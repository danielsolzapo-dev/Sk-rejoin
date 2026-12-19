"""Signed GitHub release updates and recoverable Windows executable replacement."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import uuid
from urllib.request import urlopen

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

VERSION = "0.15.8"
LIMIT = 100 * 1024 * 1024
SIGNATURE_LIMIT = 4096
PUBLIC_KEY_B64 = "t3Jz1SAOvG6Emy//BuUH4YRC/t1j2jNlQsJnqxgm0+o="
UPDATE_LOCK = threading.Lock()
UPDATING = False


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{1,5}\.\d{1,5}\.\d{1,5}", value):
        raise ValueError("Versão inválida.")
    return tuple(map(int, value.split(".")))


def _read_limited(url, limit, timeout):
    with urlopen(url, timeout=timeout) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Resposta do GitHub acima do limite.")
    return raw


def _verify_manifest(raw, signature_raw):
    try:
        public_key = Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64, validate=True))
        signature = base64.b64decode(signature_raw.strip(), validate=True)
        public_key.verify(signature, raw)
    except (ValueError, InvalidSignature):
        raise ValueError("Assinatura do manifesto inválida.") from None


def manifest(repo, tag=None):
    if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Informe o repositório no formato dono/repo.")
    if tag is not None:version(tag)
    channel='download/v'+tag if tag else 'latest/download'
    base = f"https://github.com/{repo}/releases/{channel}/"
    raw = _read_limited(base + "rejoin-manifest.json", 8192, 15)
    signature = _read_limited(base + "rejoin-manifest.sig", SIGNATURE_LIMIT, 15)
    _verify_manifest(raw, signature)
    try:
        info = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise ValueError("Manifesto de atualização inválido.") from None
    if not isinstance(info, dict) or info.get("app") != "RejoinDesk":
        raise ValueError("Manifesto não pertence ao Rejoin Desk.")
    version(info.get("version"))
    if type(info.get("size")) is not int or not 0 < info["size"] <= LIMIT:
        raise ValueError("Tamanho de atualização inválido.")
    if not re.fullmatch(r"[a-f0-9]{64}", str(info.get("sha256", ""))):
        raise ValueError("Hash de atualização inválido.")
    return info, version(info["version"]) > version(VERSION)


def _powershell_script():
    return r"""$ErrorActionPreference = 'Stop'
