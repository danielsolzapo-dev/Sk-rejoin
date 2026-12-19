# SK Rejoin · Nova e Clássica

[Novidades da versão 0.16.0](docs/release-0.16.0.md) · [Conexão e fila](docs/LOTE-8.md) · [Personalização](docs/LOTE-9.md)

No Windows, feche a outra instância do SK Rejoin. Abra o PowerShell na pasta que contém app.py. Com Python, Tk e os requisitos instalados, execute `python app.py`. Para uma instalação nova, veja os comandos abaixo.

A tela inicial usa Nova, clara e em modo Lista até a primeira escolha. No canto superior direito use Clássica para voltar à versão anterior. No cabeçalho da Clássica, clique em Interface: Nova para retornar. As opções ficam em `%LOCALAPPDATA%\RejoinDesk\sk-ui.json` junto das preferências visuais. A Nova mantém a própria paleta, o modo de exibição e a escolha de recolher o gráfico. Contas, favoritos e seleção usam o mesmo estado nas duas telas.

## Usar a Nova

- Clique na linha para selecionar, na caixa para alternar uma conta ou use Ctrl e Shift. Use a estrela para favoritar. Na Grade, arraste para reordenar. O botão direito abre as ações existentes.
- Use Ctrl+F para pesquisar e Ctrl+K para a paleta de comandos. Grupos também oferece as visões disponíveis. Recursos, Modos e Utilitários ficam na parte inferior esquerda.
- O painel à direita usa as ações do app. Clique em editar ao lado de Place ID para definir o destino de abertura. As configurações dos perfis continuam valendo.
- O gráfico diário mostra contagens observadas nesta execução, com uma amostra por minuto. O sinal é uma escala de recência do Heartbeat. Até 5, 10, 15 e menos de 20 segundos correspondem a 4, 3, 2 e 1 barras. O painel resume os últimos 60 segundos em grupos de três segundos. Períodos sem amostras não recebem valores inventados.
- A barra lateral abre as janelas originais de diagnóstico, atividade, atualizações, configurações e informações. A Clássica conserva seus temas. Montserrat e Open Sans são usadas quando disponíveis, com Segoe UI como alternativa.
- Para executar o teste isolado, use `python tests/test_dashboard.py`. O teste usa apenas perfis temporários, dados fictícios e ações externas simuladas.

## Base da interface clássica

Esta cópia usa Python com Tk no Windows. Base local da branch ui/grade-violeta, derivada de ui/visual-03-on-0.15.4 no commit 68d905d (0.15.8). A documentação abaixo descreve a interface anterior.

## Como executar

No PowerShell, entre na pasta extraída que contém app.py. Com Python para Windows e Tk instalados, execute

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Para conferir a interface com contas fictícias, use `.\.venv\Scripts\python.exe tests/test_deck.py`. As janelas desse teste fecham automaticamente. O aplicativo normal utiliza o armazenamento existente. Não use contas reais para testar operações destrutivas.

## Organização

- desktop.py e ui_refinement.py montam a janela e reutilizam controles do aplicativo.
- ui_deck.py desenha a grade, a lista, os indicadores, o gráfico e o cabeçalho do perfil. Compacto mantém a tabela original e a configuração de colunas.
- ui_workspace.py, ui_controls.py e theme.py tratam da navegação e da aparência. O seletor nas configurações oferece oito temas. As seis cores rápidas permanecem no topo.
- ui_preferences.py mantém sk-ui.json. As chaves viewV1, favoritesV1, orderV1, cardsV1 e backgroundV1 guardam só informações visuais. A imagem de fundo é referenciada localmente.
- docs/INVENTARIO-GRADE.md enumera funções da base. docs/VERIFICACAO.md descreve cobertura e diferenças em relação às imagens.

---

# SK Rejoin

Aplicativo Windows x64 para organizar suas contas Roblox e acompanhar sessões por Heartbeat. A versão 0.15.8 usa o painel nativo do Windows e permite selecionar várias contas no painel do Discord.

### Interface nativa (0.15.2)

O aplicativo abre diretamente em uma janela nativa do Windows, sem servir a interface em um site ou abrir uma janela do navegador. O layout SK Rejoin 03 usa uma barra lateral, seis paletas, métricas, lista de contas e detalhes na mesma janela. A Central de atividade, diagnóstico, atualizações e configurações continuam conectados ao serviço local. O navegador instalado continua sendo usado somente no fluxo de login oficial de contas.

