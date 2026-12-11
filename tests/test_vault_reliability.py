"""Vault preservation and recovery checks; all data is synthetic."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import accounts


def run():
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / 'native-sessions.json'
        first = {'1': {'username': 'fixture_one'}, '2': {'username': 'fixture_two'}}
        second = {'1': {'username': 'fixture_one'}, '2': {'username': 'fixture_two'},
                  '3': {'username': 'fixture_three'}}

        assert accounts.read_vault(vault) == {}
        accounts.write_vault(first, vault)
        assert not vault.with_name(vault.name + '.bak').exists()
        accounts.write_vault(second, vault)
        backup = vault.with_name(vault.name + '.bak')
        assert json.loads(backup.read_text(encoding='utf-8')) == first
        assert json.loads(vault.read_text(encoding='utf-8')) == second

        vault.write_text('{truncated', encoding='utf-8')
        assert accounts.read_vault(vault) == first
        assert accounts.consume_vault_notice()
        assert list(Path(folder).glob('native-sessions.corrupt-*.json'))
        assert accounts.read_vault(vault) == first  # Restores the valid backup if the primary was quarantined.

    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / 'native-sessions.json'
        vault.write_text('{broken', encoding='utf-8')
        try:
            accounts.read_vault(vault)
            raise AssertionError('A corrupt vault without backup must not look empty')
        except accounts.VaultError as error:
            assert 'Nenhum dado foi sobrescrito' in str(error)
        try:
            accounts.write_vault({'9': {'username': 'fixture_new'}}, vault)
            raise AssertionError('A quarantined vault must not be replaced silently')
        except accounts.VaultError:
            pass
        assert list(Path(folder).glob('native-sessions.corrupt-*.json'))

    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / 'native-sessions.json'
        vault.write_text('{truncated', encoding='utf-8')
        original_vault = accounts.VAULT
        try:
            accounts.VAULT = vault
            with patch.object(accounts, 'authenticated', return_value={'userId': 9, 'username': 'fixture_new', 'displayName': 'Fixture'}), \
                 patch.object(accounts, 'protect', return_value=b'fixture-encrypted-session'):
                try:
                    accounts.save_session('fixture-cookie', expected_username='fixture_new')
                    raise AssertionError('Saving after a corrupt vault must stop without data loss')
                except accounts.VaultError:
                    pass
            assert not vault.exists()
            assert list(Path(folder).glob('native-sessions.corrupt-*.json'))
        finally:
            accounts.VAULT = original_vault

    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / 'native-sessions.json'
        vault.write_text('{bad', encoding='utf-8')
        backup = vault.with_name(vault.name + '.bak')
        backup.write_text(json.dumps({'1': {'username': 'fixture_backup'}}), encoding='utf-8')
        assert accounts.read_vault(vault) == {'1': {'username': 'fixture_backup'}}
        assert 'cópia de segurança' in accounts.consume_vault_notice()

    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / 'native-sessions.json'
        vault.mkdir()  # Produces a deterministic access/read failure on Windows and POSIX.
        try:
            accounts.read_vault(vault)
            raise AssertionError('An unreadable vault must raise instead of returning an empty mapping')
        except accounts.VaultError:
            pass

    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / 'native-sessions.json'
        original = json.dumps({'1': {'username': 'fixture_original'}}).encode()
        vault.write_bytes(original)
        real_replace = accounts.os.replace
        calls = 0

        def fail_primary_replace(source, destination):
            nonlocal calls
            calls += 1
            if Path(destination) == vault:
                raise OSError('synthetic replace failure')
            return real_replace(source, destination)

        with patch.object(accounts.os, 'replace', side_effect=fail_primary_replace):
            try:
                accounts.write_vault({'2': {'username': 'fixture_new'}}, vault)
                raise AssertionError('A failed atomic replacement must be reported')
            except accounts.VaultError:
                pass
        assert vault.read_bytes() == original
        assert vault.with_name(vault.name + '.bak').read_bytes() == original

    print('PASS vault: missing file, atomic backup, corruption quarantine, valid backup recovery, read failure and failed replacement preservation')


run()
