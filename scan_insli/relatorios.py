"""
Exportação de relatórios em .TXT e .PDF.

O PDF usa a biblioteca fpdf2 (puro Python, funciona bem com PyInstaller) e as
fontes padrão do PDF, que cobrem os acentos do português.
"""

from datetime import datetime
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from . import APP_NOME
from .config import TIPOS
from .dados import MODOS_HISTORICO, formatar_data, marcas_de_relacao

# Cores do PDF (R, G, B), no estilo da logo
ACENTO = (139, 61, 255)
MAGENTA = (232, 30, 160)
FUNDO_CABECALHO = (14, 10, 22)
TEXTO = (26, 21, 36)
SUAVE = (118, 110, 138)
FUNDO_BLOCO = (245, 242, 250)
DEGRADE = [(91, 91, 255), (139, 61, 255), (255, 47, 185), (255, 138, 61), (255, 197, 61)]
LOGO = Path(__file__).resolve().parent / "assets" / "logo.png"
VERDE = (22, 150, 100)
VERMELHO = (214, 51, 86)
AMARELO = (176, 120, 0)


def _agora():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


# =============================================================================
# TXT
# =============================================================================

def _linhas_nomes(titulo, nomes):
    linhas = [f"{titulo} ({len(nomes)}):"]
    linhas += [f"  @{nome}" for nome in nomes] or ["  (ninguém)"]
    return linhas


def _com_marcas(c, nomes, marcas):
    """Nomes seguidos da marca ('você segue'...), quando houver coleta da outra lista."""
    return [f"{n}  ({marcas[n]})" if n in marcas else n for n in nomes]


def _n(c, nomes):
    """Nomes de uma lista de mudança, já com as marcas do cruzamento (calculadas uma vez)."""
    if not hasattr(c, "_marcas"):
        c._marcas = marcas_de_relacao(
            c, list(c.entraram) + list(c.sairam) + list(c.passageiros))[0]
    return _com_marcas(c, nomes, c._marcas)


def _colunas(c):
    return 2 if getattr(c, "_marcas", None) else 3


def _perfil_mostrava(c):
    """'No perfil: 787 -> 785' quando os números foram guardados na coleta."""
    if c.esperado_antes and c.esperado_depois and not c.inicial:
        return f"Contador do perfil: {c.esperado_antes} -> {c.esperado_depois}"
    if c.esperado_depois:
        return f"Contador do perfil: {c.esperado_depois}"
    return ""


def texto_comparacoes(comparacoes):
    """Relatório em texto de uma ou mais comparações."""
    linhas = [f"{APP_NOME} - Relatório de comparação", f"Gerado em {_agora()}", ""]
    for c in comparacoes:
        linhas += [
            "=" * 60,
            f" {c.nome_tipo.upper()}",
            "=" * 60,
            *([f"Conta: @{c.perfil}"] if c.perfil else []),
            f"Anterior: {formatar_data(c.anterior.get('data_hora'))}  ({c.anterior['_arquivo']})",
            f"Atual:    {formatar_data(c.atual.get('data_hora'))}  ({c.atual['_arquivo']})",
        ]
        linhas += [f"AVISO: {aviso}" for aviso in c.avisos]
        linhas += [
            "",
            f"Total antes:  {c.total_antes}",
            f"Total agora:  {c.total_depois}",
            f"Diferença:    {c.diferenca_texto}",
            *([_perfil_mostrava(c)] if _perfil_mostrava(c) else []),
            "",
            *_linhas_nomes(c.texto_entraram, _n(c, c.entraram)),
            "",
            *_linhas_nomes(c.texto_sairam, _n(c, c.sairam)),
            "",
        ]
    return "\n".join(linhas)


def texto_lista(varredura):
    """Lista de nomes de uma coleta, em texto."""
    tipo = TIPOS[varredura["tipo"]]["nome"]
    situacao = "completa" if varredura.get("completo", True) else "PARCIAL"
    linhas = [
        f"{APP_NOME} - Lista de {tipo}",
        f"Coleta de {formatar_data(varredura.get('data_hora'))} ({situacao})",
        f"Total: {len(varredura['usuarios'])} nomes",
        "",
        *[f"@{nome}" for nome in varredura["usuarios"]],
    ]
    return "\n".join(linhas)


