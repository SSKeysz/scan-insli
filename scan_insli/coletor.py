"""
Coleta da lista aberta no navegador.

Roda numa thread separada para a interface não travar. Toda comunicação com a
interface é feita por uma fila (queue.Queue) com mensagens:
    ("log", texto)
    ("progresso", rolagens, total_de_usuarios)
    ("fim", conjunto_de_usuarios, completo, endereco_da_pagina)   <- sempre enviada

Duas fontes de nomes, usadas juntas:
    - a TELA: os links e fotos de perfil da janela da lista;
    - a REDE: os dados que o Instagram manda para a página a cada pedaço da
      lista (o mesmo que aparece na aba "Rede" do Inspecionar). Essa é a fonte
      mais certeira: traz o nome exato de cada conta e diz quando a lista acabou.

Etapas da coleta:
    1. Descida: rola a lista até o fim, lendo os nomes a cada passo.
    2. Revisão: sobe a lista de volta até o topo, lendo de novo.
    3. Complemento: se a tela travou antes do fim, pede os pedaços que faltam
       direto ao Instagram (com pausas), usando o mesmo pedido que o site usa.
"""

import random
import re
import threading
from datetime import datetime
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from . import config
from .dados import (endereco_da_lista, extrair_de_fotos, extrair_usuarios, ler_pedaco_da_lista,
                    perfil_da_url)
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

