"""
Comunicação com o navegador.

O app abre o Chrome (ou Edge) com a "porta de depuração" ligada e conversa com
ele pelo Chrome DevTools Protocol, usando só um WebSocket. Isso permite ler o
HTML da página (os links dos perfis) sem tirar print e sem OCR, e mantém o
.exe pequeno (não precisa embutir um navegador).
"""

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


class SessaoAba:
    """Conexão com uma aba: permite executar JavaScript e ler o resultado."""

    def __init__(self, info_aba, tempo_limite=20):
        # suppress_origin: o Chrome recusa conexões com cabeçalho Origin externo
        self._ws = websocket.create_connection(
            info_aba["webSocketDebuggerUrl"], timeout=tempo_limite, suppress_origin=True
        )
        self._proximo_id = 0

    def avaliar(self, expressao):
        """Executa uma expressão JavaScript na página e devolve o valor."""
        self._proximo_id += 1
        meu_id = self._proximo_id
        self._ws.send(json.dumps({
            "id": meu_id,
            "method": "Runtime.evaluate",
            "params": {"expression": expressao, "returnByValue": True},
        }))
        while True:  # ignora eventos até chegar a resposta com o nosso id
            mensagem = json.loads(self._ws.recv())
            if mensagem.get("id") == meu_id:
                break
        if "error" in mensagem:
            raise RuntimeError(mensagem["error"].get("message", "erro do navegador"))
        resultado = mensagem["result"]
        if "exceptionDetails" in resultado:
            raise RuntimeError("Erro ao executar o script na página.")
        return resultado["result"].get("value")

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
