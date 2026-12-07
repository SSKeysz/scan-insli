"""
Aba "Tutorial": guia de uso, boas práticas e solução de problemas.
"""

import customtkinter as ctk

from .. import APP_NOME
from ..config import PASTA_DADOS
from . import tema

PASSOS = [
    ("Abra o navegador pelo app",
     "Na aba Escanear, clique em \"Abrir navegador\". Abre uma janela separada do Chrome "
     "(ou Edge) que o app consegue ler. Na primeira vez, faça login nela; o login fica "
     "salvo para as próximas vezes. Seu Chrome normal pode continuar aberto."),
    ("Deixe a lista aberta",
     "Entre no perfil e clique em Seguidores ou Seguindo para abrir a janela com a lista. "
     "Não feche a lista nem o navegador durante a coleta."),
    ("Selecione o tipo certo",
     "No passo 2, escolha Seguidores ou Seguindo, igual à lista que está aberta. É isso que "
     "garante que as duas listas nunca se misturem. Se o endereço da página indicar a outra "
     "lista, o app avisa antes de começar."),
    ("Inicie e aguarde a coleta",
     "Clique em \"Iniciar coleta\". O app rola a lista sozinho, com pausas aleatórias, e para "
     "quando chega ao fim. Enquanto isso você pode continuar usando o PC: o app não mexe no seu "
     "mouse nem no teclado, e o navegador pode ficar atrás de outras janelas. Se ele for "
     "minimizado, o app reabre a janela para não perder nomes. Use \"Parar\" se precisar "
     "interromper; nesse caso a lista pode ser salva como parcial."),
    ("Confira os resultados",
     "Na aba Resultado, o app compara sozinho as duas coletas mais recentes de cada tipo: quem "
     "entrou, quem saiu, total antes e agora e a diferença. Troque as datas nos seletores para "
     "ver outra comparação e exporte em TXT ou PDF."),
]

BOAS_PRATICAS = [
    "Colete uma lista de cada vez e confira o tipo selecionado antes de iniciar.",
    "Para ter o que comparar, colete de novo em outro dia. Coletas do mesmo dia não se "
    "sobrescrevem (a segunda vira _2).",
    "Evite coletar muitas vezes por dia. As pausas aleatórias existem para não sobrecarregar o site.",
    "Use só nas suas próprias listas. Automação pode ir contra os termos de uso de algumas redes sociais.",
    "O app guarda de qual conta é cada coleta (lida do endereço da página). Se você testar "
    "mais de uma conta, o Resultado e o Histórico não misturam: escolha a conta no Histórico.",
    "No Histórico, cada período mostra o saldo: quem começou e já parou de "
    "seguir dentro do mesmo período aparece numa lista amarela à parte, porque o saldo só "
    "mostra quem seguia no começo e quem segue no fim. A linha \"perfil mostrava\" é o número do perfil no Instagram "
    "na hora da coleta, para você comparar antes de escanear de novo.",
    "Na aba Histórico você vê a linha do tempo de quem entrou e saiu, por coleta, dia, semana "
    "ou mês, e exporta em PDF ou TXT. Coletas parciais ficam de fora por padrão.",
    "Comparações com coletas parciais podem mostrar falsos \"saíram\". Prefira coletas completas.",
    f"Seus dados ficam só no seu computador, na pasta: {PASTA_DADOS}",
]

PROBLEMAS = [
    ("\"Navegador não conectado\"",
     "Abra o navegador pelo botão do app. Janelas abertas de outro jeito não podem ser lidas."),
    ("\"Não consegui descobrir em qual aba está a lista\"",
     "Escolha a aba manualmente no campo \"Aba com a lista\"."),
    ("\"Não encontrei uma lista rolável\"",
     "Confira se a janela da lista está aberta e visível, e tente de novo."),
    ("\"O site parou de enviar a lista antes do fim\"",
     "O Instagram às vezes segura a lista quando acha que houve acessos demais. O app tenta "
     "destravar sozinho por alguns minutos; se não der, espere uns 15 minutos e colete de novo. "
     "Coletas assim ficam marcadas como parciais para não gerar falsos \"saíram\"."),
    ("Faltam poucas pessoas em relação ao número do perfil",
     "Normal: o número do perfil conta contas desativadas ou suspensas, que nem o próprio "
     "Instagram envia na lista. O app lê os dados que o site recebe (como a aba Rede do "
     "Inspecionar) e, quando a lista inteira chega, diz no registro que a diferença é só disso."),
    ("O Windows mostrou \"O Windows protegeu o computador\"",
     "Acontece com programas sem assinatura digital. Clique em \"Mais informações\" e "
     "\"Executar assim mesmo\" se você baixou o app de quem confia."),
]


