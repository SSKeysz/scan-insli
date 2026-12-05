"""
Visual do aplicativo: cores, fontes, ícone e componentes reutilizáveis.

A paleta segue a logo: fundo quase preto com toque roxo e destaques em
roxo, magenta e laranja. Para mudar a cara do app, ajuste as cores abaixo.
"""

import sys
import tkinter as tk
from pathlib import Path

import customtkinter as ctk
from PIL import Image

# -----------------------------------------------------------------------------
# PALETA
# -----------------------------------------------------------------------------
FUNDO = "#0a0710"          # fundo da janela
CARTAO = "#130f1b"         # cartões
CARTAO_2 = "#1b1625"       # campos e blocos dentro dos cartões
BORDA = "#2a2238"
TEXTO = "#f3effa"
TEXTO_SUAVE = "#968cab"
ACENTO = "#8b3dff"         # roxo principal (botões, abas)
ACENTO_HOVER = "#7629f0"
MAGENTA = "#ff2fb9"        # destaques
LARANJA = "#ff8a3d"
VERDE = "#3ddc97"
VERMELHO = "#ff4d7d"
VERMELHO_HOVER = "#e83a6a"
AMARELO = "#ffc53d"

# Degradê da logo (azul -> roxo -> magenta -> laranja -> amarelo)
DEGRADE = ["#5b5bff", "#8b3dff", "#ff2fb9", "#ff8a3d", "#ffc53d"]

FAMILIA = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"
FAMILIA_MONO = "Consolas" if sys.platform.startswith("win") else "Courier"

# Pasta com a logo e o ícone (funciona rodando o .py e dentro do .exe)
PASTA_RECURSOS = Path(__file__).resolve().parent.parent / "assets"
LOGO_PNG = PASTA_RECURSOS / "logo.png"
ICONE_ICO = PASTA_RECURSOS / "icone.ico"


def fonte(tamanho=13, peso="normal", mono=False):
    return ctk.CTkFont(family=FAMILIA_MONO if mono else FAMILIA, size=tamanho, weight=peso)


def imagem_logo(tamanho):
    """Logo como CTkImage, ou None se o arquivo não existir."""
    try:
        return ctk.CTkImage(Image.open(LOGO_PNG), size=(tamanho, tamanho))
    except OSError:
        return None


# -----------------------------------------------------------------------------
# COMPONENTES
# -----------------------------------------------------------------------------

def cartao(master, **kwargs):
    """Painel arredondado, sem borda (visual mais limpo)."""
    kwargs.setdefault("fg_color", CARTAO)
    return ctk.CTkFrame(master, corner_radius=18, border_width=0, **kwargs)


def titulo_cartao(master, numero, texto):
    """Cabeçalho de cartão: 'PASSO n' pequeno em magenta + título."""
    bloco = ctk.CTkFrame(master, fg_color="transparent")
    if numero:
        ctk.CTkLabel(bloco, text=f"PASSO {numero}", font=fonte(11, "bold"),
                     text_color=MAGENTA, height=16).pack(anchor="w")
    ctk.CTkLabel(bloco, text=texto, font=fonte(18, "bold"), text_color=TEXTO,
                 height=26).pack(anchor="w")
    return bloco


def texto_suave(master, texto, largura=420, **kwargs):
    return ctk.CTkLabel(master, text=texto, font=fonte(13), text_color=TEXTO_SUAVE,
                        justify="left", anchor="w", wraplength=largura, **kwargs)


def botao_primario(master, texto, comando, **kwargs):
    kwargs.setdefault("height", 40)
    return ctk.CTkButton(master, text=texto, command=comando, fg_color=ACENTO,
                         hover_color=ACENTO_HOVER, text_color="white",
                         text_color_disabled="#b9a6e6", corner_radius=12,
                         font=fonte(14, "bold"), **kwargs)


def botao_secundario(master, texto, comando, **kwargs):
    kwargs.setdefault("height", 40)
    return ctk.CTkButton(master, text=texto, command=comando, fg_color="transparent",
                         hover_color=CARTAO_2, text_color=TEXTO, border_width=1,
                         border_color=BORDA, corner_radius=12, font=fonte(13), **kwargs)


