"""Regression tests for scripts/provision_artifacts.py using a local HTTP server fixture."""

from __future__ import annotations

import hashlib
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from scripts.provision_artifacts import provision_artifacts


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        return


@pytest.fixture
def local_artifact_server(tmp_path):
    """Serve staged test artifact payloads over loopback HTTP."""
    serve_dir = tmp_path / "remote_release"
    serve_dir.mkdir()

    reg_bytes = b"dummy-verified-regressor-bytes-v1"
    clf_bytes = b"dummy-verified-classifier-bytes-v1"
    (serve_dir / "extra_trees_regressor.joblib").write_bytes(reg_bytes)
    (serve_dir / "extra_trees_classifier.joblib").write_bytes(clf_bytes)

    manifest = {
        "version": 1,
        "regression": {"sha256": hashlib.sha256(reg_bytes).hexdigest()},
        "classification": {"sha256": hashlib.sha256(clf_bytes).hexdigest()},
    }

    handler = partial(_QuietHandler, directory=str(serve_dir))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield {
            "base_url": f"http://127.0.0.1:{server.server_port}",
            "serve_dir": serve_dir,
            "manifest": manifest,
            "reg_bytes": reg_bytes,
            "clf_bytes": clf_bytes,
        }
    finally:
        server.shutdown()
        server.server_close()


def _write_manifest(tmp_path: Path, manifest: dict) -> tuple[Path, Path]:
    models_dir = tmp_path / "models"
    models_dir.mkdir(exist_ok=True)
    manifest_path = models_dir / "artifact_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return models_dir, manifest_path


def test_provision_downloads_and_verifies_valid_artifacts(tmp_path, local_artifact_server):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])

    rc = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
    )
    assert rc == 0
    assert (models_dir / "extra_trees_regressor.joblib").read_bytes() == local_artifact_server["reg_bytes"]
    assert (models_dir / "extra_trees_classifier.joblib").read_bytes() == local_artifact_server["clf_bytes"]
    assert not list(models_dir.glob("*.part"))

    # Subsequent --verify-only confirms verified status cleanly
    assert provision_artifacts(models_dir=models_dir, manifest_path=manifest_path, verify_only=True) == 0


def test_provision_fails_when_remote_artifact_missing(tmp_path, local_artifact_server):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])
    (local_artifact_server["serve_dir"] / "extra_trees_classifier.joblib").unlink()

    rc = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
    )
    assert rc == 1
    assert not (models_dir / "extra_trees_classifier.joblib").exists()
    assert not list(models_dir.glob("*.part"))


def test_provision_rejects_corrupted_checksum_and_leaves_no_bad_file(tmp_path, local_artifact_server):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])
    (local_artifact_server["serve_dir"] / "extra_trees_regressor.joblib").write_bytes(b"tampered-payload")

    rc = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
    )
    assert rc == 1
    assert not (models_dir / "extra_trees_regressor.joblib").exists()
    assert not list(models_dir.glob("*.part"))


def test_provision_enforces_rsa_pss_signature_and_rejects_invalid_signature(tmp_path, local_artifact_server):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    pub_path = tmp_path / "manifest_pub.pem"
    pub_path.write_bytes(public_pem)

    manifest_bytes = manifest_path.read_bytes()
    valid_sig = private_key.sign(
        manifest_bytes,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
        hashes.SHA256(),
    )
    sig_path = manifest_path.with_suffix(".json.sig")
    sig_path.write_bytes(valid_sig)

    # Valid signature succeeds
    rc_ok = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
        public_key_path=pub_path,
        require_signature=True,
    )
    assert rc_ok == 0

    # Tampered signature fails closed and never downloads/trusts
    (models_dir / "extra_trees_regressor.joblib").unlink()
    sig_path.write_bytes(b"invalid-signature-bytes")
    rc_bad = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
        public_key_path=pub_path,
        require_signature=True,
    )
    assert rc_bad == 1
    assert not (models_dir / "extra_trees_regressor.joblib").exists()


