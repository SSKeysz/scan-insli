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
     "No perfil, clique em Seguidores ou Seguindo para abrir a janela com a lista. "
     "Não feche a lista nem o navegador durante a coleta."),
    ("Selecione o tipo certo",
     "No passo 2 do app, escolha Seguidores ou Seguindo, igual à lista que está aberta. É isso "
     "que impede as duas listas de se misturarem. Se o endereço da página indicar a outra "
     "lista, o app avisa antes de começar."),
    ("Inicie e aguarde",
     "Clique em \"Iniciar coleta\". O app lê a lista sozinho e você pode usar o PC normalmente. "
     "Em contas grandes pode levar de 15 a 30 minutos, porque o app lê a lista mais de uma vez "
     "para não perder ninguém. Acompanhe pelo registro na tela. \"Parar\" interrompe, e a lista "
     "fica salva como parcial."),
    ("Repita com a outra lista",
     "Para ter também a lista de quem a conta segue, repita os passos 2 a 4 com Seguindo. Cada "
     "lista é salva separada, com a data e a conta."),
]

ABAS = [
    ("Resultado: comparar duas coletas",
     "Mostra sozinho a comparação entre as duas coletas mais recentes de cada lista. Para ver "
     "outra, troque as datas nos campos \"De\" e \"para\". Aqui você compara quaisquer duas "
     "coletas, por exemplo o fim de um dia com o fim de outro. Em cada bloco, a letra pequena "
     "mostra o número que o perfil exibia no Instagram na hora da coleta."),
    ("Histórico: a linha do tempo",
     "1) Escolha Seguidores ou Seguindo.  2) Escolha Por coleta, Por dia, Por semana ou Por mês.  "
     "3) Em \"Conta\", escolha o perfil (útil se você testa mais de uma conta).\n"
     "Cada cartão mostra quem começou e quem parou de seguir naquele período. Por dia, semana e "
     "mês, o app compara a primeira e a última coleta de dentro do período. Se houver só 1 coleta, "
     "o cartão avisa que não dá para comparar (isso NÃO quer dizer que ninguém mudou): use o "
     "Resultado para comparar duas datas. A lista amarela mostra quem começou e já parou de "
     "seguir no meio do período."),
    ("As marcas \"@conta segue\" e \"segue @conta\"",
     "Ao lado dos nomes o app mostra a relação com a conta escaneada (@conta). Em Seguidores: "
     "\"@conta segue\" ou \"@conta não segue\" (a conta segue essa pessoa de volta?). Em Seguindo: "
     "\"segue @conta\" ou \"não segue @conta\" (a pessoa segue a conta de volta?). Elas vêm da "
     "última coleta da outra lista, então só aparecem se você já coletou as duas. Use para conferir "
     "no Instagram só quem importa, sem escanear as duas listas de novo. Se a outra coleta for "
     "antiga, a marca pode estar desatualizada: o app mostra a data dela."),
    ("Buscar uma pessoa",
     "No Histórico, digite o @ no campo \"Buscar @usuário\" e clique em Buscar. O app mostra se "
     "a pessoa segue você, se você a segue e em quais coletas ela aparecia (✓ estava na lista, "
     "✗ não estava). Clique em \"Voltar à linha do tempo\" para sair da busca."),
    ("Exportar relatórios",
     "No Resultado e no Histórico, use \"Relatório PDF\" ou \"Relatório TXT\". O PDF sai "
     "formatado, pronto para guardar ou enviar. No Resultado também dá para exportar a lista "
     "completa de nomes de um dia."),
]

BOAS_PRATICAS = [
    "Colete uma lista de cada vez e confira o tipo selecionado antes de iniciar.",
    "Para ter o que comparar, colete de novo depois. Mais de uma coleta no mesmo dia funciona: "
    "a segunda é salva à parte.",
    "Prefira coletas completas. Parciais podem gerar falsos \"saíram\" e por isso ficam fora "
    "do Histórico (a menos que você ligue \"Incluir parciais\").",
    "Se o app avisar que a coleta ficou parcial, espere um pouco e colete de novo.",
    "Evite coletar muitas vezes por dia. As pausas existem para não sobrecarregar o site.",
    "Use só nas suas próprias listas. Automação pode ir contra os termos de uso de algumas redes sociais.",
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
     "O app relê a lista até ela parar de mudar e espera quando o Instagram pede. Se mesmo assim "
     "ficar incompleta, espere uns 15 minutos e colete de novo. Coletas assim ficam marcadas como "
     "parciais para não gerar falsos \"saíram\"."),
    ("Faltam poucas pessoas em relação ao número do perfil",
     "É comum: o número do perfil também conta contas desativadas ou suspensas, que o Instagram "
     "não envia na lista. Quando a lista estabiliza, o registro da coleta informa isso."),
    ("No Histórico aparece \"Só 1 coleta neste período\"",
     "Não é erro: com uma coleta só não há com o que comparar. Faça outra coleta no mesmo "
     "período, ou compare duas datas na aba Resultado."),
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
        ctk.CTkLabel(topo, text="Primeiro escaneie as listas (5 passos). Depois use as abas Resultado e "
                                "Histórico para ver quem começou e quem parou de seguir.", font=tema.fonte(14),
                     text_color=tema.TEXTO_SUAVE, wraplength=760, justify="left",
                     anchor="w").grid(row=1, column=1, sticky="nw", pady=(2, 24), padx=(0, 22))
        tema.BarraDegrade(topo, altura=3, fundo=tema.CARTAO).grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=22, pady=(0, 18))

        # Parte 1: escanear (passos numerados)
        self._titulo_parte("1.  Escanear uma lista")
        for numero, (titulo, texto) in enumerate(PASSOS, start=1):
            self._cartao_passo(str(numero), titulo, texto)

        # Parte 2: ver os resultados (uma aba por cartão)
        self._titulo_parte("2.  Ver quem começou e quem parou de seguir")
        for marcador, (titulo, texto) in zip("RHMBE", ABAS):
            self._cartao_passo(marcador, titulo, texto)

        self._titulo_parte("3.  Dicas e problemas")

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

    def _titulo_parte(self, texto):
        ctk.CTkLabel(self, text=texto, font=tema.fonte(18, "bold"), text_color=tema.TEXTO,
                     anchor="w").pack(anchor="w", padx=4, pady=(10, 8))

    def _cartao_passo(self, marcador, titulo, texto):
        c = tema.cartao(self)
        c.pack(fill="x", padx=(0, 6), pady=(0, 10))
        c.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(c, text=marcador, width=40, height=40, corner_radius=20,
                     fg_color=tema.CARTAO_2, text_color=tema.MAGENTA,
                     font=tema.fonte(18, "bold")).grid(row=0, column=0, rowspan=2,
                                                        padx=(20, 16), pady=18, sticky="n")
        ctk.CTkLabel(c, text=titulo, font=tema.fonte(16, "bold"), text_color=tema.TEXTO,
                     anchor="w").grid(row=0, column=1, sticky="w", pady=(18, 2), padx=(0, 20))
        ctk.CTkLabel(c, text=texto, font=tema.fonte(13), text_color=tema.TEXTO_SUAVE,
                     wraplength=820, justify="left", anchor="w").grid(
            row=1, column=1, sticky="w", pady=(0, 18), padx=(0, 20))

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
