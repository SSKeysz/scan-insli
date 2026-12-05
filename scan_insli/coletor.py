"""
Coleta da lista aberta no navegador.

Roda numa thread separada para a interface não travar. Toda comunicação com a
interface é feita por uma fila (queue.Queue) com mensagens:
    ("log", texto)
    ("progresso", rolagens, total_de_usuarios)
    ("fim", conjunto_de_usuarios, completo, endereco_da_pagina)   <- sempre enviada

Etapas da coleta:
    1. Descida: rola a lista até o fim, lendo os nomes a cada passo.
    2. Revisão: sobe a lista de volta até o topo, lendo de novo. Isso recupera
       nomes que o site tenha tirado da tela rápido demais na descida.
"""

import random
import re
import threading

from . import config
from .dados import extrair_usuarios
from .navegador import SessaoAba, ativar_aba, restaurar_janela

# Caminhos de um nível só ("/algo/"), usados para avisar sobre links ignorados
_REGEX_UM_NIVEL = re.compile(r"^(?:https?://[^/]+)?/([^/?#]+)/?(?:[?#].*)?$")

# -----------------------------------------------------------------------------
# JavaScript executado dentro da página (lê o HTML, não a imagem da tela)
# -----------------------------------------------------------------------------

# Acha o elemento rolável que contém a lista (normalmente dentro da janela
# pop-up [role="dialog"]) e o marca com um atributo para acharmos depois.
JS_MARCAR_CAIXA_DA_LISTA = """
(() => {
    document.querySelectorAll('[data-scaninsli]')
        .forEach(el => el.removeAttribute('data-scaninsli'));
    const raiz = document.querySelector('[role="dialog"]') || document.body;
    let melhor = null;
    for (const el of [raiz, ...raiz.querySelectorAll('*')]) {
        const estilo = getComputedStyle(el);
        const rolavel = ['auto', 'scroll'].includes(estilo.overflowY);
        if (rolavel && el.scrollHeight > el.clientHeight + 20) {
            if (!melhor || el.scrollHeight > melhor.scrollHeight) melhor = el;
        }
    }
    if (!melhor) return false;
    melhor.setAttribute('data-scaninsli', '1');
    return true;
})()
"""

# Lê os links (href) de TODA a janela da lista, e não só da parte rolável:
# assim nenhum item que o site coloque fora da área de rolagem fica de fora.
JS_LER_LINKS = """
(() => {
    const raiz = document.querySelector('[role="dialog"]')
              || document.querySelector('[data-scaninsli]');
    if (!raiz) return [];
    return [...raiz.querySelectorAll('a[href]')].map(a => a.getAttribute('href'));
})()
"""

# Rola a caixa um pedaço (fração positiva desce, negativa sobe) e informa se
# chegou ao fim ou ao topo. %s = fração da altura visível.
JS_ROLAR = """
(() => {
    const caixa = document.querySelector('[data-scaninsli]');
    if (!caixa) return {ok: false, fim: false, topo: false};
    caixa.scrollTop += Math.round(caixa.clientHeight * %s);
    const fim = caixa.scrollTop + caixa.clientHeight >= caixa.scrollHeight - 5;
    return {ok: true, fim: fim, topo: caixa.scrollTop <= 0};
})()
"""


