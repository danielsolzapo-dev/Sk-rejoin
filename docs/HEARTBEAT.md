# SK Rejoin 0.15.8 • Heartbeat • Etapa B

## Entrega local

A branch feature/heartbeat-v2 nasceu da tag v0.15.8 (7027fe6c3170321add4b88ddc5f195d7958363a1). Antes das alterações, ela avançou até o descendente e2f1432122aff6f25d39be54b4b75597aa9dc8e8 para incorporar os 24 recursos anteriores. A tag estável e a branch feature/24-recursos permanecem intactas. Não houve alteração em update.py, heartbeat.luau, dependências nem build. Não há release.

- Pasta da source — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual
- Referência Git local — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\.git\refs\heads\feature\heartbeat-v2
- Backup da source rastreada antes das mudanças — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\backup-e2f1432.zip
- Source da Etapa B — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Heartbeat-B.zip
- Relatório — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\docs\HEARTBEAT.md
- Simulador — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\tests\heartbeat_simulator.py
- Testes — C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\tests\test_heartbeat_v2.py

Os dois ZIPs são cópias de código. Não contêm os perfis do usuário nem o histórico do Git.

## Como usar

No Windows, use o ambiente Python existente do projeto e abra a pasta da source. Execute python app.py para iniciar o aplicativo normal. Ele usa o perfil local e respeita as opções de inicialização já salvas. Para um teste sem contas reais use o simulador abaixo.

1. Abra Configurações → Avançado → Heartbeat. O Clássico é o padrão. Marcar Modo Novo aplica a mudança e desmarcar restaura a política clássica.
2. Em Configurar e testar ou no botão Heartbeat existente, confira a porta efetiva. Testar serviço envia uma amostra reservada que não altera nenhuma conta. Reiniciar serviço reinicia a escuta local compartilhada, mantendo a porta.
3. Em Monitoramento, selecione uma conta. A tabela, o gráfico e o histórico exibem idade, média, variação dos intervalos, perda, atrasos, servidor e recuperações. A perda fica indisponível sem uma sequência contínua. O relatório copiado usa números de ordem em vez dos nomes.
4. Em Configurações do Heartbeat, ajuste os intervalos e salve. A porta preferencial passa a valer na próxima abertura. O app tenta a porta escolhida e até dez seguintes. Se mudar, atualize o endereço nos remetentes que usam uma URL fixa. O script antigo continua válido na porta original.
5. Em Como configurar, a chave compartilhada fica oculta até Mostrar script ou Copiar script. Pareamento é opcional e independente do modo. Gerar novo exige que o remetente dessa conta passe o token adicional no cabeçalho X-Heartbeat-Token. O script original não inclui esse token. Deixe o pareamento desativado para clientes antigos. O token anterior deixa de funcionar ao gerar outro. Não compartilhe o script preenchido ou o conteúdo da área de transferência.
6. Para pausa por falta de internet, habilite também Configurações → Geral → Pausa sem internet. A verificação aproveita o recurso existente.

## Comportamento e ajustes da análise

O endereço é http://127.0.0.1:49327/heartbeat por padrão. O POST recebe JSON com userId, placeId e session e preserva a autenticação X-Heartbeat-Key e os campos antigos. Aceita JSON com o tipo usado pelo cliente anterior, inclusive application/x-www-form-urlencoded contendo JSON. O serviço limita o corpo a 4096 bytes e a taxa a cinco sinais por conta em um segundo nos dois modos. Clientes personalizados que excedam esses limites precisam se ajustar.

Opcionais novos — version, seq crescente por sessão, interval de 1 a 120 segundos, sentAt informativo e status textual ou objeto limitado. A medição usa o relógio monotônico local. A estimativa de perda usa lacunas da sequência. A memória mantém até 60 amostras por série e dez mudanças de destino. Reiniciar o app mostra o último horário salvo, sem reutilizar o sinal como prova de conexão.

O modo Clássico preserva o motor de reconexão anterior. A janela permite observar as métricas sem ativar decisões novas. No modo Novo, a verificação ocorre por segundo e o tempo inicial é de 120 segundos. A tolerância padrão é o maior valor entre 10 segundos e três intervalos mais 5 segundos. Com intervalo de 5 segundos, resulta em 20 segundos. No adaptativo, a mediana utiliza até os 20 últimos intervalos após três amostras. O valor enviado tem prioridade. Dois sinais novos permitem sair de Sem sinal. A primeira chegada já bloqueia uma tentativa pendente.