def salvar_txt(caminho, texto):
    # utf-8-sig: o Bloco de Notas do Windows reconhece os acentos com certeza
    with open(caminho, "w", encoding="utf-8-sig") as arquivo:
        arquivo.write(texto + "\n")


# =============================================================================
# PDF
# =============================================================================

def _t(texto):
    """As fontes padrão do PDF usam Latin-1; troca o que não couber por '?'."""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


class _PDF(FPDF):
    """PDF com cabeçalho colorido e rodapé com número da página."""

    def __init__(self, subtitulo):
        super().__init__(format="A4")
        self.subtitulo = subtitulo
        self.set_margins(16, 16, 16)
        self.set_auto_page_break(True, margin=18)
        self.set_title(f"{APP_NOME} - {subtitulo}")
        self.set_author(APP_NOME)

    def _faixa_degrade(self, y, altura):
        """Faixa horizontal com o degradê da logo (feita de tiras finas)."""
        tiras = 120
        largura = self.w / tiras
        for i in range(tiras):
            t = i / (tiras - 1) * (len(DEGRADE) - 1)
            j = min(int(t), len(DEGRADE) - 2)
            a, b, f = DEGRADE[j], DEGRADE[j + 1], t - j
            self.set_fill_color(*[round(x + (y2 - x) * f) for x, y2 in zip(a, b)])
            self.rect(i * largura, y, largura + 0.2, altura, style="F")

    def header(self):
        self.set_fill_color(*FUNDO_CABECALHO)
        self.rect(0, 0, self.w, 26, style="F")
        self._faixa_degrade(26, 1.4)
        x_texto = 16
        if LOGO.exists():
            self.image(str(LOGO), x=14, y=4.5, w=17, h=17)
            x_texto = 35
        self.set_text_color(255, 255, 255)
        self.set_xy(x_texto, 7)
        self.set_font("Helvetica", "B", 16)
        self.cell(100, 7, _t(APP_NOME))
        self.set_xy(x_texto, 15)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(200, 190, 225)
        self.cell(120, 5, _t(self.subtitulo))
        self.set_xy(self.w - 86, 15)
        self.set_font("Helvetica", "", 8.5)
        self.cell(70, 5, _t(f"Gerado em {_agora()}"), align="R")
        self.set_text_color(*TEXTO)
        self.set_y(34)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*SUAVE)
        self.cell(0, 6, _t(f"{APP_NOME}  ·  página {self.page_no()} de {{nb}}"), align="C")

    # --- blocos reutilizáveis -------------------------------------------------

    def espaco_minimo(self, altura):
        """Começa nova página se não couber 'altura' mm na atual."""
        if self.get_y() + altura > self.page_break_trigger:
            self.add_page()

    def titulo_secao(self, texto):
        self.espaco_minimo(70)
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(*TEXTO)
        self.cell(0, 9, _t(texto), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*MAGENTA)
        self.set_line_width(0.7)
        self.line(self.l_margin, self.get_y(), self.l_margin + 18, self.get_y())
        self.ln(4)

    def linha_info(self, texto, cor=SUAVE, negrito=False):
        self.set_font("Helvetica", "B" if negrito else "", 9.5)
        self.set_text_color(*cor)
        self.multi_cell(0, 5, _t(texto), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*TEXTO)

    def blocos_numeros(self, itens):
        """Caixas lado a lado: [(rótulo, valor, cor), ...]."""
        self.ln(3)
        espaco = 4
        largura = (self.epw - espaco * (len(itens) - 1)) / len(itens)
        y = self.get_y()
        for i, (rotulo, valor, cor) in enumerate(itens):
            x = self.l_margin + i * (largura + espaco)
            self.set_fill_color(*FUNDO_BLOCO)
            self.rect(x, y, largura, 20, style="F", round_corners=True, corner_radius=3)
            self.set_xy(x + 4, y + 3)
            self.set_font("Helvetica", "B", 7.5)
            self.set_text_color(*SUAVE)
            self.cell(largura - 8, 4, _t(rotulo.upper()))
            self.set_xy(x + 4, y + 9)
            self.set_font("Helvetica", "B", 15)
            self.set_text_color(*cor)
            self.cell(largura - 8, 8, _t(valor))
        self.set_text_color(*TEXTO)
        self.set_y(y + 26)

    def lista_nomes(self, titulo, nomes, cor, colunas=3):
        """Título colorido + nomes em colunas, quebrando página se precisar."""
        self.espaco_minimo(20)
        y = self.get_y()
        self.set_fill_color(*cor)
        self.rect(self.l_margin, y + 1, 1.6, 6, style="F")
        self.set_x(self.l_margin + 4)
        self.set_font("Helvetica", "B", 11.5)
        self.set_text_color(*cor)
        self.cell(0, 8, _t(f"{titulo} ({len(nomes)})"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*TEXTO)
        if not nomes:
            self.set_text_color(*SUAVE)
            self.cell(0, 6, _t("(ninguém)"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_text_color(*TEXTO)
        largura = self.epw / colunas
        for inicio in range(0, len(nomes), colunas):
            self.espaco_minimo(6)
            for nome in nomes[inicio:inicio + colunas]:
                self.cell(largura, 5.6, _t(f"@{nome}"))
            self.ln(5.6)
        self.ln(5)


def pdf_comparacoes(caminho, comparacoes):
    """Gera o PDF do relatório de comparação (um ou mais tipos)."""
    pdf = _PDF("Relatório de comparação")
    pdf.add_page()
    for c in comparacoes:
        pdf.titulo_secao(c.nome_tipo)
        pdf.linha_info(
            f"De {formatar_data(c.anterior.get('data_hora'))} para "
            f"{formatar_data(c.atual.get('data_hora'))}"
        )
        if c.perfil:
            pdf.linha_info(f"Conta: @{c.perfil}")
        if _perfil_mostrava(c):
            pdf.linha_info(_perfil_mostrava(c))
        for aviso in c.avisos:
            pdf.linha_info(f"Aviso: {aviso}", cor=AMARELO, negrito=True)
        cor_dif = VERDE if c.diferenca > 0 else VERMELHO if c.diferenca < 0 else TEXTO
        pdf.blocos_numeros([
            ("Antes", str(c.total_antes), TEXTO),
            ("Agora", str(c.total_depois), TEXTO),
            ("Diferença", c.diferenca_texto, cor_dif),
            ("Novos" if c.tipo == "seguidores" else "Começou", str(len(c.entraram)), VERDE),
            ("Pararam" if c.tipo == "seguidores" else "Parou", str(len(c.sairam)), VERMELHO),
        ])
        pdf.lista_nomes(c.texto_entraram, _n(c, c.entraram), VERDE, colunas=_colunas(c))
        pdf.lista_nomes(c.texto_sairam, _n(c, c.sairam), VERMELHO, colunas=_colunas(c))
        pdf.ln(4)
    pdf.output(str(caminho))


def pdf_lista(caminho, varredura):
    """Gera o PDF com todos os nomes de uma coleta."""
    tipo = TIPOS[varredura["tipo"]]["nome"]
    pdf = _PDF(f"Lista de {tipo}")
    pdf.add_page()
    pdf.titulo_secao(f"{tipo} em {formatar_data(varredura.get('data_hora'), com_hora=False)}")
    completo = varredura.get("completo", True)
    pdf.blocos_numeros([
        ("Total de nomes", str(len(varredura["usuarios"])), ACENTO),
        ("Data da coleta", formatar_data(varredura.get("data_hora")), TEXTO),
        ("Situação", "Completa" if completo else "Parcial", VERDE if completo else AMARELO),
    ])
    pdf.lista_nomes("Nomes", varredura["usuarios"], ACENTO)
    pdf.output(str(caminho))


# =============================================================================
# HISTÓRICO (linha do tempo)
# =============================================================================

def _grupos_historico(historicos):
    """[(nome do tipo, [Comparacao, ...])] só com os tipos que têm eventos."""
    return [(TIPOS[chave]["nome"], eventos) for chave, eventos in historicos.items() if eventos]


def texto_historico(historicos, modo):
    """Linha do tempo em texto. historicos = {chave_tipo: [Comparacao, ...]}."""
    linhas = [f"{APP_NOME} - Histórico ({MODOS_HISTORICO[modo].lower()})",
              f"Gerado em {_agora()}", ""]
    for nome, eventos in _grupos_historico(historicos):
        linhas += ["=" * 60, f" {nome.upper()}", "=" * 60, ""]
        if eventos[0].perfil:
            linhas += [f"Conta: @{eventos[0].perfil}", ""]
        for c in eventos:
            if c.unica:
                linhas += [f"--- {c.rotulo} ---",
                           f"Só 1 coleta neste período ({c.total_depois} nomes): não dá para "
                           "comparar. Isso não quer dizer que ninguém mudou.", ""]
                continue
            if c.inicial:
                linhas += [f"--- {c.rotulo} ---",
                           f"Primeira coleta (ponto de partida): {c.total_depois} nomes"]
                if _perfil_mostrava(c):
                    linhas.append(_perfil_mostrava(c))
                linhas.append("")
                continue
            linhas += [f"--- {c.rotulo} ---",
                       f"Total: {c.total_antes} -> {c.total_depois} ({c.diferenca_texto})"]
            if _perfil_mostrava(c):
                linhas.append(_perfil_mostrava(c))
            if c.n_coletas > 1:
                linhas.append(f"Coletas neste período: {c.n_coletas}")
            linhas += [f"AVISO: {aviso}" for aviso in c.avisos]
            linhas += _linhas_nomes(c.texto_entraram, _n(c, c.entraram))
            linhas += _linhas_nomes(c.texto_sairam, _n(c, c.sairam))
            if c.passageiros:
                linhas += _linhas_nomes(c.texto_passageiros, _n(c, c.passageiros))
            linhas.append("")
    if len(linhas) <= 3:
        linhas.append("Ainda não há coletas suficientes para montar o histórico.")
    return "\n".join(linhas)


def pdf_historico(caminho, historicos, modo):
    """PDF da linha do tempo, uma seção por período."""
    pdf = _PDF(f"Histórico · {MODOS_HISTORICO[modo].lower()}")
    pdf.add_page()
    grupos = _grupos_historico(historicos)
    if not grupos:
        pdf.linha_info("Ainda não há coletas suficientes para montar o histórico.")
    for nome, eventos in grupos:
        pdf.titulo_secao(nome + (f"  ·  @{eventos[0].perfil}" if eventos[0].perfil else ""))
        for c in eventos:
            pdf.espaco_minimo(60)
            pdf.linha_info(c.rotulo, cor=ACENTO, negrito=True)
            if c.unica:
                pdf.linha_info(f"Só 1 coleta neste período ({c.total_depois} nomes): não dá para "
                               "comparar. Isso não quer dizer que ninguém mudou.")
                continue
            if c.inicial:
                pdf.linha_info(f"Primeira coleta (ponto de partida): {c.total_depois} nomes. "
                               + _perfil_mostrava(c))
                continue
            if _perfil_mostrava(c):
                pdf.linha_info(_perfil_mostrava(c))
            for aviso in c.avisos:
                pdf.linha_info(f"Aviso: {aviso}", cor=AMARELO, negrito=True)
            cor_dif = VERDE if c.diferenca > 0 else VERMELHO if c.diferenca < 0 else TEXTO
            pdf.blocos_numeros([
                ("Antes", str(c.total_antes), TEXTO), ("Agora", str(c.total_depois), TEXTO),
                ("Diferença", c.diferenca_texto, cor_dif),
                ("Novos" if c.tipo == "seguidores" else "Começou", str(len(c.entraram)), VERDE),
                ("Pararam" if c.tipo == "seguidores" else "Parou", str(len(c.sairam)), VERMELHO),
            ])
            pdf.lista_nomes(c.texto_entraram, _n(c, c.entraram), VERDE, colunas=_colunas(c))
            pdf.lista_nomes(c.texto_sairam, _n(c, c.sairam), VERMELHO, colunas=_colunas(c))
            if c.passageiros:
                pdf.lista_nomes(c.texto_passageiros, _n(c, c.passageiros), AMARELO, colunas=_colunas(c))
    pdf.output(str(caminho))