class Coletor(threading.Thread):
    """Thread que rola a lista e junta os nomes de usuário sem duplicar."""

    def __init__(self, info_aba, tipo, fila):
        super().__init__(daemon=True)
        self.info_aba = info_aba
        self.tipo = tipo
        self.fila = fila
        self._parar = threading.Event()
        self.usuarios = set()
        self.ignorados = set()   # links de um nível que não viraram nome (diagnóstico)
        self.completo = False
        self.rolagens = 0
        self._avisou_escondida = False

    def parar(self):
        """Pedido de parada vindo do botão 'Parar'."""
        self._parar.set()

    # --- auxiliares -----------------------------------------------------------

    def _pausa(self, minimo, maximo, chance_longa=0.0):
        if random.random() < chance_longa:
            segundos = random.uniform(config.PAUSA_LONGA_MIN, config.PAUSA_LONGA_MAX)
        else:
            segundos = random.uniform(minimo, maximo)
        self._parar.wait(segundos)  # espera, mas acorda na hora se pedirem para parar

    def _ler(self, aba):
        """Lê os links visíveis agora; devolve quantos nomes novos apareceram."""
        links = aba.avaliar(JS_LER_LINKS) or []
        encontrados = extrair_usuarios(links)
        # Guarda links "de perfil" que foram descartados, para avisar no fim
        for href in links:
            casou = _REGEX_UM_NIVEL.match(href or "")
            if casou and not extrair_usuarios([href]):
                self.ignorados.add(casou.group(1))
        novos = encontrados - self.usuarios
        self.usuarios |= novos
        return len(novos)

    def _garantir_visivel(self, aba):
        """
        Página escondida (janela minimizada ou outra aba na frente) não carrega
        nomes novos. Nesse caso, traz a aba de volta e desminimiza a janela.
        Janela só coberta por outros programas continua funcionando normalmente.
        """
        if aba.visivel():
            return
        ativar_aba(self.info_aba)
        restaurar_janela(self.info_aba)
        aba.manter_ativa()
        if not self._avisou_escondida:
            self._avisou_escondida = True
            self.fila.put(("log", "O navegador foi minimizado ou trocou de aba; reabri a lista "
                                  "para não perder nomes. Pode deixar a janela atrás de outras, "
                                  "só não minimize."))
        self._parar.wait(1.5)

    def _rolar(self, aba, fracao):
        """Rola; se a página recriou a lista, marca de novo. None = lista sumiu."""
        resultado = aba.avaliar(JS_ROLAR % f"{fracao:.2f}") or {}
        self.rolagens += 1
        if not resultado.get("ok"):
            if not aba.avaliar(JS_MARCAR_CAIXA_DA_LISTA):
                return None
            return {"ok": True, "fim": False, "topo": False}
        return resultado

    def _progresso(self):
        self.fila.put(("progresso", self.rolagens, len(self.usuarios)))

    # --- coleta ---------------------------------------------------------------

    def run(self):
        try:
            self._coletar()
        except Exception as erro:
            self.fila.put(("log", f"Erro durante a coleta: {erro}"))
        finally:
            if self.ignorados:
                exemplos = ", ".join(sorted(self.ignorados)[:15])
                self.fila.put(("log", f"Links ignorados por não parecerem perfis: {exemplos}"))
            # Sempre avisa a interface, mesmo em caso de erro
            self.fila.put(("fim", set(self.usuarios), self.completo,
                           self.info_aba.get("url", "")))

    def _coletar(self):
        ativar_aba(self.info_aba)        # aba em segundo plano carrega a lista devagar
        restaurar_janela(self.info_aba)  # janela minimizada não carrega nada
        with SessaoAba(self.info_aba) as aba:
            aba.manter_ativa()           # continua ativa mesmo com você usando o PC
            if not aba.avaliar(JS_MARCAR_CAIXA_DA_LISTA):
                self.fila.put(("log", "Não encontrei uma lista rolável nessa aba. "
                                      "Confira se a janela da lista está aberta."))
                return

            self.fila.put(("log", f"Lista encontrada. Coletando {self.tipo['nome']}..."))

            # 1) DESCIDA: rola até o fim, lendo a cada passo
            sem_novos = 0
            while not self._parar.is_set():
                self._garantir_visivel(aba)
                novos = self._ler(aba)
                resultado = self._rolar(aba, random.uniform(config.ROLAGEM_MIN,
                                                            config.ROLAGEM_MAX))
                if resultado is None:
                    self.fila.put(("log", "A lista foi fechada ou sumiu da tela."))
                    return
                # No fim da lista e sem nomes novos? Conta uma tentativa
                sem_novos = sem_novos + 1 if (not novos and resultado.get("fim")) else 0
                self._progresso()
                if sem_novos >= config.TENTATIVAS_SEM_NOVOS:
                    break
                self._pausa(config.PAUSA_MIN, config.PAUSA_MAX, config.CHANCE_PAUSA_LONGA)

            if self._parar.is_set():
                self.fila.put(("log", "Coleta interrompida por você."))
                return

            # 2) REVISÃO: sobe até o topo lendo de novo (nada é carregado aqui,
            #    então as pausas podem ser curtas)
            antes = len(self.usuarios)
            self.fila.put(("log", f"Fim da lista ({antes} nomes). Revisando de baixo para cima..."))
            while not self._parar.is_set():
                self._garantir_visivel(aba)
                self._ler(aba)
                resultado = self._rolar(aba, -random.uniform(config.ROLAGEM_MIN,
                                                             config.ROLAGEM_MAX))
                if resultado is None:
                    self.fila.put(("log", "A lista sumiu durante a revisão."))
                    return
                self._progresso()
                if resultado.get("topo"):
                    self._ler(aba)
                    break
                self._pausa(config.PAUSA_REVISAO_MIN, config.PAUSA_REVISAO_MAX)

            if self._parar.is_set():
                self.fila.put(("log", "Revisão interrompida por você."))
                return

            self.completo = True
            recuperados = len(self.usuarios) - antes
            self._progresso()
            self.fila.put(("log", f"Revisão concluída: {recuperados} nome(s) a mais. "
                                  f"Total: {len(self.usuarios)}."))
