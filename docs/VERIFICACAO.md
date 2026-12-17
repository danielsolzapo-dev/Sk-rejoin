# Verificação da interface

A base é a edição Python/Tk 0.15.8. Não foram modificados o serviço de contas, a API, o monitor de sessão, os arquivos de dependências ou o processo de build. A verificação estática identificou 367 nomes de funções por módulo na raiz do projeto, sem remoção de nomes. Isso não substitui testes de integração.

## Cobertura

- test_ui_tokens.py verifica contraste, dimensões de ícones e persistência isolada.
- test_ui_workspace.py verifica navegação, temas, seleção de contas, ordem, 100 linhas e desfazer. Esse teste legado escreve dados de exemplo na área de transferência.
- test_visual.py verifica filtragem, seleção oculta, colunas, cópia e rolagem da configuração. Também substitui o conteúdo da área de transferência.
- test_ui_refinement.py verifica estados, rodapé, destinos, encaixe de colunas e escala de 100%, 125%, 150% e 200% em claro e escuro.
- test_deck.py verifica favoritos, arraste, seleção múltipla, três modos, oito temas, HEX curto e abertura das janelas com serviços simulados. Testa a apresentação de diagnóstico, histórico, Heartbeat, atualizações, colunas, paleta de comandos, guia, detalhes, FPS, configurações e perfil.
- Capturas reais de janelas Tk com dados de exemplo em docs/visual-violeta. As telas de referência são ilustrações, sem garantia de correspondência pixel a pixel.

## Diferenças e limites

O serviço não fornece na tabela o conjunto de imagens, país e ping usado na arte. A apresentação usa iniciais, paisagem desenhada, Place ID, identificador curto do servidor e gráfico das últimas 60 amostras de conexões. O gráfico aguarda duas amostras. O tempo de sinal não é interpretado como ping.

O título, a janela de configurações, a posição da barra de ações e os diálogos seguem os componentes nativos existentes. O painel lateral permanece integrado ao layout. O efeito de transparência usa mistura de cores, sem vidro nativo. Não foram reproduzidas todas as animações da proposta.

Não foram testados com serviços reais o login, o lançamento de jogos, os comandos de reconexão, Heartbeat em partida, Discord, a bandeja, atualização, instalação, alteração de inicialização ou operações sobre dados de contas. Não houve publicação de release.
