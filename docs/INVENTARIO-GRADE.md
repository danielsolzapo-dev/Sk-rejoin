# Inventário de funções da base 0.15.8

Comparação estática com 68d905d. A presença de um nome não comprova o funcionamento do recurso.

## accounts.py

_atomic_bytes, _decode_vault, _prepare_ticket, _quarantine, _store_auth, _vault_paths, accounts, auth_diagnostics, authenticated, check_launch_auth, consume_json_notice, consume_vault_notice, launch, load_session, network_diagnostic, open_game, protect, read, read_vault, redirect_request, remove_accounts, request_roblox, reserve_multi_instance, save_session, valid_cookie, write, write_vault

## app.py

active_jobs, add, block_enabled, choose_server, close_for_update, collision_action, diagnostic, do_GET, do_POST, execute_unified, finish_discord_add_request, launch_accounts, local, log, log_message, machine_status, main, multi_status, public_state, receive_discord_add_request, record, reply, restore_profiles, run, save_account_profile, save_profiles, server_confirmed, show_request, start_job, startup_sequence, update_visibility, wait_new_pid, watch, watch_once

## bootstrapper.py

download, open_tool, release, select, state

## bridge_commands.py

mark, run, snapshot, submit

## browser_login.py

import_batch, login, parse_credentials

## desktop.py

__init__, _temporary_dialog_closed, account_context, account_selected, action, add_tray, apply, auth_check, bootstrap_action, build_config, build_discord_settings, build_startup, button, change, check, check_startup_update, checked, choose_bootstrapper, choose_companion, choose_optimization_folder, close, connection_details, connection_text, copy, copy_account, diagnostic, dialog, dispatch, done, drain, entry, export_account, filter_accounts, finished, fps_dialog, heartbeat, history, ids, import_dialog, label, launch, load_profile, manual_dialog, optimize, password_dialog, paste, recognize, refresh, refresh_config_nav, refresh_discord_status, refresh_done, rejoin, remove, render, report, request, reset_config_scroll, resize_body, run, save_block_acc, save_discord_settings, save_selected_profile, save_startup, saved, scroll_page, scroll_page_wheel, select_all, select_config_section, set_list_columns, set_startup_accounts, show, show_config, show_optimization, show_search, submit, toggle_compact, toggle_controls, update_scroll_region, updated, updates, validate, worker

## discord_control.py

__init__, _decode_secret, _encode_secret, _notify, _read_config, _request, _run, _run_webhook_only, _save_webhook_message_id, _start, _status_payload, _validate_webhook, account_select, accounts_button, accounts_command, add_button, add_command, allowed, cancel_button, cancel_command, configure, ensure_persistent_panel, finish_add_account_request, load_config, on_ready, on_submit, open_account_picker, panel_allowed, panel_command, publish_status, reconnect_button, reconnect_command, redirect_request, request_account, request_add_account, run_start, save_config, send_accounts, send_status, sequence_button, serve, start_button, start_command, start_saved, state, status, status_button, status_command, stop, webhook_status_loop

## optimization.py

apply, installation, load_flags, restore

## server_picker.py

candidates

## session_export.py

__init__, copy, expire, export_session

## session_export_ui.py

change_mode, close, copy, received, show_export, worker

## startup.py

executable, launch, sequence, set_enabled

## theme.py

_visual_palette, apply, enable_dpi, enter, leave, resolve, scale_for, style_button, walk, windows_theme, work_area

## tray.py

attach, hide, poll, post, stop, update_icon, worker

## ui_controls.py

__getitem__, __init__, __setitem__, _colors, _draw, _hover_in, _hover_out, _invoke, cget, config, invoke, set_palette

## ui_icons.py

points, render_icon

## ui_preferences.py

load, location, save

## ui_refinement.py

__init__, clear_status_message, column_press, column_release, config, fit_columns, horizontal_visibility, init_refinement, install_selection_detail, make_chip, refinement_icons_ready, render_footer, render_refinement, render_update_chip, schedule_fit, select_recent, semantic_state, status_text, style_refinement, summary_text, toggle_theme_mode, transient_status, truncated_cell, update_horizontal

## ui_services.py

change_fps

## ui_text.py

tr

## ui_workspace.py

add_tray_actions, apply_custom_accent, apply_theme, begin_drag, build_ui_sections, calibrate_content_size, choose_theme, close_config, close_profile, close_selected, column_dialog, command_palette, commit, destination_history, drag_select, enter, execute, find_setting, finish, first_run, hide_tooltip, icon_key, icons_ready, init_workspace, install_tooltip, load, load_ui_icons, mapped, mark_config_clean, minimize, move, navigate, navigate_action, notify, persist_columns, persist_ui, poll_windows_theme, preferences_loaded, presentation_error, reconnect_all, refresh_appearance_cards, refresh_icon_rows, render, reset_section, reset_visual_options, rounded_button, row_has_error, row_order, row_tooltip, save, save_visual_options, schedule_remove, select, settings_button, show, show_about, show_banner, show_timeline, sort_by, texts, undo_remove, update, update_footer, validate_destination, value, worker

## update.py

_download_verified, _powershell_script, _read_limited, _remove_legacy_pending, _verify_manifest, confirm_startup, install, manifest, version

## windows.py

close_bound, collect, compact, executable_running, process_stamp, running, same_process
