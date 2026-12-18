# SK Rejoin • versão de teste dos 24 recursos

A base é a edição nativa Python/Tkinter 0.15.8, branch feature/24-recursos, a partir de 72ae32e. Não houve atualização de dependências ou configuração de build. Use o ambiente Windows com as dependências de requirements.txt e execute python app.py na raiz. Feche outra instância antes de usar a mesma porta. A execução normal usa os perfis locais e pode reativar monitoramento configurado anteriormente. Para ensaios isolados, use os testes abaixo.

Em perfis novos, apenas os avatares começam ligados. O app respeita a opção salva nos perfis existentes. Em Configurações, marque a opção desejada e confirme as dependências quando solicitado. Abra as ferramentas em Utilitários → Recursos ou no cabeçalho. Os arquivos abaixo ficam em %LOCALAPPDATA%\RejoinDesk. Os interruptores, a organização e os ajustes ficam em features.json, com versão e cópia .bak. Os nomes entre parênteses identificam arquivos em features/.

## Lote 1 • Geral

2. Pausa sem internet (internet.py). Verifica dois destinos e aguarda duas leituras para mudar de estado. Retomada escalonada.
1. Reconexão por causa (causes.py). Usa a pausa, sinais do processo e Heartbeat. O reconhecimento por logs requer um arquivo recente identificável por PID. Não identifica todas as quedas.
3. Retomada após falha (recovery.py). state_snapshot.json registra IDs. O diálogo recupera monitoramento a partir dos perfis locais. Reabrir é opcional. A fila anterior não é reexecutada automaticamente.
4. Backup protegido (backup.py). Exportar e restaurar .skrbackup com senha. Perfis por ID, ajustes, ordem e organização. Notas são opcionais. Não guarde segredos nelas. Sessões e credenciais não são exportadas. Mescla perfis, permite substituir a organização e salva antes-de-restaurar.skrbackup. Não recupera login. Reinicie após importar.
5. PIN e privacidade (privacy.py). Configure em Recursos. Ctrl+Shift+P alterna a máscara. O bloqueio protege a interface local. Não criptografa os arquivos existentes. Guarde o PIN e a senha de backup em local seguro.

## Lote 2 • Geral

6. Grupos (groups.py). Crie grupos coloridos, atribua contas e filtre no cabeçalho. A navegação usa filtros, sem seções recolhíveis por grupo.
7. Biblioteca (library.py). Salve e escolha destinos no painel ou pela paleta Ctrl+K.
8. Apelido e notas (notes.py). Selecione uma conta para editar e pesquisar. A apresentação varia conforme o modo.
9. Agendador (schedule.py). Escolha ação, contas ou grupo, dias e horário local. Requer o app aberto. A tolerância na reabertura é opcional.
10. Mini janela (mini.py). Ctrl+M abre a janela flutuante.
11. Desfazer e refazer (undo.py). Ctrl+Z e Ctrl+Y para organização e ajustes visuais nesta sessão. Não revertem ações já executadas no Roblox.

## Lote 3 • Avançado

12. Estatísticas (stats.py). Abra Estatísticas no cabeçalho ou em Recursos. A janela usa stats.db com tempo monitorado, sessões e eventos. O histórico começa com a coleta ativada.
13. Relatórios (reports.py). Exporte o período selecionado em CSV ou TXT a partir de Estatísticas.
14. Consumo por instância (resources.py). Requer psutil opcional e um processo identificado. Sem a biblioteca, a opção fica oculta.
15. Pacote de suporte (support.py). Confira a prévia e escolha onde salvar o ZIP. Revise os arquivos antes de compartilhar.
16. Rotação de logs (logs.py). Ajuste tamanho, quantidade e retenção em Preferências de alertas e registros. O arquivo logs/events.log guarda categorias de eventos.

## Lote 4 • Avançado

17. Central de notificações (notifications.py). Abra o contador para revisar avisos e configurar silêncio. Usa notices.json.
18. Queda em massa (outage.py). Ajuste mínimo e percentual em Preferências de alertas e registros.
19. Resumo diário (daily.py). Configure o horário do webhook e o mascaramento. O comando /relatorio requer o bot autorizado e o registro de comandos. Reinicie o bot após ativar.
20. Alertas do Discord (alerts.py). Configure tipos, silêncio e intervalo. O envio de teste usa o webhook real após confirmação.

## Lote 5 • Aparência

21. Avatares (avatars.py e media.py). Em Configurações → Aparência → Imagens e interface, use “Mostrar avatar real do Roblox”. A Grade, a Lista e o Compacto mostram a cabeça. Selecione uma conta para ver a skin no painel. As consultas usam somente IDs públicos das contas visíveis e da seleção individual com painel aberto. O Modo Privacidade oculta as imagens e mantém as iniciais. A mesma alternativa aparece se faltar Pillow ou a miniatura estiver indisponível. Os PNGs em cache/avatars valem por 24 horas. Para apagar os arquivos sem baixá-los de novo, desligue a opção antes de clicar em “Limpar cache de avatares”.
22. Nomes e jogos (games.py). Cache local em cache, com ícones em cache/games. Depende dos serviços públicos do Roblox.
23. Confirmações (dialogs.py). Em desktop.py, troca de perfil com edição pendente, remoção de contas e atualização/reparo. Em ui_workspace.py, HEX inválido, Sobre, fechamento de clientes, restauração da aparência e descarte de edições em Configurações e Perfil. Em app.py, solicitação do Discord. Erros de porta e inicialização anteriores à interface continuam nativos. Há alternativa nativa se o diálogo falhar.
24. Painel e abertura (panel.py). Ctrl+B ou setas para recolher. Recolhimento automático abaixo de 1000 px. A abertura usa progresso condicional durante a construção da janela.

## Validação e pendências

- python tests/test_features.py passou nos 15 casos da primeira rodada corrigida. Inclui armazenamento, causas, internet, recuperação, backup adulterado e senha incorreta, PIN, organização, agendamento, histórico, métricas, suporte, logs, avisos e mídia simulada.
- python tests/test_reconnect.py passou com serviço local e perfis fictícios. O teste acompanha as quatro seções atuais e a janela separada de otimização.
- python tests/test_extras_window.py passou antes dos últimos ajustes de menu, privacidade, carregamento de imagens e inicialização. Foram 110 contas fictícias, oito temas, efeitos ligados e desligados, grade, lista e compacto. Janelas auxiliares foram abertas em uma rodada. Não houve verificação manual de cada combinação.
- python tests/test_feature_rules.py passou em cinco casos adicionais de política e esquema de backup.
- python tests/test_features_startup.py foi escrito e ainda não foi executado. Repetir a suíte completa na versão final. A revisão automática impediu a última rodada de janelas.
- Faltam testes com serviços externos, queda física da conexão, encerramento forçado, múltiplos monitores, CPU/RAM com psutil, Excel, restauração de ponta a ponta, atalhos e diálogos em todos os temas, auditoria de privacidade em todas as telas e comparação de tempo de abertura. Não há certificação de ausência de regressões. Não houve publicação.
