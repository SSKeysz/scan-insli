"""
Janela principal do Scan Insli: cabeçalho + 3 abas.
"""

import customtkinter as ctk

from .. import APP_NOME, VERSAO
from . import tema
from .aba_escanear import AbaEscanear
from .aba_resultado import AbaResultado
from .aba_tutorial import AbaTutorial


class App(ctk.CTk):

    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=tema.FUNDO)
        self.title(APP_NOME)
        self.geometry("1080x780")
        self.minsize(960, 680)
        tema.aplicar_icone_padrao(self)

        self._cabecalho().pack(fill="x", padx=28, pady=(22, 4))

        self.abas = ctk.CTkTabview(
            self, fg_color=tema.FUNDO, corner_radius=0, anchor="w",
            segmented_button_fg_color=tema.CARTAO,
            segmented_button_selected_color=tema.ACENTO,
            segmented_button_selected_hover_color=tema.ACENTO_HOVER,
            segmented_button_unselected_color=tema.CARTAO,
            segmented_button_unselected_hover_color=tema.CARTAO_2,
            text_color=tema.TEXTO, command=self._ao_trocar_aba,
        )
        self.abas.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        # Botões das abas maiores (atributo interno do CustomTkinter)
        self.abas._segmented_button.configure(font=tema.fonte(14, "bold"), height=38)

        for nome in ("Escanear", "Resultado", "Tutorial"):
            self.abas.add(f"  {nome}  ")

        self.aba_resultado = AbaResultado(self.abas.tab("  Resultado  "))
        self.aba_escanear = AbaEscanear(self.abas.tab("  Escanear  "),
                                        ao_salvar=self.aba_resultado.recarregar)
        self.aba_tutorial = AbaTutorial(self.abas.tab("  Tutorial  "))
        for aba in (self.aba_escanear, self.aba_resultado, self.aba_tutorial):
            aba.pack(fill="both", expand=True, padx=8, pady=(8, 0))

        self.protocol("WM_DELETE_WINDOW", self._fechar)

    def _cabecalho(self):
        """Nome do app em texto (o app não usa logo)."""
        topo = ctk.CTkFrame(self, fg_color="transparent")
        nome = ctk.CTkFrame(topo, fg_color="transparent")
        nome.pack(side="left")
        ctk.CTkLabel(nome, text="Scan", font=tema.fonte(30, "bold"),
                     text_color=tema.TEXTO).pack(side="left")
        ctk.CTkLabel(nome, text=" Insli", font=tema.fonte(30, "bold"),
                     text_color=tema.ACENTO).pack(side="left")
        ctk.CTkLabel(topo, text="Acompanhe quem entrou e quem saiu das suas listas",
                     font=tema.fonte(13), text_color=tema.TEXTO_SUAVE).pack(
            side="left", padx=(18, 0), pady=(10, 0))
        ctk.CTkLabel(topo, text=f"v{VERSAO}", font=tema.fonte(12, "bold"),
                     text_color=tema.TEXTO_SUAVE, fg_color=tema.CARTAO, corner_radius=10,
                     height=26, padx=12).pack(side="right")
        return topo

    def _ao_trocar_aba(self):
        if self.abas.get().strip() == "Resultado":
            self.aba_resultado.recarregar()

    def _fechar(self):
        self.aba_escanear.ao_fechar()
        self.destroy()


def iniciar():
    App().mainloop()
