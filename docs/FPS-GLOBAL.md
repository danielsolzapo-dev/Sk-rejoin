# SK Rejoin 0.15.8 • Limite de FPS global • Etapa B

## Onde usar

Abra Configurações → Roblox → Limite de FPS global. Há também um atalho em Utilitários → Limite de FPS. A primeira execução começa com a opção desligada e a caixa vazia. O exemplo 60 é uma dica e não preenche a caixa.

Digite de 1 a 9999 e marque Ativar limite de FPS. Aplicar ou Enter também ativa o limite ou atualiza um limite ativo. Um número abaixo de 10 pede confirmação. O estado exibe o caminho em uso, o valor lido e o original. O modo de privacidade abrevia a pasta do usuário. Desmarcar a opção ou clicar em Restaurar valor original repõe a propriedade anterior e desativa a reaplicação.

O arquivo é compartilhado pelo Roblox Player deste usuário do Windows. A mudança persiste quando o SK Rejoin fecha e pode afetar aberturas externas. Um programa externo que regrave o arquivo pode mudar o valor. O SK Rejoin confere novamente antes da próxima abertura que ele próprio fizer. Não há vigilância contínua de disco nem fechamento automático de instâncias.

## Convivência com os recursos antigos

| Recurso | Como funciona |
|---|---|
| Janela de FPS | Continua aplicando ou removendo DFIntTaskSchedulerTargetFps no ClientAppSettings.json da instalação. Faixa de 1 a 240. |
| Otimizar | Continua alterando o mesmo parâmetro JSON junto dos outros ajustes, com restauração própria. |
| Perfil | O Heartbeat envia o valor salvo de 1 a 240 quando existe. Com o global ativo envia o menor dos dois, sem regravar o perfil. Sem FPS de perfil não inventa um limite para o coletor. |
| Global | Usa FramerateCap no XML do Player, com limite solicitado de 1 a 9999. Não grava no JSON dos recursos anteriores. |

Exemplo — global 20 e perfil 60 resultam em uma instrução de 20 pelo Heartbeat. Global 60 e perfil 10 conservam 10. Ao desativar, o perfil volta a ser enviado normalmente. O valor efetivo depende do cliente, do suporte do coletor, do hardware e de outros tetos. A verificação do XML não mede o FPS renderizado.

## Proteção dos dados

- A busca usa a pasta Roblox do LOCALAPPDATA e aceita apenas nomes GlobalBasicSettings_N.xml com sufixo numérico. Prioriza o maior número e usa a data como desempate. Ignora arquivos do Studio.
- O leitor valida a estrutura e edita o trecho exato, sem reformatar o documento. Há testes de UTF-8 com e sem BOM, UTF-16 LE/BE com BOM e quebras LF/CRLF. XML ausente, inválido, duplicado, ambíguo ou protegido não é sobrescrito. Para somente leitura, a solução adotada foi avisar e preservar as permissões.
- Quando a propriedade não existe e há um bloco de propriedades identificável, o app insere a linha e registra a ausência anterior. Restaurar remove essa propriedade. O restante do documento é mantido, inclusive alterações posteriores do Roblox.
- O backup .skrejoin.bak é criado antes da primeira modificação de cada arquivo e não é sobrescrito. O valor anterior é guardado por arquivo a cada ciclo de ativação. A restauração usa o original salvo e tem o backup como alternativa. Se o Player migrar de versão, o app registra o original do novo arquivo separadamente e restaura os arquivos ainda presentes.
- A escrita temporária ocorre na mesma pasta. O app confere se o original mudou, troca o arquivo e relê o resultado. Em falha de verificação, tenta reverter quando a própria gravação ainda está presente. Não força uma cópia antiga por cima de uma mudança concorrente.
- A interface usa uma fila de trabalho e bloqueia envios repetidos enquanto processa. A abertura confere o limite no último ponto comum à fila e às reconexões. Não regrava o XML quando o valor já confere. Se houver bloqueio, faz uma tentativa adicional curta e registra falha na Atividade. Nesse caso a abertura prossegue e pode sair sem o limite solicitado.
- O registro de FPS não inclui nome de conta. As preferências do limitador usam schema_version 1 em arquivo separado. Nenhum perfil recebe alteração persistente de FPS.

## Arquivos da entrega

