"""
Janela principal do Scan Insli: cabeçalho com a logo + 3 abas.
"""

import customtkinter as ctk

from .. import APP_NOME, VERSAO
from ..migracao import migrar_pasta_antiga
from . import tema
from .aba_escanear import AbaEscanear
from .aba_historico import AbaHistorico
from .aba_resultado import AbaResultado
from .aba_tutorial import AbaTutorial

NOMES_ABAS = ("Escanear", "Resultado", "Histórico", "Tutorial")


class App(ctk.CTk):

    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=tema.FUNDO)
        self.title(APP_NOME)
        self.geometry("1100x800")
        self.minsize(980, 700)
        tema.aplicar_icone(self)
        # Move os dados da pasta antiga (até a v2.1) para o AppData, antes de ler
        aviso_migracao = migrar_pasta_antiga()

        self._cabecalho().pack(fill="x", padx=32, pady=(22, 14))
        tema.BarraDegrade(self, altura=2).pack(fill="x", padx=32)

        self.abas = ctk.CTkTabview(
            self, fg_color=tema.FUNDO, corner_radius=0, anchor="w",
            segmented_button_fg_color=tema.CARTAO,
            segmented_button_selected_color=tema.ACENTO,
            segmented_button_selected_hover_color=tema.ACENTO_HOVER,
            segmented_button_unselected_color=tema.CARTAO,
            segmented_button_unselected_hover_color=tema.CARTAO_2,
            text_color=tema.TEXTO, command=self._ao_trocar_aba,
        )
        self.abas.pack(fill="both", expand=True, padx=24, pady=(10, 22))
        # Botões das abas maiores (atributo interno do CustomTkinter)
        self.abas._segmented_button.configure(font=tema.fonte(14, "bold"), height=38,
                                              corner_radius=12)

        for nome in NOMES_ABAS:
            self.abas.add(self._rotulo_aba(nome))

        self.aba_resultado = AbaResultado(self.abas.tab(self._rotulo_aba("Resultado")))
        self.aba_historico = AbaHistorico(self.abas.tab(self._rotulo_aba("Histórico")))
        self.aba_escanear = AbaEscanear(self.abas.tab(self._rotulo_aba("Escanear")),
                                        ao_salvar=self._ao_salvar_coleta)
        self.aba_tutorial = AbaTutorial(self.abas.tab(self._rotulo_aba("Tutorial")))
        for aba in (self.aba_escanear, self.aba_resultado, self.aba_historico, self.aba_tutorial):
            aba.pack(fill="both", expand=True, padx=8, pady=(12, 0))

        if aviso_migracao:
            self.aba_escanear._log(aviso_migracao)
        self.protocol("WM_DELETE_WINDOW", self._fechar)

    @staticmethod
    def _rotulo_aba(nome):
        return f"   {nome}   "

    def _cabecalho(self):
        """Logo + nome do app + versão."""
        topo = ctk.CTkFrame(self, fg_color="transparent")

        logo = tema.imagem_logo(52)
        if logo:
            ctk.CTkLabel(topo, image=logo, text="").pack(side="left", padx=(0, 14))

        textos = ctk.CTkFrame(topo, fg_color="transparent")
        textos.pack(side="left")
        nome = ctk.CTkFrame(textos, fg_color="transparent")
        nome.pack(anchor="w")
        ctk.CTkLabel(nome, text="Scan", font=tema.fonte(26, "bold"), text_color=tema.TEXTO,
                     height=30).pack(side="left")
        ctk.CTkLabel(nome, text=" Insli", font=tema.fonte(26, "bold"), text_color=tema.MAGENTA,
                     height=30).pack(side="left")
        ctk.CTkLabel(textos, text="Acompanhe quem entrou e quem saiu das suas listas",
                     font=tema.fonte(13), text_color=tema.TEXTO_SUAVE, height=18).pack(anchor="w")

        ctk.CTkLabel(topo, text=f"v{VERSAO}", font=tema.fonte(12, "bold"),
                     text_color=tema.TEXTO_SUAVE, fg_color=tema.CARTAO, corner_radius=10,
                     height=28, padx=12).pack(side="right")
        return topo

    def _ao_salvar_coleta(self):
        self.aba_resultado.recarregar()
        self.aba_historico.recarregar()

    def _ao_trocar_aba(self):
        atual = self.abas.get().strip()
        if atual == "Resultado":
            self.aba_resultado.recarregar()
        elif atual == "Histórico":
            self.aba_historico.recarregar()

    def _fechar(self):
        self.aba_escanear.ao_fechar()
        self.destroy()


def iniciar():
    App().mainloop()
