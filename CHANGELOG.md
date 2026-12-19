# Histórico de versões

## SK Rejoin 0.16.0 para Windows

- Escolha entre a interface Nova e a Clássica. A preferência fica salva. A Nova traz pesquisa, filtros, favoritos, gráfico recolhível e modos Grade, Lista e Compacto.
- Heartbeat v2 opcional, com o modo clássico preservado. Avatares do Roblox respeitam a privacidade e usam iniciais quando a imagem está indisponível.
- Limitador global de FPS, organização de janelas, modos de uso e ferramentas de contas.
- Em Recursos → Conexão e fila, configure a prioridade pelo mesmo servidor, horários de manutenção e limites de abertura. O retorno depende do identificador enviado pelo Heartbeat e da disponibilidade do servidor.
- Atalhos globais opcionais, tema automático, mudança verificada da pasta de dados e modo portátil.
- Notas de versões e retorno manual após uma atualização compatível. A restauração exige uma cópia íntegra e o manifesto assinado da versão anterior.
- Português do Brasil por padrão e inglês parcial, com retorno ao português quando a tradução estiver ausente.

### Instalação

Baixe **RejoinDesk.exe**, feche a versão anterior inclusive na bandeja e execute no Windows. Os arquivos rejoin-manifest.json e rejoin-manifest.sig são usados pelo atualizador. A atualização mantém a pasta de dados existente. Sessões protegidas pelo Windows podem precisar de nova autenticação ao mudar de computador.

## 0.15.8 — identidade visual SK Rejoin 03

- Integra a barra lateral vertical com as seis áreas já existentes do aplicativo.
- Adiciona seis paletas: Violeta, Azul, Menta, Rosa, Preto e Branco.
- Permite aplicar uma cor de destaque HEX personalizada e salvá-la nas preferências visuais.
- Amplia a janela inicial respeitando a área útil e a escala DPI do monitor.
- Mantém a tabela real, seleção múltipla, filtros, ordenação, colunas, detalhes, menus, atalhos e integrações existentes.
- Preserva contas, sessões, perfis, reconexão, Heartbeat, Discord, atualizações e bandeja sem copiar as ações simuladas da prévia WPF.

## 0.15.4 — painel nativo redesenhado e status Discord

- Troca a navegação lateral pela barra horizontal e alinha métricas, contas e detalhes na mesma área compacta da janela nativa.
- Coloca a conta selecionada e seu estado no topo do painel de detalhes, mantendo as ações existentes.
- Publica um cartão Embed pelo webhook com visibilidade, contas ativas, fila, monitoramentos e inicialização.
- Atualiza a mesma mensagem do webhook quando o estado muda; recria o cartão se a mensagem for apagada.
- Permite publicar o cartão usando somente o webhook, sem exigir token do bot.

## 0.15.3 — seleção múltipla no Discord

- O botão Contas abre um menu nativo do Discord com seleção de várias contas.
- Permite iniciar ou reconectar todas as contas marcadas; cada conta usa seu próprio Place ID salvo.
- Mantém o seletor privado e limitado ao usuário e servidor configurados; comandos de texto continuam disponíveis.

## 0.15.2 — interface nativa como painel principal

- Abre o painel compacto na janela Tk do aplicativo; remove a interface web, sua abertura no Edge/Chrome e a opção de alternar para ela.
- Remove o endpoint local que servia a página, os arquivos web e seu empacotamento no executável.
- Mantém contas, configurações, atualização, diagnóstico, atividade e controles Discord ligados ao serviço local.
- Migra preferências antigas que selecionavam a interface web para o painel nativo.

## 0.15.1 — interface nativa alinhada ao novo visual

- Atualiza a navegação lateral e os rótulos do painel Tk com acesso à Central de atividade.
- A versão 0.15.2 passa a usar esse painel como principal e elimina a antiga opção web.

## 0.15.0 — painel Discord persistente

- Publica um painel com botões persistentes no canal Discord configurado e o recupera após reiniciar o app.
- Permite consultar status e contas, iniciar a sequência, escolher conta para iniciar/reconectar, cancelar a fila e pedir para adicionar conta.
- A solicitação de conta continua exigindo confirmação local; login e senha permanecem no computador.
- Mantém os comandos slash e o painel privado existentes; o canal para painel público é opcional.

