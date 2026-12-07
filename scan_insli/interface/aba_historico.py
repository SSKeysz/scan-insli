"""
Aba "Histórico": linha do tempo de quem entrou e saiu, por coleta, dia, semana ou mês.
"""

from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

from ..config import PASTA_DADOS, TIPOS
from ..dados import MODOS_HISTORICO, linha_do_tempo, perfis_salvos
from ..relatorios import pdf_historico, salvar_txt, texto_historico
from . import tema
from .aba_resultado import avisar_exportado, perguntar_destino

MAX_EVENTOS = 60     # cartões desenhados de uma vez (o relatório exporta todos)
MAX_NOMES = 80       # nomes mostrados por lista dentro de um cartão


class AbaHistorico(ctk.CTkFrame):

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self._assinatura = None
        self._modo = "coleta"
        self._tipo = "seguidores"
        self._ordem_crescente = False
        self._perfil = None          # None = todos os perfis
        TODOS = "Todos os perfis"
        self._todos = TODOS

        # Título e exportação
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 10))
        titulos = ctk.CTkFrame(barra, fg_color="transparent")
        titulos.pack(side="left")
        ctk.CTkLabel(titulos, text="Linha do tempo", font=tema.fonte(20, "bold"),
                     text_color=tema.TEXTO).pack(anchor="w")
        tema.texto_suave(titulos, "Quem entrou e quem saiu em cada período. Só coletas "
                                  "completas entram, para não gerar falsos \"saíram\".",
                         largura=470).pack(anchor="w")
        tema.botao_primario(barra, "Relatório PDF", lambda: self.exportar("pdf"),
                            width=130).pack(side="right")
        tema.botao_secundario(barra, "Relatório TXT", lambda: self.exportar("txt"),
                              width=130).pack(side="right", padx=8)
        tema.botao_secundario(barra, "↻  Atualizar", lambda: self.recarregar(forcar=True),
                              width=110).pack(side="right")

        # Filtros
        filtros = ctk.CTkFrame(self, fg_color="transparent")
        filtros.pack(fill="x", pady=(0, 10))
        self.seg_tipo = self._segmentos(filtros, [t["nome"] for t in TIPOS.values()],
                                        self._trocar_tipo)
        self.seg_tipo.pack(side="left")
        self.seg_modo = self._segmentos(filtros, list(MODOS_HISTORICO.values()),
                                        self._trocar_modo)
        self.seg_modo.pack(side="left", padx=(12, 0))
        self.seg_tipo.set(TIPOS["seguidores"]["nome"])
        self.seg_modo.set(MODOS_HISTORICO["coleta"])

        self.var_parciais = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(filtros, text="Incluir parciais", variable=self.var_parciais,
                      command=lambda: self.recarregar(forcar=True), text_color=tema.TEXTO_SUAVE,
                      progress_color=tema.ACENTO, font=tema.fonte(13)).pack(side="right")
        self.botao_ordem = tema.botao_secundario(filtros, "Mais recentes primeiro",
                                                 self._inverter_ordem, width=190)
        self.botao_ordem.pack(side="right", padx=(0, 14))

        # Conta: evita misturar o histórico de perfis diferentes
        conta = ctk.CTkFrame(self, fg_color="transparent")
        conta.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(conta, text="Conta", font=tema.fonte(12, "bold"),
                     text_color=tema.TEXTO_SUAVE).pack(side="left", padx=(2, 8))
        self.menu_perfil = tema.menu_opcoes(conta, [TODOS], self._trocar_perfil, width=240)
        self.menu_perfil.pack(side="left")

        self.rolagem = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                              scrollbar_button_color=tema.BORDA,
                                              scrollbar_button_hover_color=tema.ACENTO)
        self.rolagem.pack(fill="both", expand=True)
        self.recarregar(forcar=True)

    @staticmethod
    def _segmentos(master, valores, comando):
        return ctk.CTkSegmentedButton(
            master, values=valores, command=comando, fg_color=tema.CARTAO,
            selected_color=tema.ACENTO, selected_hover_color=tema.ACENTO_HOVER,
            unselected_color=tema.CARTAO, unselected_hover_color=tema.CARTAO_2,
            text_color=tema.TEXTO, font=tema.fonte(13, "bold"), height=34, corner_radius=10)

    # --- filtros ---------------------------------------------------------------

    def _trocar_tipo(self, nome):
        self._tipo = next(k for k, t in TIPOS.items() if t["nome"] == nome)
        self._desenhar()

    def _trocar_perfil(self, nome):
        self._perfil = None if nome == self._todos else nome.lstrip("@")
        self._ler_dados()
        self._desenhar()

    def _atualizar_perfis(self):
        """Lista as contas conhecidas; começa pela conta da coleta mais recente."""
        perfis = perfis_salvos()
        valores = [self._todos] + [f"@{p}" for p in perfis]
        self.menu_perfil.configure(values=valores)
        if self._perfil not in perfis:          # primeira vez, ou a conta sumiu
            self._perfil = perfis[0] if perfis else None
        self.menu_perfil.set(f"@{self._perfil}" if self._perfil else self._todos)

    def _trocar_modo(self, nome):
        self._modo = next(k for k, v in MODOS_HISTORICO.items() if v == nome)
        self._ler_dados()
        self._desenhar()

    def _inverter_ordem(self):
        self._ordem_crescente = not self._ordem_crescente
        self.botao_ordem.configure(text="Mais antigos primeiro" if self._ordem_crescente
                                   else "Mais recentes primeiro")
        self._desenhar()

    # --- dados -----------------------------------------------------------------

    def _ler_dados(self, modo=None):
        incluir = self.var_parciais.get()
        self.historicos = {chave: linha_do_tempo(chave, modo or self._modo, incluir,
                                                 self._perfil)
                           for chave in TIPOS}

    @staticmethod
    def _assinatura_arquivos():
        try:
            return tuple(sorted((p.name, p.stat().st_mtime_ns)
                                for p in PASTA_DADOS.glob("*.json")))
        except OSError:
            return None

    def recarregar(self, forcar=False):
        assinatura = self._assinatura_arquivos()
        if not forcar and assinatura is not None and assinatura == self._assinatura:
            return
        self._assinatura = assinatura
        self._atualizar_perfis()
        self._ler_dados()
        self._desenhar()

    # --- tela ------------------------------------------------------------------

    def _desenhar(self):
        for filho in self.rolagem.winfo_children():
            filho.destroy()
        eventos = list(self.historicos.get(self._tipo, []))
        if self._ordem_crescente:
            eventos.reverse()
        nome = TIPOS[self._tipo]["nome"]
        if not eventos:
            c = tema.cartao(self.rolagem)
            c.pack(fill="x", padx=(0, 6), pady=(4, 0))
            ctk.CTkLabel(c, text=f"Ainda não há histórico de {nome}", font=tema.fonte(15, "bold"),
                         text_color=tema.AMARELO).pack(anchor="w", padx=24, pady=(20, 4))
            tema.texto_suave(c, "O histórico precisa de pelo menos duas coletas completas "
                                "dessa conta. Colete de novo em outro dia. Coletas parciais não "
                                "contam (ligue \"Incluir parciais\" para vê-las).",
                             largura=760).pack(anchor="w", padx=24, pady=(0, 20))
            return
        for c in eventos[:MAX_EVENTOS]:
            self._cartao_evento(c).pack(fill="x", padx=(0, 6), pady=(0, 10))
        if len(eventos) > MAX_EVENTOS:
            tema.texto_suave(self.rolagem, f"Mostrando {MAX_EVENTOS} de {len(eventos)} períodos. "
                                           "O relatório exportado inclui todos.",
                             largura=700).pack(anchor="w", pady=6)

    def _cartao_evento(self, c):
        cartao = tema.cartao(self.rolagem)
        cabeca = ctk.CTkFrame(cartao, fg_color="transparent")
        cabeca.pack(fill="x", padx=22, pady=(16, 2))
        ctk.CTkLabel(cabeca, text="●", font=tema.fonte(16, "bold"),
                     text_color=tema.MAGENTA).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(cabeca, text=c.rotulo, font=tema.fonte(16, "bold"),
                     text_color=tema.TEXTO).pack(side="left")
        if c.inicial:
            ctk.CTkLabel(cabeca, text=f"{c.total_depois} nomes", font=tema.fonte(14, "bold"),
                         text_color=tema.TEXTO_SUAVE).pack(side="right")
            nota = ("Primeira coleta: é o ponto de partida. As mudanças aparecem a partir da "
                    "próxima coleta.")
            if c.esperado_depois:
                nota += f"  O perfil mostrava {c.esperado_depois}."
            ctk.CTkLabel(cartao, text=nota, font=tema.fonte(13), text_color=tema.TEXTO_SUAVE,
                         wraplength=860, justify="left", anchor="w").pack(
                anchor="w", padx=22, pady=(4, 16))
            return cartao
        cor = tema.VERDE if c.diferenca > 0 else tema.VERMELHO if c.diferenca < 0 else tema.TEXTO_SUAVE
        ctk.CTkLabel(cabeca, text=f"{c.total_antes} → {c.total_depois}   ({c.diferenca_texto})",
                     font=tema.fonte(14, "bold"), text_color=cor).pack(side="right")
        # linha pequena: o contador do perfil na hora de cada coleta + nº de coletas
        detalhes = []
        if c.esperado_antes and c.esperado_depois:
            detalhes.append(f"perfil mostrava {c.esperado_antes} → {c.esperado_depois}")
        elif c.esperado_depois:
            detalhes.append(f"perfil mostrava {c.esperado_depois}")
        if c.n_coletas > 1:
            detalhes.append(f"{c.n_coletas} coletas neste período")
        if detalhes:
            ctk.CTkLabel(cartao, text="   ·   ".join(detalhes), font=tema.fonte(12),
                         text_color=tema.TEXTO_SUAVE, anchor="w").pack(
                anchor="w", padx=(46, 22), pady=(0, 6))
        for aviso in c.avisos:
            ctk.CTkLabel(cartao, text=f"⚠  {aviso}", font=tema.fonte(12, "bold"),
                         text_color=tema.AMARELO, wraplength=860, justify="left",
                         anchor="w").pack(anchor="w", padx=22, pady=(0, 4))
        if not c.entraram and not c.sairam and not c.passageiros:
            ctk.CTkLabel(cartao, text="Nenhuma mudança neste período.", font=tema.fonte(13),
                         text_color=tema.TEXTO_SUAVE).pack(anchor="w", padx=22, pady=(6, 6))
        else:
            self._lista(cartao, c.texto_entraram, c.entraram, tema.VERDE)
            self._lista(cartao, c.texto_sairam, c.sairam, tema.VERMELHO)
        if c.passageiros:
            self._lista(cartao, c.texto_passageiros, c.passageiros, tema.AMARELO)
            ctk.CTkLabel(cartao, text="Essas contas aparecem só numa coleta do meio do período: "
                                      "não estavam no começo nem estão no fim, por isso as duas "
                                      "listas de cima (que mostram o resultado final) não as contam.",
                         font=tema.fonte(12), text_color=tema.TEXTO_SUAVE, wraplength=860,
                         justify="left", anchor="w").pack(anchor="w", padx=22, pady=(2, 0))
        ctk.CTkFrame(cartao, fg_color="transparent", height=10).pack()
        return cartao

    @staticmethod
    def _lista(master, titulo, nomes, cor):
        ctk.CTkLabel(master, text=f"{titulo} ({len(nomes)})", font=tema.fonte(13, "bold"),
                     text_color=cor).pack(anchor="w", padx=22, pady=(6, 0))
        if nomes:
            texto = "   ".join(f"@{n}" for n in nomes[:MAX_NOMES])
            if len(nomes) > MAX_NOMES:
                texto += f"   … e mais {len(nomes) - MAX_NOMES} (veja no relatório)"
        else:
            texto = "ninguém"
        # A linha em branco no fim evita que o "_" da última linha seja cortado
        ctk.CTkLabel(master, text=texto + ("\n" if nomes else ""),
                     font=tema.fonte(13, mono=nomes != []),
                     text_color=tema.TEXTO if nomes else tema.TEXTO_SUAVE, wraplength=860,
                     justify="left", anchor="w").pack(anchor="w", padx=22)

    # --- exportar ---------------------------------------------------------------

    def exportar(self, formato):
        if not any(self.historicos.values()):
            messagebox.showwarning("Nada para exportar",
                                   "Ainda não há coletas suficientes para montar o histórico.")
            return
        caminho = perguntar_destino(f"historico_{self._modo}_{datetime.now():%Y-%m-%d}", formato)
        if not caminho:
            return
        try:
            if formato == "txt":
                salvar_txt(caminho, texto_historico(self.historicos, self._modo))
            else:
                pdf_historico(caminho, self.historicos, self._modo)
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", str(erro))
            return
        avisar_exportado(caminho)
