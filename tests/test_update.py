"""Release signature and Windows updater recovery helpers."""
import base64
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import update
from sign_release import sign_manifest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def raw_private_key(key):
    return key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())


def raw_public_key(key):
    return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def test_signed_manifest_and_invalid_signature():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        manifest_path = root / "rejoin-manifest.json"
        signature_path = root / "rejoin-manifest.sig"
        manifest = json.dumps({
            "app": "RejoinDesk",
            "version": "0.13.8",
            "size": 1234,
            "sha256": "a" * 64,
        }, separators=(",", ":")).encode("utf-8")
        manifest_path.write_bytes(manifest)
        key = Ed25519PrivateKey.generate()
        encoded_private = base64.b64encode(raw_private_key(key)).decode("ascii")
        sign_manifest(manifest_path, signature_path, encoded_private)
        public_b64 = base64.b64encode(raw_public_key(key)).decode("ascii")

        with patch.object(update, "PUBLIC_KEY_B64", public_b64):
            responses = [BytesIO(manifest), BytesIO(signature_path.read_bytes())]
            with patch.object(update, "urlopen", side_effect=responses):
                info, newer = update.manifest("danielsolzapo-dev/Sk-rejoin")
            assert newer and info["version"] == "0.13.8"

            with patch.object(update, "urlopen", side_effect=[BytesIO(manifest), BytesIO(b"invalid")]):
                try:
                    update.manifest("danielsolzapo-dev/Sk-rejoin")
                    raise AssertionError("An invalid release signature must be rejected")
                except ValueError as error:
                    assert "Assinatura" in str(error)


def test_signer_rejects_missing_key():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        manifest = root / "manifest.json"
        manifest.write_text("{}", encoding="utf-8")
        try:
            sign_manifest(manifest, root / "manifest.sig", "")
            raise AssertionError("Signing without a private key must fail")
        except ValueError as error:
            assert "REJOIN_RELEASE_SIGNING_KEY" in str(error)


def test_legacy_pending_cleanup_and_rollback_script():
    with tempfile.TemporaryDirectory() as temp:
        executable = Path(temp) / "RejoinDesk.exe"
        legacy = executable.with_name(executable.name + ".pending")
        legacy.write_bytes(b"stale")
        update._remove_legacy_pending(executable)
        assert not legacy.exists()

    script = update._powershell_script()
    assert "REJOIN_UPDATE_CONFIRM" in script
    assert "Rollback concluído" in script
    assert "Falha no rollback" in script
    assert "+$ErrorActionPreference" not in script


def test_startup_confirmation_writes_marker():
    with tempfile.TemporaryDirectory() as temp:
        marker = Path(temp) / "ready.marker"
        with patch.dict("os.environ", {"REJOIN_UPDATE_CONFIRM": str(marker)}, clear=False):
            assert update.confirm_startup()
        assert marker.read_text(encoding="ascii") == "ready"


test_signed_manifest_and_invalid_signature()
test_signer_rejects_missing_key()
test_legacy_pending_cleanup_and_rollback_script()
test_startup_confirmation_writes_marker()
print("PASS signed release manifest, signature rejection, stale staging cleanup and updater rollback helpers")