## 0.14.10 — painel Discord

- Adiciona painel Discord por bot com comandos restritos a um servidor e usuário configurados; ações remotas usam a API local existente.
- Solicitações `/adicionar` exigem confirmação no PC e validam o nome solicitado durante login no navegador local; credenciais não trafegam pelo Discord.
- Protege token do bot e URL de webhook com DPAPI do Windows; o webhook opcional recebe somente avisos de ações.
- Remove a integração MuMu / Delta de APK, seus módulos, textos, documentação e etapa de CI.

## 0.14.8 — interface compacta com conteúdo visível

- Reorganiza a interface nova em duas colunas na janela compacta para manter métricas, contas e detalhes visíveis ao mesmo tempo.
- Reduz alturas, espaçamentos, controles e rodapé sem remover informações ou ações.
- Em telas muito estreitas, mantém rolagem vertical para preservar os controles sem sobreposição.

## 0.14.7 — reparo, diagnóstico e atividade

- Usa o emblema SK enviado no ícone do executável, da janela principal, da interface nova e da bandeja.
- Atualizações mostram versão instalada e publicada e separam atualizar de reparar/reinstalar.
- Diagnóstico guiado classifica verificações em OK, atenção ou falha e apresenta instruções práticas.
- Central de atividade filtra por conta e tipo e registra horário, heartbeat, servidor, erros e ações; permite copiar o relatório.
- Exibe se o app está visível, minimizado ou residente na bandeja, além do heartbeat e próximo retry por conta.
- Preserva arquivos JSON danificados, tenta recuperar cópias válidas e grava com temporários únicos e substituição atômica.
- Valida o histórico persistido de comandos para que uma entrada incompleta não interrompa o estado da integração.

## 0.14.6 — atualizações dentro da interface atual

- Mantém Verificar versão e Instalar e reiniciar na aba Atualizações da interface nova, sem abrir uma segunda janela clássica.
- Fecha a janela da interface e o processo do app depois de iniciar uma atualização para liberar o executável à substituição.

## 0.14.0 — nova interface com opção de voltar à clássica

- Adiciona uma nova interface (cartões de métricas, lista de contas e painel de detalhes) aberta em janela própria do Edge ou Chrome, servida pela mesma API local.
- Mantém contas, cofre, heartbeat, reconexão e atualizador exatamente como antes; só a interface muda.
- Novo botão em Configurações → Aparência para usar a nova interface e, na própria interface nova, Configurações → Voltar à interface clássica.
- Se Edge ou Chrome não forem encontrados, o app mantém a interface clássica.

## 0.13.7 — métricas compactas

- Reduz a altura dos cartões de Contas, Ativas e Erros, colocando título e valor na mesma linha.
- Mantém os três cartões alinhados em uma única fileira também em janelas estreitas.
- Move o resumo de seleção para a barra inferior para liberar largura para as métricas.

## 0.13.6 — Configurações compactas

- Esconde a barra de rolagem em páginas que cabem na janela e impede rolagem sem conteúdo excedente.
- Reabre Configurações e cada seção no topo, evitando páginas que pareciam vazias por manter posição antiga.
- Reúne BLOCK ACC e WebLauncher em Roblox e move os controles de reconexão para Geral.

## 0.13.5 — proteção do cofre e cadência do heartbeat

- Não trata falhas de leitura do cofre como se não houvesse contas; preserva arquivos danificados, recupera uma cópia válida e cria backup atômico antes de salvar.
- Limita o heartbeat ao intervalo configurado de cinco segundos em operação normal, mantendo a atualização local do estado a cada segundo e o backoff em falhas.
- Mantém a blacklist vinculada ao jobId que falhou e limpa o identificador após aceitar um novo destino.
- Mantém as ações de conta indisponíveis quando nenhuma conta está selecionada e mostra aviso após recuperar o cofre.

## 0.13.4 — botões arredondados em toda a interface

- Aplica cantos moderadamente arredondados às ações, navegação e controles do cabeçalho para aproximar a interface da referência visual.
- Mantém a proporção compacta e ajusta a largura dos botões ao texto.

