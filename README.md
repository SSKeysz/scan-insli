# Scan Insli

Aplicativo desktop para acompanhar quem **entrou** e quem **saiu** das suas listas de
**Seguidores** e **Seguindo**. Ele lê os nomes direto da página aberta no navegador:
sem copiar à mão e sem OCR (nada de print de tela).

- **Escanear**: escolha Seguidores ou Seguindo, inicie e acompanhe a coleta.
- **Resultado**: comparação automática, escolha de datas e exportação em TXT e PDF.
- **Tutorial**: guia de uso e boas práticas dentro do próprio app.

---

## Estrutura do projeto

```
scan-insli/
├── .github/
│   └── workflows/
│       └── build.yml          # compila o .exe no GitHub e gera o SHA-256
├── scan_insli/
│   ├── __init__.py            # nome do app e versão
│   ├── config.py              # pausas, pastas, porta do navegador (ajustes)
│   ├── navegador.py           # abre o Chrome/Edge e conversa com ele (DevTools)
│   ├── coletor.py             # rola a lista e junta os nomes (thread)
│   ├── dados.py               # salva/carrega JSON e compara listas
│   ├── relatorios.py          # exporta TXT e PDF
│   ├── migracao.py            # move dados da pasta antiga para o AppData
│   ├── assets/
│   │   ├── icone.ico          # ícone do .exe e da janela
│   │   └── logo.png           # logo do cabeçalho e dos PDFs
│   └── interface/
│       ├── app.py             # janela principal com as 3 abas
│       ├── tema.py            # cores, fontes e componentes do visual
│       ├── aba_escanear.py
│       ├── aba_resultado.py
│       └── aba_tutorial.py
├── main.py                    # ponto de entrada
├── requirements.txt
├── .gitignore
└── README.md
```

Os dados ficam escondidos no AppData do Windows, longe dos seus documentos:

| O quê | Onde |
|---|---|
| Listas salvas (JSON) | `%APPDATA%\Scan Insli\dados` |
| Login/perfil do navegador do app | `%LOCALAPPDATA%\Scan Insli\navegador` |

Para abrir a pasta das listas, use o botão **Abrir pasta de dados** na aba Resultado.
Quem usava a versão 2.1 ou anterior (pasta `C:\Users\<você>\Scan Insli`) não perde
nada: ao abrir, o app move tudo sozinho para as pastas novas.

---

## Gerar o .exe pelo GitHub (passo a passo)

1. Crie uma conta em https://github.com (se ainda não tiver).
2. Clique em **New repository**, dê um nome (ex: `scan-insli`) e clique em
   **Create repository**.
3. Na página do repositório, clique em **uploading an existing file** e arraste
   **todo o conteúdo** da pasta `scan-insli`.
   > A pasta `.github` começa com ponto e às vezes fica escondida. No Windows,
   > ative *Exibir > Itens ocultos* no Explorador de Arquivos para vê-la e arrastar
   > junto. Sem ela, o build não roda.
4. Clique em **Commit changes**. O build começa sozinho.
5. Vá na aba **Actions** e clique na execução **Build Windows EXE**. Espere ficar
   com o ✓ verde (leva uns 3 a 5 minutos).
6. Role até **Artifacts** e baixe **Scan Insli**. Vem um .zip com:
   - `Scan Insli.exe`
   - `Scan Insli.exe.sha256` (o hash, para conferir se o arquivo não foi alterado)

   O hash também aparece no resumo da execução.

### Trocar o nome do executável
Em **Actions > Build Windows EXE > Run workflow**, digite outro nome no campo
**Nome do executável** e clique em **Run workflow**.

### Publicar uma versão para os amigos baixarem
Crie uma tag começando com `v` (ex: em **Releases > Draft a new release**, crie a
tag `v2.0.0` e publique). O workflow anexa o `.exe` e o `.sha256` na Release, num
link fixo que você pode compartilhar.

### Sobre o ícone
A logo fica em `scan_insli/assets/`: `icone.ico` é o ícone do `.exe` e da janela,
e `logo.png` aparece no cabeçalho do app e dos PDFs. Para trocar a logo, substitua
esses dois arquivos mantendo os nomes.

> Se o Windows continuar mostrando o ícone antigo depois de baixar a versão nova,
> é o cache de ícones dele: renomeie o arquivo ou reinicie o computador.

---

## Como usar

1. Abra o **Scan Insli** e, na aba **Escanear**, clique em **Abrir navegador**.
   Na primeira vez, faça login nessa janela; o login fica salvo.
2. No navegador, abra o perfil e clique em **Seguidores** (ou **Seguindo**), deixando
   a lista aberta na tela.
3. No app, selecione **Seguidores** ou **Seguindo**, igual à lista aberta.
4. Clique em **Iniciar coleta**. O app rola a lista com pausas aleatórias, para sozinho
   no fim e salva o arquivo. **Você pode continuar usando o PC**: o app não usa seu mouse
   nem teclado, e o navegador pode ficar atrás de outras janelas. Se ele for minimizado,
   o app reabre a janela para não perder nomes.
5. Dias depois, colete de novo e abra a aba **Resultado**: a comparação aparece sozinha.
   Exporte em **TXT** ou **PDF** quando quiser.

### Conferir o hash (opcional)
No PowerShell, na pasta do arquivo:
```powershell
Get-FileHash ".\Scan Insli.exe" -Algorithm SHA256
```
O resultado deve ser igual ao do arquivo `.sha256`.

### Aviso do Windows (SmartScreen)
Programas sem assinatura digital paga mostram "O Windows protegeu o computador".
Clique em **Mais informações > Executar assim mesmo** se o arquivo veio de quem
você confia e o hash confere.

---

## Rodar sem compilar (para quem programa)

```bash
pip install -r requirements.txt
python main.py
```

Requer Python 3.10+ e Google Chrome ou Microsoft Edge instalados.

## Boas práticas

- Use só nas suas próprias listas. Automação pode ir contra os termos de uso de
  algumas redes sociais; não reduza muito as pausas em `config.py`.
- O app reconhece perfis pelos links no formato `site.com/usuario/`. Se o site
  mudar o layout, o ajuste costuma ser em `coletor.py` (`JS_MARCAR_CAIXA_DA_LISTA`).
