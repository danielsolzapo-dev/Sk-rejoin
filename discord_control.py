"""Discord slash-command bridge for the local SK Rejoin instance."""
import asyncio
import base64
from datetime import datetime, timezone
import hashlib
import json
import re
import threading
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener, urlopen

import accounts

CONFIG_PATH = accounts.ROOT / 'discord-control.json'
USERNAME = re.compile(r'[A-Za-z0-9_]{3,20}\Z')
WEBHOOK_PATH = re.compile(r'/api/webhooks/\d+/[A-Za-z0-9._-]+/?\Z')


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _decode_secret(value):
    if not value:
        return ''
    try:
        return accounts.protect(base64.b64decode(value, validate=True), True).decode('utf-8')
    except Exception:
        raise ValueError('Uma chave salva do Discord não pôde ser aberta neste usuário do Windows.') from None


def _encode_secret(value):
    if not value:
        return ''
    try:
        return base64.b64encode(accounts.protect(value.encode('utf-8'))).decode('ascii')
    except Exception:
        raise ValueError('O Windows não conseguiu proteger a chave do Discord.') from None


def _read_config():
    value = accounts.read(CONFIG_PATH, {})
    if not isinstance(value, dict):
        raise ValueError('A configuração do Discord está inválida.')
    return value


def load_config():
    value = _read_config()
    enabled = value.get('enabled') is True
    guild_id = str(value.get('guild_id', ''))
    user_id = str(value.get('user_id', ''))
    channel_id = str(value.get('channel_id', ''))
    panel_message_id = str(value.get('panel_message_id', ''))
    webhook_message_id = str(value.get('webhook_message_id', ''))
    if webhook_message_id and not re.fullmatch(r'\d{5,25}', webhook_message_id):
        raise ValueError('O ID da mensagem de status do Discord está inválido.')
    token = _decode_secret(value.get('token_cipher', ''))
    webhook_url = _validate_webhook(_decode_secret(value.get('webhook_cipher', '')))
    if enabled and (not token or not re.fullmatch(r'\d{5,25}', guild_id)
                    or not re.fullmatch(r'\d{5,25}', user_id)):
        raise ValueError('A configuração salva do Discord está incompleta. Revise servidor, usuário e token.')
    return {'enabled': enabled, 'guild_id': guild_id, 'user_id': user_id,
            'channel_id': channel_id, 'panel_message_id': panel_message_id,
            'webhook_message_id': webhook_message_id,
            'token': token, 'webhook_url': webhook_url}


def _validate_webhook(value):
    if not value:
        return ''
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
    except ValueError:
        raise ValueError('URL de webhook inválido.') from None
    if (parsed.scheme != 'https' or hostname not in ('discord.com', 'discordapp.com')
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or not WEBHOOK_PATH.fullmatch(parsed.path)):
        raise ValueError('Use um webhook HTTPS do Discord válido.')
    return value


def save_config(data):
    if not isinstance(data, dict):
        raise ValueError('Configuração do Discord inválida.')
    previous = _read_config()
    token = str(data.get('token', '')).strip()
    webhook = '' if data.get('clear_webhook') is True else str(data.get('webhook_url', '')).strip()
    if len(token) > 200 or len(webhook) > 500:
        raise ValueError('Uma configuração do Discord ultrapassa o limite permitido.')
    if not token:
        token = _decode_secret(previous.get('token_cipher', ''))
    if not webhook and data.get('clear_webhook') is not True:
        webhook = _decode_secret(previous.get('webhook_cipher', ''))
    enabled = data.get('enabled') is True
    guild_id = str(data.get('guild_id', '')).strip()
    user_id = str(data.get('user_id', '')).strip()
    channel_id = str(data.get('channel_id', '')).strip()
    if enabled:
        if not token or not re.fullmatch(r'\d{5,25}', guild_id) or not re.fullmatch(r'\d{5,25}', user_id):
            raise ValueError('Para ativar, informe o token do bot, o ID do servidor e seu ID de usuário Discord.')
    if channel_id and not re.fullmatch(r'\d{5,25}', channel_id):
        raise ValueError('Informe um ID de canal Discord válido ou deixe o campo vazio.')
    webhook = _validate_webhook(webhook)
    same_panel_channel = channel_id == str(previous.get('channel_id', ''))
    same_webhook = webhook == _decode_secret(previous.get('webhook_cipher', ''))
    value = {
        'enabled': enabled,
        'guild_id': guild_id,
        'user_id': user_id,
        'channel_id': channel_id,
        'panel_message_id': str(previous.get('panel_message_id', '')) if same_panel_channel else '',
        'webhook_message_id': str(previous.get('webhook_message_id', '')) if same_webhook else '',
        'token_cipher': _encode_secret(token),
        'webhook_cipher': _encode_secret(webhook),
    }
    accounts.write(CONFIG_PATH, value)
    return {**value, 'token': token, 'webhook_url': webhook}