## 0.13.3 — configurações reorganizadas

- Refaz a janela de configurações com navegação lateral, busca no cabeçalho e seções sem abas nativas.
- Usa cartões mais consistentes com o painel principal e botões com cantos suavemente arredondados.
- Mantém as mesmas opções, ações de inicialização, aparência, desempenho e reconexão.

## 0.13.2 — interface aproximada ao mockup

- Reorganiza cabeçalho, navegação lateral, estatísticas e painel de detalhes para acompanhar a referência visual enviada.
- Mantém a largura em 784 px e reserva 420 px de altura para cartões, lista e painel de detalhes sem cortes.
- Remove a barra de menus nativa da área principal; as ações frequentes permanecem na interface.

## 0.13.1 — proporção compacta restaurada

- Ajusta a janela principal para a proporção compacta anterior de 784×380 na escala padrão.
- Compacta a navegação lateral e o painel de detalhes para manter contas, estatísticas e controles visíveis nesse tamanho.

## 0.13.0 — SK Rejoin 2.0: temas e redesign

- Nova navegação lateral, cartões de estatísticas, painel de conta ampliado e lista com linhas mais espaçosas.
- Adiciona os temas Classic, Dark Premium e Midnight Aurora, com troca instantânea e salvamento automático.
- Inclui prévias de paleta, controles de efeitos visuais, intensidade do feedback e restauração da aparência padrão.
- Mantém os fluxos existentes de contas, filtros, seleção múltipla, reconexão, Heartbeat e Place ID.
- Amplia os critérios da interface para o novo tamanho da janela e adapta as cores dos botões ao contraste de cada tema.

## 0.12.4 — segurança de atualização e heartbeat

- Manifestos de atualização passam a exigir assinatura Ed25519; o release workflow assina com o segredo `REJOIN_RELEASE_SIGNING_KEY` e publica a assinatura junto do manifesto e do EXE.
- O atualizador usa arquivos temporários únicos, remove o `.pending` legado, registra falhas em `RejoinDesk.exe.update.log` e restaura a versão anterior se a nova não confirmar a inicialização.
- O servidor aceita os códigos de erro `277`, `279`, `273`, `769`, `770`, `771` e `773`; `277` e os códigos já recuperáveis continuam com recuperação direcionada. Conflitos de sessão e falhas de teleporte são reportados sem loop automático.
- A aba Atualizações usa o repositório fixo do app. O workflow compila o heartbeat com o compilador oficial Luau e inclui testes do verificador e do fluxo de recuperação do updater.
- Migração de confiança: versões anteriores não verificam a nova assinatura durante a primeira atualização para 0.12.4. Depois de instalada, 0.12.4 exige a assinatura nos próximos manifestos.

## 0.12.2 — 2026-11-10

- Menu Contas e clique direito: copiar cookie ou nick:senha:cookie de uma conta selecionada.
- Sessão lida exclusivamente do cofre local, em worker; nenhum novo endpoint HTTP de exportação.
- Cookie não exibido; senha preenchida manualmente só para a cópia, sem armazenamento.
- Área de transferência limpa após 30 s somente se ainda contiver o texto copiado pelo app.
- Testes de formato, falhas, seleção, worker, clipboard e diálogo com contas sintéticas.


## Refinamento da prévia 0.12.0 — composição compacta

- Colunas medidas pelo conteúdo, Estado flexível, rolagem horizontal condicional e larguras manuais isoladas por usuário.
- Rodapé com duas linhas, resumo pluralizado, mensagens transitórias e chips de diagnóstico/atualização com foco de teclado.
- Hierarquia única de botões; painel sem duplicação dos menus Utilitários/Configurações.
- Ícones rasterizados da mesma geometria em 16/20/24/32 px.
- Estados verde/azul/âmbar/cinza/vermelho, inclusive seleção; bordas claras de 1px, cabeçalho SK discreto, etapa observada e cinco destinos recentes.
- Smoke de composição em escalas Tk 100/125/150/200 e comparação antes/depois claro/escuro em 100/150. DPI físico e múltiplos monitores permanecem verificações manuais.
- Nenhuma alteração em autenticação, heartbeat, reconexão, BLOCK ACC ou atualizador.

