# Configurações do SK Rejoin

Execute `python app.py` na raiz do projeto. Abra Configurações e use Ctrl+F para pesquisar. Enter percorre as correspondências e Esc limpa o campo. As duas interfaces principais usam a mesma janela.

Para voltar à janela de configurações anterior, defina `ENABLED = False` em `sk_settings/window.py` e reinicie. Essa flag interna não altera as preferências salvas. Para validar com perfis temporários, use `python tests/test_settings_ui.py`. A suíte completa roda com `python scripts/run_tests.py`.

## Correspondência com o ZIP visual

UI representa `sk-ui.json`. F representa `features.json` no campo `features.<recurso>.enabled`. FPS representa `global-fps.json`, DC representa `discord-control.json` e HB representa `heartbeat-settings.json`. Os controles consultam as variáveis reais do aplicativo. Os valores da demonstração não são importados.

| Controle de referência | Chave ou destino | Ação real |
|---|---|---|
| close_to_tray | UI.minimizeToTray | minimize → persist_ui |
| first_steps | UI.onboarded | first_run |
| connection_notifications | UI.notifications | notify → persist_ui |
| selected_profiles | Perfil da seleção | toggle_controls |
| restore_reconnect | UI.minimizeToTray e UI.notifications | reset_section em Geral, preserva os perfis |
| pause_without_internet | F.internet | Hub.change |
| reconnect_by_cause | F.causes | Hub.change |
| resume_after_failure | F.recovery | Hub.change |
| protected_backup | F.backup | Hub.change, habilita as ferramentas manuais |
| pin_privacy | F.privacy | Hub.change, disponibiliza proteção e ocultação |
| block_acc | sk-settings.json / blockACC | save_block_acc |
| fps_enabled | FPS.enabled | Section.toggle |
| fps_limit | FPS.value | Section.apply via botão ou Enter, 1 a 9999 |
| restore_fps | Originais do limitador | Section.restore |
| theme | UI.theme | choose_theme, oito cartões |
| custom_hex | Rascunho | preview_hex e seletor |
| apply_custom_hex | UI.customAccent e UI.theme | apply_custom_accent |
| cancel_custom_hex | Valor anterior | draft |
| animations | UI.effectsEnabled | save_visual_options |
| glass | UI.cardsV1.glass | Controle de transparência existente |
| card_shadows | UI.cardsV1.shadow | Controle de sombra existente |
| smooth_transitions | UI.effectsEnabled | Efeitos compartilhados |
| animation_intensity | UI.animationIntensity | Reduzida ou Suave |
| corner_radius | UI.cardsV1.radius | save_cards |
| card_height | UI.cardsV1.density | save_cards |
| font_size | UI.cardsV1.font | save_cards, fonte dos cartões |
| shadow_intensity | UI.cardsV1.shadow | save_cards |
| card_transparency | UI.cardsV1.glass | save_cards |
| background_image | UI.backgroundV1 | Fundo da grade, caminho privado omitido |
| choose_background | UI.backgroundV1 | background → save_cards |
| background_blur | UI.cardsV1.blur | save_cards |
| background_darken | UI.cardsV1.dim | save_cards |
| columns | UI.columns e UI.widths | column_dialog → persist_columns |
| restore_appearance | Preferências visuais | reset_visual_options após confirmação |
| discord_enabled | DC.enabled | save_discord_settings |
| discord_server | DC.guild_id | save_discord_settings |
| discord_user | DC.user_id | save_discord_settings |
| discord_channel | DC.channel_id | save_discord_settings |
| discord_webhook | DC.webhook_cipher | Campo protegido, remoção explícita |
| discord_status | /discord/status | refresh_discord_status |
| discord_token | DC.token_cipher | Campo protegido, vazio mantém o salvo |
| backup_auto | Ausente | Sem controle automático |
| backup_interval | Ausente | Sem agendamento fictício |
| backup_now | F.backup | Hub.export_backup |
| log_enabled | F.logs | Hub.change, rotação de logs |
| log_retention | features.json / settings.logDays | Hub.options_form |
| open_logs | F.logs | Hub.open_logs |
| heartbeat_enabled | HB.new | configure, desligado mantém o Clássico |
| heartbeat_interval | HB.interval | Configurar e testar, 1 a 120 segundos |
| heartbeat_discord | Ausente | F.alerts continua sendo o recurso geral |

## Outros controles preservados

- Geral mantém grupos, biblioteca de destinos, notas, agendador, mini janela, desfazer e refazer, ferramentas de contas, idioma, pasta de dados e atalhos.
- Roblox mantém o estado do Multi Roblox, o BLOCK ACC e a restauração do FPS original.
- Aparência mantém a prévia, o tema automático, os avatares, o cache, os jogos, as confirmações, o painel e os dois comandos de restauração com escopos diferentes.
- Avançado mantém diagnóstico, autenticação, histórico, atualizações, monitoramento, relatórios, consumo quando disponível, suporte, alertas, registros, organização de janelas, modos, economia, monitor do rodapé, conexão e fila.
- O Discord continua exigindo Salvar e conectar. O modo privado mascara os identificadores sem mudar seus valores. O token e o webhook permanecem ocultos.
- Otimizar continua em sua janela própria. Os diálogos auxiliares mantêm os fluxos originais.
