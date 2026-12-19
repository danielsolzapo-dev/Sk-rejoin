# SK Rejoin — Lote 8

Base local ui/nova-classica em 5fe18d0999aacde9081c884f5cd01c3a54d21c47. Branch feature/lote8-conexao.
Use o Python do projeto no Windows. Extraia o ZIP, entre em SK-Rejoin-Visual e execute `python app.py` com as outras cópias fechadas. Não há dependências novas.

## Verificação manual

1. Na Nova ou na Clássica, abra Recursos → Conexão e fila ou Configurações → Avançado → Conexão e fila. Se quiser apenas conhecer os controles, feche sem salvar. O app lê o perfil normal do Windows ao executar.
2. Selecione uma conta de teste, abra Mesmo servidor para a seleção, marque a opção e salve. Use de 1 a 5 tentativas, inicialmente 2. Reconecte após receber um Heartbeat com jobId e confira a rota na Atividade. Desmarque e salve para desativar.
3. Para testar manutenção, habilite a Central de Notificações e adicione um horário próximo, global ou de um grupo. Observe os avisos de início e fim. A regra é diária, na hora local, aceita passagem pela meia-noite e inclui o início, excluindo o fim. Remova o horário para cancelar. A pausa afeta só novas reconexões automáticas. Não fecha o jogo nem reativa perfis pausados. Se houver sobreposição, a conta espera o último bloqueio terminar. A liberação segue por conta com espaçamento de pelo menos 5 segundos, além das proteções do perfil.
4. Em Editar limites, selecione 2 aberturas e 5 segundos entre envios. Com o limite geral de instâncias suficiente, teste uma fila de contas de teste. Volte a 1 abertura e 0 segundos para o comportamento sequencial. A sugestão de memória é uma estimativa de 1 a 5, reservando 2 GB e considerando 2 GB por abertura. Só muda o valor se você salvar.
5. Alterne de interface e reabra os controles. As escolhas são comuns às duas e ficam em `%LOCALAPPDATA%\RejoinDesk\connection-v1.json`. O arquivo usa gravação atômica e cópia anterior .bak. As regras começam vazias.

## Limites

- O Roblox decide a entrada. Sem identificador válido, com outro Place ID, instância já sinalizada como falha ou BLOCK ACC ativo, vale a entrada normal. O destino temporário fica na memória. A última tentativa automática do perfil é reservada à entrada normal, inclusive se o perfil aceita só uma.
- Quando o processo identificado encerra sem sinal, a fila manual pode tentar novamente. A automática espera o monitor e respeita o limite do perfil. Falha de autenticação, processo ativo ou identificação ambígua não provocam uma segunda abertura forçada. O app não interrompe uma sessão aceita em outro servidor.
- A fila permite 1 a 20 aberturas em andamento e intervalo de 0 a 600 segundos. Identificação de processos ocorre uma por vez. Apenas a etapa de ajuste e espera de confirmação pode se sobrepor. Reconexão automática, tentativa direcionada e BLOCK ACC mantêm a confirmação sequencial. O limite geral de instâncias continua independente.
- Os testes usam simulações. Não houve login, acesso ao jogo, entrega de mensagens ao Discord ou instalação de atualização real. A medição de rolagem não é garantia para outras máquinas.

## Testes específicos

Com as dependências do projeto, execute `python tests/test_connection.py`, `python tests/test_connection_ui.py` e `python tests/test_features_startup.py`. Os três criam perfis temporários. O segundo e o terceiro abrem janelas de teste no Windows.