# Lê TODA a janela da lista (não só a parte rolável) e devolve:
#   links     -> endereços dos links (fonte principal dos nomes)
#   fotos     -> descrições das fotos de perfil ("Foto do perfil de fulano"),
#                segunda fonte para linhas cujo nome não é um link
#   suspeitos -> textos com cara de nome de usuário que não vieram de link nem
#                de foto, com o HTML da linha (para diagnóstico)
JS_LER = """
(() => {
    const raiz = document.querySelector('[role="dialog"]')
              || document.querySelector('[data-scaninsli]');
    if (!raiz) return {links: [], fotos: [], suspeitos: []};
    const links = [...raiz.querySelectorAll('a[href]')].map(a => a.getAttribute('href'));
    const fotos = [...raiz.querySelectorAll('img[alt]')].map(i => i.getAttribute('alt'));

    const conhecidos = new Set();
    for (const h of links) {
        const m = (h || '').replace(/^https?:\\/\\/[^/]+/, '').match(/^\\/([^/?#]+)\\/?$/);
        if (m) conhecidos.add(m[1].toLowerCase());
    }
    const pareceUsuario = /^(?=.*[a-z])[a-z0-9._]{3,30}$/;
    const suspeitos = [];
    for (const el of raiz.querySelectorAll('span, div, a, p, h1, h2, h3')) {
        if (el.children.length) continue;
        const t = (el.textContent || '').trim();
        if (!pareceUsuario.test(t) || conhecidos.has(t)) continue;
        if (fotos.some(a => (a || '').toLowerCase().includes(t))) continue;
        // sobe até a "linha" da lista
        let linha = el;
        while (linha.parentElement && linha.parentElement !== raiz
               && (linha.parentElement.textContent || '').length < 250) {
            linha = linha.parentElement;
        }
        // Linha que já tem link de perfil ou foto de perfil já foi lida: o texto
        // é só o nome de exibição da pessoa, não um perfil perdido.
        if (linha.querySelector('a[href], img[alt]')) continue;
        // HTML enxuto (sem classes/estilos/endereços de imagem) para diagnóstico
        const copia = linha.cloneNode(true);
        for (const e of [copia, ...copia.querySelectorAll('*')]) {
            for (const at of ['class', 'style', 'src', 'srcset', 'crossorigin', 'draggable']) {
                e.removeAttribute(at);
            }
        }
        suspeitos.push({texto: t, html: copia.outerHTML.slice(0, 3000)});
    }
    return {links, fotos, suspeitos};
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


# Textos dos contadores do perfil ("785 seguidores"). %s = followers/following
# Procura no link do contador e, se o site não usar link, em qualquer texto curto
# fora da janela da lista que tenha número + "seguidores"/"seguindo".
JS_CONTADOR = """
(() => {
    const alvo = '%s';
    const palavras = alvo === 'followers' ? ['seguidores', 'followers'] : ['seguindo', 'following'];
    const outras = alvo === 'followers' ? ['seguindo', 'following'] : ['seguidores', 'followers'];
    const dialogo = document.querySelector('[role="dialog"]');
    const textos = [];
    const comTitulo = (el) => {
        for (const s of el.querySelectorAll('[title]')) {
            const t = s.getAttribute('title') || '';
            if (/[0-9]/.test(t)) textos.push(t + ' ' + palavras[0]);
        }
    };
    for (const a of document.querySelectorAll('a[href]')) {
        const h = (a.getAttribute('href') || '').split('?')[0];
        if (h.endsWith('/' + alvo + '/') || h.endsWith('/' + alvo)) {
            comTitulo(a);
            textos.push((a.textContent || '') + ' ' + palavras[0]);
        }
    }
    for (const el of document.querySelectorAll('a, button, [role="button"], [role="link"], li, span, div')) {
        if (dialogo && dialogo.contains(el)) continue;
        const t = (el.textContent || '').trim();
        if (!t || t.length > 40 || !/[0-9]/.test(t)) continue;
        const tl = t.toLowerCase();
        if (!palavras.some(p => tl.includes(p))) continue;
        // Bloco que contém os DOIS contadores ("56 seguidores 52 seguindo") é
        // ambíguo: os números escondidos dentro dele podem ser do outro tipo.
        // Só usa blocos que falam apenas da lista que está sendo coletada.
        if (outras.some(p => tl.includes(p))) continue;
        comTitulo(el);
        textos.push(t);
    }
    return textos;
})()
"""

# O site está mostrando o ícone de "carregando" dentro da janela da lista?
JS_CARREGANDO = """
(() => {
    const r = document.querySelector('[role="dialog"]') || document.body;
    return !!r.querySelector('[role="progressbar"], svg[aria-label*="arregando" i], '
                          + 'svg[aria-label*="oading" i]');
})()
"""

# "Cutucão" para destravar a lista: sobe um pouco e desce até o fim de novo.
# O site só pede o próximo bloco de nomes quando percebe que você CHEGOU ao
# fim; se um pedido falhou, ficar parado no fim não dispara outro.
JS_SUBIR_UM_POUCO = """
(() => {
    const c = document.querySelector('[data-scaninsli]');
    if (!c) return false;
    c.scrollTop = Math.max(0, c.scrollTop - c.clientHeight * 1.5);
    c.dispatchEvent(new Event('scroll'));
    return true;
})()
"""
JS_IR_AO_FIM = """
(() => {
    const c = document.querySelector('[data-scaninsli]');
    if (!c) return false;
    c.scrollTop = c.scrollHeight;
    c.dispatchEvent(new Event('scroll'));
    c.dispatchEvent(new WheelEvent('wheel', {deltaY: 300, bubbles: true}));
    return true;
})()
"""


# Número seguido da palavra do tipo certo. Separado por tipo para que, num
# trecho como "785 seguidores 52 seguindo", cada lista pegue o SEU número.
_PALAVRAS_CONTADOR = {
    "followers": "seguidores|followers",
    "following": "seguindo|following",
}


def _regex_contador(alvo):
    return re.compile(
        r"(\d[\d.,]*(?:\s*(?:mil|mi|k|m)\b)?)\s*(?:" + _PALAVRAS_CONTADOR[alvo] + r")",
        re.IGNORECASE)


def interpretar_contagem(texto):
    """
    "785" -> (785, True)   "1.234" -> (1234, True)
    "1,2 mil" / "12.3K" -> (1200, False) / (12300, False)   (aproximado)
    """
    t = (texto or "").strip().lower().replace("\u00a0", " ")
    m = re.search(r"(\d[\d.,]*)\s*(mil|mi|k|m)?\b", t)
    if not m:
        return None
    numero, sufixo = m.group(1), m.group(2)
    if sufixo:
        multiplicador = {"mil": 1_000, "k": 1_000, "mi": 1_000_000, "m": 1_000_000}[sufixo]
        partes = re.split(r"[.,]", numero)
        valor = float(partes[0] + ("." + partes[1] if len(partes) > 1 else ""))
        return int(valor * multiplicador), False
    return int(re.sub(r"[.,]", "", numero)), True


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
        self.por_link = set()    # nomes achados pelos links
        self.por_foto = set()    # nomes achados pelas fotos de perfil
        self.suspeitos = {}      # texto com cara de usuário -> HTML da linha
        self.completo = False
        self.rolagens = 0
        self._avisou_escondida = False
        self.esperado = None     # total mostrado no perfil (ex: 785)
        self.esperado_exato = True
        # Rede (dados que o site recebe)
        self.por_rede = set()
        self.rede_primeira = False   # recebeu o primeiro pedaço da lista
        self.rede_fim = False        # o site disse que a lista acabou
        self.convergiu = False       # uma passada inteira não achou nada novo
        self.rede_falhas = 0         # pedaços que não deu para ler
        self.rede_erro = None        # recusa do site (ex.: "Please wait...")
        self._modelo = None          # (endereço, cabeçalhos) de um pedido da lista
        self._pedidos_feitos = set() # max_id já pedidos (None = primeiro pedaço)
        self._proximos = []          # max_id anunciados pelo site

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
        """Lê a lista carregada agora; devolve quantos nomes novos apareceram."""
        leitura = aba.avaliar(JS_LER) or {}
        links = leitura.get("links") or []
        de_links = extrair_usuarios(links)
        de_fotos = extrair_de_fotos(leitura.get("fotos"))
        self.por_link |= de_links
        self.por_foto |= de_fotos
        encontrados = de_links | de_fotos
        for item in leitura.get("suspeitos") or []:
            self.suspeitos.setdefault(item.get("texto", ""), item.get("html", ""))
        # Guarda links "de perfil" que foram descartados, para avisar no fim
        for href in links:
            casou = _REGEX_UM_NIVEL.match(href or "")
            if casou and not extrair_usuarios([href]):
                self.ignorados.add(casou.group(1))
        encontrados |= self._ler_rede(aba)
        novos = encontrados - self.usuarios
        self.usuarios |= novos
        return len(novos)

    def _ler_rede(self, aba):
        """Nomes dos pedaços da lista que chegaram pela rede desde a última leitura."""
        nomes = set()
        try:
            respostas = aba.respostas_novas()
        except Exception:
            return nomes
        for url, cabecalhos, corpo in respostas:
            pedaco = ler_pedaco_da_lista(url, corpo) if corpo is not None else None
            if pedaco is None:
                self.rede_falhas += 1
                continue
            if pedaco.erro:
                self.rede_erro = pedaco.erro
                continue
            self.rede_erro = None
            self._modelo = (url, {k: v for k, v in cabecalhos.items()
                                  if k.lower().startswith("x-")})
            self._pedidos_feitos.add((parse_qs(urlsplit(url).query).get("max_id") or [None])[0])
            nomes |= pedaco.usuarios
            self.rede_primeira |= pedaco.primeiro
            self.rede_fim |= pedaco.fim
            if pedaco.proximo:
                self._proximos.append(pedaco.proximo)
        self.por_rede |= nomes
        return nomes

    def _proximo_pendente(self):
        """Próximo pedaço anunciado pelo site que ainda não foi pedido."""
        if not self.rede_primeira and None not in self._pedidos_feitos:
            return ("primeiro", None)
        for max_id in self._proximos:
            if max_id not in self._pedidos_feitos:
                return ("max_id", max_id)
        return None

    def _pedir_pedaco(self, aba, max_id):
        """Pede um pedaço da lista ao site, igual a página faz ao rolar."""
        url, cabecalhos = self._modelo
        partes = urlsplit(url)
        consulta = parse_qs(partes.query)
        consulta.pop("max_id", None)
        if max_id is not None:
            consulta["max_id"] = [max_id]
        self._pedidos_feitos.add(max_id)
        status = aba.buscar(urlunsplit(partes._replace(query=urlencode(consulta, doseq=True))),
                            cabecalhos)
        self._parar.wait(0.3)
        if status != 200:
            self.rede_erro = f"o site respondeu com o código {status}"
        return self._ler(aba)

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

    def _ler_total_esperado(self, aba):
        """Lê o número que o perfil mostra (ex: 785 seguidores), se der."""
        try:
            textos = aba.avaliar(JS_CONTADOR % self.tipo["url"]) or []
        except Exception:
            return
        regex = _regex_contador(self.tipo["url"])
        aproximado = None
        for texto in textos:
            casou = regex.search(texto or "")
            lido = interpretar_contagem(casou.group(1)) if casou else None
            if lido and lido[1]:
                self.esperado, self.esperado_exato = lido
                return
            if lido and not aproximado:
                aproximado = lido
        if aproximado:
            self.esperado, self.esperado_exato = aproximado

    def _tolerancia(self):
        """
        Quantos nomes podem faltar sem desconfiar. O contador do perfil inclui
        contas desativadas/suspensas que nunca aparecem na lista.
        """
        margem = max(5, round(self.esperado * 0.03))
        if not self.esperado_exato:            # "1,2 mil" pode ser 1.150 a 1.249
            margem = max(margem, round(self.esperado * 0.05))
        return margem

    def _faltando(self):
        return None if not self.esperado else self.esperado - len(self.usuarios)

    def _destravar(self, aba, espera):
        """Cutuca a lista (sobe e desce) e espera o site responder."""
        aba.avaliar(JS_SUBIR_UM_POUCO)
        self._parar.wait(1.0)
        aba.avaliar(JS_IR_AO_FIM)
        self.rolagens += 1
        self._parar.wait(espera)

    def _progresso(self):
        self.fila.put(("progresso", self.rolagens, len(self.usuarios)))

    # --- coleta ---------------------------------------------------------------

    def run(self):
        try:
            self._coletar()
        except Exception as erro:
            self.fila.put(("log", f"Erro durante a coleta: {erro}"))
        finally:
            self._relatorio_diagnostico()
            if self.ignorados:
                exemplos = ", ".join(sorted(self.ignorados)[:15])
                self.fila.put(("log", f"Links ignorados por não parecerem perfis: {exemplos}"))
            # Sempre avisa a interface, mesmo em caso de erro
            self.fila.put(("fim", set(self.usuarios), self.completo,
                           self.info_aba.get("url", "")))

    def _relatorio_diagnostico(self):
        """Informa no registro de onde vieram os nomes e salva os casos estranhos."""
        if self.usuarios:
            self.fila.put(("log", f"Fontes: {len(self.por_rede)} nome(s) pelos dados do site, "
                                  f"{len(self.por_link)} pelo link, "
                                  f"{len(self.por_foto)} pela foto de perfil, "
                                  f"{len(self.usuarios)} no total."))
        so_rede = self.por_rede - self.por_link - self.por_foto
        if so_rede:
            self.fila.put(("log", f"{len(so_rede)} nome(s) vieram só pelos dados do site (não "
                                  f"apareceram na tela): {', '.join(sorted(so_rede)[:10])}"))
        so_foto = self.por_foto - self.por_link
        if so_foto:
            self.fila.put(("log", f"{len(so_foto)} nome(s) achado(s) só pela foto de perfil "
                                  f"(a linha não tinha link): {', '.join(sorted(so_foto)[:10])}"))
        suspeitos = {t: h for t, h in self.suspeitos.items() if t not in self.usuarios}
        if not suspeitos:
            return
        pasta = config.PASTA_BASE / "diagnostico"
        try:
            pasta.mkdir(parents=True, exist_ok=True)
            arquivo = pasta / f"{self.tipo['chave']}_{datetime.now():%Y-%m-%d_%H-%M-%S}.txt"
            with open(arquivo, "w", encoding="utf-8") as saida:
                saida.write("Textos com cara de nome de usuário que NÃO foram coletados.\n"
                            "Pode ser nome de exibição (normal) ou um perfil perdido.\n\n")
                for texto, html in sorted(suspeitos.items()):
                    saida.write(f"=== {texto} ===\n{html}\n\n")
            self.fila.put(("log", f"Atenção: {len(suspeitos)} texto(s) parecido(s) com nome de "
                                  f"usuário não foram coletados: {', '.join(sorted(suspeitos)[:10])}. "
                                  f"Detalhes salvos em: {arquivo}"))
        except OSError:
            pass

    def _coletar(self):
        ativar_aba(self.info_aba)        # aba em segundo plano carrega a lista devagar
        restaurar_janela(self.info_aba)  # janela minimizada não carrega nada
        with SessaoAba(self.info_aba) as aba:
            aba.manter_ativa()           # continua ativa mesmo com você usando o PC
            try:                          # lê os dados da lista que o site recebe
                aba.ouvir_rede(lambda url: endereco_da_lista(url, self.tipo["url"]))
            except Exception:
                pass
            if not aba.avaliar(JS_MARCAR_CAIXA_DA_LISTA):
                self.fila.put(("log", "Não encontrei uma lista rolável nessa aba. "
                                      "Confira se a janela da lista está aberta."))
                return

            perfil = perfil_da_url(self.info_aba.get("url", ""))
            dono = f" de @{perfil}" if perfil else ""
            self.fila.put(("log", f"Lista encontrada. Coletando {self.tipo['nome']}{dono}..."))

            # Total que o perfil mostra: serve para saber se a lista travou no meio
            self._ler_total_esperado(aba)
            if self.esperado:
                aprox = "" if self.esperado_exato else "cerca de "
                self.fila.put(("log", f"O perfil mostra {aprox}{self.esperado} "
                                      f"{self.tipo['nome'].lower()}."))

            # 1) DESCIDA: rola até o fim, lendo a cada passo
            sem_novos = 0
            carregando_seguidos = 0
            esperas = list(config.ESPERAS_DESTRAVAR)   # segundos, cada vez maiores
            while not self._parar.is_set():
                self._garantir_visivel(aba)
                novos = self._ler(aba)
                resultado = self._rolar(aba, random.uniform(config.ROLAGEM_MIN,
                                                            config.ROLAGEM_MAX))
                if resultado is None:
                    self.fila.put(("log", "A lista foi fechada ou sumiu da tela."))
                    return

                if novos:
                    sem_novos = carregando_seguidos = 0
                    esperas = list(config.ESPERAS_DESTRAVAR)   # voltou a andar: zera
                elif resultado.get("fim"):
                    # No fim e sem nomes novos. Se o site mostra "carregando",
                    # ainda não conta como fim (até um limite, caso o ícone trave).
                    if aba.avaliar(JS_CARREGANDO) and carregando_seguidos < 30:
                        carregando_seguidos += 1
                    else:
                        sem_novos += 1
                else:
                    sem_novos = 0
                self._progresso()

                if sem_novos >= config.TENTATIVAS_SEM_NOVOS:
                    self._ler(aba)
                    if self.rede_fim or self._modelo:
                        break   # a rede diz que acabou, ou o complemento pega o resto
                    faltando = self._faltando()
                    # Quantas vezes tentar destravar:
                    #   faltando muita gente -> todas as esperas da configuração
                    #   faltando poucos, ou total desconhecido -> 2 tentativas
                    #   lista completa -> nenhuma
                    if faltando is None or 0 < faltando <= self._tolerancia():
                        limite = 2
                    elif faltando > self._tolerancia():
                        limite = len(config.ESPERAS_DESTRAVAR)
                    else:
                        limite = 0
                    feitas = len(config.ESPERAS_DESTRAVAR) - len(esperas)
                    if feitas < limite and esperas:
                        espera = esperas.pop(0)
                        quanto = f" de {self.esperado}" if self.esperado else ""
                        self.fila.put(("log", f"A lista parou em {len(self.usuarios)}{quanto}. "
                                              f"Tentando destravar (aguardando {espera}s)..."))
                        self._destravar(aba, espera)
                        sem_novos = 0
                        continue
                    break
                self._pausa(config.PAUSA_MIN, config.PAUSA_MAX, config.CHANCE_PAUSA_LONGA)

            if self._parar.is_set():
                self.fila.put(("log", "Coleta interrompida por você."))
                return

            # 2) REVISÃO: sobe até o topo lendo de novo (nada é carregado aqui,
            #    então as pausas podem ser curtas)
            antes = len(self.usuarios)
            self.fila.put(("log", f"Descida concluída ({antes} nomes). Revisando de baixo para cima..."))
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

            recuperados = len(self.usuarios) - antes
            self._progresso()
            self.fila.put(("log", f"Revisão concluída: {recuperados} nome(s) a mais. "
                                  f"Total: {len(self.usuarios)}."))

            # 3) COMPLEMENTO: pede ao site os pedaços que a tela não mostrou.
            #    Se o total ficar longe do número do perfil, refaz a leitura
            #    inteira (até 3 vezes) e junta os nomes de todas as passadas.
            # O Instagram às vezes pula contas numa leitura e entrega na outra.
            # Por isso só para quando uma passada inteira NÃO acrescenta ninguém
            # (resultado estável) ou quando o total já bate com o perfil.
            passada = 0
            self.convergiu = False
            while True:
                antes_da_passada = len(self.usuarios)
                self._complementar_pela_rede(aba)
                if self._parar.is_set():
                    self.fila.put(("log", "Coleta interrompida por você."))
                    return
                faltando = self._faltando()
                acrescentou = len(self.usuarios) - antes_da_passada
                if passada > 0 and acrescentou == 0:
                    self.convergiu = True
                if (not self._modelo or faltando is None or faltando <= 0
                        or self.convergiu or passada >= 8):
                    break
                passada += 1
                espera = min(30 + 10 * passada, 60)
                self.fila.put(("log", f"Faltam {faltando} nomes em relação ao perfil. Lendo de novo "
                                      f"pelo site para conferir (passada {passada} de 8) "
                                      f"em {espera}s..."))
                self._parar.wait(espera)
                self.rede_fim = self.rede_primeira = False
                self.rede_erro = None
                self._pedidos_feitos = set()
                self._proximos = []

            faltando = self._faltando()
            confere = faltando is None or faltando <= self._tolerancia()
            if self.rede_primeira and self.rede_fim and not self.rede_falhas and confere:
                self._concluir_pela_rede()
                return
            if not self._modelo:
                self.fila.put(("log", "Não consegui ler os dados da lista pela rede; "
                                      "usei só a leitura da tela."))

            faltando = self._faltando()
            if faltando is not None and faltando > self._tolerancia():
                # Faltou gente demais: o Instagram parou de mandar a lista
                self.completo = False
                self.fila.put(("log", f"Coletados {len(self.usuarios)} de {self.esperado}: o site "
                                      "parou de enviar a lista antes do fim. Isso costuma "
                                      "acontecer quando o Instagram limita acessos seguidos. "
                                      "Espere uns 15 minutos e colete de novo."))
            else:
                self.completo = True
                if faltando:
                    self.fila.put(("log", f"Coletados {len(self.usuarios)} de {self.esperado}. "
                                          f"A diferença de {faltando} costuma ser de contas "
                                          "desativadas ou suspensas, que o perfil conta mas a "
                                          "lista não mostra."))


    def _complementar_pela_rede(self, aba):
        if not self._modelo or self.rede_fim and self.rede_primeira:
            return
        avisou = False
        esperas = list(config.ESPERAS_DESTRAVAR)
        pedidos = 0
        while not self._parar.is_set():
            pendente = self._proximo_pendente()
            if not pendente:
                break
            if not avisou:
                avisou = True
                self.fila.put(("log", f"A tela mostrou {len(self.usuarios)} nomes. Pedindo os "
                                      "pedaços que faltam direto ao Instagram..."))
            self._pedir_pedaco(aba, pendente[1])
            self._progresso()
            if self.rede_erro:
                if not esperas:
                    self.fila.put(("log", f"O Instagram recusou continuar ({self.rede_erro})."))
                    break
                espera = esperas.pop(0)
                self.fila.put(("log", f"O Instagram pediu para esperar ({self.rede_erro}). "
                                      f"Tentando de novo em {espera}s..."))
                self._pedidos_feitos.discard(pendente[1])   # tenta o mesmo pedaço de novo
                self._parar.wait(espera)
                continue
            pedidos += 1
            if pedidos > 3000:      # trava de segurança contra repetição sem fim
                break
            self._pausa(config.PAUSA_MIN, config.PAUSA_MAX, config.CHANCE_PAUSA_LONGA)
        if avisou:
            self.fila.put(("log", f"Complemento concluído. Total: {len(self.usuarios)}."))

    def _concluir_pela_rede(self):
        """A lista inteira veio pela rede: ela é a referência final."""
        so_tela = self.usuarios - self.por_rede
        if so_tela:
            # Ex.: "Sugestões para você" no fim da lista de Seguindo
            self.usuarios -= so_tela
            self.fila.put(("log", f"{len(so_tela)} nome(s) apareceram na tela mas não fazem parte "
                                  f"da lista enviada pelo Instagram (ex.: sugestões) e ficaram de "
                                  f"fora: {', '.join(sorted(so_tela)[:10])}"))
        self.completo = True
        total = len(self.usuarios)
        faltando = self._faltando()
        if faltando and faltando > 0:
            if self.convergiu:
                self.fila.put(("log", f"A última leitura inteira não achou nenhum nome novo: a lista "
                                      f"estabilizou em {total}. Os {faltando} que faltam para o "
                                      f"número do perfil ({self.esperado}) não vieram em nenhuma "
                                      "leitura; provavelmente são contas desativadas, suspensas ou "
                                      "com restrição."))
            else:
                self.fila.put(("log", f"Chegaram {total} nomes, mas a lista ainda não estabilizou "
                                      f"(faltam {faltando} para {self.esperado}). Se quiser mais "
                                      "precisão, colete de novo mais tarde."))
                self.completo = False
        else:
            self.fila.put(("log", f"O Instagram enviou a lista inteira e todos os {total} nomes "
                                  "foram coletados."))
