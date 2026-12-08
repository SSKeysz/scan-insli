# Notas das atualizações — Scan Insli

## v2.7.3 — Marcas com o nome da conta escaneada
- As marcas do cruzamento agora usam o **@ da conta escaneada**, em vez de "você". Isso importa
  quando você escaneia a conta de outra pessoa:
  - **Seguidores:** `@conta segue` / `@conta não segue` (a conta segue essa pessoa de volta?);
  - **Seguindo:** `segue @conta` / `não segue @conta` (a pessoa segue a conta de volta?).
- A busca por usuário usa o mesmo texto. Em coletas sem perfil gravado, continua "você".


## v2.7.2 — Tutorial reorganizado
- O Tutorial agora tem três partes: **1. Escanear uma lista** (5 passos), **2. Ver quem começou e
  quem parou de seguir** (um cartão para cada recurso: Resultado, Histórico, marcas "você segue" /
  "te segue", busca e exportação) e **3. Dicas e problemas**.
- Textos mais curtos e com passos numerados. Removido o texto desatualizado sobre "destravar a
  lista"; agora avisa que contas grandes podem levar de 15 a 30 minutos.
- Novo problema comum explicado: "Só 1 coleta neste período".


## v2.7.1 — Histórico por dia, semana e mês mais intuitivo
- **Por dia, semana e mês, o app agora compara a primeira e a última coleta de dentro do período.**
  O cartão do dia mostra o que mudou entre as coletas daquele dia, e o mesmo vale para semana e mês.
  (Antes comparava com o fim do período anterior.)
- **Período com uma coleta só** não fica mais vazio: o cartão avisa "Só 1 coleta neste período:
  não dá para comparar. Isso não quer dizer que ninguém mudou". Para comparar entre períodos,
  use as duas datas da aba **Resultado**.
- **Cada cartão diz exatamente o que comparou** ("comparado de 06/12 10:00 até 06/12 20:00").
- **Por coleta** continua comparando cada coleta com a anterior.


## v2.7.0 — Cruzamento entre as listas e busca por usuário
- **Cruzamento Seguidores x Seguindo.** Ao ver quem entrou/saiu de uma lista, cada nome ganha uma
  marca tirada da última coleta da lista contrária (mesma conta, mais próxima no tempo):
  - em **Seguidores:** `você segue` / `você não segue`;
  - em **Seguindo:** `te segue` / `não te segue`.
  Assim você não precisa escanear as duas listas: vê quem parou de te seguir e ainda é seguido por
  você, e confere no Instagram só esses. Aparece no **Resultado**, no **Histórico** e nos
  relatórios PDF/TXT, com a data da coleta usada no cruzamento.
- **Busca por usuário** (Histórico, campo "Buscar @usuário"): mostra se a pessoa segue você / você
  segue a pessoa e em quais coletas ela aparecia (✓ estava, ✗ não estava).
- **Histórico:** quando o contador do perfil e a lista variam diferente (ex.: contador 0, lista +1),
  o cartão avisa, para você conferir.
- As marcas são tão atuais quanto a coleta da outra lista; o app mostra a data dela.


## v2.6.1 — Texto do histórico mais claro
- A lista amarela "Entraram e saíram dentro deste período" passou a se chamar
  **"Começaram e já pararam de seguir @conta"** (em Seguindo: "@conta começou e já parou de
  seguir"), para deixar claro que é a mesma coisa que "começou a seguir", só que a pessoa já
  tinha parado antes do fim do período.
- Abaixo dessa lista, uma frase explica por que ela fica separada: as duas listas de cima mostram
  o resultado final do período (quem seguia no começo x quem segue no fim).
- Tutorial e relatórios PDF/TXT atualizados com o mesmo texto.

## v2.6.0 — Contas, contador do perfil e histórico mais claro

### Novidades
- **Contador do perfil em cada coleta.** O app guarda o número que o Instagram mostrava no perfil
  na hora de escanear (ex.: 787 seguidores / 52 seguindo) e mostra, bem pequeno, em:
  - **Resultado:** embaixo dos blocos "Antes" e "Agora" (`perfil mostrava 787`).
  - **Histórico:** em cada cartão (`perfil mostrava 787 → 785`).
  - **Relatórios PDF/TXT:** linha "Contador do perfil".
  Assim você compara com o que vê no Instagram antes de escanear de novo, sem escanear à toa.
  (Só coletas feitas a partir desta versão têm o número guardado.)
- **Títulos mais claros.** Em vez de "Entraram/Saíram":
  - **Seguidores:** "Começaram a seguir @conta" / "Pararam de seguir @conta".
  - **Seguindo:** "@conta começou a seguir" / "@conta parou de seguir".
  O nome da conta é lido sozinho do endereço da página (instagram.com/conta/followers/).
  Sem o nome (coletas antigas), aparece "você".
- **Contas separadas.** Cada coleta guarda de qual conta é. O **Resultado** compara só coletas da
  mesma conta da coleta mais recente, e o **Histórico** ganhou o seletor **Conta**. Quem testa mais
  de um perfil não mistura mais os dados. Comparar contas diferentes gera um aviso.
- **Histórico: cartão "ponto de partida".** A primeira coleta aparece como ponto de partida,
  em vez de o período ficar sem nada.
- **Histórico: "Entraram e saíram dentro deste período".** Na visão por dia/semana/mês o cartão
  mostra o *saldo*. Quem entrou e saiu no mesmo período não conta no saldo, mas agora aparece
  numa lista à parte. Antes, uma semana com saldo zero parecia vazia. Cada cartão também diz
  quantas coletas houve no período e escreve "Nenhuma mudança neste período" quando for o caso.

### Melhorias
- Log da coleta informa de qual conta é a lista (`Coletando Seguidores de @conta...`).
- Tutorial atualizado (contas, saldo por período, contador do perfil).

### Para atualizar
Envie o conteúdo da pasta `scan-insli` para a raiz do repositório e faça o commit. Coletas
antigas continuam funcionando. As sem conta gravada entram junto com qualquer conta.

---

## v2.5.0 — Aba Histórico
- Linha do tempo de quem entrou e saiu, **por coleta, dia, semana ou mês**.
- Botão Seguidores/Seguindo, ordem mais recente/mais antiga, "Incluir parciais".
- Relatório da linha do tempo em **PDF** e **TXT**.
- Coletas parciais ficam de fora por padrão (geram falsos "saíram").

## v2.4.x — Leitura pelos dados do site (precisão)
- O app lê os dados que o Instagram envia a cada pedaço da lista (a aba "Rede" do Inspecionar),
  não só a tela, e pede ao site os pedaços que faltam.
- **v2.4.1:** só marca como completa se o total bater com o contador do perfil (margem de 3%
  para contas escondidas). Alerta quando saem muitos nomes de uma vez.
- **v2.4.2:** o Instagram às vezes pula contas numa leitura. O app relê a lista inteira, até 8
  passadas, e só para quando uma passada não acha ninguém novo (lista estável).

## v2.3.x — Coleta mais confiável
- Recuperação quando a lista trava no meio (esperas progressivas).
- Leitura do total do perfil em português e inglês (followers/following), com número exato.
- Correção: Seguindo lia o número de Seguidores.
- Dados no AppData (`%APPDATA%\Scan Insli`), perfil do navegador em `%LOCALAPPDATA%`.

## v2.2 e anteriores
- Coleta em segundo plano (pode usar o PC), interface sem travadas, logo e tema roxo/magenta,
  3 abas (Escanear, Resultado, Tutorial), exportação TXT/PDF, build do .exe no GitHub Actions.
