#!/usr/bin/env python3
"""Sign ``models/artifact_manifest.json`` with a persistent RSA-PSS SHA-256 identity.

The private signing key is stored OUTSIDE the Git repository by default
(``~/.campuspulse/keys/artifact_manifest_private.pem``) with restrictive OS
filesystem permissions, while the non-secret public key is saved at
``models/artifact_manifest_public.pem`` and the detached signature is saved at
``models/artifact_manifest.json.sig``.

If a valid keypair already exists, it is reused (never regenerated silently).
If only one half of an existing keypair is present, execution fails closed.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.campuspulse.artifact_verification import sha256_of, verify_manifest_signature

DEFAULT_PRIVATE_KEY_PATH = (
    Path.home() / ".campuspulse" / "keys" / "artifact_manifest_private.pem"
)
DEFAULT_PUBLIC_KEY_PATH = PROJECT_ROOT / "models" / "artifact_manifest_public.pem"
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "models" / "artifact_manifest.json"


def _restrict_private_key_permissions(path: Path) -> None:
    """Apply restrictive file/directory ACLs without leaking secrets."""
    if os.name == "nt":
        icacls_exe = str(
            Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "icacls.exe"
        )
        username = getpass.getuser()
        for target in (path.parent, path):
            res = subprocess.run(  # nosec B603
                [icacls_exe, str(target), "/inheritance:r", "/grant:r", f"{username}:F"],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode != 0:
                raise RuntimeError(
                    f"Failed to lock Windows ACL on {target}: {res.stderr.strip() or res.stdout.strip()}"
                )
    else:
        os.chmod(path.parent, 0o700)
        os.chmod(path, 0o600)


def _assert_outside_repo(path: Path, repo_root: Path = PROJECT_ROOT) -> None:
    resolved = path.resolve()
    repo_resolved = repo_root.resolve()
    if resolved == repo_resolved or resolved.is_relative_to(repo_resolved):
        raise ValueError(
            f"Refusing to store private signing key inside repository tree: {resolved}"
        )


def ensure_keypair(
    private_key_path: Path = DEFAULT_PRIVATE_KEY_PATH,
    public_key_path: Path = DEFAULT_PUBLIC_KEY_PATH,
    allow_in_repo_private_for_test: bool = False,
) -> tuple[rsa.RSAPrivateKey, bool]:
    """Load existing RSA keypair or generate a new persistent RSA-3072 keypair."""
    if not allow_in_repo_private_for_test:
        _assert_outside_repo(private_key_path)

    priv_exists = private_key_path.exists()
    pub_exists = public_key_path.exists()

    if priv_exists != pub_exists:
        raise RuntimeError(
            "Incomplete existing signing identity detected "
            f"(private exists={priv_exists}, public exists={pub_exists}). "
            "Refusing to silently replace or regenerate keypair."
        )

    if priv_exists and pub_exists:
        private_key = serialization.load_pem_private_key(
            private_key_path.read_bytes(), password=None
        )
        public_key = serialization.load_pem_public_key(public_key_path.read_bytes())
        if not isinstance(private_key, rsa.RSAPrivateKey) or not isinstance(
            public_key, rsa.RSAPublicKey
        ):
            raise RuntimeError("Existing signing keys must be RSA keys.")
        if private_key.public_key().public_numbers() != public_key.public_numbers():
            raise RuntimeError(
                "Existing private key and public key do not match. Refusing to sign."
            )
        return private_key, False

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    private_key_path.parent.mkdir(parents=True, exist_ok=True)
    private_key_path.write_bytes(private_pem)
    _restrict_private_key_permissions(private_key_path)

    public_key_path.parent.mkdir(parents=True, exist_ok=True)
    public_key_path.write_bytes(public_pem)
    return private_key, True


def sign_manifest(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    private_key_path: Path = DEFAULT_PRIVATE_KEY_PATH,
    public_key_path: Path = DEFAULT_PUBLIC_KEY_PATH,
    verify_binaries: bool = True,
    allow_in_repo_private_for_test: bool = False,
) -> Path:
    """Sign ``manifest_path`` using RSA-PSS SHA-256 and verify resulting ``.sig``."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if verify_binaries:
        models_dir = manifest_path.parent
        binaries = {
            "regression": models_dir / "extra_trees_regressor.joblib",
            "classification": models_dir / "extra_trees_classifier.joblib",
        }
        for key, path in binaries.items():
            if not path.exists():
                raise FileNotFoundError(f"Cannot sign manifest; model binary missing: {path}")
            expected = (manifest_data.get(key) or {}).get("sha256")
            actual = sha256_of(path)
            if expected != actual:
                raise ValueError(
                    f"Manifest hash mismatch for {key}: expected {expected}, actual {actual}"
                )

    private_key, created = ensure_keypair(
        private_key_path=private_key_path,
        public_key_path=public_key_path,
        allow_in_repo_private_for_test=allow_in_repo_private_for_test,
    )
    manifest_bytes = manifest_path.read_bytes()
    signature = private_key.sign(
        manifest_bytes,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.DIGEST_LENGTH,
        ),
        hashes.SHA256(),
    )

    sig_path = manifest_path.with_suffix(manifest_path.suffix + ".sig")
    sig_path.write_bytes(signature)

    ok, msg = verify_manifest_signature(manifest_path, public_key_path)
    if not ok:
        sig_path.unlink(missing_ok=True)
        raise RuntimeError(f"Generated signature failed self-verification: {msg}")

    action = "Generated new RSA-3072 keypair" if created else "Reused existing RSA keypair"
    print(f"{action}.")
    print(f"Public key saved: {public_key_path}")
    print(f"Manifest signed & verified: {sig_path}")
    return sig_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--private-key", type=Path, default=DEFAULT_PRIVATE_KEY_PATH)
    parser.add_argument("--public-key", type=Path, default=DEFAULT_PUBLIC_KEY_PATH)
    parser.add_argument(
        "--skip-binary-hash-check",
        action="store_true",
        help="Sign manifest even if .joblib binaries are not present alongside it.",
    )
    args = parser.parse_args()
    sign_manifest(
        manifest_path=args.manifest,
        private_key_path=args.private_key,
        public_key_path=args.public_key,
        verify_binaries=not args.skip_binary_hash_check,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