Na janela compacta (0.14.8), métricas, lista de contas e detalhes ficam lado a lado com espaçamentos e controles menores; em janelas muito estreitas, a tela permite rolagem para manter todas as ações acessíveis.

## Aparência e navegação

Escolha entre Violeta, Azul, Menta, Rosa, Preto e Branco pela barra lateral ou em Configurações → Aparência. Também é possível definir uma cor HEX personalizada. A escolha é aplicada sem reiniciar o app e salva nas preferências visuais. A barra lateral organiza as seis áreas do aplicativo; métricas, tabela de contas, filtros e detalhes continuam usando os dados reais do serviço local.

### Antes e depois

![Antes: interface compacta original](docs/screenshots/before-dark-100-main.png)

![Depois: tema escuro](docs/screenshots/after-dark-100-main.png)

![Depois: tema claro](docs/screenshots/after-light-100-main.png)

As imagens mostram contas fictícias. [Matriz completa](docs/screenshots/) · [Inventário anterior](docs/INVENTARIO_UI.md) · [Validação visual](docs/VALIDACAO_VISUAL.md) · [Histórico](CHANGELOG.md) · [Mapa da integração SK Rejoin 03](docs/SK-REJOIN-03-MAP.md).

A interface refinada tem rodapé em duas linhas, chips acessíveis, colunas automáticas, estados semânticos e destinos recentes. [Comparação completa](docs/screenshots/comparison.png). As larguras ajustadas manualmente são mantidas nas preferências visuais; a coluna Estado absorve a área restante.

### Ferramentas de suporte (0.14.7)

A aba Atualizações mostra as versões instalada e publicada e permite atualizar ou reparar/reinstalar o executável oficial. Diagnóstico guiado apresenta resultados e instruções por verificação. Central de atividade filtra eventos por conta e categoria e copia um relatório com heartbeat, servidor, erros e ações. O status também informa quando o app está minimizado ou na bandeja. Arquivos JSON de configuração e histórico são gravados atomicamente e podem ser recuperados de cópias válidas.

## Instalação em Windows recém-formatado

O EXE inclui o interpretador Python e as bibliotecas Python da aplicação. Não é necessário instalar Python, pip, Pillow, pystray ou Playwright separadamente para executar o EXE.