class AbaTutorial(ctk.CTkScrollableFrame):

    def __init__(self, master):
        super().__init__(master, fg_color="transparent",
                         scrollbar_button_color=tema.BORDA,
                         scrollbar_button_hover_color=tema.ACENTO)

        # Destaque inicial: logo + título, com a linha em degradê embaixo
        topo = tema.cartao(self)
        topo.pack(fill="x", padx=(0, 6), pady=(0, 16))
        topo.grid_columnconfigure(1, weight=1)
        logo = tema.imagem_logo(84)
        if logo:
            ctk.CTkLabel(topo, image=logo, text="").grid(row=0, column=0, rowspan=2,
                                                         padx=(22, 18), pady=20)
        ctk.CTkLabel(topo, text=f"Como usar o {APP_NOME}", font=tema.fonte(24, "bold"),
                     text_color=tema.TEXTO, anchor="w").grid(row=0, column=1, sticky="sw",
                                                             pady=(24, 0))
        ctk.CTkLabel(topo, text="Cinco passos: abrir o navegador, deixar a lista aberta, escolher "
                                "o tipo, coletar e conferir.", font=tema.fonte(14),
                     text_color=tema.TEXTO_SUAVE, wraplength=760, justify="left",
                     anchor="w").grid(row=1, column=1, sticky="nw", pady=(2, 24), padx=(0, 22))
        tema.BarraDegrade(topo, altura=3, fundo=tema.CARTAO).grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=22, pady=(0, 18))

        # Passos numerados
        for numero, (titulo, texto) in enumerate(PASSOS, start=1):
            c = tema.cartao(self)
            c.pack(fill="x", padx=(0, 6), pady=(0, 10))
            c.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(c, text=str(numero), width=40, height=40, corner_radius=20,
                         fg_color=tema.CARTAO_2, text_color=tema.MAGENTA,
                         font=tema.fonte(18, "bold")).grid(row=0, column=0, rowspan=2,
                                                            padx=(20, 16), pady=18, sticky="n")
            ctk.CTkLabel(c, text=titulo, font=tema.fonte(16, "bold"), text_color=tema.TEXTO,
                         anchor="w").grid(row=0, column=1, sticky="w", pady=(18, 2), padx=(0, 20))
            ctk.CTkLabel(c, text=texto, font=tema.fonte(13), text_color=tema.TEXTO_SUAVE,
                         wraplength=820, justify="left", anchor="w").grid(
                row=1, column=1, sticky="w", pady=(0, 18), padx=(0, 20))

        # Boas práticas
        self._lista_com_marcadores("Boas práticas", BOAS_PRATICAS, tema.VERDE, "✓")

        # Problemas comuns
        c = tema.cartao(self)
        c.pack(fill="x", padx=(0, 6), pady=(6, 10))
        tema.titulo_cartao(c, None, "Problemas comuns").pack(anchor="w", padx=22, pady=(18, 8))
        for problema, solucao in PROBLEMAS:
            ctk.CTkLabel(c, text=problema, font=tema.fonte(13, "bold"), text_color=tema.TEXTO,
                         anchor="w").pack(anchor="w", padx=22, pady=(6, 0))
            ctk.CTkLabel(c, text=solucao, font=tema.fonte(13), text_color=tema.TEXTO_SUAVE,
                         wraplength=860, justify="left", anchor="w").pack(anchor="w", padx=22)
        ctk.CTkFrame(c, fg_color="transparent", height=14).pack()

    def _lista_com_marcadores(self, titulo, itens, cor, marcador):
        c = tema.cartao(self)
        c.pack(fill="x", padx=(0, 6), pady=(6, 10))
        tema.titulo_cartao(c, None, titulo).pack(anchor="w", padx=22, pady=(18, 8))
        for item in itens:
            linha = ctk.CTkFrame(c, fg_color="transparent")
            linha.pack(fill="x", padx=22, pady=3)
            ctk.CTkLabel(linha, text=marcador, font=tema.fonte(14, "bold"), text_color=cor,
                         width=20).pack(side="left", anchor="n")
            ctk.CTkLabel(linha, text=item, font=tema.fonte(13), text_color=tema.TEXTO_SUAVE,
                         wraplength=840, justify="left", anchor="w").pack(side="left", padx=(6, 0))
        ctk.CTkFrame(c, fg_color="transparent", height=12).pack()