Origem ui/filtro-desconectadas no commit 211731b42cf4f2d163393ce075aa5ed26960539e, já com Heartbeat v2. Branch local feature/fps-global. A versão estável, as dependências e a configuração de build foram mantidas. Não houve publicação, tag nem instalador.

~~~text
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\backup-211731b.zip
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-FPS-Global.zip
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\.git\refs\heads\feature\fps-global
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\docs\FPS-GLOBAL.md
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\features\global_fps.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\features\global_fps_ui.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\app.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\desktop.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\heartbeat\monitor.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\tests\test_global_fps.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\tests\test_global_fps_ui.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\tests\test_external_launcher.py
C:\Users\SnyX\Documents\Codex\2026-12-16\f\outputs\SK-Rejoin-Visual\tests\test_heartbeat_v2.py
~~~

Caminhos previstos no uso normal, com a versão 13 do XML como exemplo. Estes arquivos do Roblox não foram usados nos testes.

~~~text
C:\Users\SnyX\AppData\Local\RejoinDesk\global-fps.json
C:\Users\SnyX\AppData\Local\RejoinDesk\global-fps.json.bak
C:\Users\SnyX\AppData\Local\Roblox\GlobalBasicSettings_13.xml
C:\Users\SnyX\AppData\Local\Roblox\GlobalBasicSettings_13.xml.skrejoin.bak
~~~

## Testes e resultados

Os 24 arquivos de testes passaram na suíte isolada. Após os ajustes finais, foram repetidos os oito arquivos de teste relacionados a FPS, interface, fila, Heartbeat, otimização, reconexão, preferências e atualizações. Passaram novamente.

- Os 12 casos finais de XML e preferências cobrem validação, preservação byte a byte, ausência e duplicação da propriedade, arquivo inexistente ou corrompido, backup único, somente leitura, bloqueio, restauração por backup, falha de verificação, versões distintas, concorrência e persistência.
- A janela nativa foi exercitada nos oito temas com efeitos ligados e desligados. Foram verificados campo vazio, rejeição de caracteres, cancelamento abaixo de 10, alteração por Enter, aviso com processo simulado, desativação e botão de restaurar.
- A fila simulada regravou o original antes de cada uma de duas aberturas para conferir a reaplicação. Uma reconexão com gravação bloqueada chegou à rotina simulada de abertura e gerou evento de falha.
- Passaram os testes de FPS antigo em instalação fictícia, perfil, Otimizar, BLOCK ACC, reconexão, Heartbeat com 1, 10 e 100 contas, montagem local do status do Discord e validação de atualização. Não houve envio real ao Discord, instalação de atualização ou sessão real do jogo.
- Uma execução preliminar do teste visual importou o módulo de contas antes de redirecionar a pasta temporária. A verificação de isolamento interrompeu o teste antes de qualquer acesso ao XML do Roblox. A inicialização de app.py nessa execução pôde regravar a chave local existente do próprio SK Rejoin. A ordem foi corrigida e a suíte foi repetida em isolamento.

## Roteiro manual para o PC

1. Encerre a edição anterior do SK Rejoin pela bandeja. Na pasta da source, execute python app.py com o ambiente Python já configurado. Não use um executável antigo para validar esta mudança.
2. Abra Configurações → Roblox. Anote o caminho e o valor original. Se não existir um XML do Player, abra o Roblox uma vez, feche-o e retorne à seção.
3. Escolha uma conta cujo perfil não imponha menos de 60 FPS e confira se a janela antiga e Otimizar não têm um teto menor. Isso evita interpretar outro limitador como falha do novo recurso.
4. Digite 20 e ative. Confira Atual no arquivo e Original. Abra uma conta pelo SK Rejoin e observe a taxa em uma cena estável. O objetivo é um teto próximo de 20 se o cliente aceitar o valor.
5. Troque para 60 e pressione Enter. Reinicie manualmente a instância pelo fluxo normal. Confira o XML e a taxa novamente. O PC pode entregar menos de 60.
6. Para testar persistência, feche e abra o SK Rejoin com o limite ligado. Confira se o valor e a opção foram mantidos.
7. Desmarque a opção ou use Restaurar valor original. Confira se o valor anotado voltou e o estado ficou desativado. Se originalmente não existia a linha, ela deve voltar a estar ausente.
8. Em caso de divergência, compare o valor lido com a Atividade e os demais limites antes de concluir que o XML foi ignorado.
