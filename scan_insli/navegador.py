"""
Comunicação com o navegador.

O app abre o Chrome (ou Edge) com a "porta de depuração" ligada e conversa com
ele pelo Chrome DevTools Protocol, usando só um WebSocket. Isso permite ler o
HTML da página (os links dos perfis) sem tirar print e sem OCR, e mantém o
.exe pequeno (não precisa embutir um navegador).
"""

import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import websocket  # pacote "websocket-client"

from .config import PASTA_PERFIL_NAVEGADOR, PORTA_DEPURACAO, URL_INICIAL

ENDERECO = f"http://127.0.0.1:{PORTA_DEPURACAO}"

# Abridor de URLs que ignora proxies do sistema (o endereço é local).
_abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))

_PREFIXOS_INTERNOS = ("devtools://", "chrome://", "edge://", "chrome-extension://", "about:")


class NavegadorIndisponivel(Exception):
    """O navegador não está aberto em modo leitura (porta fechada)."""


# =============================================================================
# ABRIR O NAVEGADOR
# =============================================================================

def encontrar_navegador():
    """Procura o Chrome e, se não houver, o Edge. Devolve o caminho ou None."""
    candidatos = []
    if sys.platform.startswith("win"):
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                     os.environ.get("LOCALAPPDATA")):
            if base:
                candidatos.append(Path(base) / "Google/Chrome/Application/chrome.exe")
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
            if base:
                candidatos.append(Path(base) / "Microsoft/Edge/Application/msedge.exe")
    elif sys.platform == "darwin":
        candidatos += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                       Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for caminho in candidatos:
        if caminho.exists():
            return str(caminho)
    for nome in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        achado = shutil.which(nome)
        if achado:
            return achado
    return None


