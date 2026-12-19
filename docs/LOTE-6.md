# SK Rejoin · Lote 6

Na pasta da source, com as dependências do projeto instaladas, use `python app.py`.
Feche outra instância do SK Rejoin antes. O uso normal carrega as contas e preferências locais.

## Organizar janelas

Abra Modos → Organizar janelas ou pressione Ctrl+Shift+W no app. Escolha o monitor, o layout e a margem. Salvar solicita a movimentação das janelas identificadas pelo app. As dimensões do modo ativo, do perfil ou do padrão global são limitadas ao espaço disponível. A margem considera a escala do monitor. O próprio jogo pode impor tamanho mínimo. Monitores desconectados e janelas ambíguas exigem nova seleção ou verificação. A opção de reaplicar começa desligada. Desmarque e salve para desativar.

Minimizar todas e Restaurar todas usam comandos do Windows. Restaurar muda o estado da janela, sem recuperar uma disposição antiga.

## Modos

Na barra superior ou na mini janela, abra Modos. Selecione Economia, Equilibrado, Máximo ou um modo criado em Editar modos. Confira a prévia antes de confirmar. Modos → Voltar ao anterior restaura o último conjunto. Com Desfazer ligado, Ctrl+Z e Ctrl+Y também funcionam para as mudanças manuais durante a sessão. Alterações de FPS usam o limitador global existente. É necessário ter um XML válido do Roblox. O valor pode valer apenas na próxima abertura. O tamanho vale nas novas aberturas e ao organizar. Os intervalos valem para os próximos cálculos de reconexão. Os atrasos já agendados e os perfis salvos são preservados.

## Economia automática

Em Configurações → Avançado → Janelas e economia, abra Economia automática. As regras começam desligadas. CPU e RAM usam 60 segundos consecutivos acima do limite. O período por horário aceita atravessar a meia-noite. Basta uma condição para entrar e todas precisam terminar para sair. O modo mantém o Heartbeat atual, sem pausar reconexão ou fechar o jogo. Consulte Atividade e a Central de notificações. Para desligar, desmarque bateria e horário e informe zero nos dois limites. Aguarde a próxima verificação. Enquanto as regras continuarem atendidas, a economia poderá ser reaplicada após uma troca manual.

## Monitor

Na mesma seção, marque Monitor do sistema no rodapé. Clique na leitura para ver instâncias identificadas. A CPU precisa de duas amostras. Disco indica espaço ocupado no volume do sistema. Temperatura depende de sensor compatível e da biblioteca opcional psutil. O rodapé atualiza a cada cinco segundos quando visível. Regras habilitadas podem continuar verificando condições em segundo plano.

## Dados e testes

As preferências ficam em `%LOCALAPPDATA%\RejoinDesk\desktop-modes.json`, esquema 1. O arquivo é criado ao salvar. A configuração de FPS e o modo do Heartbeat mantêm seus mecanismos de persistência originais.

Execute em processos separados para testar com dados fictícios.

```powershell
python tests/test_modes.py
python tests/test_modes_ui.py
python tests/test_extras_window.py
```
