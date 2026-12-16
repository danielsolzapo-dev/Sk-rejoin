# SK Rejoin 0.15.6

Aplicativo para Windows x64 com .NET Framework 4.8. Execute RejoinDesk.exe. A primeira abertura começa sem perfis. Use Adicionar perfil, informe um apelido e digite o Place ID. Pressione Enter para atualizar os indicadores. Pronto significa que o ID tem formato válido. Abrir jogo no Roblox abre a página oficial usando a conta ativa no navegador. A seleção de um cartão não muda essa conta.

Os perfis, favoritos, ordem e tema ficam em %LOCALAPPDATA%\RejoinDesk\Visual03. A preferência de modo compacto pode vir do sk-ui.json anterior. Não há importação de contas, login, monitoramento de partidas ou reconexão automática. Em Editar dados públicos, os IDs opcionais permitem carregar imagens do Roblox ao salvar e ao reabrir o aplicativo. A região é manual. Diagnóstico mede o próprio app e opcionalmente a resposta HTTPS do serviço de imagens.

Ctrl+N cria um perfil, Ctrl+F busca, Ctrl+G alterna a grade. Ctrl+clique marca vários perfis. No menu de três pontos, escolha Favoritar seleção.

Para compilar e validar, execute build.ps1 no PowerShell. O teste usa dados fictícios numa subpasta SK- com identificador aleatório. As seis imagens PNG mostram exemplos fictícios.
**SK Rejoin 0.15.6 para Windows x64** · Baixe `RejoinDesk.exe`, feche a edição anterior e abra a nova. Os perfis locais da 0.15.5 são mantidos.

- **Login no Roblox** (Ctrl + L) abre o site oficial. Conclua o login no navegador. Escolher um cartão não troca a conta do Roblox.
- **Reconectar agora** (Ctrl + R) solicita a entrada manual no Place ID selecionado. Confirme a abertura no Roblox se solicitado.
- Em **Editar perfil e servidor**, informe opcionalmente o Job ID de um servidor público. O servidor precisa continuar disponível. Deixe vazio para usar o matchmaking do Roblox.
- Se o link de entrada não iniciar o jogo, use **Abrir página do jogo**. O Roblox indica que o [formato de link direto](https://create.roblox.com/docs/production/promotion/deeplinks) está em descontinuação.

O painel não verifica se o login ou a entrada foram concluídos. Não há detecção de queda, reconexão automática, importação de sessões nem controle pelo Discord. A atualização a partir da 0.15.5 é manual. O manifesto é assinado com Ed25519, o executável não tem assinatura Authenticode.
