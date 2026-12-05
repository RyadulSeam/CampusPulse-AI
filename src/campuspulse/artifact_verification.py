"""Shared artifact SHA-256 and optional RSA-PSS manifest verification helpers."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


def sha256_of(path: Path) -> str:
    """Return the lowercase hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest_signature(manifest_path: Path, public_key_path: Path) -> tuple[bool, str]:
    """Verify RSA-PSS SHA-256 signature on `<manifest_path>.sig` using PEM public key."""
    if not HAS_CRYPTOGRAPHY:
        return False, "cryptography package unavailable"
    if not public_key_path.exists():
        return False, f"Public key not found: {public_key_path}"
    sig_path = manifest_path.with_suffix(manifest_path.suffix + ".sig")
    if not sig_path.exists():
        return False, f"Signature file not found: {sig_path}"
    try:
        public_key = serialization.load_pem_public_key(public_key_path.read_bytes())
        public_key.verify(
            sig_path.read_bytes(),
            manifest_path.read_bytes(),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.DIGEST_LENGTH,
            ),
            hashes.SHA256(),
        )
        return True, "Signature valid"
    except Exception as exc:
        return False, f"Verification failed: {exc}"


@dataclass(frozen=True)
class ManifestTrustResult:
    """Result of loading and trusting an artifact manifest."""

    manifest: dict | None
    trusted: bool
    reason: str


def load_trusted_manifest(
    manifest_path: Path,
    public_key_path: Path | None = None,
    require_signature: bool | None = None,
) -> ManifestTrustResult:
    """Load `artifact_manifest.json` and evaluate trust policy cleanly (fail-closed)."""
    if require_signature is None:
        require_signature = os.environ.get("CAMPUSPULSE_ENV", "development").strip().lower() == "production"

    if public_key_path is None:
        env_key = os.environ.get("CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY", "").strip()
        if env_key:
            public_key_path = Path(env_key)

    if not manifest_path.exists():
        return ManifestTrustResult(None, False, f"Manifest not found: {manifest_path}")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return ManifestTrustResult(None, False, f"Invalid manifest JSON: {exc}")

    if not isinstance(manifest, dict):
        return ManifestTrustResult(None, False, "Manifest root must be a JSON object")

    if require_signature:
        if public_key_path is None:
            return ManifestTrustResult(
                manifest,
                False,
                "Signature enforcement enabled without CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY",
            )
        ok, msg = verify_manifest_signature(manifest_path, public_key_path)
        return ManifestTrustResult(manifest, ok, msg)

    if public_key_path is not None:
        ok, msg = verify_manifest_signature(manifest_path, public_key_path)
        return ManifestTrustResult(manifest, ok, msg)

    return ManifestTrustResult(manifest, True, "Hash-only manifest trust (development)")


def check_artifact_integrity(
    artifact_path: Path,
    manifest: dict | None,
    manifest_trusted: bool,
    model_key: str,
) -> tuple[str, str | None, str | None]:
    """Verify a single artifact against a loaded manifest without executing pickle data.

    Returns ``(status, actual_sha256, expected_sha256)`` where ``status`` is one of
    ``"verified"``, ``"mismatch"``, or ``"unavailable"``.
    """
    if not artifact_path.exists():
        return "unavailable", None, None

    actual_sha = sha256_of(artifact_path)
    expected_sha: str | None = None
    if manifest_trusted and manifest and isinstance(manifest.get(model_key), dict):
        expected_sha = manifest[model_key].get("sha256")

    if not expected_sha:
        return "unavailable", actual_sha, None
    if actual_sha != expected_sha:
        return "mismatch", actual_sha, expected_sha
    return "verified", actual_sha, expected_sha
