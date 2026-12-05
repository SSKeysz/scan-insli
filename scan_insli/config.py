"""
Configurações gerais do Scan Insli.

Tudo que você talvez queira ajustar (pausas, pastas, porta do navegador)
fica concentrado aqui.
"""

from pathlib import Path

from . import APP_NOME

# -----------------------------------------------------------------------------
# PASTAS
# -----------------------------------------------------------------------------
# Os dados ficam na pasta do usuário (ex: C:\Users\Fulano\Scan Insli), e não ao
# lado do .exe. Assim o app funciona mesmo se o .exe estiver em Downloads ou
# numa pasta sem permissão de escrita.
PASTA_BASE = Path.home() / APP_NOME
PASTA_DADOS = PASTA_BASE / "dados"

# Perfil separado do navegador usado pelo app. Por ser separado, ele abre
# mesmo que o seu Chrome normal já esteja aberto, e o login fica salvo aqui.
PASTA_PERFIL_NAVEGADOR = PASTA_BASE / "perfil-navegador"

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