## Versão 0.12.0 — Revamp visual 2 (em revisão)

- Temas escuro, claro e sistema; tokens testados para contraste AA e ícones SVG/PNG.
- Janela compacta, colunas organizáveis, ordenação, atalhos e atualização por diferença.
- Config em oito seções, primeiros passos, diagnóstico copiável e campos sensíveis mascarados.
- Preferências visuais isoladas em sk-ui.json; operações de FPS extraídas para worker.
- Capturas antes/depois e matriz 100%/150% com contas fictícias no Windows.
- Esta versão não corrige nem altera o fluxo de autenticação do 403.

## 0.11.8 — correção da regressão HTTP 415

Restaura Content-Type application/json e corpo JSON vazio na emissão de tickets. A versão 0.11.7 retirou o formato e o endpoint respondeu HTTP 415 no PC afetado. O teste agora passa pelo transporte HTTP real contra um servidor local que rejeita formatos incorretos. O cabeçalho adicional RBXAuthenticationNegotiation permanece ausente. Esta correção trata a regressão 415; a resolução do 403 durante o resgate ainda não foi confirmada no cliente.

## 0.11.7 — requisição de ticket para abertura nativa

A emissão usa POST vazio com Referer e renovação CSRF, alinhado ao fluxo do Roblox Account Manager. Foram removidos o corpo JSON vazio e os cabeçalhos Origin e RBXAuthenticationNegotiation adicionados pelo Rejoin. Cada abertura emite seu próprio ticket; o teste de autenticação nunca fornece o ticket de uma abertura posterior. Os testes verificam a requisição e a entrega ao protocolo com sessões simuladas; não confirmam o resgate no cliente Roblox. O log do PC afetado identifica 403 em authentication-ticket/redeem, portanto essa etapa ainda requer validação real após atualizar.



## 0.11.6 — configuração de rede da autenticação

A autenticação deixa de desativar explicitamente os proxies do sistema/ambiente. O diagnóstico informa somente a presença de proxy HTTPS, sem endereços, credenciais ou tickets. PAC, proxies específicos de outros programas e VPNs ainda podem produzir rotas diferentes. A alteração corrige a divergência de configuração; não confirma a causa de um 403 no cliente.



## 0.11.5 — compatibilidade do protocolo de abertura

O campo gameinfo recebe o ticket validado no formato original, como no Roblox Account Manager, sem percent-encoding adicional. A URL do destino continua codificada separadamente. Cada abertura recebe um browserTrackerId não zero, igual no protocolo e na URL do destino. Isso ajusta a passagem dos parâmetros ao launcher registrado; a confirmação do 403 depende do teste no PC afetado. Nenhuma sessão ou ticket é incluído nos diagnósticos.



## 0.11.4 — diagnóstico de autenticação

A emissão de tickets inclui o cabeçalho de negociação e mantém uma única renovação CSRF fornecida pelo Roblox. Verificações adicionais interrompem a abertura e pedem login oficial. Utilitários → Testar autenticação valida uma conta selecionada e informa a etapa e o HTTP sem exibir cookies ou tickets. Diagnóstico mostra as últimas tentativas, apenas durante esta execução. Um ticket emitido não garante que o launcher/cliente conseguirá autenticar: um 403 posterior ainda exige verificar essa etapa no PC afetado.



## 0.11.3 — User:Pass em campo único

A opção Nick e senha (User:Pass) agora abre diretamente um único campo de texto. Cole nick:senha, uma conta por linha. O APP reconhece e conta as linhas válidas automaticamente. Senhas com dois-pontos continuam preservadas. Permanecem o limite de 6 contas por lote e até 3 navegadores simultâneos. Os dados digitados são limpos ao iniciar ou fechar a importação.



## 0.11.2 — Adicionar contas

O botão Adicionar conta abre o login manual. A seta ao lado oferece Login manual, Nick e senha (User:Pass) e Cookies. Não há opção Custom. O menu pertence ao próprio botão da seta para postagem correta no Tk/Windows.

