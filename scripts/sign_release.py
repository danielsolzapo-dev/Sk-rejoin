"""Sign the exact release manifest with the CI-only Ed25519 private key."""
import argparse
import base64
import os
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def sign_manifest(manifest_path, signature_path, encoded_private_key):
    if not isinstance(encoded_private_key, str) or not encoded_private_key:
        raise ValueError("Configure o segredo REJOIN_RELEASE_SIGNING_KEY no GitHub Actions.")
    try:
        raw_key = base64.b64decode(encoded_private_key, validate=True)
        private_key = Ed25519PrivateKey.from_private_bytes(raw_key)
    except (ValueError, TypeError):
        raise ValueError("A chave Ed25519 do release está inválida.") from None

    manifest = Path(manifest_path).read_bytes()
    signature = base64.b64encode(private_key.sign(manifest)) + b"\n"
    Path(signature_path).write_bytes(signature)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--signature", required=True)
    args = parser.parse_args()
    sign_manifest(args.manifest, args.signature, os.environ.get("REJOIN_RELEASE_SIGNING_KEY", ""))


if __name__ == "__main__":
    main()

