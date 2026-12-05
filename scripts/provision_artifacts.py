#!/usr/bin/env python3
"""Download and cryptographically verify CampusPulse AI model artifacts.

Streams the required ``.joblib`` artifacts from a release base URL (configured via
``--base-url`` or ``CAMPUSPULSE_ARTIFACTS_BASE_URL``, defaulting to the
v1.0.0 GitHub Release download URL), verifies each file's SHA-256 digest against
``models/artifact_manifest.json`` (and optionally verifies the manifest's RSA-PSS
``.sig`` signature before trusting expected digests), enforces HTTPS on
non-loopback endpoints, blocks HTTPS-to-HTTP redirect downgrades and untrusted
hosts, caps download sizes, guards against symlink/path traversal, and atomically
places verified artifacts into ``models/``.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.campuspulse.artifact_verification import (
    check_artifact_integrity,
    load_trusted_manifest,
)

DEFAULT_MODELS_DIR = PROJECT_ROOT / "models"
DEFAULT_MANIFEST_PATH = DEFAULT_MODELS_DIR / "artifact_manifest.json"
DEFAULT_RELEASE_TAG = "v1.0.0"
DEFAULT_BASE_URL = (
    f"https://github.com/RyadulSeam/CampusPulse-AI/releases/download/{DEFAULT_RELEASE_TAG}"
)
DEFAULT_ALLOWED_HOSTS = frozenset(
    {
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
        "github-releases.githubusercontent.com",
    }
)
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
MAX_ARTIFACT_BYTES = 256 * 1024 * 1024  # 256 MiB ceiling (models are ~97 MB and ~28 MB)
MAX_REDIRECTS = 5

ARTIFACTS = {
    "regression": "extra_trees_regressor.joblib",
    "classification": "extra_trees_classifier.joblib",
}


def _is_loopback_host(host: str | None) -> bool:
    return bool(host and host.lower() in LOOPBACK_HOSTS)


def _validate_url(
    url: str,
    allowed_hosts: frozenset[str] | None = None,
    require_https_only: bool = False,
) -> tuple[str, str]:
    """Validate URL scheme, credentials absence, loopback HTTP rules, and host allowlist.

    Returns ``(normalized_scheme, normalized_host)``.
    """
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()

    if scheme not in {"http", "https"} or not parsed.netloc or not host:
        raise ValueError(
            f"Invalid artifacts URL {url!r}: expected http(s):// URL with explicit host."
        )
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"Refusing URL containing embedded credentials: {url!r}")

    if require_https_only and scheme != "https":
        raise ValueError(f"HTTPS downgrade or insecure HTTP redirect blocked for URL: {url!r}")

    if scheme == "http" and not _is_loopback_host(host):
        raise ValueError(
            f"Insecure HTTP URL blocked for non-loopback host {host!r}; HTTPS is required."
        )

    if allowed_hosts is not None and host not in allowed_hosts:
        raise ValueError(
            f"Untrusted host {host!r} is not in allowed artifact hosts {sorted(allowed_hosts)}."
        )

    return scheme, host


def _validate_base_url(
    base_url: str,
    explicit_allowed_hosts: frozenset[str] | None = None,
) -> tuple[str, frozenset[str]]:
    """Validate configured base URL and derive effective host allowlist."""
    _, host = _validate_url(base_url, allowed_hosts=explicit_allowed_hosts)
    cleaned = base_url.strip().rstrip("/")
    if explicit_allowed_hosts is not None:
        effective_hosts = explicit_allowed_hosts
    elif cleaned == DEFAULT_BASE_URL:
        effective_hosts = DEFAULT_ALLOWED_HOSTS
    elif _is_loopback_host(host):
        effective_hosts = LOOPBACK_HOSTS
    else:
        effective_hosts = frozenset({host})
    return cleaned, effective_hosts


def _validate_safe_artifact_path(models_dir: Path, filename: str) -> Path:
    """Resolve destination path safely, rejecting symlinks and path traversal."""
    if models_dir.exists() and models_dir.is_symlink():
        raise ValueError(f"Refusing symlink models directory: {models_dir}")
    if "/" in filename or "\\" in filename or ".." in Path(filename).parts:
        raise ValueError(f"Invalid artifact filename {filename!r}: traversal characters rejected.")

    base_resolved = models_dir.resolve()
    dest_path = models_dir / filename
    if dest_path.is_symlink():
        raise ValueError(f"Refusing to read or overwrite symlink artifact target: {dest_path}")

    dest_resolved = dest_path.resolve()
    if not dest_resolved.is_relative_to(base_resolved):
        raise ValueError(f"Resolved artifact path escapes models directory: {dest_path}")
    return dest_path


def _parse_allowed_hosts(raw: str | None) -> frozenset[str] | None:
    if not raw:
        return None
    hosts = frozenset(h.strip().lower() for h in raw.split(",") if h.strip())
    return hosts or None


def _download_and_verify(
    url: str,
    dest_path: Path,
    expected_sha256: str,
    allowed_hosts: frozenset[str],
    timeout: float = 120.0,
    max_bytes: int = MAX_ARTIFACT_BYTES,
) -> str:
    """Download ``url`` with safe redirects and byte cap, verify SHA-256, and atomic-replace."""
    if timeout <= 0:
        raise ValueError(f"Timeout must be positive, got {timeout}")
    if max_bytes <= 0:
        raise ValueError(f"max_bytes must be positive, got {max_bytes}")

    initial_scheme, _ = _validate_url(url, allowed_hosts=allowed_hosts)

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{dest_path.name}.",
        suffix=".part",
        dir=str(dest_path.parent),
    )
    tmp_path = Path(tmp_name)
    hasher = hashlib.sha256()
    http_timeout = httpx.Timeout(connect=10.0, read=timeout, write=10.0, pool=10.0)

    try:
        current_url = url
        current_https_locked = initial_scheme == "https"

        with os.fdopen(fd, "wb") as tmp_file:
            with httpx.Client(follow_redirects=False, timeout=http_timeout) as client:
                for _ in range(MAX_REDIRECTS + 1):
                    _validate_url(
                        current_url,
                        allowed_hosts=allowed_hosts,
                        require_https_only=current_https_locked,
                    )
                    with client.stream("GET", current_url) as response:
                        if response.is_redirect:
                            location = response.headers.get("location")
                            if not location:
                                raise ValueError(
                                    f"Redirect response missing Location header for {current_url}"
                                )
                            next_url = urljoin(current_url, location)
                            next_scheme, _ = _validate_url(
                                next_url,
                                allowed_hosts=allowed_hosts,
                                require_https_only=current_https_locked,
                            )
                            current_https_locked = current_https_locked or (next_scheme == "https")
                            current_url = next_url
                            continue

                        response.raise_for_status()
                        content_length = response.headers.get("content-length")
                        if content_length is not None:
                            try:
                                declared_size = int(content_length)
                            except ValueError as exc:
                                raise ValueError(
                                    f"Invalid Content-Length header {content_length!r} for {current_url}"
                                ) from exc
                            if declared_size < 0 or declared_size > max_bytes:
                                raise ValueError(
                                    f"Artifact Content-Length ({declared_size} bytes) exceeds "
                                    f"allowed ceiling ({max_bytes} bytes)."
                                )

                        total_bytes = 0
                        for chunk in response.iter_bytes(chunk_size=1024 * 1024):
                            if chunk:
                                total_bytes += len(chunk)
                                if total_bytes > max_bytes:
                                    raise ValueError(
                                        f"Downloaded stream exceeded max_bytes ceiling ({max_bytes} bytes)."
                                    )
                                hasher.update(chunk)
                                tmp_file.write(chunk)
                        break
                else:
                    raise ValueError(f"Exceeded maximum redirects ({MAX_REDIRECTS}) for {url}")

        actual_sha256 = hasher.hexdigest()
        if actual_sha256 != expected_sha256:
            raise ValueError(
                f"SHA-256 checksum mismatch for {dest_path.name}: "
                f"expected {expected_sha256}, got {actual_sha256}."
            )

        try:
            os.chmod(tmp_path, 0o644)
        except OSError:
            pass

        os.replace(tmp_path, dest_path)
        return actual_sha256
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def provision_artifacts(
    models_dir: Path = DEFAULT_MODELS_DIR,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    base_url: str | None = None,
    allowed_hosts: frozenset[str] | None = None,
    public_key_path: Path | None = None,
    require_signature: bool | None = None,
    verify_only: bool = False,
    if_enabled: bool = False,
    force: bool = False,
    timeout: float = 120.0,
    max_bytes: int = MAX_ARTIFACT_BYTES,
) -> int:
    """Verify and (unless ``verify_only``) provision model artifacts into ``models_dir``."""
    if manifest_path.is_symlink():
        print(f"ERROR: Refusing symlink manifest path: {manifest_path}", file=sys.stderr)
        return 1

    trust = load_trusted_manifest(
        manifest_path=manifest_path,
        public_key_path=public_key_path,
        require_signature=require_signature,
    )
    if not trust.trusted or trust.manifest is None:
        print(
            f"ERROR: Cannot trust artifact manifest at {manifest_path}: {trust.reason}\n"
            "Remediation: Ensure models/artifact_manifest.json is present, and in signature-enforced "
            "environments provide both <manifest>.sig and CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY.",
            file=sys.stderr,
        )
        return 1

    manifest = trust.manifest
    missing_keys = [
        key
        for key in ARTIFACTS
        if not isinstance(manifest.get(key), dict) or not manifest[key].get("sha256")
    ]
    if missing_keys:
        print(
            f"ERROR: Manifest {manifest_path} is missing expected entries for: {', '.join(missing_keys)}",
            file=sys.stderr,
        )
        return 1

    try:
        safe_paths = {
            key: _validate_safe_artifact_path(models_dir, filename)
            for key, filename in ARTIFACTS.items()
        }
    except ValueError as exc:
        print(f"ERROR: Unsafe artifact destination path: {exc}", file=sys.stderr)
        return 1

    if verify_only:
        all_ok = True
        for key, dest_path in safe_paths.items():
            status, actual_sha, expected_sha = check_artifact_integrity(
                dest_path, manifest, trust.trusted, key
            )
            print(
                f"{dest_path.name}: {status} (sha256={actual_sha or 'missing'}, expected={expected_sha})"
            )
            if status != "verified":
                all_ok = False
        if not all_ok:
            print(
                "Remediation: Run `python scripts/provision_artifacts.py` with network access "
                "or set CAMPUSPULSE_ARTIFACTS_BASE_URL to a reachable HTTPS mirror holding verified artifacts.",
                file=sys.stderr,
            )
            return 1
        return 0

    if if_enabled:
        flag = os.environ.get("CAMPUSPULSE_PROVISION_ARTIFACTS", "false").strip().lower()
        if flag not in {"1", "true", "yes"}:
            print(
                "INFO: CAMPUSPULSE_PROVISION_ARTIFACTS is disabled (API-only deployment mode). "
                "Trusted manifest signature verified; skipping remote model download. "
                "/model-info will report 'unavailable' until artifacts are provisioned."
            )
            return 0

    explicit_hosts = allowed_hosts or _parse_allowed_hosts(
        os.environ.get("CAMPUSPULSE_ARTIFACTS_ALLOWED_HOSTS")
    )
    raw_base_url = (
        base_url
        or os.environ.get("CAMPUSPULSE_ARTIFACTS_BASE_URL", "")
        or DEFAULT_BASE_URL
    )
    try:
        resolved_base_url, effective_hosts = _validate_base_url(
            raw_base_url, explicit_allowed_hosts=explicit_hosts
        )
    except ValueError as exc:
        print(f"ERROR: Invalid artifact source URL configuration: {exc}", file=sys.stderr)
        return 1

    for key, dest_path in safe_paths.items():
        status, actual_sha, _ = check_artifact_integrity(
            dest_path, manifest, trust.trusted, key
        )
        expected_sha = manifest[key]["sha256"]
        if not force and status == "verified":
            print(f"OK (already verified): {dest_path} (sha256={actual_sha})")
            continue

        url = f"{resolved_base_url}/{dest_path.name}"
        print(f"Downloading {url} -> {dest_path} ...")
        try:
            verified_sha = _download_and_verify(
                url=url,
                dest_path=dest_path,
                expected_sha256=expected_sha,
                allowed_hosts=effective_hosts,
                timeout=timeout,
                max_bytes=max_bytes,
            )
        except httpx.HTTPStatusError as exc:
            print(
                f"ERROR: Failed to download {dest_path.name} from {url} (HTTP {exc.response.status_code}).\n"
                "Remediation: Confirm the GitHub Release assets for this tag are published or set "
                "--base-url / CAMPUSPULSE_ARTIFACTS_BASE_URL to your HTTPS artifact mirror.",
                file=sys.stderr,
            )
            return 1
        except httpx.HTTPError as exc:
            print(
                f"ERROR: Network error downloading {dest_path.name} from {url}: {exc}\n"
                "Remediation: Check outbound network access or configure an accessible HTTPS mirror via "
                "--base-url / CAMPUSPULSE_ARTIFACTS_BASE_URL.",
                file=sys.stderr,
            )
            return 1
        except ValueError as exc:
            print(f"ERROR: Verification failed for {dest_path.name}: {exc}", file=sys.stderr)
            return 1

        print(f"VERIFIED: {dest_path} (sha256={verified_sha})")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path(os.environ.get("CAMPUSPULSE_MODELS_DIR", str(DEFAULT_MODELS_DIR))),
        help="Target directory for .joblib artifacts (default: models/).",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(
            os.environ.get("CAMPUSPULSE_ARTIFACT_MANIFEST_PATH", str(DEFAULT_MANIFEST_PATH))
        ),
        help="Path to trusted artifact_manifest.json.",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Base URL serving extra_trees_regressor.joblib and extra_trees_classifier.joblib "
        "(overrides CAMPUSPULSE_ARTIFACTS_BASE_URL).",
    )
    parser.add_argument(
        "--allowed-hosts",
        default=None,
        help="Comma-separated allowlist of trusted download/redirect hostnames "
        "(overrides CAMPUSPULSE_ARTIFACTS_ALLOWED_HOSTS).",
    )
    parser.add_argument(
        "--public-key",
        type=Path,
        default=(
            Path(os.environ["CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY"])
            if os.environ.get("CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY")
            else None
        ),
        help="Optional RSA PEM public key to verify <manifest>.sig.",
    )
    parser.add_argument(
        "--require-signature",
        action="store_true",
        default=None,
        help="Require RSA-PSS signature verification on artifact_manifest.json.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify existing local artifacts against the manifest without downloading.",
    )
    parser.add_argument(
        "--if-enabled",
        action="store_true",
        help="After validating the manifest/signature, download only when CAMPUSPULSE_PROVISION_ARTIFACTS=true.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download and re-verify artifacts even if matching files exist locally.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Read timeout in seconds per artifact request (default: 120; connect timeout 10s).",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=MAX_ARTIFACT_BYTES,
        help=f"Maximum permitted artifact download size in bytes (default: {MAX_ARTIFACT_BYTES}).",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return provision_artifacts(
        models_dir=args.models_dir,
        manifest_path=args.manifest,
        base_url=args.base_url,
        allowed_hosts=_parse_allowed_hosts(args.allowed_hosts),
        public_key_path=args.public_key,
        require_signature=args.require_signature,
        verify_only=args.verify_only,
        if_enabled=args.if_enabled,
        force=args.force,
        timeout=args.timeout,
        max_bytes=args.max_bytes,
    )


if __name__ == "__main__":
    raise SystemExit(main())