Login manual abre um navegador isolado em www.roblox.com/login. Entre na conta e conclua as verificações solicitadas. A sessão só é salva depois de ser validada pelo Roblox. Usa Chrome e tenta Edge se o Chrome não abrir.

User:Pass permite preencher até 6 contas ou colar nick:senha, uma por linha. Senhas que contêm dois-pontos são preservadas. Até 3 janelas são abertas em paralelo. Os campos são limpos ao iniciar ou fechar a importação. Cookies mantém a importação existente, uma sessão por linha.

A captura usa apenas a sessão do contexto de login aberto pelo APP e o User-Agent desse navegador. A sessão continua protegida pelo Windows no PC local. Nenhum cookie é enviado ao Tracker.


## 0.11.1 — Janela compacta

A janela principal usa 784 × 301 pixels de área de conteúdo, com linhas de 20 pixels. A lista fica à esquerda e o painel de entrada à direita, como no formato compacto do Roblox Account Manager. A moldura e a escala de exibição do Windows acrescentam dimensões externas.

Perfil/reconexão e Configurações abrem em janelas separadas, preservando o tamanho da janela principal. Busca e filtros ficam em Utilitários > Buscar / filtrar (Ctrl+F). Servidor e tentativas podem ser exibidos pelo mesmo menu. O APP continua redimensionável.


## 0.11.0 — Interface clássica de contas

Interface organizada no estilo do Roblox Account Manager: lista de contas à esquerda, destino e ações à direita, adicionar/remover na barra inferior e menus Contas, Utilitários, Exibir e Configurações. A identidade permanece SK Rejoin.

Adicionar conta abre as opções Nick e senha ou Importar cookies. Clique direito na lista oferece entrar, reconectar, copiar nick/UserId, detalhes e remover. Exibir permite mostrar servidor e tentativas, alterar altura das linhas e recolher os controles. Busca, filtros e seleção múltipla permanecem disponíveis. Config mantém inicialização, WebLauncher e BLOCK ACC.

Esta atualização reorganiza a interface. Não implementa Refresh Cookie nem altera as sessões armazenadas, a autenticação, os comandos do Tracker ou a rotina de abertura dos jogos.


## 0.10.0 — SK Control / Tracker 3.20.0

Na aba Gerenciador do Tracker, o painel SK Control mostra cada PC, o estado dos programas e suas contas salvas no SK Rejoin. A seleção e os comandos ficam presos ao computador escolhido. Quando o Tracker tem dados do mesmo UserId nesse PC, a conta mostra também nível, mar e atualização do coletor.

Comandos disponíveis: preparar PC usando a sequência salva, abrir, reconectar, fechar, aplicar perfil (incluindo ativar/pausar reconexão), diagnóstico, verificar atualização e instalar atualização do APP pelo GitHub. Abrir e reconectar usam os destinos salvos por conta; salve o Place ID primeiro. Preparar usa os executáveis e as contas configurados localmente na aba Inicialização. O painel não recebe cookies e não permite escolher comandos executáveis arbitrários remotamente.

Recebido, executando, concluído, falhou ou resultado incerto são estados separados. Abrir/reconectar exige uma sessão nova confirmada pelo Heartbeat. Fechar exige o PID e o tempo de criação vinculados localmente e pausa a reconexão das contas fechadas. A preparação confirma a execução da sequência e a entrega das contas à fila; a conexão de cada conta continua visível separadamente.

Pedidos expiram, ficam registrados antes da execução e não são reaplicados após reinício sem confirmação. Um resultado incerto requer conferir o PC antes de solicitar novamente. A instalação de atualização confirma o envio ao atualizador; a versão exibida após o reinício confirma a instalação efetiva. Não feche o APP durante a instalação.

Execute Tracker e SK Rejoin no mesmo usuário Windows em cada PC. Atualize também os agentes do Tracker. O APP precisa estar aberto para receber comandos; ligar o PC remotamente não faz parte desta integração.


## 0.9.0 — Revamp visual

Nova navegação lateral, cabeçalho compacto com a arte SK, indicadores maiores e tabela com linhas alternadas. Busca por nick/ID e filtros por estado só mudam a visualização. Linhas escondidas pelos filtros são removidas da seleção para impedir ações em contas ocultas. Duplo clique abre os detalhes da conexão.