$target = $env:REJOIN_UPDATE_TARGET
$staged = $env:REJOIN_UPDATE_STAGED
$backup = $env:REJOIN_UPDATE_BACKUP
$confirm = $env:REJOIN_UPDATE_CONFIRM
$log = $env:REJOIN_UPDATE_LOG
$proc = $null
function Write-UpdateLog([string]$message) {
  try { Add-Content -LiteralPath $log -Value ("{0:u} {1}" -f (Get-Date), $message) -Encoding UTF8 } catch {}
}
try {
  $replaced = $false
  for ($i = 0; $i -lt 80; $i++) {
    try { [IO.File]::Replace($staged, $target, $backup); $replaced = $true; break }
    catch { Start-Sleep -Milliseconds 500 }
  }
  if (-not $replaced) { throw 'Não foi possível substituir o executável após 40 segundos.' }
  $env:PYINSTALLER_RESET_ENVIRONMENT = '1'
  $env:REJOIN_UPDATE_CONFIRM = $confirm
  $proc = Start-Process -FilePath $target -PassThru
  $deadline = (Get-Date).AddSeconds(30)
  while ((Get-Date) -lt $deadline) {
    if (Test-Path -LiteralPath $confirm) {
      Remove-Item -LiteralPath $confirm -Force -ErrorAction SilentlyContinue
      if ($env:SK_KEEP_PREVIOUS -eq '1') {
        try {
          $archive = $target + '.rollback'
          if (Test-Path -LiteralPath $archive) { [IO.File]::Replace($backup, $archive, $null) }
          else { [IO.File]::Move($backup, $archive) }
          [IO.File]::WriteAllText($archive + '.version', $env:SK_OLD_VERSION)
        } catch { Write-UpdateLog 'Não foi possível guardar a versão anterior para retorno manual.' }
      } else { Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue }
      Write-UpdateLog 'Atualização confirmada pela nova versão.'
      exit 0
    }
    $proc.Refresh()
    if ($proc.HasExited) { throw 'A nova versão fechou antes de confirmar a inicialização.' }
    Start-Sleep -Milliseconds 500
  }
  throw 'A nova versão não confirmou a inicialização em 30 segundos.'
} catch {
  Write-UpdateLog ("Falha: " + $_.Exception.Message)
  try {
    if ($proc) {
      $proc.Refresh()
      if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force; Start-Sleep -Milliseconds 500 }
    }
    if (Test-Path -LiteralPath $backup) {
      $failed = $target + '.failed-' + [Guid]::NewGuid().ToString('N')
      if (Test-Path -LiteralPath $target) { Move-Item -LiteralPath $target -Destination $failed -Force }
      Move-Item -LiteralPath $backup -Destination $target -Force
      Remove-Item -LiteralPath $failed -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path -LiteralPath $target) { Start-Process -FilePath $target }
    Write-UpdateLog 'Rollback concluído; executável anterior iniciado.'
  } catch { Write-UpdateLog ("Falha no rollback: " + $_.Exception.Message) }
  Remove-Item -LiteralPath $staged -Force -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath $confirm -Force -ErrorAction SilentlyContinue
  exit 1
}
""".lstrip()


def _download_verified(repo, info, staged):
    url = f"https://github.com/{repo}/releases/download/v{info['version']}/RejoinDesk.exe"
    digest = hashlib.sha256()
    size = 0
    with urlopen(url, timeout=25) as response, staged.open("xb") as output:
        while chunk := response.read(65536):
            size += len(chunk)
            if size > info["size"]:
                raise ValueError("Download acima do tamanho esperado.")
            digest.update(chunk)
            output.write(chunk)
    if size != info["size"] or digest.hexdigest() != info["sha256"]:
        raise ValueError("A atualização falhou na verificação de integridade.")


def _remove_legacy_pending(executable):
    """Remove the fixed-name staging file left by releases before 0.12.4."""
    executable.with_name(executable.name + ".pending").unlink(missing_ok=True)


def previous(executable):
    archive=executable.with_name(executable.name+'.rollback')
    marker=archive.with_suffix('.rollback.version')
    if not archive.is_file() or not marker.is_file() or marker.stat().st_size>32:return None
    value=marker.read_text(encoding='utf8').strip()
    return value if version(value)<version(VERSION) else None


def stage_previous(executable,staged):
    old=previous(executable)
    if not old:raise ValueError('Nenhuma versão anterior disponível.')
    info,_=manifest('danielsolzapo-dev/Sk-rejoin',old)
    if info['version']!=old:raise ValueError('Versão divergente.')
    archive=executable.with_name(executable.name+'.rollback')
    if archive.stat().st_size!=info['size']:raise ValueError('Tamanho da cópia anterior inválido.')
    digest=hashlib.sha256()
    with archive.open('rb') as source,staged.open('xb') as out:
        while chunk:=source.read(65536):
            digest.update(chunk)
            out.write(chunk)
    if digest.hexdigest()!=info['sha256']:raise ValueError('Integridade da versão anterior inválida.')


def install(repo, repair=False, rollback=False):
    global UPDATING
    if os.name != "nt" or not getattr(sys, "frozen", False):
        raise ValueError("Instalação automática disponível na edição autônoma compilada.")
    if UPDATING:
        raise ValueError("Já existe uma atualização em andamento.")
    if not UPDATE_LOCK.acquire(blocking=False):
        raise ValueError("Já existe uma atualização em andamento.")
    staged = confirm = None
    try:
        if not rollback:info, newer = manifest(repo)
        if not rollback and not newer and not repair:
            raise ValueError("Você já está na versão mais recente. Use Reparar para reinstalar a versão publicada.")
        executable = Path(sys.executable).resolve()
        token = uuid.uuid4().hex
        staged = executable.with_name(executable.name + ".pending-" + token)
        confirm = executable.with_name(executable.name + ".confirm-" + token)
        backup = executable.with_name(executable.name + ".previous-" + token)
        log = executable.with_name(executable.name + ".update.log")

        # Um arquivo legado não pode bloquear o arquivo temporário desta tentativa.
        _remove_legacy_pending(executable)
        if rollback:stage_previous(executable,staged)
        else:_download_verified(repo, info, staged)

        import base64
        encoded = base64.b64encode(_powershell_script().encode("utf-16-le")).decode()
        env = {
            **os.environ,
            "SK_KEEP_PREVIOUS":"1" if not rollback and newer else "0",
            "SK_OLD_VERSION":VERSION,
            "REJOIN_UPDATE_TARGET": str(executable),
            "REJOIN_UPDATE_STAGED": str(staged),
            "REJOIN_UPDATE_BACKUP": str(backup),
            "REJOIN_UPDATE_CONFIRM": str(confirm),
            "REJOIN_UPDATE_LOG": str(log),
        }
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            env=env,
            creationflags=0x08000000,
        )
        UPDATING = True
    except Exception:
        UPDATING = False
        if staged is not None:
            staged.unlink(missing_ok=True)
        if confirm is not None:
            confirm.unlink(missing_ok=True)
        raise
    finally:
        UPDATE_LOCK.release()


def confirm_startup():
    """Confirm a replacement only after the new app has initialized its UI."""
    path = os.environ.pop("REJOIN_UPDATE_CONFIRM", "")
    if not path:
        return False
    try:
        Path(path).write_text("ready", encoding="ascii")
        return True
    except OSError:
        return False