class DiscordController:
    def __init__(self, port, admin_key, state_provider, add_account_request):
        self.port = int(port)
        self.admin_key = admin_key
        self.state_provider = state_provider
        self.add_account_request = add_account_request
        self._lock = threading.RLock()
        self._thread = None
        self._loop = None
        self._client = None
        self._status = 'Desconectado'
        self._config = None
        self._account_request_pending = False
        self._webhook_lock = threading.Lock()
        self._webhook_signature = None
        self._stop_event = threading.Event()

    def status(self):
        with self._lock:
            active = bool(self._config and (self._config.get('enabled') or self._config.get('webhook_url')))
            return {'status': self._status, 'enabled': active}

    def request_add_account(self, username):
        with self._lock:
            if self._account_request_pending:
                return False
            self._account_request_pending = True
        try:
            self.add_account_request(username)
        except Exception:
            self.finish_add_account_request()
            raise
        return True

    def finish_add_account_request(self):
        with self._lock:
            self._account_request_pending = False

    def start_saved(self):
        try:
            config = load_config()
        except (ValueError, OSError) as error:
            with self._lock:
                self._status = str(error)
            return
        with self._lock:
            self._config = config
            self._status = 'Desativado' if not config['enabled'] else 'Conectando ao Discord…'
        if config['enabled'] or config.get('webhook_url'):
            self._start(config)

    def configure(self, data):
        config = save_config(data)
        self.stop()
        with self._lock:
            self._config = config
            self._status = 'Desativado' if not config['enabled'] else 'Conectando ao Discord…'
            self._webhook_signature = None
        if config['enabled'] or config.get('webhook_url'):
            self._start(config)
        return self.status()

    def stop(self):
        self._stop_event.set()
        with self._lock:
            loop, client, thread = self._loop, self._client, self._thread
        if loop and client and loop.is_running():
            try:
                asyncio.run_coroutine_threadsafe(client.close(), loop).result(timeout=6)
            except Exception:
                pass
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=6)
        with self._lock:
            self._loop = self._client = self._thread = None
            if not (self._config and self._config.get('enabled')):
                self._status = 'Desativado'

    def _start(self, config):
        if not config.get('enabled') or not config.get('token'):
            if config.get('webhook_url'):
                self._stop_event = threading.Event()
                thread = threading.Thread(target=self._run_webhook_only, args=(dict(config),),
                                          name='SK-Rejoin-Webhook-Status', daemon=True)
                with self._lock:
                    self._thread = thread
                    self._status = 'Publicando cartão de status no Discord…'
                thread.start()
                return
            with self._lock:
                self._status = ('Token do bot não configurado.' if config.get('enabled')
                                else 'Desativado')
            return
        self._stop_event = threading.Event()
        thread = threading.Thread(target=self._run, args=(dict(config),), name='SK-Rejoin-Discord', daemon=True)
        with self._lock:
            self._thread = thread
            self._status = 'Conectando ao Discord…'
        thread.start()

    def _run_webhook_only(self, config):
        while not self._stop_event.is_set():
            self.publish_status(config)
            if self._stop_event.wait(15):
                break
        with self._lock:
            if self._thread is threading.current_thread():
                self._thread = None
                self._status = 'Desativado'

    def _request(self, path, payload):
        request = Request(
            f'http://127.0.0.1:{self.port}{path}',
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'X-Rejoin-Key': self.admin_key},
            method='POST',
        )
        try:
            with build_opener(ProxyHandler({})).open(request, timeout=8) as response:
                value = json.loads(response.read(900001).decode('utf-8'))
        except HTTPError as error:
            try:
                value = json.loads(error.read(65536).decode('utf-8'))
            except (ValueError, UnicodeError):
                raise ValueError('O app recusou a solicitação.') from None
            if not isinstance(value, dict):
                raise ValueError('O app recusou a solicitação.') from None
            raise ValueError(value.get('error', 'O app recusou a solicitação.')) from None
        except (URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError):
            raise ValueError('Não foi possível conectar ao SK Rejoin neste PC.') from None
        if not isinstance(value, dict):
            raise ValueError('Resposta inválida do SK Rejoin.')
        return value

    def _notify(self, config, message):
        webhook = config.get('webhook_url', '')
        if not webhook:
            return
        data = json.dumps({'content': message[:1800], 'allowed_mentions': {'parse': []}}).encode('utf-8')
        request = Request(webhook, data=data, headers={'Content-Type': 'application/json'}, method='POST')
        try:
            with build_opener(_NoRedirect()).open(request, timeout=5):
                pass
        except (HTTPError, URLError, TimeoutError, OSError):
            pass

    @staticmethod
    def _status_payload(value):
        rows = [row for row in value.get('accounts', []) if isinstance(row, dict)]
        active = sum(row.get('age') is not None and row.get('age', 10**9) < 20 for row in rows)
        errors = sum(bool(row.get('errorCode')) for row in rows)
        visibility = str(value.get('appVisibility') or 'Estado indisponível')[:180]
        startup = str(value.get('startupStatus') or 'Nenhuma sequência recente')[:180]
        waiting = max(0, int(value.get('waiting') or 0))
        monitoring = max(0, int(value.get('rejoin') or 0))
        version = str(value.get('version') or '—')[:32]
        color = 0xF16B78 if errors else 0x35D69A if active else 0x7657FF
        embed = {
            'title': f'SK Rejoin · v{version}',
            'description': f"{'🟢' if active else '🟡'} **{visibility}**",
            'color': color,
            'thumbnail': {'url': f'https://raw.githubusercontent.com/danielsolzapo-dev/Sk-rejoin/v{version}/artwork/sk-rejoin.png'},
            'fields': [
                {'name': 'Contas', 'value': f"{len(rows)} salvas · {active} ativas", 'inline': True},
                {'name': 'Fila', 'value': str(waiting), 'inline': True},
                {'name': 'Monitoramentos', 'value': str(monitoring), 'inline': True},
                {'name': 'Inicialização', 'value': startup, 'inline': False},
            ],
            'footer': {'text': 'SK Rejoin · status deste computador'},
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }
        if errors:
            embed['fields'].insert(3, {'name': 'Erros ativos', 'value': str(errors), 'inline': True})
        signature = json.dumps({key: value for key, value in embed.items() if key != 'timestamp'},
                               ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        return {'embeds': [embed], 'allowed_mentions': {'parse': []}}, hashlib.sha256(signature.encode()).hexdigest()

    def _save_webhook_message_id(self, message_id, expected_webhook):
        stored = _read_config()
        if _decode_secret(stored.get('webhook_cipher', '')) != expected_webhook:
            return False
        stored['webhook_message_id'] = str(message_id)
        accounts.write(CONFIG_PATH, stored)
        return True

    def publish_status(self, config):
        """Create one webhook embed and edit that message only when status changes."""
        webhook = config.get('webhook_url', '')
        if not webhook:
            return
        try:
            payload, signature = self._status_payload(self.state_provider())
        except Exception:
            return
        with self._webhook_lock:
            if signature == self._webhook_signature:
                return
            message_id = str(config.get('webhook_message_id', ''))
            base = webhook.rstrip('/')
            url = f'{base}/messages/{message_id}' if message_id.isdigit() else base + '?wait=true'
            method = 'PATCH' if message_id.isdigit() else 'POST'
            data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            request = Request(url, data=data, headers={'Content-Type': 'application/json'}, method=method)
            try:
                with build_opener(_NoRedirect()).open(request, timeout=8) as response:
                    result = json.loads(response.read(65536).decode('utf-8')) if method == 'POST' else {}
                if method == 'POST':
                    created_id = str(result.get('id', '')) if isinstance(result, dict) else ''
                    if not created_id.isdigit():
                        return
                    config['webhook_message_id'] = created_id
                    self._save_webhook_message_id(created_id, webhook)
                self._webhook_signature = signature
            except HTTPError as error:
                # If the stored card was deleted in Discord, recreate it on the next pass.
                if method == 'PATCH' and error.code == 404:
                    config['webhook_message_id'] = ''
                    try:
                        self._save_webhook_message_id('', webhook)
                    except Exception:
                        pass
            except (URLError, TimeoutError, OSError, UnicodeError, ValueError):
                pass

    def _run(self, config):
        try:
            import discord
            from discord import app_commands
        except ImportError:
            with self._lock:
                self._status = 'Componente Discord ausente. Reinstale o SK Rejoin.'
            return

        controller = self
        guild = discord.Object(id=int(config['guild_id']))
        client = discord.Client(intents=discord.Intents(guilds=True))
        tree = app_commands.CommandTree(client)
        panel_lock = asyncio.Lock()
        status_task = None
        with self._lock:
            self._client = client

        async def allowed(interaction):
            if interaction.guild_id != int(config['guild_id']) or interaction.user.id != int(config['user_id']):
                if not interaction.response.is_done():
                    await interaction.response.send_message('Você não está autorizado a controlar este SK Rejoin.', ephemeral=True)
                return False
            return True

        async def panel_allowed(interaction, persistent=False):
            if not await allowed(interaction):
                return False
            channel_id = config.get('channel_id')
            if persistent:
                message_id = str(config.get('panel_message_id', ''))
                if not channel_id or not message_id.isdigit() or str(interaction.channel_id) != channel_id \
                        or str(getattr(interaction.message, 'id', '')) != message_id:
                    if not interaction.response.is_done():
                        await interaction.response.send_message(
                            'Este painel não está mais ativo. Use `/painel` no canal configurado.', ephemeral=True)
                    return False
            if channel_id and interaction.channel_id != int(channel_id):
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        'Use o painel no canal Discord configurado.', ephemeral=True)
                return False
            return True

        async def state():
            return await asyncio.to_thread(controller.state_provider)

        async def send_status(interaction):
            if not await allowed(interaction):
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                value = await state()
                text = (f"**SK Rejoin v{value.get('version', '—')}**\n"
                        f"Estado: {value.get('appVisibility', '—')}\n"
                        f"Contas: {len(value.get('accounts', []))} · Fila: {value.get('waiting', 0)} · "
                        f"Monitoramentos configurados: {value.get('rejoin', 0)}\n"
                        f"{value.get('startupStatus', '')}")
                await interaction.followup.send(text[:1900], ephemeral=True)
            except ValueError as error:
                await interaction.followup.send(str(error), ephemeral=True)
            except Exception:
                await interaction.followup.send('Não foi possível consultar o estado do SK Rejoin.', ephemeral=True)

        async def send_accounts(interaction):
            if not await allowed(interaction):
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                value = await state()
                rows = value.get('accounts', [])
                lines = [f"• **{row.get('username', 'Conta')}** — {row.get('connection', row.get('status', 'Sem estado'))}"
                         for row in rows[:25] if isinstance(row, dict)]
                if len(rows) > 25:
                    lines.append(f"… e mais {len(rows) - 25} conta(s)")
                await interaction.followup.send(('**Contas deste PC**\n' + '\n'.join(lines))[:1900] if lines else 'Nenhuma conta cadastrada neste PC.', ephemeral=True)
            except ValueError as error:
                await interaction.followup.send(str(error), ephemeral=True)
            except Exception:
                await interaction.followup.send('Não foi possível listar as contas deste PC.', ephemeral=True)

        async def run_start(interaction, username=None, reconnect=False):
            if not await allowed(interaction):
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                if username:
                    usernames = [username] if isinstance(username, str) else list(username)
                    if not usernames or len(usernames) > 25 or any(not isinstance(name, str) or not USERNAME.fullmatch(name) for name in usernames):
                        raise ValueError('Selecione até 25 contas válidas.')
                    value = await state()
                    rows_by_name = {item.get('username', '').casefold(): item for item in value.get('accounts', [])
                                    if isinstance(item, dict) and isinstance(item.get('username'), str)}
                    rows = [rows_by_name.get(name.casefold()) for name in usernames]
                    if any(row is None for row in rows):
                        raise ValueError('Uma ou mais contas selecionadas não estão mais cadastradas neste PC.')
                    places = []
                    for row in rows:
                        profile = row.get('profile') if isinstance(row.get('profile'), dict) else {}
                        place = profile.get('place') if 'place' in profile else row.get('place')
                        if type(place) is not int or place <= 0:
                            raise ValueError(f'Salve um Place ID no perfil de {row["username"]} antes de iniciar pelo Discord.')
                        places.append(place)
                    result = await asyncio.to_thread(controller._request,
                        '/reconnect' if reconnect else '/launch',
                        {'ids': [row['userId'] for row in rows], 'place': places[0], 'use_profiles': True})
                    label = 'Reconexão solicitada' if reconnect else 'Abertura solicitada'
                    names = ', '.join(discord.utils.escape_markdown(row['username']) for row in rows)
                    await interaction.followup.send(f'{label} para {len(rows)} conta(s): **{names}**. Acompanhe o app do PC.', ephemeral=True)
                else:
                    if reconnect:
                        raise ValueError('Informe a conta para reconectar.')
                    result = await asyncio.to_thread(controller._request, '/startup', {'action': 'sequence'})
                    await interaction.followup.send(result.get('message', 'Sequência solicitada.'), ephemeral=True)
                summary = ', '.join(usernames) if username else 'sequência de inicialização'
                await asyncio.to_thread(controller._notify, config, 'Comando remoto recebido pelo SK Rejoin: ' + summary)
            except ValueError as error:
                await interaction.followup.send(str(error), ephemeral=True)
            except Exception:
                await interaction.followup.send('O SK Rejoin não conseguiu executar essa ação.', ephemeral=True)

        async def request_account(interaction, username):
            if not await panel_allowed(interaction):
                return
            username = username.strip()
            if not USERNAME.fullmatch(username):
                await interaction.response.send_message('Nome de usuário Roblox inválido.', ephemeral=True)
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                value = await state()
                if any(isinstance(row, dict) and row.get('username', '').casefold() == username.casefold()
                       for row in value.get('accounts', [])):
                    await interaction.followup.send('Essa conta já está cadastrada neste PC.', ephemeral=True)
                    return
                if not controller.request_add_account(username):
                    await interaction.followup.send(
                        'Já existe uma solicitação aguardando confirmação no PC.', ephemeral=True)
                    return
                await interaction.followup.send(
                    f'Solicitação de **{discord.utils.escape_markdown(username)}** enviada. '
                    'Confirme no SK Rejoin deste PC; login e senha ficam somente no app.', ephemeral=True)
                await asyncio.to_thread(controller._notify, config,
                                        f'Pedido para adicionar {username}; aguardando confirmação local no PC.')
            except Exception:
                await interaction.followup.send('Não foi possível enviar a solicitação ao SK Rejoin.', ephemeral=True)

        class AddAccountModal(discord.ui.Modal, title='Adicionar conta ao SK Rejoin'):
            username = discord.ui.TextInput(label='Nome de usuário Roblox', min_length=3, max_length=20,
                                            placeholder='Nome exato da conta')

            async def on_submit(self, interaction):
                await request_account(interaction, self.username.value)

        class AccountPicker(discord.ui.View):
            def __init__(self, rows):
                super().__init__(timeout=180)
                self.selected_usernames = []
                options = []
                for row in rows[:25]:
                    if not isinstance(row, dict):
                        continue
                    username = str(row.get('username', ''))
                    if USERNAME.fullmatch(username):
                        options.append(discord.SelectOption(
                            label=username[:100], value=username,
                            description=str(row.get('connection', row.get('status', 'Conta salva')))[:100]))
                if options:
                    self.account_select.options = options
                    self.account_select.max_values = len(options)
                    self.available_count = len(options)
                else:
                    self.available_count = 0
                    self.remove_item(self.account_select)
                    self.start_button.disabled = True
                    self.reconnect_button.disabled = True

            @discord.ui.select(placeholder='Selecione uma ou mais contas', min_values=1, max_values=25,
                options=[discord.SelectOption(label='Carregando contas', value='__loading__')])
            async def account_select(self, interaction, select):
                if not await panel_allowed(interaction):
                    return
                self.selected_usernames = list(select.values)
                self.start_button.disabled = False
                self.reconnect_button.disabled = False
                names = ', '.join(discord.utils.escape_markdown(name) for name in self.selected_usernames[:5])
                if len(self.selected_usernames) > 5:
                    names += f' e mais {len(self.selected_usernames) - 5}'
                await interaction.response.edit_message(
                    content=f'{len(self.selected_usernames)} conta(s) selecionada(s): **{names}**. Escolha uma ação.', view=self)

            @discord.ui.button(label='Iniciar selecionadas', style=discord.ButtonStyle.success, row=1, disabled=True)
            async def start_button(self, interaction, _button):
                if not await panel_allowed(interaction):
                    return
                if not self.selected_usernames:
                    await interaction.response.send_message('Selecione pelo menos uma conta.', ephemeral=True)
                    return
                await run_start(interaction, self.selected_usernames)

            @discord.ui.button(label='Reconectar selecionadas', style=discord.ButtonStyle.primary, row=1, disabled=True)
            async def reconnect_button(self, interaction, _button):
                if not await panel_allowed(interaction):
                    return
                if not self.selected_usernames:
                    await interaction.response.send_message('Selecione pelo menos uma conta.', ephemeral=True)
                    return
                await run_start(interaction, self.selected_usernames, reconnect=True)

        async def open_account_picker(interaction):
            if not await panel_allowed(interaction):
                return
            try:
                value = await state()
                rows = value.get('accounts', [])
                if not isinstance(rows, list):
                    rows = []
                if not rows:
                    await interaction.response.send_message('Nenhuma conta está cadastrada neste PC.', ephemeral=True)
                    return
                view = AccountPicker(rows)
                content = ('Selecione uma ou mais contas para iniciar ou reconectar. O Discord mostra até 25 opções por seletor.' if view.account_select in view.children
                           else 'Não encontrei contas com nomes válidos neste PC.')
                await interaction.response.send_message(content, view=view, ephemeral=True)
            except Exception:
                if not interaction.response.is_done():
                    await interaction.response.send_message('Não foi possível carregar as contas deste PC.', ephemeral=True)

        class ControlPanel(discord.ui.View):
            def __init__(self, persistent=False):
                super().__init__(timeout=None if persistent else 180)
                self.persistent = persistent

            @discord.ui.button(label='Status', style=discord.ButtonStyle.primary,
                               custom_id='skrejoin:panel:status:v1', row=0)
            async def status_button(self, interaction, _button):
                if await panel_allowed(interaction, self.persistent):
                    await send_status(interaction)

            @discord.ui.button(label='Contas', style=discord.ButtonStyle.secondary,
                               custom_id='skrejoin:panel:accounts:v1', row=0)
            async def accounts_button(self, interaction, _button):
                if await panel_allowed(interaction, self.persistent):
                    await open_account_picker(interaction)

            @discord.ui.button(label='Iniciar sequência', style=discord.ButtonStyle.success,
                               custom_id='skrejoin:panel:start:v1', row=1)
            async def sequence_button(self, interaction, _button):
                if await panel_allowed(interaction, self.persistent):
                    await run_start(interaction)

            @discord.ui.button(label='Adicionar conta', style=discord.ButtonStyle.secondary,
                               custom_id='skrejoin:panel:add:v1', row=1)
            async def add_button(self, interaction, _button):
                if await panel_allowed(interaction, self.persistent):
                    await interaction.response.send_modal(AddAccountModal())

            @discord.ui.button(label='Cancelar fila', style=discord.ButtonStyle.danger,
                               custom_id='skrejoin:panel:cancel:v1', row=2)
            async def cancel_button(self, interaction, _button):
                if not await panel_allowed(interaction, self.persistent):
                    return
                await interaction.response.defer(ephemeral=True, thinking=True)
                try:
                    result = await asyncio.to_thread(controller._request, '/cancel', {'action': 'cancel'})
                    await interaction.followup.send(result.get('message', 'Cancelamento solicitado.'), ephemeral=True)
                except ValueError as error:
                    await interaction.followup.send(str(error), ephemeral=True)
                except Exception:
                    await interaction.followup.send('Não foi possível cancelar a fila do SK Rejoin.', ephemeral=True)

        async def ensure_persistent_panel():
            channel_id = config.get('channel_id')
            if not channel_id:
                return True
            async with panel_lock:
                guild_obj = client.get_guild(int(config['guild_id']))
                channel = guild_obj.get_channel(int(channel_id)) if guild_obj else None
                if not isinstance(channel, discord.TextChannel):
                    with controller._lock:
                        controller._status = 'Discord conectado; canal do painel não encontrado.'
                    return False
                message = None
                stored_id = str(config.get('panel_message_id', ''))
                if stored_id.isdigit():
                    try:
                        message = await channel.fetch_message(int(stored_id))
                        if (message.author.id != client.user.id or not any(
                                getattr(component, 'custom_id', None) == 'skrejoin:panel:status:v1'
                                for row in message.components for component in getattr(row, 'children', ()))):
                            message = None
                    except discord.NotFound:
                        message = None
                if message is None:
                    async for previous in channel.history(limit=100):
                        if previous.author.id == client.user.id and any(
                                getattr(component, 'custom_id', None) == 'skrejoin:panel:status:v1'
                                for row in previous.components for component in getattr(row, 'children', ())):
                            message = previous
                            break
                content = ('**SK Rejoin · painel deste PC**\n'
                           'As ações são privadas e executadas pelo app aberto ou minimizado na bandeja. '
                           'A confirmação para adicionar conta e qualquer login acontecem neste computador.')
                view = ControlPanel(persistent=True)
                if message is None:
                    message = await channel.send(content, view=view)
                else:
                    await message.edit(content=content, view=view)
                config['panel_message_id'] = str(message.id)
                stored = _read_config()
                stored['panel_message_id'] = str(message.id)
                accounts.write(CONFIG_PATH, stored)
                return True

        client.add_view(ControlPanel(persistent=True))

        @tree.command(name='status', description='Ver o estado do SK Rejoin neste PC.', guild=guild)
        async def status_command(interaction: discord.Interaction):
            await send_status(interaction)

        extra=globals().get('features_engine')
        if extra and extra.on('daily'):
            @tree.command(name='relatorio',description='Resumo de disponibilidade.',guild=guild)
            async def report_command(interaction: discord.Interaction,periodo:str='hoje'):
                if not await allowed(interaction):return
                if not extra.on('daily') or periodo not in ('hoje','ontem','7 dias'):
                    await interaction.response.send_message('Use hoje, ontem ou 7 dias com o recurso ativo.',ephemeral=True)
                    return
                await interaction.response.defer(ephemeral=True)
                text=await asyncio.to_thread(extra.summary,periodo)
                await interaction.followup.send(embed=discord.Embed(title='SK Rejoin • '+periodo,description=text or 'Sem dados.'),ephemeral=True)

        @tree.command(name='contas', description='Listar as contas salvas neste PC.', guild=guild)
        async def accounts_command(interaction: discord.Interaction):
            await send_accounts(interaction)

        @tree.command(name='iniciar', description='Iniciar a sequência configurada ou uma conta salva.', guild=guild)
        @app_commands.describe(username='Opcional: nome exato de uma conta com perfil salvo')
        async def start_command(interaction: discord.Interaction, username: str | None = None):
            await run_start(interaction, username)

        @tree.command(name='reconectar', description='Reconectar uma conta salva neste PC.', guild=guild)
        @app_commands.describe(username='Nome exato da conta com perfil salvo')
        async def reconnect_command(interaction: discord.Interaction, username: str):
            await run_start(interaction, username, reconnect=True)

        @tree.command(name='adicionar', description='Pedir para adicionar uma conta com confirmação no PC.', guild=guild)
        @app_commands.describe(username='Nome de usuário Roblox a adicionar')
        async def add_command(interaction: discord.Interaction, username: str):
            if not await allowed(interaction):
                return
            if not USERNAME.fullmatch(username):
                await interaction.response.send_message('Nome de usuário inválido.', ephemeral=True)
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                value = await state()
                if any(isinstance(row, dict) and row.get('username', '').casefold() == username.casefold()
                       for row in value.get('accounts', [])):
                    await interaction.followup.send('Essa conta já está cadastrada neste PC.', ephemeral=True)
                    return
                if not controller.request_add_account(username):
                    await interaction.followup.send('Já existe uma solicitação de conta aguardando confirmação no PC.', ephemeral=True)
                    return
                await interaction.followup.send('Solicitação enviada. Confirme no SK Rejoin deste PC; os dados de login serão informados somente no app.', ephemeral=True)
                await asyncio.to_thread(controller._notify, config, f'Pedido para adicionar {username}; aguardando confirmação local no PC.')
            except Exception:
                await interaction.followup.send('Não foi possível enviar a solicitação de conta ao PC.', ephemeral=True)

        @tree.command(name='cancelar', description='Cancelar a fila de abertura do SK Rejoin.', guild=guild)
        async def cancel_command(interaction: discord.Interaction):
            if not await allowed(interaction):
                return
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                await asyncio.to_thread(controller._request, '/cancel', {'action': 'cancel'})
                await interaction.followup.send('Pedido de cancelamento enviado ao SK Rejoin.', ephemeral=True)
            except ValueError as error:
                await interaction.followup.send(str(error), ephemeral=True)
            except Exception:
                await interaction.followup.send('Não foi possível cancelar a fila do SK Rejoin.', ephemeral=True)

        @tree.command(name='painel', description='Abrir o painel privado do SK Rejoin.', guild=guild)
        async def panel_command(interaction: discord.Interaction):
            if not await panel_allowed(interaction):
                return
            await interaction.response.send_message(
                '**SK Rejoin · painel deste PC**\nUse os botões para controlar a sequência, escolher uma conta, '
                'adicionar uma conta ou consultar o estado. Login e senha ficam somente no app do PC.',
                view=ControlPanel(), ephemeral=True)

        async def serve():
            with self._lock:
                self._loop = asyncio.get_running_loop()
            try:
                await client.start(config['token'])
            finally:
                if status_task:
                    status_task.cancel()

        async def webhook_status_loop():
            while not client.is_closed():
                await asyncio.to_thread(controller.publish_status, config)
                await asyncio.sleep(15)

        @client.event
        async def on_ready():
            nonlocal status_task
            try:
                await tree.sync(guild=guild)
                panel_ready = await ensure_persistent_panel()
                if config.get('webhook_url') and (status_task is None or status_task.done()):
                    status_task = asyncio.create_task(webhook_status_loop(), name='SK-Rejoin-Webhook-Status')
                with controller._lock:
                    controller._status = (f'Conectado ao Discord · {client.user}' if panel_ready else
                                          'Discord conectado; confira o ID e as permissões do canal do painel.')
            except Exception:
                with controller._lock:
                    controller._status = 'Conectado; não foi possível sincronizar comandos ou atualizar o painel.'

        try:
            asyncio.run(serve())
        except Exception:
            with self._lock:
                if self._config and self._config.get('enabled'):
                    self._status = 'Não foi possível conectar ao Discord. Confira token, servidor e conexão.'
        finally:
            with self._lock:
                if self._client is client:
                    self._client = self._loop = None
                    if self._config and self._config.get('enabled'):
                        self._status = 'Desconectado do Discord.'
