"""
Armazenamento e comparação das listas.

Cada coleta vira um arquivo JSON em PASTA_DADOS:
    seguidores_2026-12-05.json
    seguindo_2026-12-05.json
    seguidores_2026-12-05_2.json   (segunda coleta do mesmo dia)
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlsplit

from .config import CAMINHOS_RESERVADOS, PASTA_DADOS, TIPOS

# Aceita só caminhos do tipo "/usuario/" ou "/usuario"
REGEX_USUARIO = re.compile(r"^/([A-Za-z0-9._]{1,30})/?$")


# =============================================================================
# EXTRAÇÃO
# =============================================================================

def extrair_usuarios(links):
    """Transforma uma lista de links (href) em nomes de usuário, sem o @."""
    usuarios = set()
    for href in links or []:
        if not href:
            continue
        # Links completos (https://site.com/usuario/) viram só o caminho
        href = re.sub(r"^https?://[^/]+", "", href)
        encontrado = REGEX_USUARIO.match(href)
        if encontrado:
            nome = encontrado.group(1).lower()
            if nome not in CAMINHOS_RESERVADOS:
                usuarios.add(nome)
    return usuarios


def perfil_da_url(url):
    """Dono da conta, tirado do endereço da página (instagram.com/fulano/followers/)."""
    caminho = urlsplit(url or "").path
    primeiro = caminho.strip("/").split("/")[0] if caminho.strip("/") else ""
    if _REGEX_NOME_VALIDO.match(primeiro.lower()) and primeiro.lower() not in CAMINHOS_RESERVADOS:
        return primeiro.lower()
    return None


# Descrição da foto de perfil (atributo "alt" da imagem), em vários idiomas:
#   "Foto do perfil de fulano" / "Foto de perfil de fulano" / "Foto del perfil de fulano"
#   "fulano's profile picture" / "Profile picture of fulano"
_REGEX_FOTO = [
    re.compile(r"perfil (?:de|do|da)\s+@?([A-Za-z0-9._]{1,30})\s*$", re.IGNORECASE),
    re.compile(r"^@?([A-Za-z0-9._]{1,30})['’]s profile (?:picture|photo)\s*$", re.IGNORECASE),
    re.compile(r"profile (?:picture|photo) of\s+@?([A-Za-z0-9._]{1,30})\s*$", re.IGNORECASE),
]


def extrair_de_fotos(descricoes):
    """Nomes de usuário tirados da descrição das fotos de perfil."""
    usuarios = set()
    for texto in descricoes or []:
        for regex in _REGEX_FOTO:
            encontrado = regex.search((texto or "").strip())
            if encontrado:
                nome = encontrado.group(1).lower()
                if nome not in CAMINHOS_RESERVADOS:
                    usuarios.add(nome)
                break
    return usuarios


# Dados que o site recebe (aba "Rede" do Inspecionar). Cada pedaço da lista
# chega como JSON, por exemplo:
#   /api/v1/friendships/123/followers/?count=12&max_id=24
#   {"users": [{"username": "fulano", ...}, ...], "next_max_id": "36", "status": "ok"}
# Sem "next_max_id" = o próprio Instagram diz que a lista acabou.

_REGEX_NOME_VALIDO = re.compile(r"^[a-z0-9._]{1,30}$")


def endereco_da_lista(url, tipo_url):
    """True se o endereço é um pedaço da lista do tipo escolhido (nunca do outro)."""
    caminho = urlsplit(url or "").path.rstrip("/")
    return "/friendships/" in caminho and caminho.endswith("/" + tipo_url)


@dataclass
class PedacoDaLista:
    usuarios: set
    primeiro: bool          # primeiro pedaço (sem max_id)
    proximo: str | None     # max_id do próximo pedaço; None = acabou
    fim: bool               # o site disse que a lista acabou
    erro: str | None        # mensagem do site quando recusa (ex.: "Please wait...")


def ler_pedaco_da_lista(url, corpo):
    """Interpreta a resposta de um pedaço da lista. None se não der para ler."""
    try:
        dados = json.loads(corpo or "")
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(dados, dict):
        return None
    consulta = parse_qs(urlsplit(url).query)
    if dados.get("status") not in (None, "ok") or not isinstance(dados.get("users"), list):
        erro = str(dados.get("message") or dados.get("status") or "resposta inesperada")
        return PedacoDaLista(set(), False, None, False, erro)
    usuarios = set()
    for u in dados["users"]:
        nome = str((u or {}).get("username", "")).lower() if isinstance(u, dict) else ""
        if _REGEX_NOME_VALIDO.match(nome) and nome not in CAMINHOS_RESERVADOS:
            usuarios.add(nome)
    proximo = dados.get("next_max_id")
    proximo = str(proximo) if proximo not in (None, "", 0) else None
    busca = (consulta.get("query") or [""])[0]   # pesquisa na caixa da lista: não vale como fim
    return PedacoDaLista(usuarios, "max_id" not in consulta and not busca, proximo,
                         proximo is None and not busca, None)


# =============================================================================
# SALVAR / CARREGAR
# =============================================================================

def _caminho_para_salvar(chave_tipo):
    """<tipo>_<AAAA-MM-DD>.json; se já existir no mesmo dia, cria _2, _3..."""
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    data = datetime.now().strftime("%Y-%m-%d")
    caminho = PASTA_DADOS / f"{chave_tipo}_{data}.json"
    contador = 2
    while caminho.exists():
        caminho = PASTA_DADOS / f"{chave_tipo}_{data}_{contador}.json"
        contador += 1
    return caminho


def salvar_lista(chave_tipo, usuarios, completo, pagina, esperado=None, perfil=None):
    """Salva uma coleta em JSON e devolve o caminho do arquivo criado."""
    caminho = _caminho_para_salvar(chave_tipo)
    dados = {
        "tipo": chave_tipo,
        "data_hora": datetime.now().isoformat(timespec="seconds"),
        "pagina": pagina,
        "completo": completo,          # False = coleta interrompida (parcial)
        "total": len(usuarios),
        "esperado": esperado,          # número que o perfil mostrava na hora
        "perfil": perfil,              # dono da conta cuja lista foi coletada
        "usuarios": sorted(usuarios),
    }
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
    return caminho


def carregar_varreduras(chave_tipo):
    """Todas as coletas salvas de um tipo, da mais antiga para a mais nova."""
    varreduras = []
    if not PASTA_DADOS.exists():
        return varreduras
    for caminho in PASTA_DADOS.glob(f"{chave_tipo}_*.json"):
        try:
            with open(caminho, encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            continue  # arquivo corrompido: ignora sem travar o app
        # Segurança: o tipo gravado dentro do arquivo precisa bater
        if dados.get("tipo") == chave_tipo and isinstance(dados.get("usuarios"), list):
            dados["_arquivo"] = caminho.name
            varreduras.append(dados)
    varreduras.sort(key=lambda d: (d.get("data_hora", ""), d["_arquivo"]))
    return varreduras


def todas_varreduras():
    """Coletas de todos os tipos, da mais nova para a mais antiga."""
    todas = [v for chave in TIPOS for v in carregar_varreduras(chave)]
    todas.sort(key=lambda d: (d.get("data_hora", ""), d["_arquivo"]), reverse=True)
    return todas


# =============================================================================
# RÓTULOS (texto mostrado nos seletores da interface)
# =============================================================================

def formatar_data(data_iso, com_hora=True):
    try:
        formato = "%d/%m/%Y %H:%M" if com_hora else "%d/%m/%Y"
        return datetime.fromisoformat(data_iso).strftime(formato)
    except (TypeError, ValueError):
        return str(data_iso)


def rotulo(varredura, com_tipo=False):
    partes = []
    if com_tipo:
        partes.append(TIPOS[varredura["tipo"]]["nome"])
    partes.append(formatar_data(varredura.get("data_hora")))
    partes.append(f"{len(varredura['usuarios'])} nomes")
    if not varredura.get("completo", True):
        partes.append("parcial")
    return "  ·  ".join(partes)


def mapa_rotulos(varreduras, com_tipo=False):
    """Dicionário {rótulo único: varredura}, mantendo a ordem recebida."""
    mapa = {}
    for v in varreduras:
        base = rotulo(v, com_tipo)
        texto, n = base, 2
        while texto in mapa:          # duas coletas no mesmo minuto
            texto = f"{base}  ({n})"
            n += 1
        mapa[texto] = v
    return mapa


# =============================================================================
# COMPARAÇÃO
# =============================================================================

@dataclass
class Comparacao:
    tipo: str
    anterior: dict
    atual: dict
    entraram: list = field(default_factory=list)
    sairam: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    rotulo: str = ""        # nome do período na linha do tempo ("Semana 49...")
    inicial: bool = False   # primeira coleta: só ponto de partida, sem comparação
    unica: bool = False     # período com uma coleta só: não dá para comparar
    passageiros: list = field(default_factory=list)  # entraram e saíram no mesmo período
    n_coletas: int = 1      # coletas dentro do período

    @property
    def perfil(self):
        return self.atual.get("perfil") or self.anterior.get("perfil")

    @property
    def esperado_antes(self):
        return self.anterior.get("esperado")

    @property
    def esperado_depois(self):
        return self.atual.get("esperado")

    @property
    def variacao_contador(self):
        """Quanto o contador do perfil variou entre as duas coletas (None se não guardado)."""
        if self.inicial or self.esperado_antes is None or self.esperado_depois is None:
            return None
        return self.esperado_depois - self.esperado_antes

    @property
    def texto_entraram(self):
        return textos_mudanca(self.tipo, self.perfil)[0]

    @property
    def texto_sairam(self):
        return textos_mudanca(self.tipo, self.perfil)[1]

    @property
    def texto_passageiros(self):
        return texto_passageiros(self.tipo, self.perfil)

    @property
    def nome_tipo(self):
        return TIPOS[self.tipo]["nome"]

    @property
    def total_antes(self):
        return len(self.anterior["usuarios"])

    @property
    def total_depois(self):
        return len(self.atual["usuarios"])

    @property
    def diferenca(self):
        return self.total_depois - self.total_antes

    @property
    def diferenca_texto(self):
        return f"+{self.diferenca}" if self.diferenca > 0 else str(self.diferenca)


def textos_mudanca(chave_tipo, perfil=None):
    """
    Títulos das listas de mudança, conforme o tipo:
      Seguidores: quem começou / parou de seguir o dono da conta
      Seguindo:   quem o dono da conta começou / parou de seguir
    """
    dono = f"@{perfil}" if perfil else None
    if chave_tipo == "seguidores":
        alvo = dono or "você"
        return f"Começaram a seguir {alvo}", f"Pararam de seguir {alvo}"
    quem = dono or "Você"
    return f"{quem} começou a seguir", f"{quem} parou de seguir"


def texto_passageiros(chave_tipo, perfil=None):
    """Quem começou e já parou de seguir dentro do mesmo período."""
    dono = f"@{perfil}" if perfil else None
    if chave_tipo == "seguidores":
        return f"Começaram e já pararam de seguir {dono or 'você'}"
    return f"{dono or 'Você'} começou e já parou de seguir"


def comparar(chave_tipo, anterior, atual):
    """Compara duas coletas do mesmo tipo (a mais antiga vira 'anterior')."""
    if anterior.get("data_hora", "") > atual.get("data_hora", ""):
        anterior, atual = atual, anterior
    antes = set(anterior["usuarios"])
    depois = set(atual["usuarios"])

    comparacao = Comparacao(
        tipo=chave_tipo,
        anterior=anterior,
        atual=atual,
        entraram=sorted(depois - antes),
        sairam=sorted(antes - depois),
    )
    pa, pb = anterior.get("perfil"), atual.get("perfil")
    if pa and pb and pa != pb:
        comparacao.avisos.append(
            f"Estas coletas são de perfis diferentes (@{pa} e @{pb}). A comparação não faz sentido.")
    for dados in (anterior, atual):
        esperado, total = dados.get("esperado"), len(dados["usuarios"])
        if esperado and dados.get("completo", True) and total < esperado * 0.95 - 5:
            comparacao.avisos.append(
                f"A coleta de {formatar_data(dados.get('data_hora'))} tem {total} nomes, mas o "
                f"perfil mostrava {esperado}: provavelmente ficou incompleta.")
        if not dados.get("completo", True):
            comparacao.avisos.append(
                f"A coleta de {formatar_data(dados.get('data_hora'))} é PARCIAL: "
                "pode haver falsos 'saíram'/'entraram'."
            )
    if len(comparacao.sairam) > max(10, comparacao.total_antes * 0.10):
        comparacao.avisos.append(
            f"{len(comparacao.sairam)} nomes saíram de uma vez. Isso quase sempre indica que uma das "
            "coletas veio incompleta. Confira antes de acreditar, ou colete de novo.")
    return comparacao


# =============================================================================
# LINHA DO TEMPO (histórico de quem entrou e saiu)
# =============================================================================

MODOS_HISTORICO = {"coleta": "Por coleta", "dia": "Por dia", "semana": "Por semana",
                   "mes": "Por mês"}
_MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
          "setembro", "outubro", "novembro", "dezembro"]


def _data_da_coleta(varredura):
    try:
        return datetime.fromisoformat(varredura.get("data_hora"))
    except (TypeError, ValueError):
        return datetime.min


def _chave_periodo(varredura, modo, indice):
    d = _data_da_coleta(varredura)
    if modo == "dia":
        return d.strftime("%Y-%m-%d")
    if modo == "semana":
        ano, semana, _ = d.isocalendar()
        return f"{ano}-{semana:02d}"
    if modo == "mes":
        return d.strftime("%Y-%m")
    return indice                      # "coleta": cada coleta é seu próprio período


def _rotulo_periodo(modo, coletas):
    d = _data_da_coleta(coletas[-1])
    if modo == "dia":
        return d.strftime("%d/%m/%Y")
    if modo == "semana":
        segunda = d - timedelta(days=d.weekday())
        domingo = segunda + timedelta(days=6)
        return (f"Semana {d.isocalendar()[1]}  ·  {segunda:%d/%m} a {domingo:%d/%m/%Y}")
    if modo == "mes":
        return f"{_MESES[d.month - 1].capitalize()} de {d.year}"
    return formatar_data(coletas[-1].get("data_hora"))


def do_mesmo_perfil(varreduras, perfil):
    """Filtra pelas coletas desse perfil. Coletas antigas, sem perfil gravado, ficam junto."""
    if not perfil:
        return list(varreduras)
    return [v for v in varreduras if not v.get("perfil") or v.get("perfil") == perfil]


def perfis_salvos():
    """Perfis que aparecem nas coletas salvas, do mais usado recentemente para o menos."""
    perfis = []
    for v in todas_varreduras():          # da mais nova para a mais antiga
        if v.get("perfil") and v["perfil"] not in perfis:
            perfis.append(v["perfil"])
    return perfis


def linha_do_tempo(chave_tipo, modo="coleta", incluir_parciais=False, perfil=None):
    """
    Lista de Comparacao, da mais recente para a mais antiga.

    Por coleta: cada coleta é comparada com a anterior.
    Por dia/semana/mês: compara a primeira e a última coleta de DENTRO do período;
    quem entrou e saiu no meio aparece em "passageiros". Período com uma coleta só
    vira um cartão "unica" (não dá para comparar). Para comparar entre períodos,
    use as duas datas da aba Resultado.
    Coletas parciais ficam de fora por padrão, porque geram falsos "saíram".
    A primeira coleta de todas vira um cartão "inicial" (ponto de partida).
    """
    coletas = [v for v in do_mesmo_perfil(carregar_varreduras(chave_tipo), perfil)
               if incluir_parciais or v.get("completo", True)]
    periodos = []                      # [(chave, [coletas])]
    for i, v in enumerate(coletas):
        chave = _chave_periodo(v, modo, i)
        if periodos and periodos[-1][0] == chave:
            periodos[-1][1].append(v)
        else:
            periodos.append((chave, [v]))
    eventos = []
    for j, (_, grupo) in enumerate(periodos):
        if modo == "coleta":
            # cada coleta contra a anterior
            if j > 0:
                base, intermediarias = periodos[j - 1][1][-1], []
            else:
                c = Comparacao(tipo=chave_tipo, anterior=grupo[0], atual=grupo[0], inicial=True)
                c.rotulo = _rotulo_periodo(modo, grupo)
                eventos.append(c)
                continue
        else:
            # dia/semana/mês: só as coletas de dentro do período, da primeira à última
            if len(grupo) < 2:
                c = Comparacao(tipo=chave_tipo, anterior=grupo[0], atual=grupo[0], unica=True)
                c.rotulo = _rotulo_periodo(modo, grupo)
                eventos.append(c)
                continue
            base, intermediarias = grupo[0], grupo[1:-1]
        c = comparar(chave_tipo, base, grupo[-1])
        c.rotulo = _rotulo_periodo(modo, grupo)
        c.n_coletas = len(grupo)
        # Quem apareceu numa coleta do meio mas não está no começo nem no fim
        fixos = set(base["usuarios"]) | set(grupo[-1]["usuarios"])
        passou = set().union(*(set(v["usuarios"]) for v in intermediarias)) if intermediarias else set()
        c.passageiros = sorted(passou - fixos)
        eventos.append(c)
    return eventos[::-1]


# =============================================================================
# CRUZAMENTO ENTRE AS DUAS LISTAS E BUSCA POR PESSOA
# =============================================================================

def coleta_oposta(chave_tipo, perfil, referencia_iso, _cache=None):
    """
    Coleta completa da lista contrária (Seguidores <-> Seguindo), da mesma conta,
    mais próxima no tempo da data de referência. None se nunca coletou.
    """
    oposto = "seguindo" if chave_tipo == "seguidores" else "seguidores"
    chave = (oposto, perfil)
    if _cache is not None and chave in _cache:
        candidatas = _cache[chave]
    else:
        candidatas = [v for v in do_mesmo_perfil(carregar_varreduras(oposto), perfil)
                      if v.get("completo", True)]
        if _cache is not None:
            _cache[chave] = candidatas
    if not candidatas:
        return None
    ref = _data_da_coleta({"data_hora": referencia_iso})
    return min(candidatas, key=lambda v: abs((_data_da_coleta(v) - ref).total_seconds()))


def marcas_de_relacao(c, nomes, _cache=None):
    """
    Para cada nome, diz se ele aparece na lista contrária. "Dono" é a conta escaneada
    (ou "você", se o perfil não foi gravado):
      Seguidores: "@dono segue" / "@dono não segue"   (o dono segue essa pessoa de volta?)
      Seguindo:   "segue @dono" / "não segue @dono"   (essa pessoa segue o dono de volta?)
    Devolve ({nome: marca}, coleta_usada). Sem coleta da outra lista: ({}, None).
    """
    oposta = coleta_oposta(c.tipo, c.perfil, c.atual.get("data_hora"), _cache)
    if not oposta or not nomes:
        return {}, oposta
    conjunto = set(oposta["usuarios"])
    dono = f"@{c.perfil}" if c.perfil else None
    if c.tipo == "seguidores":
        sim, nao = ((f"{dono} segue", f"{dono} não segue") if dono
                    else ("você segue", "você não segue"))
    else:
        sim, nao = ((f"segue {dono}", f"não segue {dono}") if dono
                    else ("te segue", "não te segue"))
    return {n: (sim if n in conjunto else nao) for n in nomes}, oposta


def presenca_da_pessoa(nome, perfil=None, maximo=12):
    """
    Em quais coletas um usuário aparece. Devolve (nome_limpo, {tipo: [(data_iso, presente,
    completa), ...]}) com as coletas mais recentes primeiro.
    """
    nome = (nome or "").strip().lstrip("@").lower()
    saida = {}
    for chave in TIPOS:
        coletas = do_mesmo_perfil(carregar_varreduras(chave), perfil)
        saida[chave] = [(v.get("data_hora"), nome in set(v["usuarios"]), v.get("completo", True))
                        for v in reversed(coletas)][:maximo]
    return nome, saida