def abrir_navegador():
    """Abre uma janela do navegador em modo leitura, com perfil próprio."""
    executavel = encontrar_navegador()
    if not executavel:
        raise FileNotFoundError("Não encontrei o Google Chrome nem o Microsoft Edge instalados.")
    PASTA_PERFIL_NAVEGADOR.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(
        [
            executavel,
            f"--remote-debugging-port={PORTA_DEPURACAO}",
            f"--user-data-dir={PASTA_PERFIL_NAVEGADOR}",
            "--no-first-run",
            "--no-default-browser-check",
            # Não "congelar" a página quando a janela fica atrás de outras ou
            # perde o foco: assim a coleta continua enquanto você usa o PC.
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-features=CalculateNativeWinOcclusion",
            URL_INICIAL,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


# =============================================================================
# ABAS
# =============================================================================

def listar_abas():
    """Lista as abas abertas no navegador em modo leitura."""
    try:
        with _abridor.open(f"{ENDERECO}/json/list", timeout=3) as resposta:
            itens = json.load(resposta)
    except (OSError, ValueError) as erro:
        raise NavegadorIndisponivel(str(erro)) from erro
    return [
        item for item in itens
        if item.get("type") == "page"
        and item.get("webSocketDebuggerUrl")
        and not item.get("url", "").startswith(_PREFIXOS_INTERNOS)
    ]


def ativar_aba(info_aba):
    """
    Traz a aba da lista para a frente. O navegador desacelera abas em segundo
    plano, e aí a lista para de carregar nomes novos durante a rolagem.
    """
    try:
        with _abridor.open(f"{ENDERECO}/json/activate/{info_aba['id']}", timeout=3):
            pass
    except (OSError, KeyError):
        pass  # não é crítico: a coleta tenta mesmo assim


def _comando_navegador(metodo, parametros=None):
    """Envia um comando ao navegador como um todo (não a uma aba)."""
    with _abridor.open(f"{ENDERECO}/json/version", timeout=3) as resposta:
        url_ws = json.load(resposta)["webSocketDebuggerUrl"]
    ws = websocket.create_connection(url_ws, timeout=5, suppress_origin=True)
    try:
        ws.send(json.dumps({"id": 1, "method": metodo, "params": parametros or {}}))
        while True:
            mensagem = json.loads(ws.recv())
            if mensagem.get("id") == 1:
                if "error" in mensagem:
                    raise RuntimeError(mensagem["error"].get("message"))
                return mensagem.get("result", {})
    finally:
        ws.close()


def restaurar_janela(info_aba):
    """
    Se a janela do navegador estiver minimizada, volta ao tamanho normal.
    Janela minimizada não carrega nomes novos na lista. Devolve True se
    precisou restaurar.
    """
    try:
        janela = _comando_navegador("Browser.getWindowForTarget", {"targetId": info_aba["id"]})
        if janela.get("bounds", {}).get("windowState") != "minimized":
            return False
        _comando_navegador("Browser.setWindowBounds", {
            "windowId": janela["windowId"], "bounds": {"windowState": "normal"}})
        return True
    except Exception:
        return False


class SessaoAba:
    """Conexão com uma aba: permite executar JavaScript e ler o resultado."""

    def __init__(self, info_aba, tempo_limite=20):
        # suppress_origin: o Chrome recusa conexões com cabeçalho Origin externo
        self._ws = websocket.create_connection(
            info_aba["webSocketDebuggerUrl"], timeout=tempo_limite, suppress_origin=True
        )
        self._proximo_id = 0
        # Escuta da rede (veja ouvir_rede): pedidos da lista e respostas prontas
        self._filtro_rede = None
        self._pedidos = {}
        self._prontos = []

    def comando(self, metodo, parametros=None):
        """Envia um comando do DevTools Protocol para a aba e devolve o resultado."""
        self._proximo_id += 1
        meu_id = self._proximo_id
        self._ws.send(json.dumps({"id": meu_id, "method": metodo, "params": parametros or {}}))
        while True:  # ignora eventos até chegar a resposta com o nosso id
            mensagem = json.loads(self._ws.recv())
            if mensagem.get("id") == meu_id:
                break
            self._tratar_evento(mensagem)
        if "error" in mensagem:
            raise RuntimeError(mensagem["error"].get("message", "erro do navegador"))
        return mensagem.get("result", {})

    # --- rede: lê os dados que o site recebe (como a aba "Rede" do Inspecionar)

    def _tratar_evento(self, mensagem):
        metodo = mensagem.get("method")
        if not self._filtro_rede or not metodo:
            return
        p = mensagem.get("params") or {}
        if metodo == "Network.requestWillBeSent":
            pedido = p.get("request") or {}
            if self._filtro_rede(pedido.get("url", "")):
                self._pedidos[p.get("requestId")] = {"id": p.get("requestId"),
                                                     "url": pedido.get("url", ""),
                                                     "headers": pedido.get("headers") or {}}
        elif metodo == "Network.loadingFinished" and p.get("requestId") in self._pedidos:
            self._prontos.append(p["requestId"])
        elif metodo == "Network.loadingFailed":
            self._pedidos.pop(p.get("requestId"), None)

    def ouvir_rede(self, filtro_url):
        """Passa a guardar as respostas cujo endereço passe no filtro."""
        self._filtro_rede = filtro_url
        self.comando("Network.enable", {"maxTotalBufferSize": 100_000_000,
                                        "maxResourceBufferSize": 20_000_000})

    def respostas_novas(self):
        """
        Respostas que terminaram de chegar desde a última chamada, como
        [(url, cabecalhos_do_pedido, corpo_ou_None)]. corpo None = não deu para ler.
        """
        self.comando("Runtime.evaluate", {"expression": "0"})  # recebe eventos pendentes
        saida = []
        while self._prontos:
            pedido = self._pedidos.pop(self._prontos.pop(0), None)
            if not pedido:
                continue
            try:
                r = self.comando("Network.getResponseBody", {"requestId": pedido["id"]})
                corpo = r.get("body", "")
                if r.get("base64Encoded"):
                    corpo = base64.b64decode(corpo).decode("utf-8", "replace")
            except Exception:
                corpo = None
            saida.append((pedido["url"], pedido["headers"], corpo))
        return saida

    def buscar(self, url, cabecalhos):
        """
        Pede um endereço de dentro da página (com o login dela), como o próprio
        site faz ao rolar a lista. A resposta é capturada pela escuta da rede.
        Devolve o código HTTP (ou -1 se falhou).
        """
        js = ("(async () => { try { const r = await fetch(%s, {credentials: 'include', "
              "headers: %s}); await r.text(); return r.status; } catch (e) { return -1; } })()"
              % (json.dumps(url), json.dumps(cabecalhos)))
        r = self.comando("Runtime.evaluate", {"expression": js, "awaitPromise": True,
                                              "returnByValue": True})
        return (r.get("result") or {}).get("value", -1)

    def avaliar(self, expressao):
        """Executa uma expressão JavaScript na página e devolve o valor."""
        resultado = self.comando("Runtime.evaluate",
                                 {"expression": expressao, "returnByValue": True})
        if "exceptionDetails" in resultado:
            raise RuntimeError("Erro ao executar o script na página.")
        return resultado["result"].get("value")

    def manter_ativa(self):
        """
        Faz a página agir como se estivesse em foco e ativa, mesmo com você
        usando outras janelas. Se o navegador não aceitar, segue sem isso.
        """
        for metodo, parametros in (("Emulation.setFocusEmulationEnabled", {"enabled": True}),
                                   ("Page.setWebLifecycleState", {"state": "active"})):
            try:
                self.comando(metodo, parametros)
            except Exception:
                pass

    def visivel(self):
        """False quando a página está escondida (janela minimizada ou outra aba na frente)."""
        try:
            return self.avaliar("document.visibilityState") != "hidden"
        except Exception:
            return True

    def fechar(self):
        try:
            self._ws.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fechar()


def aba_tem_janela_aberta(info_aba):
    """True se a aba tem uma janela pop-up (role=dialog) aberta."""
    try:
        with SessaoAba(info_aba, tempo_limite=5) as sessao:
            return bool(sessao.avaliar("!!document.querySelector('[role=\"dialog\"]')"))
    except Exception:
        return False


def escolher_aba_automatica(abas, tipo):
    """
    Tenta descobrir sozinho em qual aba está a lista:
      1) endereço com /followers ou /following do tipo escolhido;
      2) a única aba com uma janela pop-up aberta;
      3) a única aba aberta.
    Devolve None se não for possível decidir com segurança.
    """
    for aba in abas:
        if f"/{tipo['url']}" in aba.get("url", ""):
            return aba
    com_janela = [aba for aba in abas if aba_tem_janela_aberta(aba)]
    if len(com_janela) == 1:
        return com_janela[0]
    if len(abas) == 1:
        return abas[0]
    return None


def tipo_oposto_na_url(info_aba, tipo):
    """True se o endereço da aba indica a lista CONTRÁRIA à escolhida."""
    oposto = "following" if tipo["url"] == "followers" else "followers"
    return f"/{oposto}" in info_aba.get("url", "")
