# Integração visual SK Rejoin 03 sobre a versão 0.15.4

## Base e escopo

A base é exclusivamente a tag estável `v0.15.4` (commit `3c7613f`). A branch de trabalho foi criada desse commit; a branch de backup mantém a mesma árvore original.

O ZIP `SK-Rejoin-03-Source.zip` contém uma prévia WPF autônoma. O próprio LEIA-ME descreve cartões, perfis temporários e conexões simuladas. Esses comportamentos de demonstração não foram transplantados. Foram aproveitados somente a direção visual, a paleta, a hierarquia da barra lateral e a seleção de temas.

## Mapa de interface

| Área | Antes (0.15.4) | Depois (SK Rejoin 03) | Comportamento preservado |
|---|---|---|---|
| Navegação principal | Barra horizontal no topo | Barra lateral vertical com seis destinos | Contas, Diagnóstico, Atividade, Atualizações, Configurações e Sobre continuam chamando as mesmas ações |
| Identidade | Cores Dark Premium / Classic / Midnight Aurora | Identidade Violeta e seis amostras rápidas | Tema é visual; não altera contas, perfis ou serviço |
| Temas | Três paletas | Violeta, Azul, Menta, Rosa, Preto e Branco | Preferência continua em `sk-ui.json` |
| Cor customizada | Não disponível | Campo HEX em Configurações → Aparência | Salva somente em preferências visuais |
| Janela principal | 784 × 420 como tamanho solicitado | Janela ampliada, limitada pela área útil e DPI do monitor | Tabela, seleção, filtros e painel de detalhes continuam presentes |
| Contas | Métricas, Treeview, busca, filtro, colunas e detalhes | Mesma estrutura funcional com nova moldura visual e navegação lateral | Nenhuma operação de conta foi substituída por simulação |
| Perfil / reconexão | Janela própria | Mantida | Limites, FPS, dimensões, tentativas, salvar, pausar, cancelar e reconectar continuam ligados ao serviço |
| Configurações | Janela e seções existentes | Mantidas, com nova seleção de paleta e cor HEX | Inicialização, desempenho, BLOCK ACC, WebLauncher e Discord preservados |
| Rodapé e feedback | Chips e avisos da UI refinada | Mantidos dentro da área de conteúdo | Diagnóstico, atualização e status continuam usando dados recebidos |
| Menus e atalhos | Menus Contas, Utilitários e Exibir | Mantidos | Atalhos e comandos não foram removidos |
| Bandeja | Mostrar / encerrar e minimizar | Mantida | Ciclo de vida do aplicativo não foi alterado |

## Superfícies e ações preservadas

- **Contas:** adicionar por login manual, User:Pass ou cookies; remover com desfazer; selecionar uma ou várias; pesquisar e filtrar; ordenar e ajustar colunas; copiar usuário/ID; exportar sessão; abrir detalhes; informar Place ID; entrar e reconectar.
- **Perfil:** tempo sem sinal, tentativas, destinos individuais, limite de instâncias, dimensões, FPS, salvar, ativar, pausar e cancelar.
- **Configurações:** Geral, Reconexão, Aparência e opções avançadas; inicialização do Windows, WebLauncher, desempenho, BLOCK ACC e painel do Discord.
- **Utilitários:** Heartbeat, autenticação, diagnóstico, FPS, histórico/atividade, atualizações e detalhes da conexão.
- **Integrações:** serviço local, navegador de login oficial, bandeja, Discord, atualizador assinado e script Heartbeat.

## Limites deliberados

O protótipo WPF do ZIP usa contas fictícias, conexões simuladas e ações de demonstração. Não foram copiados esses dados nem os métodos de simulação. A interface real continua apresentando estados recebidos do serviço local e acionando os endpoints existentes.

A tabela real foi mantida em vez de substituída pelos cartões fictícios do protótipo, para preservar seleção múltipla, ordenação, colunas, filtros, copiar/exportar, menu de contexto e atualização diferencial.

## Testes

A suíte Windows do workflow `.github/workflows/release.yml` continua sendo a validação de referência: compilação, contratos de Heartbeat, autenticação, cofre, reconexão, sessão, integração externa, interface, captura visual e empacotamento PyInstaller. O teste de UI foi ampliado para validar as seis paletas, a barra lateral e a cor personalizada.

## Validação final da versão 0.15.8

- Base validada: tag estável `v0.15.4`, sem recuperar a linha 0.15.7.
- Testes automatizados: compilação Python, compilação Heartbeat/Luau, contratos de sessão/autenticação/cofre/reconexão/integrações, tokens visuais, refinamento da UI, workspace, visual e atualização — todos aprovados no Windows CI.
- Capturas antes/depois geradas com sucesso em 100% e 150% de escala.
- Build Windows PyInstaller concluído; artefato `RejoinDesk-Windows` gerado.
- As ações de demonstração da prévia WPF não foram incorporadas.
