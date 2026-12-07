"""
Aba "Escanear": abre o navegador, escolhe o tipo de lista e faz a coleta.
"""

import queue
import threading
from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

from ..coletor import Coletor
from ..config import TIPOS
from ..dados import perfil_da_url, salvar_lista
from ..navegador import (NavegadorIndisponivel, abrir_navegador, escolher_aba_automatica,
                         listar_abas, tipo_oposto_na_url)
from . import tema

AUTOMATICO = "Automático (recomendado)"
TEXTO_INICIAR = "▶  Iniciar coleta"
NOMES_PARA_CHAVE = {tipo["nome"]: chave for chave, tipo in TIPOS.items()}


class AbaEscanear(ctk.CTkFrame):

    def __init__(self, master, ao_salvar):
        super().__init__(master, fg_color="transparent")
        self.ao_salvar = ao_salvar          # chamado após salvar (atualiza Resultado)
        self.fila = queue.Queue()           # mensagens vindas da thread de coleta
        self.coletor = None
        self.tipo_escolhido = None
        self.abas_por_rotulo = {}
        self._verificando = False   # evita duas verificações ao mesmo tempo
        self._preparando = False    # procurando a aba da lista antes de coletar

        self.grid_columnconfigure((0, 1), weight=1, uniform="colunas")
        self.grid_rowconfigure(1, weight=1)

        self._cartao_navegador().grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 16))
        self._cartao_tipo().grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 16))
        self._cartao_coleta().grid(row=1, column=0, columnspan=2, sticky="nsew")

        self.after(300, self.verificar_conexao)
        self.after(120, self._processar_fila)
        self.after(5000, self._verificar_periodicamente)

    # =========================================================================
    # MONTAGEM DOS CARTÕES
    # =========================================================================

    def _cartao_navegador(self):
        c = tema.cartao(self)
        tema.titulo_cartao(c, 1, "Navegador").pack(anchor="w", padx=24, pady=(20, 6))
        tema.texto_suave(c, "Abra uma janela do navegador pelo app. É nela que você faz "
                            "login e abre a lista. O app lê os nomes direto da página, "
                            "sem tirar print da tela.").pack(anchor="w", padx=24)

        botoes = ctk.CTkFrame(c, fg_color="transparent")
        botoes.pack(anchor="w", padx=24, pady=(14, 8))
        tema.botao_primario(botoes, "Abrir navegador", self.abrir_navegador,
                            width=170).pack(side="left", padx=(0, 10))
        tema.botao_secundario(botoes, "Verificar conexão", self.verificar_conexao,
                              width=150).pack(side="left")

        self.rotulo_status = ctk.CTkLabel(c, text="●  Verificando...", font=tema.fonte(13, "bold"),
                                          text_color=tema.TEXTO_SUAVE)
        self.rotulo_status.pack(anchor="w", padx=24, pady=(2, 8))

        ctk.CTkLabel(c, text="Aba com a lista", font=tema.fonte(12, "bold"),
                     text_color=tema.TEXTO_SUAVE).pack(anchor="w", padx=24)
        self.menu_aba = tema.menu_opcoes(c, [AUTOMATICO], width=340)
        self.menu_aba.pack(anchor="w", padx=24, pady=(4, 20))
        return c

    def _cartao_tipo(self):
        c = tema.cartao(self)
        tema.titulo_cartao(c, 2, "Qual lista está aberta?").pack(anchor="w", padx=24, pady=(20, 6))
        tema.texto_suave(c, "Escolha o mesmo tipo da lista aberta no navegador. Seguidores e "
                            "Seguindo são salvos em arquivos separados e nunca se misturam."
                         ).pack(anchor="w", padx=24)

        self.seletor_tipo = ctk.CTkSegmentedButton(
            c, values=list(NOMES_PARA_CHAVE), command=self._ao_escolher_tipo,
            height=48, corner_radius=12, font=tema.fonte(15, "bold"),
            fg_color=tema.CARTAO_2, selected_color=tema.ACENTO,
            selected_hover_color=tema.ACENTO_HOVER, unselected_color=tema.CARTAO_2,
            unselected_hover_color=tema.BORDA, text_color=tema.TEXTO,
        )
        self.seletor_tipo.pack(fill="x", padx=24, pady=(16, 10))

        self.rotulo_tipo = ctk.CTkLabel(c, text="Nenhuma lista selecionada ainda.",
                                        font=tema.fonte(13), text_color=tema.AMARELO,
                                        anchor="w", justify="left", wraplength=420)
        self.rotulo_tipo.pack(anchor="w", padx=24, pady=(0, 20))
        return c

    def _cartao_coleta(self):
        c = tema.cartao(self)
        c.grid_columnconfigure(0, weight=1)
        c.grid_rowconfigure(3, weight=1)

        topo = ctk.CTkFrame(c, fg_color="transparent")
        topo.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 8))
        tema.titulo_cartao(topo, 3, "Coleta").pack(side="left")
        self.botao_parar = tema.botao_perigo(topo, "■  Parar", self.parar, width=120,
                                             state="disabled")
        self.botao_parar.pack(side="right")
        self.botao_iniciar = tema.botao_primario(topo, TEXTO_INICIAR, self.iniciar,
                                                 width=180)
        self.botao_iniciar.pack(side="right", padx=(0, 10))

        numeros = ctk.CTkFrame(c, fg_color="transparent")
        numeros.grid(row=1, column=0, sticky="ew", padx=24)
        self.rotulo_total = self._numero(numeros, "0", "usuários coletados", tema.MAGENTA)
        self.rotulo_rolagens = self._numero(numeros, "0", "rolagens", tema.TEXTO)
        self.rotulo_situacao = ctk.CTkLabel(numeros, text="Pronto", font=tema.fonte(13, "bold"),
                                            text_color=tema.TEXTO_SUAVE, fg_color=tema.CARTAO_2,
                                            corner_radius=12, height=30, padx=14)
        self.rotulo_situacao.pack(side="right", pady=(18, 0))

        self.barra = ctk.CTkProgressBar(c, mode="determinate", height=6, corner_radius=3,
                                        fg_color=tema.CARTAO_2, progress_color=tema.CARTAO_2)
        self.barra.grid(row=2, column=0, sticky="ew", padx=24, pady=(10, 12))
        self.barra.set(0)

        self.registro = tema.caixa_texto(c, height=120)
        self.registro.grid(row=3, column=0, sticky="nsew", padx=24, pady=(0, 20))
        self.registro.configure(state="disabled")
        self._log("Pronto. Siga os passos 1, 2 e 3.")
        return c

    def _numero(self, master, valor, legenda, cor):
        bloco = ctk.CTkFrame(master, fg_color="transparent")
        bloco.pack(side="left", padx=(0, 40))
        rotulo = ctk.CTkLabel(bloco, text=valor, font=tema.fonte(40, "bold"), text_color=cor)
        rotulo.pack(anchor="w")
        ctk.CTkLabel(bloco, text=legenda, font=tema.fonte(12),
                     text_color=tema.TEXTO_SUAVE).pack(anchor="w")
        return rotulo

    # =========================================================================
    # AÇÕES
    # =========================================================================

    def _log(self, texto):
        self.registro.configure(state="normal")
        self.registro.insert("end", f"[{datetime.now():%H:%M:%S}]  {texto}\n")
        self.registro.see("end")
        self.registro.configure(state="disabled")

    def _situacao(self, texto, cor):
        self.rotulo_situacao.configure(text=texto, text_color=cor)

    def abrir_navegador(self):
        try:
            abrir_navegador()
        except FileNotFoundError as erro:
            messagebox.showerror("Navegador não encontrado",
                                 f"{erro}\n\nInstale o Google Chrome e tente de novo.")
            return
        except OSError as erro:
            messagebox.showerror("Erro", f"Não consegui abrir o navegador:\n{erro}")
            return
        self._log("Navegador aberto. Faça login (só na primeira vez) e abra a lista.")
        self.after(2500, self.verificar_conexao)

    def verificar_conexao(self):
        """
        Consulta o navegador numa thread separada (a interface não trava se o
        navegador demorar a responder). O resultado chega pela fila.
        """
        if self._verificando:
            return
        self._verificando = True

        def tarefa():
            try:
                abas = listar_abas()
            except NavegadorIndisponivel:
                abas = None
            self.fila.put(("abas", abas))

        threading.Thread(target=tarefa, daemon=True).start()

    def _atualizar_abas(self, abas):
        """Atualiza o indicador de conexão e o menu de abas (thread principal)."""
        self._verificando = False
        if abas is None:
            self.rotulo_status.configure(text="●  Navegador não conectado",
                                         text_color=tema.VERMELHO)
            self.abas_por_rotulo = {}
            self.menu_aba.configure(values=[AUTOMATICO])
            self.menu_aba.set(AUTOMATICO)
            return

        rotulos = {}
        for i, aba in enumerate(abas, start=1):
            titulo = (aba.get("title") or aba.get("url") or "Aba sem título").strip()
            rotulos[f"{i}. {titulo[:42]}"] = aba["id"]
        if rotulos != self.abas_por_rotulo:      # só mexe no menu se algo mudou
            escolhido = self.menu_aba.get()
            self.abas_por_rotulo = rotulos
            self.menu_aba.configure(values=[AUTOMATICO, *rotulos])
            if escolhido not in rotulos:
                self.menu_aba.set(AUTOMATICO)
        total = len(abas)
        self.rotulo_status.configure(
            text=f"●  Conectado  ·  {total} aba{'s' if total != 1 else ''} aberta{'s' if total != 1 else ''}",
            text_color=tema.VERDE)

    def _verificar_periodicamente(self):
        if self.coletor is None and not self._preparando:
            self.verificar_conexao()
        self.after(5000, self._verificar_periodicamente)

    def _ao_escolher_tipo(self, nome):
        self.tipo_escolhido = NOMES_PARA_CHAVE[nome]
        self.rotulo_tipo.configure(
            text=f"✓  Coletando {nome}. Será salvo como "
                 f"{self.tipo_escolhido}_{datetime.now():%Y-%m-%d}.json",
            text_color=tema.VERDE)

    def iniciar(self):
        """Valida o tipo e procura a aba da lista numa thread (sem travar a tela)."""
        if self._preparando or self.coletor:
            return
        # 1) Tipo escolhido explicitamente
        if not self.tipo_escolhido:
            messagebox.showwarning("Escolha a lista",
                                   "Selecione no passo 2 se a lista aberta é de "
                                   "Seguidores ou de Seguindo.")
            return
        tipo = TIPOS[self.tipo_escolhido]
        escolha = self.menu_aba.get()
        id_escolhido = self.abas_por_rotulo.get(escolha)

        self._preparando = True
        self.botao_iniciar.configure(state="disabled", text="Procurando a lista...")

        def tarefa():
            # 2) Navegador conectado  3) Qual aba tem a lista
            try:
                abas = listar_abas()
            except NavegadorIndisponivel:
                self.fila.put(("preparo", tipo, "sem_navegador", None))
                return
            if not abas:
                self.fila.put(("preparo", tipo, "sem_abas", None))
                return
            if escolha == AUTOMATICO:
                aba = escolher_aba_automatica(abas, tipo)
            else:
                aba = next((a for a in abas if a["id"] == id_escolhido), None)
            self.fila.put(("preparo", tipo, None if aba else "sem_aba", aba))

        threading.Thread(target=tarefa, daemon=True).start()

    def _continuar_inicio(self, tipo, erro, aba):
        """Segunda parte do início, já com a aba encontrada (thread principal)."""
        self._preparando = False
        self.botao_iniciar.configure(state="normal", text=TEXTO_INICIAR)
        if erro == "sem_navegador":
            messagebox.showerror("Navegador não conectado",
                                 "Clique em \"Abrir navegador\", faça login e deixe a lista "
                                 "aberta.\n\nJanelas do navegador abertas de outro jeito não "
                                 "podem ser lidas pelo app.")
            return
        if erro == "sem_abas":
            messagebox.showerror("Nenhuma aba", "Não há nenhuma página aberta no navegador.")
            return
        if erro == "sem_aba":
            messagebox.showwarning("Qual aba?",
                                   "Não consegui descobrir sozinho em qual aba está a lista.\n\n"
                                   "Escolha a aba no campo \"Aba com a lista\" (passo 1).")
            return

        # 4) Proteção contra misturar listas
        if tipo_oposto_na_url(aba, tipo):
            if not messagebox.askyesno("Atenção",
                                       f"Você escolheu {tipo['nome']}, mas a página parece ser a "
                                       "outra lista.\n\nContinuar mesmo assim?", icon="warning"):
                return
        titulo = (aba.get("title") or aba.get("url", ""))[:60]
        if not messagebox.askyesno("Confirmar coleta",
                                   f"Coletar a lista de {tipo['nome'].upper()} da aba:\n\n"
                                   f"\"{titulo}\"\n\nVocê pode continuar usando o PC "
                                   "normalmente. Só não feche a lista nem o navegador."):
            return

        # 5) Inicia a thread de coleta
        self.coletor = Coletor(aba, tipo, self.fila)
        self.coletor.start()
        self._modo_coletando(True)
        self.rotulo_total.configure(text="0")
        self.rotulo_rolagens.configure(text="0")
        self._situacao("Coletando...", tema.MAGENTA)
        self._log(f"Iniciando coleta de {tipo['nome']}. Pode continuar usando o PC.")

    def parar(self):
        if self.coletor:
            self.coletor.parar()
            self._situacao("Parando...", tema.AMARELO)

    def _modo_coletando(self, coletando):
        self.botao_iniciar.configure(state="disabled" if coletando else "normal")
        self.botao_parar.configure(state="normal" if coletando else "disabled")
        self.seletor_tipo.configure(state="disabled" if coletando else "normal")
        if coletando:
            # barra "andando" em magenta durante a coleta; invisível quando parada
            self.barra.configure(mode="indeterminate", progress_color=tema.MAGENTA)
            self.barra.start()
        else:
            self.barra.stop()
            self.barra.configure(mode="determinate", progress_color=tema.CARTAO_2)
            self.barra.set(0)

    # =========================================================================
    # MENSAGENS DA THREAD
    # =========================================================================

    def _processar_fila(self):
        try:
            while True:
                mensagem = self.fila.get_nowait()
                if mensagem[0] == "log":
                    self._log(mensagem[1])
                elif mensagem[0] == "progresso":
                    self.rotulo_rolagens.configure(text=str(mensagem[1]))
                    self.rotulo_total.configure(text=str(mensagem[2]))
                elif mensagem[0] == "fim":
                    self._finalizar(*mensagem[1:])
                elif mensagem[0] == "abas":
                    self._atualizar_abas(mensagem[1])
                elif mensagem[0] == "preparo":
                    self._continuar_inicio(*mensagem[1:])
        except queue.Empty:
            pass
        self.after(120, self._processar_fila)

    def _finalizar(self, usuarios, completo, pagina):
        tipo = self.coletor.tipo
        esperado = self.coletor.esperado
        self.coletor = None
        self._modo_coletando(False)
        self.rotulo_total.configure(text=str(len(usuarios)))

        if not usuarios:
            self._situacao("Nada coletado", tema.VERMELHO)
            self._log("Nenhum usuário encontrado. Nada foi salvo.")
            return

        if not completo and not messagebox.askyesno(
                "Coleta incompleta",
                f"A coleta parou antes do fim da lista ({len(usuarios)} nomes).\n\n"
                "Salvar mesmo assim como lista PARCIAL?"):
            self._situacao("Não salvo", tema.AMARELO)
            self._log("Coleta descartada.")
            return

        caminho = salvar_lista(tipo["chave"], usuarios, completo, pagina, esperado,
                               perfil_da_url(pagina))
        self._situacao("Salvo ✓" if completo else "Salvo (parcial)",
                       tema.VERDE if completo else tema.AMARELO)
        self._log(f"{len(usuarios)} nomes salvos em {caminho.name}")
        self.ao_salvar()
        messagebox.showinfo("Coleta concluída",
                            f"Lista de {tipo['nome']} salva com {len(usuarios)} nomes.\n\n"
                            "Veja a comparação na aba Resultado.")

    def ao_fechar(self):
        """Chamado quando a janela do app é fechada."""
        if self.coletor:
            self.coletor.parar()
