# SK Rejoin · Lote 7

Com as dependências do projeto já instaladas, feche outra instância e execute `python app.py` na pasta da source. O uso normal carrega as preferências, contas e monitoramentos locais. Para simular, use os testes ao fim deste guia.

## Alertas

Em Configurações → Geral → Contas · alertas, sessões e pesquisa, escolha se quer exibir a fila e a busca avançada. Ambas começam ligadas. A barra no topo de Contas mostra a primeira pendência. Clique em Precisa de atenção para ver as demais. O número na aba corresponde às contas com alertas ativos. Cada conta aparece com o motivo de maior prioridade. Ignorar 1 h silencia aquela conta. Também é possível abrir a lista em Recursos.

O monitor considera sessão recusada, pareamento inválido, conflito de servidor, erros repetidos e ausência prolongada de sinal com monitoramento ou processo ativo. Uma conta simplesmente desconectada não recebe alerta por ausência de sinal.

## Sessões

As opções de consulta diária e na abertura começam desligadas. O horário inicial sugerido é 09:00 e o intervalo é de 15 segundos entre contas. Recursos → Verificar sessões executa uma consulta manual com confirmação. O app precisa estar em execução. A consulta usa apenas a identidade da conta previamente vinculada. Uma recusa HTTP 401 gera alerta. Falha de rede, resposta ambígua ou limitação do serviço não comprovam expiração. O sistema não prevê a data de expiração. A nova vinculação invalida resultados anteriores.

## Verificador de contas

Em Utilitários ou Recursos → Verificador de contas, confira a lista. A observação dos 30 dias começa com a primeira leitura local. Uma conexão observada encerra a condição de nunca conectada. Nomes iguais podem indicar cadastros distintos. Mesclar dados preenche somente apelido, notas, etiqueta e grupo ausentes e preserva as duas contas. Use Desfazer última edição de organização enquanto não houver alterações posteriores. Remover exige confirmação e permite cancelar durante seis segundos.

Destino permite alterar apenas o Place ID salvo, com prévia e desfazer específico. Aguarde a fila terminar. Com reconexão ativa, revise o destino pelo editor original de perfil. As edições feitas diretamente no editor original continuam seguindo o comportamento dele.

## Pesquisa

Combine termos como `grupo:"Farm BR" favorita:sim online>2h`. Outros exemplos são `status:erro`, `sem:apelido`, `sem:grupo`, `sem:destino` e `ping>100`. O ping exige um dado numérico real. O tempo do Heartbeat não mede latência. Clique em um chip para removê-lo. Visões salva o texto da pesquisa e permite limpar ou excluir pesquisas. Ctrl+K abre as visões salvas. Os filtros externos de grupo, status e favoritos são limpos ao carregar uma visão.

## Lista CSV ou TXT

Em Recursos → Exportar e importar lista, escolha o formato e a opção de ocultar usuários e IDs, ligada por padrão. A exportação inclui todas as linhas que passam pelos filtros. CSV usa ponto e vírgula e TXT usa tabulação. Ambos usam UTF-8. Revise os textos livres antes de compartilhar. Há proteção para campos de credenciais, padrões sensíveis e fórmulas, mas textos livres podem conter informações pessoais.

Mantenha o cabeçalho e a coluna Referência. Edite Apelido, Grupo e Notas. Grupo novo cria um grupo local. Um campo vazio apaga o conteúdo correspondente. O marcador [omitido] conserva o original. A prévia mostra o antes e o depois. Só confirme se estiver correto. Referências desconhecidas ou repetidas cancelam o lote. A importação usa referências aleatórias do mesmo perfil local. Nenhuma coluna importa contas ou autenticação. A planilha e as ferramentas de edição ficam indisponíveis em Modo Privacidade.

As opções, visões, referências e indicadores locais ficam em `%LOCALAPPDATA%\RejoinDesk\account-tools.json`, esquema 1. As alterações confirmadas de grupos e notas usam o armazenamento já existente.

## Testes isolados

```powershell
python tests/test_account_tools.py
python tests/test_account_tools_ui.py
python tests/test_extras_window.py
```