A política considera somente Sem sinal. O tempo mínimo e os limites do perfil e as restrições da reconexão por causa continuam valendo. Processo confirmado como encerrado dispensa a segunda janela. Se o processo vinculado segue aberto após a segunda janela, o app avisa e evita duplicá-lo. Sem identificação de processo e sem primeiro sinal, aguarda evidência adicional. Após retomada, reinício do serviço ou salto de relógio, há carência padrão de 60 segundos. Uma troca normal de servidor atualiza o histórico. Alternância rápida entre servidores é um indício de conflito, não prova de duas pessoas. A fila reavalia o sinal antes da abertura e devolve a tentativa cancelada.

A busca de destino do BLOCK ACC acontece em segundo plano. Se ultrapassar 150 ms, a resposta pode ficar para o próximo sinal compatível. O serviço tenta se recuperar até três vezes após falha. Diagnóstico e Atividade mostram falhas e decisões. Não há alteração do cliente Roblox.

## Estrutura e dados

- heartbeat/health.py — estados, métricas, adaptação e regras de confirmação.
- heartbeat/monitor.py — validação, pareamento, histórico, persistência e eventos em lote.
- heartbeat/service.py — instância única, seleção de porta e supervisão do serviço.
- heartbeat/window.py — controles, gráfico, tabela e relatório. A interface recebe os resultados pela fila já usada no app.
- app.py, desktop.py, ui_deck.py, ui_refinement.py, features/hub.py, features/outage.py e features/stats.py — integração com o aplicativo.

Os dados novos ficam em C:\Users\SnyX\AppData\Local\RejoinDesk no perfil normal. Os testes usaram diretórios temporários. Os arquivos heartbeat-settings.json, heartbeat-state.json e heartbeat-pairing.json usam schema_version 1 e salvamento atômico. Os tokens individuais usam DPAPI do Windows. A chave compartilhada antiga continua no armazenamento original. heartbeat.instance é o arquivo de bloqueio local. O registro de atividade mantém os campos já existentes do app.

## Verificações

Os 22 arquivos de teste passaram nas rodadas de validação e nas repetições após correções. O teste da interface teve o encerramento corrigido para não remover duas vezes comandos Tcl. O teste da janela aguarda a população assíncrona da tabela. Os testes de perfil e de BLOCK ACC respeitam o limite de envio. Os testes de interface que manipulam a área de transferência foram executados com uma substituição local em memória.

- Sete testes do Heartbeat v2 cobrem relógio simulado, carência, atraso, instabilidade, histerese, adaptação, pausa, perda, sequência, duplicação, troca de sessão, conflito, rejeições, autenticação e rate limit. Incluem porta ocupada, segunda instância, reinício manual, falha simulada do servidor, persistência, ausência de segredos no relatório de estado e na atividade, suspensão simulada, processo ativo e cancelamento de reconexão na fila.
- Simulador HTTP em loopback — 3, 30 e 300 respostas aceitas com 1, 10 e 100 contas fictícias em três rodadas. Com 100 contas, cinco rodadas e perda programada de 10%, foram enviados e aceitos 462 sinais de 500 oportunidades. O simulador omitiu 38 envios deliberadamente.
- Interface Tkinter — 110 contas fictícias, oito temas, grade, lista, compacto, configurações, efeitos ligados e desligados, privacidade, PIN e a nova tabela. A suíte anterior inclui escalas de 100% a 200%.
- Regressão — perfis, reconexão clássica, limite e atraso progressivo, erros 277 e 773, BLOCK ACC, otimização, filas, contas, armazenamento, controles locais, inicialização, interface, preferências e atualizador. Foram usados dados e serviços simulados.

### Repetir sem iniciar o jogo

Execute na raiz da source, em processos separados.

~~~powershell
python tests/test_heartbeat_v2.py
python tests/heartbeat_simulator.py --accounts 1 --legacy --interval 1
python tests/heartbeat_simulator.py --accounts 10 --interval 1
python tests/heartbeat_simulator.py --accounts 100 --interval 1 --rounds 5 --loss 0.1 --delay 0.1
~~~

O simulador abre seu próprio serviço numa porta temporária e não aponta para o app em uso. O parâmetro loss é uma fração, delay é o atraso aleatório máximo em segundos e legacy envia o formato antigo sem sequência.

## Limites da validação

Foram testes automatizados e janelas nativas com dados fictícios. Não houve sessão real de jogo, mensagem real de Discord, hibernação física, alteração de firewall, ensaio prolongado de CPU/RAM ou teste manual de cada botão. A cobertura de regressão não permite garantir ausência total de falsos positivos. O backup protege o código anterior, não substitui um backup de dados do usuário. Sem instalador, push, tag nova ou release.