Abrir e Reconectar ficam no topo do painel de execução. Há barra horizontal na tabela e rolagem nos diálogos. A janela inicial respeita o tamanho do monitor. Todas as configurações, perfis, sessões e inicialização existentes são preservadas. Nenhuma mudança na rotina de abertura, BLOCK ACC ou reconexão nesta versão.


## 0.8.1 — Ordem de inicialização

Em Config > Inicialização, configure Rejoin → WebLauncher → Executor → Contas. Escolha o WebLauncher em sua aba, selecione o executor e ajuste as esperas (10 e 20 segundos por padrão, até 180 segundos). Os intervalos não verificam se um executor concluiu sua preparação interna.

Selecione as contas na aba Contas, salve seus perfis com Place ID e depois use Usar contas selecionadas na aba Contas, dentro de Config > Inicialização. Marque Abrir contas selecionadas, salve e use Testar sequência salva. A sequência é executada a cada abertura do Rejoin. Contas já vinculadas ou com heartbeat recente são ignoradas.

Iniciar com Windows registra o Rejoin para seu usuário. A ordem é garantida dentro da sequência do Rejoin; o Windows agenda outros programas de inicialização independentemente. Uma etapa que falha interrompe a sequência e informa o motivo no painel e no histórico. Cancelar sequência interrompe as esperas; Cancelar fila interrompe aberturas de contas já enviadas. Nenhuma elevação de privilégios adicional é aplicada.


## 0.8.0

- Config > Inicialização: iniciar o .exe ao entrar no Windows e abrir um aplicativo adicional escolhido por arquivo. Salve as opções e mantenha o Rejoin em uma pasta fixa. Não grava senha do Windows. Um aplicativo adicional já aberto é reconhecido pelo caminho.
- Contas > Salvar perfil selecionadas: destino, dimensões, FPS, tempo sem sinal e tentativas. O FPS individual depende de setfpscap disponível no ambiente do coletor.
- Reconectar selecionadas encerra somente o PID/tempo de criação vinculado e abre a conta novamente. Sem vínculo seguro, a operação informa que a janela precisa ser fechada manualmente.
- Recuperação automática dos erros 279/773 requer reconexão ativada e Heartbeat atualizado que consiga ler o diálogo do Roblox. Falhas antes de o coletor executar não têm código identificado por este mecanismo. Mantém teto de tentativas e espera progressiva.
- Detalhes da conexão mostra servidor atual, conflito, destino e espera do BLOCK ACC.
- Tracker 3.19.0: na aba Gerenciador, estados do SK Rejoin e pedidos de rejoin local ou remoto. Execute ambos no mesmo usuário Windows em cada PC e atualize os agentes. O acesso de controle usa chave local de sessão separada, limitada a estado e rejoin; cookies e senhas não são enviados ao Tracker. Pedidos remotos expiram e não são repetidos após uma tentativa de execução.
- Substitua o Heartbeat no Auto Execute após atualizar.


## 0.7.1

A aba Config tem rolagem para acessar os controles em janelas pequenas.

**Otimizar** abre Config → Desempenho e BLOCK ACC. Escolha a pasta que contém RobloxPlayerBeta.exe usada pelo WebLauncher ou deixe vazio para detectar a instalação registrada. Feche os Roblox e aplique o perfil econômico. Ele solicita texturas mínimas, MSAA 1x, qualidade de renderização 1, grama e distâncias CSG reduzidas e teto de FPS escolhido (padrão 10).

A aceitação dessas flags depende do cliente. O app modifica o ClientAppSettings.json da instalação selecionada. Configurações internas próprias do executável WebLauncher não têm uma API documentada e são ajustadas na janela da ferramenta. Quando a pasta da versão do Roblox mudar, selecione a nova instalação para reaplicar o perfil.

O backup guarda os valores anteriores das flags afetadas. Restaurar anterior recupera essas chaves na última instalação otimizada e preserva as demais chaves. Reaplicar o perfil mantém o backup original. O modo econômico do app recolhe o banner e atualiza a interface a cada 4 segundos, mantendo o heartbeat independente.

