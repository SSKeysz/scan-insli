"""
Coleta da lista aberta no navegador.

Roda numa thread separada para a interface não travar. Toda comunicação com a
interface é feita por uma fila (queue.Queue) com mensagens:
    ("log", texto)
    ("progresso", rolagens, total_de_usuarios)
    ("fim", conjunto_de_usuarios, completo, endereco_da_pagina)   <- sempre enviada
"""

import random
import threading

from . import config
from .dados import extrair_usuarios
from .navegador import SessaoAba, ativar_aba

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

# Lê os links (href) de dentro da caixa da lista.
JS_LER_LINKS = """
(() => {
    const caixa = document.querySelector('[data-scaninsli]')
               || document.querySelector('[role="dialog"]');
    if (!caixa) return [];
    return [...caixa.querySelectorAll('a[href]')].map(a => a.getAttribute('href'));
})()
"""

# Rola a caixa um pedaço e informa se chegou ao fim. %s = fração da altura.
JS_ROLAR = """
(() => {
    const caixa = document.querySelector('[data-scaninsli]');
    if (!caixa) return {ok: false, fim: false};
    caixa.scrollTop += Math.round(caixa.clientHeight * %s);
    const fim = caixa.scrollTop + caixa.clientHeight >= caixa.scrollHeight - 5;
    return {ok: true, fim: fim};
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
        self.completo = False

    def parar(self):
        """Pedido de parada vindo do botão 'Parar'."""
        self._parar.set()

    def _pausa_aleatoria(self):
        if random.random() < config.CHANCE_PAUSA_LONGA:
            segundos = random.uniform(config.PAUSA_LONGA_MIN, config.PAUSA_LONGA_MAX)
        else:
            segundos = random.uniform(config.PAUSA_MIN, config.PAUSA_MAX)
        self._parar.wait(segundos)  # espera, mas acorda na hora se pedirem para parar

    def run(self):
        try:
            self._coletar()
        except Exception as erro:
            self.fila.put(("log", f"Erro durante a coleta: {erro}"))
        finally:
            # Sempre avisa a interface, mesmo em caso de erro
            self.fila.put(("fim", set(self.usuarios), self.completo,
                           self.info_aba.get("url", "")))

    def _coletar(self):
        ativar_aba(self.info_aba)   # aba em segundo plano carrega a lista devagar
        with SessaoAba(self.info_aba) as aba:
            if not aba.avaliar(JS_MARCAR_CAIXA_DA_LISTA):
                self.fila.put(("log", "Não encontrei uma lista rolável nessa aba. "
                                      "Confira se a janela da lista está aberta."))
                return

            self.fila.put(("log", f"Lista encontrada. Coletando {self.tipo['nome']}..."))
            sem_novos = 0
            rolagens = 0

            while not self._parar.is_set():
                # 1) Lê os nomes carregados agora
                novos = extrair_usuarios(aba.avaliar(JS_LER_LINKS)) - self.usuarios
                self.usuarios |= novos

                # 2) Rola um pedaço aleatório
                fracao = random.uniform(config.ROLAGEM_MIN, config.ROLAGEM_MAX)
                resultado = aba.avaliar(JS_ROLAR % f"{fracao:.2f}") or {}
                rolagens += 1

                # A página pode recriar a lista; nesse caso, marca de novo
                if not resultado.get("ok"):
                    if not aba.avaliar(JS_MARCAR_CAIXA_DA_LISTA):
                        self.fila.put(("log", "A lista foi fechada ou sumiu da tela."))
                        return
                    continue

                # 3) No fim da lista e sem nomes novos? Conta uma tentativa
                if not novos and resultado.get("fim"):
                    sem_novos += 1
                else:
                    sem_novos = 0

                self.fila.put(("progresso", rolagens, len(self.usuarios)))

                if sem_novos >= config.TENTATIVAS_SEM_NOVOS:
                    self.completo = True
                    self.fila.put(("log", "Fim da lista alcançado."))
                    return

                self._pausa_aleatoria()

            self.fila.put(("log", "Coleta interrompida por você."))
