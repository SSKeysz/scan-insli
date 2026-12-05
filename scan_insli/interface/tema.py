"""
Visual do aplicativo: cores, fontes e componentes reutilizáveis.

Para mudar a cara do app, basta ajustar as cores abaixo.
"""

import sys

import customtkinter as ctk

# -----------------------------------------------------------------------------
# PALETA (tema escuro)
# -----------------------------------------------------------------------------
FUNDO = "#0e1016"          # fundo da janela
CARTAO = "#161a23"         # cartões
CARTAO_2 = "#1e2330"       # campos e blocos dentro dos cartões
BORDA = "#272d3b"
TEXTO = "#e9ebf2"
TEXTO_SUAVE = "#8c94a8"
ACENTO = "#6d5dfc"         # roxo principal
ACENTO_HOVER = "#5b4be6"
VERDE = "#2fcf8f"
VERMELHO = "#ff5c7a"
VERMELHO_HOVER = "#e04563"
AMARELO = "#f5b942"

FAMILIA = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"
FAMILIA_MONO = "Consolas" if sys.platform.startswith("win") else "Courier"


def fonte(tamanho=13, peso="normal", mono=False):
    return ctk.CTkFont(family=FAMILIA_MONO if mono else FAMILIA, size=tamanho, weight=peso)


# -----------------------------------------------------------------------------
# COMPONENTES
# -----------------------------------------------------------------------------

def cartao(master, **kwargs):
    """Painel arredondado com borda sutil."""
    return ctk.CTkFrame(master, fg_color=CARTAO, corner_radius=16,
                        border_width=1, border_color=BORDA, **kwargs)


def titulo_cartao(master, numero, texto):
    """Cabeçalho de cartão: bolinha numerada + título."""
    linha = ctk.CTkFrame(master, fg_color="transparent")
    if numero:
        ctk.CTkLabel(linha, text=str(numero), width=28, height=28, corner_radius=14,
                     fg_color=ACENTO, text_color="white",
                     font=fonte(13, "bold")).pack(side="left", padx=(0, 10))
    ctk.CTkLabel(linha, text=texto, font=fonte(17, "bold"),
                 text_color=TEXTO).pack(side="left")
    return linha


def texto_suave(master, texto, largura=420, **kwargs):
    return ctk.CTkLabel(master, text=texto, font=fonte(13), text_color=TEXTO_SUAVE,
                        justify="left", anchor="w", wraplength=largura, **kwargs)


def botao_primario(master, texto, comando, **kwargs):
    kwargs.setdefault("height", 40)
    return ctk.CTkButton(master, text=texto, command=comando, fg_color=ACENTO,
                         hover_color=ACENTO_HOVER, text_color="white",
                         corner_radius=10, font=fonte(14, "bold"), **kwargs)


def botao_secundario(master, texto, comando, **kwargs):
    kwargs.setdefault("height", 40)
    return ctk.CTkButton(master, text=texto, command=comando, fg_color=CARTAO_2,
                         hover_color=BORDA, text_color=TEXTO, border_width=1,
                         border_color=BORDA, corner_radius=10, font=fonte(13), **kwargs)


def botao_perigo(master, texto, comando, **kwargs):
    kwargs.setdefault("height", 40)
    return ctk.CTkButton(master, text=texto, command=comando, fg_color=VERMELHO,
                         hover_color=VERMELHO_HOVER, text_color="white",
                         corner_radius=10, font=fonte(14, "bold"), **kwargs)


def menu_opcoes(master, valores, comando=None, **kwargs):
    kwargs.setdefault("width", 300)
    return ctk.CTkOptionMenu(master, values=valores, command=comando,
                             fg_color=CARTAO_2, button_color=BORDA,
                             button_hover_color=ACENTO, text_color=TEXTO,
                             dropdown_fg_color=CARTAO_2, dropdown_hover_color=ACENTO,
                             dropdown_text_color=TEXTO, corner_radius=10,
                             font=fonte(13), dropdown_font=fonte(13),
                             dynamic_resizing=False, height=36, **kwargs)


def caixa_texto(master, **kwargs):
    return ctk.CTkTextbox(master, fg_color=CARTAO_2, text_color=TEXTO, corner_radius=10,
                          border_width=0, font=fonte(13, mono=True), wrap="none", **kwargs)


def bloco_numero(master, titulo, valor, cor=TEXTO):
    """Caixinha com um número grande (Antes, Agora, Diferença...)."""
    bloco = ctk.CTkFrame(master, fg_color=CARTAO_2, corner_radius=12)
    ctk.CTkLabel(bloco, text=titulo.upper(), font=fonte(11, "bold"),
                 text_color=TEXTO_SUAVE).pack(anchor="w", padx=14, pady=(10, 0))
    ctk.CTkLabel(bloco, text=str(valor), font=fonte(26, "bold"),
                 text_color=cor).pack(anchor="w", padx=14, pady=(0, 10))
    return bloco


def preencher_caixa(caixa, linhas):
    """Escreve linhas numa caixa de texto e a deixa somente leitura."""
    caixa.configure(state="normal")
    caixa.delete("1.0", "end")
    caixa.insert("1.0", "\n".join(linhas))
    caixa.configure(state="disabled")


# -----------------------------------------------------------------------------
# ÍCONE DA JANELA
# -----------------------------------------------------------------------------

def aplicar_icone_padrao(janela):
    """
    Usa o ícone genérico de aplicativo do Windows (o mesmo que aparece quando
    um programa não tem logo), em vez da pena do Tkinter ou do ícone do
    CustomTkinter. Em outros sistemas não faz nada.
    """
    # Impede o CustomTkinter de aplicar o ícone dele alguns ms depois de abrir.
    janela._iconbitmap_method_called = True
    if not sys.platform.startswith("win"):
        return

    def aplicar():
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            user32.LoadIconW.restype = wintypes.HICON
            user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPVOID]
            user32.GetParent.restype = wintypes.HWND
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                            wintypes.WPARAM, wintypes.LPARAM]

            IDI_APPLICATION = 32512
            WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
            icone = user32.LoadIconW(None, wintypes.LPVOID(IDI_APPLICATION))
            janela_windows = user32.GetParent(janela.winfo_id())
            for tamanho in (ICON_SMALL, ICON_BIG):
                user32.SendMessageW(janela_windows, WM_SETICON, tamanho, icone)
        except Exception:
            pass  # ícone é só estética; nunca deve impedir o app de abrir

    janela.after(50, aplicar)
    janela.after(400, aplicar)   # reaplica depois que a janela termina de montar