def test_provision_rejects_remote_insecure_http_url(tmp_path, local_artifact_server):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])
    rc = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url="http://releases.example.com/v1.0.0",
    )
    assert rc == 1
    assert not (models_dir / "extra_trees_regressor.joblib").exists()


def test_provision_rejects_untrusted_redirect_host(tmp_path, local_artifact_server):
    """Redirect to a host outside the allowlist must fail closed."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class RedirectHandler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(302)
            self.send_header("Location", "https://untrusted.example.com/evil.joblib")
            self.end_headers()

        def log_message(self, format, *args):  # noqa: A002
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])
        rc = provision_artifacts(
            models_dir=models_dir,
            manifest_path=manifest_path,
            base_url=f"http://127.0.0.1:{server.server_port}",
        )
        assert rc == 1
        assert not (models_dir / "extra_trees_regressor.joblib").exists()
        assert not list(models_dir.glob("*.part"))
    finally:
        server.shutdown()
        server.server_close()


def test_provision_rejects_https_to_http_downgrade_url():
    from scripts.provision_artifacts import _validate_url

    with pytest.raises(ValueError, match="downgrade"):
        _validate_url(
            "http://127.0.0.1:8000/file.joblib",
            allowed_hosts=frozenset({"127.0.0.1"}),
            require_https_only=True,
        )


def test_provision_enforces_max_bytes_ceiling(tmp_path, local_artifact_server):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])
    rc = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
        max_bytes=10,
    )
    assert rc == 1
    assert not (models_dir / "extra_trees_regressor.joblib").exists()
    assert not list(models_dir.glob("*.part"))


def test_provision_rejects_symlink_target_and_path_traversal(tmp_path, monkeypatch):
    from scripts.provision_artifacts import _validate_safe_artifact_path

    models_dir = tmp_path / "models"
    models_dir.mkdir()
    with pytest.raises(ValueError, match="traversal"):
        _validate_safe_artifact_path(models_dir, "../escape.joblib")

    outside = tmp_path / "outside.txt"
    outside.write_text("target", encoding="utf-8")
    link = models_dir / "extra_trees_regressor.joblib"
    try:
        link.symlink_to(outside)
    except OSError:
        link.write_bytes(b"simulated-symlink-target")
        monkeypatch.setattr(Path, "is_symlink", lambda self: self == link)
    with pytest.raises(ValueError, match="symlink"):
        _validate_safe_artifact_path(models_dir, "extra_trees_regressor.joblib")


def test_provision_if_enabled_respects_api_only_vs_enabled_modes(tmp_path, local_artifact_server, monkeypatch):
    models_dir, manifest_path = _write_manifest(tmp_path, local_artifact_server["manifest"])

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_path = tmp_path / "manifest_pub.pem"
    pub_path.write_bytes(
        private_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    sig_path = manifest_path.with_suffix(".json.sig")
    sig_path.write_bytes(
        private_key.sign(
            manifest_path.read_bytes(),
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
            hashes.SHA256(),
        )
    )

    # API-only mode validates signed manifest cleanly and skips downloading binaries
    monkeypatch.setenv("CAMPUSPULSE_PROVISION_ARTIFACTS", "false")
    rc_api_only = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
        public_key_path=pub_path,
        require_signature=True,
        if_enabled=True,
    )
    assert rc_api_only == 0
    assert not (models_dir / "extra_trees_regressor.joblib").exists()

    # Enabled mode downloads, verifies signature and hashes, and writes artifacts
    monkeypatch.setenv("CAMPUSPULSE_PROVISION_ARTIFACTS", "true")
    rc_enabled = provision_artifacts(
        models_dir=models_dir,
        manifest_path=manifest_path,
        base_url=local_artifact_server["base_url"],
        public_key_path=pub_path,
        require_signature=True,
        if_enabled=True,
    )
    assert rc_enabled == 0
    assert (models_dir / "extra_trees_regressor.joblib").exists()
    assert (models_dir / "extra_trees_classifier.joblib").exists()


def test_sign_manifest_idempotent_and_rejects_incomplete_keypair(tmp_path):
    from scripts.sign_artifact_manifest import ensure_keypair, sign_manifest

    manifest_path = tmp_path / "artifact_manifest.json"
    manifest_path.write_text('{"version": 1}\n', encoding="utf-8")
    priv_path = tmp_path / "keys" / "priv.pem"
    pub_path = tmp_path / "pub.pem"

    sig_path = sign_manifest(
        manifest_path=manifest_path,
        private_key_path=priv_path,
        public_key_path=pub_path,
        verify_binaries=False,
        allow_in_repo_private_for_test=True,
    )
    assert sig_path.exists()
    first_pub = pub_path.read_bytes()

    # Second run reuses existing identity without regenerating keypair
    _, created = ensure_keypair(
        private_key_path=priv_path,
        public_key_path=pub_path,
        allow_in_repo_private_for_test=True,
    )
    assert created is False
    assert pub_path.read_bytes() == first_pub

    # Missing private key with existing public key fails closed instead of overwriting
    priv_path.unlink()
    with pytest.raises(RuntimeError, match="Incomplete existing signing identity"):
        ensure_keypair(
            private_key_path=priv_path,
            public_key_path=pub_path,
            allow_in_repo_private_for_test=True,
        )


def test_api_model_info_enforces_rsa_pss_and_fails_closed_on_missing_or_bad_sig(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import api.main as main
    from scripts.sign_artifact_manifest import sign_manifest

    reg_bin = tmp_path / "extra_trees_regressor.joblib"
    clf_bin = tmp_path / "extra_trees_classifier.joblib"
    reg_bin.write_bytes(b"reg-bytes")
    clf_bin.write_bytes(b"clf-bytes")
    manifest_path = tmp_path / "artifact_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "regression": {"sha256": hashlib.sha256(b"reg-bytes").hexdigest()},
                "classification": {"sha256": hashlib.sha256(b"clf-bytes").hexdigest()},
            }
        ),
        encoding="utf-8",
    )
    priv_path = tmp_path / "keys" / "priv.pem"
    pub_path = tmp_path / "pub.pem"
    sig_path = sign_manifest(
        manifest_path=manifest_path,
        private_key_path=priv_path,
        public_key_path=pub_path,
        verify_binaries=True,
        allow_in_repo_private_for_test=True,
    )

    monkeypatch.setattr(main, "REGRESSION_MODEL_PATH", reg_bin)
    monkeypatch.setattr(main, "CLASSIFICATION_MODEL_PATH", clf_bin)
    monkeypatch.setattr(main, "ARTIFACT_MANIFEST_PATH", manifest_path)
    monkeypatch.setattr(main, "ARTIFACT_MANIFEST_PUBLIC_KEY_PATH", pub_path)
    monkeypatch.setattr(main, "REQUIRE_SIGNATURE_ENFORCEMENT", True)

    with TestClient(main.app) as c:
        ok_resp = c.get("/model-info").json()
        assert ok_resp["regression"]["artifact_status"] == "verified"
        assert ok_resp["classification"]["artifact_status"] == "verified"

        # Tampered signature fails closed
        sig_path.write_bytes(b"tampered-sig")
        bad_sig_resp = c.get("/model-info").json()
        assert bad_sig_resp["regression"]["artifact_status"] == "unavailable"

        # Missing public key file fails closed (no 500 error)
        monkeypatch.setattr(main, "ARTIFACT_MANIFEST_PUBLIC_KEY_PATH", tmp_path / "nonexistent.pem")
        missing_key_resp = c.get("/model-info")
        assert missing_key_resp.status_code == 200
        assert missing_key_resp.json()["regression"]["artifact_status"] == "unavailable"
