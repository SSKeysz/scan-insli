"""
Migração da pasta antiga (até a v2.1) para as pastas novas no AppData.

Antes:  C:\\Users\\Fulano\\Scan Insli\\dados  e  ...\\perfil-navegador
Agora:  %APPDATA%\\Scan Insli\\dados  e  %LOCALAPPDATA%\\Scan Insli\\navegador

Roda uma vez ao abrir o app. Nunca apaga arquivos: só move, e se algo não
puder ser movido (ex: navegador aberto usando o perfil), deixa onde está.
"""

import shutil

from .config import PASTA_ANTIGA, PASTA_BASE, PASTA_DADOS, PASTA_PERFIL_NAVEGADOR


def migrar_pasta_antiga():
    """
    Move dados e perfil do navegador da pasta antiga para as novas.
    Devolve um texto descrevendo o que foi feito, ou None se não havia nada.
    """
    if not PASTA_ANTIGA.is_dir():
        return None
    try:
        if PASTA_ANTIGA.resolve() == PASTA_BASE.resolve():
            return None
    except OSError:
        return None

    mensagens = []

    # 1) Listas salvas (JSON)
    dados_antigos = PASTA_ANTIGA / "dados"
    if dados_antigos.is_dir():
        PASTA_DADOS.mkdir(parents=True, exist_ok=True)
        movidos = 0
        for arquivo in dados_antigos.glob("*.json"):
            destino = PASTA_DADOS / arquivo.name
            if destino.exists():
                continue  # já existe um com o mesmo nome: não sobrescreve
            try:
                shutil.move(str(arquivo), str(destino))
                movidos += 1
            except OSError:
                pass
        if movidos:
            mensagens.append(f"{movidos} lista(s) salva(s) movida(s) para a pasta nova.")

    # 2) Perfil do navegador (mantém o login)
    perfil_antigo = PASTA_ANTIGA / "perfil-navegador"
    if perfil_antigo.is_dir() and not PASTA_PERFIL_NAVEGADOR.exists():
        try:
            PASTA_PERFIL_NAVEGADOR.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(perfil_antigo), str(PASTA_PERFIL_NAVEGADOR))
            mensagens.append("Login do navegador movido para a pasta nova.")
        except OSError:
            mensagens.append("Não consegui mover o login do navegador (ele estava aberto?). "
                             "Feche o navegador e abra o app de novo.")

    # 3) Remove as pastas antigas só se ficaram vazias
    for pasta in (dados_antigos, PASTA_ANTIGA):
        try:
            pasta.rmdir()
        except OSError:
            pass

    return " ".join(mensagens) or None