| Componente | Quando usar | Download |
| --- | --- | --- |
| SK Rejoin x64 | Aplicativo | [Versão publicada](https://github.com/danielsolzapo-dev/Sk-rejoin/releases/latest/download/RejoinDesk.exe) |
| Roblox | Cliente do jogo e protocolo registrado no Windows | [Site oficial](https://www.roblox.com/download) |
| Chrome ou Edge | Login manual e User:Pass abrem um navegador instalado; Edge moderno já instalado também serve | [Chrome oficial](https://www.google.com/intl/pt-BR/chrome/) |
| Microsoft Visual C++ v14 x64 | Runtime recomendado em uma instalação limpa; útil se houver erro de DLL/runtime | [Microsoft](https://aka.ms/vc14/vc_redist.x64.exe) |
| WebLauncher | Opcional, para quem usa essa integração em Configurações | [Releases do projeto](https://github.com/vnnaworks/weblauncher/releases/latest) |

Instale o cliente Roblox e um dos navegadores. Abra o SK Rejoin, adicione suas contas e configure o destino. Para Heartbeat, copie novamente o script fornecido pelo próprio APP, com a chave desta instalação. O WebLauncher é uma ferramenta separada e não é requisito para executar a interface do SK Rejoin.

## Uso rápido

1. Baixe o [SK Rejoin para Windows x64](https://github.com/danielsolzapo-dev/Sk-rejoin/releases/latest/download/RejoinDesk.exe). O atualizador consulta as versões publicadas em GitHub Releases.
2. Use Adicionar conta para login manual oficial; a seta mantém User:Pass e Cookies. Conclua pessoalmente verificações solicitadas no navegador.
3. Selecione uma conta, informe Place ID e use Entrar. Em Heartbeat, copie o script fornecido pelo serviço e configure seu ambiente local. O sinal confirma a conexão observada pelo APP.

Desde a versão 0.12.4, o atualizador verifica a assinatura Ed25519 do manifesto e o SHA-256 do executável antes da troca. A atualização inicial de uma versão anterior a 0.12.4 ainda usa a validação disponível naquela versão; as atualizações seguintes exigem a assinatura.

Exibir permite trocar tema e organizar colunas. Configurações mantém os controles de inicialização, desempenho, BLOCK ACC e WebLauncher em seções próprias. Perfil / reconexão abre uma janela separada.

Atalhos: Ctrl+N adicionar; Ctrl+F buscar; Ctrl+A selecionar contas com foco na tabela; Del remover; F5 atualizar; Ctrl+Enter abrir; Ctrl+R reconectar; Ctrl+, configurações; Ctrl+K buscar ação. Duplo clique abre detalhes e clique direito oferece ações da conta. A remoção aguarda seis segundos e pode ser desfeita antes do envio ao serviço.

Preferências de tema, colunas e destinos recentes ficam em `sk-ui.json`, separado de contas e perfis. Valores sensíveis são limpos ao iniciar ou fechar a importação. Cookies são exibidos mascarados; não os envie em diagnóstico.

### Painel Discord (0.15.0)

O painel usa um bot Discord conectado pelo próprio SK Rejoin enquanto o app estiver aberto ou minimizado na bandeja; não abre portas no PC. Crie uma aplicação e um bot no Discord Developer Portal, convide-o ao seu servidor com os escopos `bot` e `applications.commands`, e não habilite intents privilegiados. Ative o Modo Desenvolvedor no Discord para copiar os IDs do servidor, do seu usuário e do canal onde quer deixar os botões. Em Configurações → Avançado → Painel do Discord, informe o token, o ID do servidor, seu ID de usuário e, para publicar o painel fixo, o ID do canal. Dê ao bot permissão para ver o canal, enviar mensagens e ler o histórico. O bot cria ou recupera a mesma mensagem de painel ao reconectar. Sem ID de canal, continuam disponíveis os comandos e o painel privado `/painel`. O webhook é opcional e recebe avisos de solicitações de conta e ações para abrir ou reconectar.

O painel oferece status, um seletor privado para marcar uma ou várias contas, sequência de inicialização, pedido para adicionar conta e cancelamento da fila. Iniciar e reconectar contas selecionadas usa o Place ID salvo no perfil de cada uma. Os comandos `/painel`, `/status`, `/contas`, `/iniciar`, `/reconectar`, `/adicionar` e `/cancelar` continuam disponíveis e aceitam apenas o usuário e o servidor configurados. `/adicionar` pede confirmação no PC e abre o login local; senha e cookie não são enviados ao Discord. `/iniciar` sem conta executa a sequência salva; com uma conta, usa o perfil dela. `/reconectar` exige uma conta com Place ID no perfil. Token do bot e URL do webhook são protegidos pelo Windows para o usuário atual.

## Limites conhecidos e validação

- Tema do Windows, monitores mistos, nitidez em 125%/150%/200%, atalhos/gestos da bandeja e notificações exigem conferência manual no PC. A matriz automatizada simula escala Tk de 100%/150%; não certifica todos os monitores.
- Aceitação de flags/FPS e teleporte dependem do cliente e do ambiente de Heartbeat. O redesign não muda essas regras.
- Instalação automática via GitHub consulta versões publicadas; dados existentes continuam nos mesmos arquivos. Não há migração do cofre nesta revisão visual.
- A UI pode mostrar o HTTP recebido e o último sinal; não inventa tempos por etapa que o backend não mede.
- Automação de contas pode contrariar os termos da plataforma. Esta UI não implementa evasão, CAPTCHA solver ou garantia contra penalidades.


## Copiar sessão de uma conta (0.12.2)

Selecione uma conta e use **Contas → Copiar cookie…** ou o menu do botão direito.
No diálogo, escolha somente cookie ou `nick:senha:cookie` e clique em Copiar.
A sessão vem apenas do cofre local deste usuário Windows. Não há busca em outros
navegadores/computadores nem envio de cookies ao GitHub ou novo endpoint HTTP.

Como o Rejoin não guarda senhas, o formato completo pede que você digite a senha
para aquela cópia. Ela não é recuperada do cookie, não é validada pela exportação,
não é salva e o campo é limpo ao iniciar a cópia/fechar. O cookie não aparece no
diálogo. Cada exportação é de uma única conta, e a área de transferência é limpa
após 30 segundos se você ainda não tiver copiado outro texto. Isso não apaga
históricos ou cópias já mantidas por outros aplicativos. Fechar o Rejoin antes do
prazo interrompe o timer; limpe a área de transferência manualmente nesse caso.
