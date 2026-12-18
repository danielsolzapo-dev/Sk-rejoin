"""Optional local SK Rejoin features."""
NAMES = {
    'internet':'Pausa sem internet', 'causes':'Reconexão por causa',
    'recovery':'Retomada após falha', 'backup':'Backup protegido',
    'privacy':'PIN e privacidade', 'groups':'Grupos', 'library':'Biblioteca de destinos',
    'notes':'Apelidos e notas', 'schedule':'Agendador', 'mini':'Mini janela',
    'undo':'Desfazer e refazer', 'stats':'Estatísticas', 'reports':'Relatórios',
    'resources':'Consumo por instância', 'support':'Pacote de suporte', 'logs':'Rotação de logs',
    'notifications':'Central de notificações', 'outage':'Queda em massa',
    'daily':'Resumo diário', 'alerts':'Alertas do Discord', 'avatars':'Avatares públicos',
    'games':'Nomes e jogos', 'dialogs':'Confirmações personalizadas', 'panel':'Painel e abertura'}
REQUIRES={'causes':['internet'],'schedule':['groups','library'],'undo':['groups','notes'],
          'reports':['stats'],'support':['privacy'],'outage':['internet','notifications'],
          'daily':['stats'],'alerts':['notifications'],'avatars':['privacy'],'games':['privacy']}

