"""
Aba "Resultado": compara automaticamente as coletas salvas e exporta TXT/PDF.
"""

import os
import subprocess
import sys
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from ..config import PASTA_DADOS, TIPOS
from ..dados import (carregar_varreduras, comparar, formatar_data, mapa_rotulos,
                     todas_varreduras)
from ..relatorios import (pdf_comparacoes, pdf_lista, salvar_txt, texto_comparacoes,
                          texto_lista)
from . import tema


def abrir_no_sistema(caminho):
    """Abre um arquivo ou pasta com o programa padrão do sistema."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(caminho)  # noqa: S606 (só existe no Windows)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(caminho)])
        else:
            subprocess.Popen(["xdg-open", str(caminho)])
    except OSError as erro:
        messagebox.showerror("Erro", f"Não consegui abrir:\n{erro}")


def perguntar_destino(nome_sugerido, formato):
    filtros = {"txt": [("Arquivo de texto", "*.txt")], "pdf": [("PDF", "*.pdf")]}
    return filedialog.asksaveasfilename(
        title="Salvar como", initialfile=f"{nome_sugerido}.{formato}",
        defaultextension=f".{formato}", filetypes=filtros[formato])


def avisar_exportado(caminho):
    if messagebox.askyesno("Exportado", f"Arquivo salvo:\n{caminho}\n\nAbrir agora?"):
        abrir_no_sistema(caminho)


# =============================================================================
# SEÇÃO DE UM TIPO (Seguidores ou Seguindo)
# =============================================================================

class SecaoComparacao(ctk.CTkFrame):
    """Cartão com seletores de datas, números e listas de quem entrou/saiu."""

    def __init__(self, master, chave_tipo):
        super().__init__(master, fg_color=tema.CARTAO, corner_radius=16,
                         border_width=1, border_color=tema.BORDA)
        self.chave = chave_tipo
        self.tipo = TIPOS[chave_tipo]
        self.comparacao = None
        self.mapa = {}

        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=22, pady=(18, 10))
        ctk.CTkLabel(topo, text=self.tipo["nome"], font=tema.fonte(20, "bold"),
                     text_color=tema.TEXTO).pack(side="left")

        seletores = ctk.CTkFrame(topo, fg_color="transparent")
        seletores.pack(side="right")
        ctk.CTkLabel(seletores, text="De", font=tema.fonte(12, "bold"),
                     text_color=tema.TEXTO_SUAVE).pack(side="left", padx=(0, 6))
        self.menu_anterior = tema.menu_opcoes(seletores, ["—"], self._comparar, width=250)
        self.menu_anterior.pack(side="left")
        ctk.CTkLabel(seletores, text="para", font=tema.fonte(12, "bold"),
                     text_color=tema.TEXTO_SUAVE).pack(side="left", padx=8)
        self.menu_atual = tema.menu_opcoes(seletores, ["—"], self._comparar, width=250)
        self.menu_atual.pack(side="left")

        self.corpo = ctk.CTkFrame(self, fg_color="transparent")
        self.corpo.pack(fill="both", expand=True, padx=22, pady=(0, 20))

    def recarregar(self):
        """Relê os arquivos e compara as duas coletas mais recentes."""
        varreduras = list(reversed(carregar_varreduras(self.chave)))   # mais nova primeiro
        self.mapa = mapa_rotulos(varreduras)
        rotulos = list(self.mapa) or ["—"]
        estado = "normal" if len(varreduras) >= 2 else "disabled"
        for menu in (self.menu_anterior, self.menu_atual):
            menu.configure(values=rotulos, state=estado)

        if not varreduras:
            self.comparacao = None
            self.menu_anterior.set("—")
            self.menu_atual.set("—")
            self._aviso(f"Ainda não há nenhuma coleta de {self.tipo['nome']}.",
                        "Faça uma coleta na aba Escanear.")
            return
        if len(varreduras) == 1:
            self.comparacao = None
            self.menu_anterior.set(rotulos[0])
            self.menu_atual.set(rotulos[0])
            self._aviso(f"Só existe uma coleta de {self.tipo['nome']} "
                        f"({formatar_data(varreduras[0].get('data_hora'))}).",
                        "Faça outra coleta mais tarde para poder comparar.")
            return

        self.menu_atual.set(rotulos[0])
        self.menu_anterior.set(rotulos[1])
        self._comparar()

    def _comparar(self, *_):
        anterior = self.mapa.get(self.menu_anterior.get())
        atual = self.mapa.get(self.menu_atual.get())
        if not anterior or not atual:
            return
        if anterior is atual:
            self.comparacao = None
            self._aviso("As duas datas escolhidas são a mesma coleta.",
                        "Escolha duas coletas diferentes nos seletores acima.")
            return
        self.comparacao = comparar(self.chave, anterior, atual)
        self._mostrar(self.comparacao)

    # --- desenho --------------------------------------------------------------

    def _limpar(self):
        for filho in self.corpo.winfo_children():
            filho.destroy()

    def _aviso(self, titulo, detalhe):
        self._limpar()
        caixa = ctk.CTkFrame(self.corpo, fg_color=tema.CARTAO_2, corner_radius=12)
        caixa.pack(fill="x")
        ctk.CTkLabel(caixa, text="ⓘ  " + titulo, font=tema.fonte(14, "bold"),
                     text_color=tema.AMARELO, anchor="w").pack(anchor="w", padx=16, pady=(14, 2))
        ctk.CTkLabel(caixa, text=detalhe, font=tema.fonte(13), text_color=tema.TEXTO_SUAVE,
                     anchor="w").pack(anchor="w", padx=16, pady=(0, 14))

    def _mostrar(self, c):
        self._limpar()
        for aviso in c.avisos:
            ctk.CTkLabel(self.corpo, text="⚠  " + aviso, font=tema.fonte(12, "bold"),
                         text_color=tema.AMARELO, anchor="w", justify="left",
                         wraplength=900).pack(anchor="w", pady=(0, 6))

        numeros = ctk.CTkFrame(self.corpo, fg_color="transparent")
        numeros.pack(fill="x", pady=(0, 12))
        cor_dif = tema.VERDE if c.diferenca > 0 else tema.VERMELHO if c.diferenca < 0 else tema.TEXTO
        blocos = [("Antes", c.total_antes, tema.TEXTO), ("Agora", c.total_depois, tema.TEXTO),
                  ("Diferença", c.diferenca_texto, cor_dif),
                  ("Entraram", len(c.entraram), tema.VERDE), ("Saíram", len(c.sairam), tema.VERMELHO)]
        for i, (titulo, valor, cor) in enumerate(blocos):
            numeros.grid_columnconfigure(i, weight=1, uniform="numeros")
            tema.bloco_numero(numeros, titulo, valor, cor).grid(
                row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))

        listas = ctk.CTkFrame(self.corpo, fg_color="transparent")
        listas.pack(fill="both", expand=True)
        listas.grid_columnconfigure((0, 1), weight=1, uniform="listas")
        for coluna, (titulo, nomes, cor) in enumerate(
                [("Entraram", c.entraram, tema.VERDE), ("Saíram", c.sairam, tema.VERMELHO)]):
            ctk.CTkLabel(listas, text=f"{titulo} ({len(nomes)})", font=tema.fonte(14, "bold"),
                         text_color=cor, anchor="w").grid(
                row=0, column=coluna, sticky="w", padx=(0 if coluna == 0 else 8, 0))
            caixa = tema.caixa_texto(listas, height=170)
            caixa.grid(row=1, column=coluna, sticky="nsew", pady=(4, 0),
                       padx=(0 if coluna == 0 else 8, 0 if coluna == 1 else 0))
            tema.preencher_caixa(caixa, [f"@{n}" for n in nomes] or ["(ninguém)"])


# =============================================================================
# ABA RESULTADO
# =============================================================================

class AbaResultado(ctk.CTkFrame):

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")

        # Barra superior com ações gerais
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 12))
        titulos = ctk.CTkFrame(barra, fg_color="transparent")
        titulos.pack(side="left")
        ctk.CTkLabel(titulos, text="Comparações", font=tema.fonte(20, "bold"),
                     text_color=tema.TEXTO).pack(anchor="w")
        tema.texto_suave(titulos, "Comparação automática das duas coletas mais recentes "
                                  "de cada lista. Troque as datas para ver outra.",
                         largura=440).pack(anchor="w")
        tema.botao_primario(barra, "Relatório PDF", lambda: self.exportar_relatorio("pdf"),
                            width=130).pack(side="right")
        tema.botao_secundario(barra, "Relatório TXT", lambda: self.exportar_relatorio("txt"),
                              width=130).pack(side="right", padx=8)
        tema.botao_secundario(barra, "↻  Atualizar", self.recarregar,
                              width=110).pack(side="right")

        rolagem = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                         scrollbar_button_color=tema.BORDA,
                                         scrollbar_button_hover_color=tema.ACENTO)
        rolagem.pack(fill="both", expand=True)

        self.secoes = [SecaoComparacao(rolagem, chave) for chave in TIPOS]
        for secao in self.secoes:
            secao.pack(fill="x", pady=(0, 14), padx=(0, 6))

        self._cartao_lista_do_dia(rolagem).pack(fill="x", pady=(0, 6), padx=(0, 6))
        self.recarregar()

    def _cartao_lista_do_dia(self, master):
        c = tema.cartao(master)
        tema.titulo_cartao(c, None, "Exportar lista de um dia").pack(anchor="w", padx=22, pady=(18, 4))
        tema.texto_suave(c, "Escolha uma coleta salva e exporte todos os nomes dela.",
                         largura=700).pack(anchor="w", padx=22)
        linha = ctk.CTkFrame(c, fg_color="transparent")
        linha.pack(fill="x", padx=22, pady=(12, 20))
        self.menu_dia = tema.menu_opcoes(linha, ["—"], width=420)
        self.menu_dia.pack(side="left")
        tema.botao_primario(linha, "PDF", lambda: self.exportar_lista("pdf"),
                            width=90).pack(side="right")
        tema.botao_secundario(linha, "TXT", lambda: self.exportar_lista("txt"),
                              width=90).pack(side="right", padx=8)
        tema.botao_secundario(linha, "Abrir pasta de dados", self.abrir_pasta,
                              width=170).pack(side="right")
        return c

    # --- ações ----------------------------------------------------------------

    def recarregar(self):
        for secao in self.secoes:
            secao.recarregar()
        self.mapa_dias = mapa_rotulos(todas_varreduras(), com_tipo=True)
        rotulos = list(self.mapa_dias) or ["—"]
        self.menu_dia.configure(values=rotulos)
        if self.menu_dia.get() not in self.mapa_dias:
            self.menu_dia.set(rotulos[0])

    def exportar_relatorio(self, formato):
        comparacoes = [s.comparacao for s in self.secoes if s.comparacao]
        if not comparacoes:
            messagebox.showwarning("Nada para exportar",
                                   "Ainda não há nenhuma comparação disponível.\n"
                                   "É preciso ter pelo menos duas coletas do mesmo tipo.")
            return
        caminho = perguntar_destino(f"relatorio_{datetime.now():%Y-%m-%d}", formato)
        if not caminho:
            return
        try:
            if formato == "txt":
                salvar_txt(caminho, texto_comparacoes(comparacoes))
            else:
                pdf_comparacoes(caminho, comparacoes)
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", str(erro))
            return
        avisar_exportado(caminho)

    def exportar_lista(self, formato):
        varredura = self.mapa_dias.get(self.menu_dia.get())
        if not varredura:
            messagebox.showwarning("Nada para exportar", "Ainda não há nenhuma coleta salva.")
            return
        data = (varredura.get("data_hora") or "")[:10]
        caminho = perguntar_destino(f"lista_{varredura['tipo']}_{data}", formato)
        if not caminho:
            return
        try:
            if formato == "txt":
                salvar_txt(caminho, texto_lista(varredura))
            else:
                pdf_lista(caminho, varredura)
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", str(erro))
            return
        avisar_exportado(caminho)

    def abrir_pasta(self):
        PASTA_DADOS.mkdir(parents=True, exist_ok=True)
        abrir_no_sistema(PASTA_DADOS)