def botao_perigo(master, texto, comando, **kwargs):
    kwargs.setdefault("height", 40)
    return ctk.CTkButton(master, text=texto, command=comando, fg_color=VERMELHO,
                         hover_color=VERMELHO_HOVER, text_color="white",
                         text_color_disabled="#ffc2d2", corner_radius=12,
                         font=fonte(14, "bold"), **kwargs)


def menu_opcoes(master, valores, comando=None, **kwargs):
    kwargs.setdefault("width", 300)
    return ctk.CTkOptionMenu(master, values=valores, command=comando,
                             fg_color=CARTAO_2, button_color=CARTAO_2,
                             button_hover_color=BORDA, text_color=TEXTO,
                             dropdown_fg_color=CARTAO_2, dropdown_hover_color=ACENTO,
                             dropdown_text_color=TEXTO, corner_radius=10,
                             font=fonte(13), dropdown_font=fonte(13),
                             dynamic_resizing=False, height=36, **kwargs)


def caixa_texto(master, **kwargs):
    return ctk.CTkTextbox(master, fg_color=CARTAO_2, text_color=TEXTO, corner_radius=12,
                          border_width=0, font=fonte(13, mono=True), wrap="none",
                          scrollbar_button_color=BORDA,
                          scrollbar_button_hover_color=ACENTO, **kwargs)


def bloco_numero(master, titulo, valor, cor=TEXTO):
    """Caixinha com um número grande (Antes, Agora, Diferença...)."""
    bloco = ctk.CTkFrame(master, fg_color=CARTAO_2, corner_radius=14)
    ctk.CTkLabel(bloco, text=titulo.upper(), font=fonte(11, "bold"),
                 text_color=TEXTO_SUAVE).pack(anchor="w", padx=16, pady=(12, 0))
    ctk.CTkLabel(bloco, text=str(valor), font=fonte(26, "bold"),
                 text_color=cor).pack(anchor="w", padx=16, pady=(0, 12))
    return bloco


def preencher_caixa(caixa, linhas):
    """Escreve linhas numa caixa de texto e a deixa somente leitura."""
    caixa.configure(state="normal")
    caixa.delete("1.0", "end")
    caixa.insert("1.0", "\n".join(linhas))
    caixa.configure(state="disabled")


def _misturar(cor_a, cor_b, t):
    a = [int(cor_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(cor_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def cor_no_degrade(t, cores=DEGRADE):
    """Cor na posição t (0 a 1) do degradê."""
    t = min(max(t, 0.0), 1.0) * (len(cores) - 1)
    i = min(int(t), len(cores) - 2)
    return _misturar(cores[i], cores[i + 1], t - i)


class BarraDegrade(tk.Canvas):
    """Linha fina com o degradê da logo; se redesenha ao redimensionar."""

    def __init__(self, master, altura=3, fundo=FUNDO, cores=DEGRADE):
        super().__init__(master, height=altura, bg=fundo, highlightthickness=0, bd=0)
        self._cores = cores
        self.bind("<Configure>", self._desenhar)

    def _desenhar(self, evento):
        self.delete("all")
        largura, altura, faixas = evento.width, evento.height, 160
        for i in range(faixas):
            x0 = largura * i / faixas
            x1 = largura * (i + 1) / faixas + 1
            self.create_rectangle(x0, 0, x1, altura, width=0,
                                  fill=cor_no_degrade(i / (faixas - 1), self._cores))


# -----------------------------------------------------------------------------
# ÍCONE DA JANELA
# -----------------------------------------------------------------------------

def aplicar_icone(janela):
    """Coloca a logo como ícone da janela e da barra de tarefas."""
    # Impede o CustomTkinter de trocar pelo ícone dele alguns ms depois.
    janela._iconbitmap_method_called = True
    try:
        if sys.platform.startswith("win"):
            # Faz o Windows agrupar a janela com o ícone do app na barra de tarefas
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ScanInsli.App")
            janela.iconbitmap(str(ICONE_ICO))
        else:
            from PIL import ImageTk
            foto = ImageTk.PhotoImage(Image.open(LOGO_PNG).resize((64, 64)))
            janela.iconphoto(True, foto)
            janela._foto_icone = foto  # mantém a referência viva
    except Exception:
        pass  # ícone é só estética; nunca deve impedir o app de abrir
