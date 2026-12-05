"""
Configurações gerais do Scan Insli.

Tudo que você talvez queira ajustar (pausas, pastas, porta do navegador)
fica concentrado aqui.
"""

import os
import sys
from pathlib import Path

from . import APP_NOME

# -----------------------------------------------------------------------------
# PASTAS
# -----------------------------------------------------------------------------
# No Windows tudo fica escondido no AppData, longe dos seus documentos:
#   %APPDATA%\Scan Insli\dados          -> listas salvas (JSON)       [Roaming]
#   %LOCALAPPDATA%\Scan Insli\navegador -> perfil/login do navegador  [Local]
# O perfil do navegador é grande e fica no "Local" porque não deve ir junto
# com sincronizações de conta do Windows. Em outros sistemas: ~/.local/share.


def _pasta_do_sistema(variavel):
    if sys.platform.startswith("win") and os.environ.get(variavel):
        return Path(os.environ[variavel]) / APP_NOME
    return Path.home() / ".local" / "share" / APP_NOME


PASTA_BASE = _pasta_do_sistema("APPDATA")
PASTA_DADOS = PASTA_BASE / "dados"

# Perfil separado do navegador usado pelo app. Por ser separado, ele abre
# mesmo que o seu Chrome normal já esteja aberto, e o login fica salvo aqui.
PASTA_PERFIL_NAVEGADOR = _pasta_do_sistema("LOCALAPPDATA") / "navegador"

# Pasta usada até a versão 2.1 (C:\Users\Fulano\Scan Insli). Se existir, o app
# move o conteúdo dela para as pastas novas ao abrir (veja migracao.py).
PASTA_ANTIGA = Path.home() / APP_NOME

# -----------------------------------------------------------------------------
# NAVEGADOR
# -----------------------------------------------------------------------------
# Porta usada para o app "conversar" com o navegador (DevTools Protocol).
PORTA_DEPURACAO = 9222

# Página aberta quando você clica em "Abrir navegador".
URL_INICIAL = "https://www.instagram.com/"

# -----------------------------------------------------------------------------
# COLETA
# -----------------------------------------------------------------------------
# Pausa aleatória entre cada rolagem (segundos).
PAUSA_MIN = 1.2
PAUSA_MAX = 2.8

# De vez em quando uma pausa mais longa, como uma pessoa faria.
CHANCE_PAUSA_LONGA = 0.10
PAUSA_LONGA_MIN = 4.0
PAUSA_LONGA_MAX = 8.0

# Pausas mais curtas na revisão final (subindo a lista; nada novo é carregado).
PAUSA_REVISAO_MIN = 0.4
PAUSA_REVISAO_MAX = 0.9

# Quanto rolar por vez (fração da altura visível da lista). Passos menores
# deixam cada nome passar por mais de uma leitura, evitando pular alguém.
ROLAGEM_MIN = 0.35
ROLAGEM_MAX = 0.60

# Quando a lista "empaca" antes do total que o perfil mostra, o app cutuca a
# lista e espera estes tempos (segundos), um de cada vez, antes de desistir.
ESPERAS_DESTRAVAR = (5, 10, 20, 30, 45, 60)

# Rolagens seguidas no fim da lista sem nomes novos até considerar terminado.
# Aumente se a internet for lenta e a lista demorar para carregar.
TENTATIVAS_SEM_NOVOS = 6

# -----------------------------------------------------------------------------
# TIPOS DE LISTA
# -----------------------------------------------------------------------------
# A chave ("seguidores"/"seguindo") vira o prefixo do nome do arquivo JSON.
# "url" é o trecho que aparece no endereço da página de cada lista.
TIPOS = {
    "seguidores": {"chave": "seguidores", "nome": "Seguidores", "url": "followers"},
    "seguindo":   {"chave": "seguindo",   "nome": "Seguindo",   "url": "following"},
}

# Caminhos de sites que parecem nomes de usuário mas não são (ignorados).
CAMINHOS_RESERVADOS = {
    "explore", "reels", "reel", "direct", "accounts", "stories", "p", "tv",
    "about", "legal", "privacy", "terms", "help", "settings", "notifications",
    "home", "search", "login", "signup", "i", "hashtag", "share", "web",
}
