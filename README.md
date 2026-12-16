# SK Rejoin 0.15.7
**SK Rejoin 0.15.7 para Windows x64** • Requer .NET Framework 4.8. Quem usa a 0.15.5 ou 0.15.6 deve fechar o aplicativo, baixar RejoinDesk.exe e abrir a nova versão. Perfis e favoritos dessas versões são preservados.

### Retorno automático opcional

Escolha um perfil com Place ID, abra o jogo e clique em **Ativar retorno automático**. Quando o único processo RobloxPlayerBeta fechar, inclusive por decisão sua, o painel aguarda 15 segundos e solicita uma única reabertura pelo site do Roblox. Cancele pelo painel ou pelo menu da bandeja. Vários clientes, troca de destino ou fechamento do painel desativam a tentativa. O navegador pode pedir confirmação.

O monitor observa o processo do Windows. Ele não identifica quedas com o cliente aberto, não confirma a entrada em partidas e não associa a janela a uma conta. O login ocorre no navegador. Selecionar um perfil não muda a conta ativa. Esta edição não inclui Heartbeat, automação de várias contas, importação de sessões, controle pelo Discord, WebLauncher nem ajustes de desempenho do cliente.

### Recursos recuperados

- Bandeja com restauração, atividade, cancelamento e saída. Inicialização com o Windows e minimização para a bandeja são opcionais em Configurações.
- Atualizar e reparar pelo aplicativo com manifesto Ed25519, conferência SHA-256 e recuperação se a nova janela não iniciar.
- Histórico local de até 200 eventos, filtros, cópia de relatório e dez destinos recentes. A aba Atividade permite limpar esse histórico.
- Diagnóstico do cliente, dos destinos e do backup. Ctrl + K abre a busca de ações. Ctrl + Z desfaz a última remoção durante a execução.

O executável não possui assinatura Authenticode. O manifesto é assinado separadamente.

### Guia rápido

Use Ctrl + N para criar um perfil e Ctrl + L para abrir o login oficial do Roblox. Em Editar perfil e servidor, o Job ID é opcional. Alterar o Place ID limpa o servidor anterior. Ctrl + R solicita entrada manual. Se a solicitação não funcionar, use Jogo para acessar a página oficial.

Os dados ficam em %LOCALAPPDATA%\RejoinDesk\Visual03. O relatório de atividade pode conter apelidos. Revise antes de compartilhar.

### Compilação

No Windows com PowerShell 7 e Python 3.12+, execute build.ps1. A compilação baixa o pacote Bouncy Castle 2.6.2 do NuGet, confere o SHA-256 e incorpora a biblioteca e a licença. Os testes usam dados fictícios. Veja [licença da biblioteca](BouncyCastle-LICENSE.md).