**BLOCK ACC** é opcional e vem desligado. Quando ativado, aberturas e reconexões selecionam servidores públicos diferentes para as contas acompanhadas pelo mesmo SK Rejoin neste PC. A seleção usa o JobId completo, reservas temporárias e a lista pública do Roblox. Falha de consulta, ausência de servidor ou heartbeat antigo interrompem a abertura em vez de escolher um servidor aleatório.

Atualize o script em Heartbeat e no Auto Execute de cada cliente. A coluna Servidor mostra o início do JobId ou Atualizar HB. O heartbeat detecta colisões após entradas externas ou teletransportes e solicita que a conta que chegou depois vá a outro servidor. Se não houver destino disponível, essa conta é desconectada para interromper a disputa. A janela pode continuar aberta e exigir revisão manual. O script precisa executar novamente depois de cada entrada/teleporte.

Esta coordenação é local ao app e não separa contas de outros PCs, apps ou clientes sem heartbeat. A lista de servidores pode mudar entre consulta e entrada. Os testes cobrem escolha e reserva concorrentes, colisão, indisponibilidade, restauração e interface Windows. Teleporte e comportamento das flags em um Roblox real precisam de validação nos seus PCs.


## 0.6.0

- A fila usa o limite configurado mesmo quando a reserva interna do modo multi não está disponível. O aviso aparece em Config e no histórico. Um novo processo junto da instância anterior confirma que múltiplos processos foram observados, e o heartbeat confirma cada conta.
- Config é uma aba separada. Downgrade / WebLauncher permite consultar a versão publicada em vnnaworks/weblauncher, baixar o executável com tamanho e SHA-256 fornecidos pelo GitHub, escolher um .exe existente e abrir a ferramenta.
- A escolha da versão e o downgrade são realizados na janela do WebLauncher. O repositório distribui executáveis e não fornece fonte ou uma API documentada para automatizar essa etapa dentro do SK Rejoin.
- Após configurar a ferramenta, o SK Rejoin continua usando a associação do protocolo Roblox no Windows. Não há garantia de compatibilidade entre versões do cliente, launchers e múltiplas instâncias.
- O download fica neste PC e só é aberto por um clique explícito em Abrir WebLauncher. Feche os jogos antes de trocar a versão.


## 0.5.0

- Diagnóstico de abertura na barra superior, com estado do Windows, protocolo Roblox, processos e modo multi-instância.
- Tempo sem heartbeat entre 10 e 3600 segundos e de 1 a 20 tentativas por conta. A espera entre tentativas dobra até 1 hora e começa após cada tentativa terminar. A contagem zera após 2 minutos de heartbeat contínuo.
- Selecione uma conta para carregar suas preferências. Informe destino e parâmetros e clique Ativar reconexão. Pausar selecionadas afeta apenas a seleção. Usar destinos salvos por conta permite abrir um lote nos destinos individuais.
- Preferências e tentativas ficam neste usuário Windows. Ao reiniciar o app, o monitoramento aguarda um novo heartbeat antes de agir. Reiniciar o app não abre contas automaticamente.
- Compacto recolhe o banner. A tabela mostra tempo conectado observado, último sinal e tentativa de reconexão.
- A instância iniciada é identificada por PID e criação. Se ainda estiver aberta sem heartbeat, o app pede para conferir o coletor e não admite uma duplicata dessa instância.

Abra o SK Rejoin antes do Roblox para reservar o modo multi-instância. Configure o limite de janelas. Adicione contas por cookie ou Nick e senha. A janela oficial do Chrome permite concluir pessoalmente CAPTCHA e 2FA. Sessões são validadas e protegidas pelo Windows no cofre local. Senhas do lote não são persistidas.

Em Heartbeat, copie o coletor para cada cliente com HTTP local. Após uma nova abertura, o coletor precisa executar novamente para confirmar a conta. O limite de FPS usa ClientAppSettings e aplica na próxima abertura do Roblox. A compatibilidade depende do cliente instalado.

O GitHub Actions compila e publica a versão declarada em update.py. Testes de reconexão e API usam processos simulados. Valide abertura, permissões e multi-instância nos seus PCs Windows.





