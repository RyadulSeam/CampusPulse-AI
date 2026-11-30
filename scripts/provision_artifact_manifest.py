#!/usr/bin/env python3
"""Provision a trusted artifact-integrity manifest for CampusPulse AI model artifacts.

This script is run by an operator OUT-OF-BAND (independently of the model
artifacts) to generate `models/artifact_manifest.json`, the deployment-controlled
trust anchor used by the API's L3 artifact-integrity verification.

Usage:
    python scripts/provision_artifact_manifest.py [--manifest PATH]

The manifest records the SHA-256 of each model artifact. If an artifact's bytes
change, its SHA-256 no longer matches the manifest and /model-info reports
"mismatch".

Security notes:
- The manifest is a hash list, NOT a signature. An attacker who can replace both
  an artifact and the manifest can forge verification. For higher assurance, sign
  the manifest and protect it with file-system permissions / out-of-band delivery.
  The API supports optional signature enforcement via
  CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY (fail-closed when enforcement is
  configured but no valid signature is present).
- Never regenerate the manifest from a potentially-tampered artifact. Generate it
  from integrity-verified artifacts obtained from a trusted build/CI system.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"

REGRESSION_MODEL_PATH = MODELS_DIR / "extra_trees_regressor.joblib"
CLASSIFICATION_MODEL_PATH = MODELS_DIR / "extra_trees_classifier.joblib"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(models_dir: Path = MODELS_DIR) -> dict:
    artifacts = {
        "regression": models_dir / "extra_trees_regressor.joblib",
        "classification": models_dir / "extra_trees_classifier.joblib",
    }
    manifest = {"version": 1}
    for key, path in artifacts.items():
        if not path.exists():
            print(f"warning: artifact not found, skipping: {path}", file=sys.stderr)
            continue
        manifest[key] = {"sha256": sha256_of(path)}
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest",
        default=os.environ.get(
            "CAMPUSPULSE_ARTIFACT_MANIFEST_PATH",
            str(MODELS_DIR / "artifact_manifest.json"),
        ),
        help="Path to write the manifest (default: models/artifact_manifest.json "
        "or CAMPUSPULSE_ARTIFACT_MANIFEST_PATH)",
    )
    args = parser.parse_args()

    manifest = build_manifest()
    if "regression" not in manifest or "classification" not in manifest:
        print(
            "error: missing one or more model artifacts; refusing to write "
            "incomplete manifest",
            file=sys.stderr,
        )
        return 1

    manifest_path = Path(args.manifest)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote trusted manifest to {manifest_path}")
    for key, entry in manifest.items():
        if key != "version":
            print(f"  {key}: {entry['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
