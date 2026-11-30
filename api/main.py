"""
CAMPUSPULSE AI — AGGREGATE ANALYTICS API
Phase 5: Model Serving (Responsible AI — Aggregate Only)

This service is intentionally aggregate-only. It does NOT expose individual
student predictions, mental health scores, or stress classifications. See
docs/governance/RESPONSIBLE_AI.md for the authoritative governance rules.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import math
import os
import threading
import time
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

# Optional cryptography support for manifest signature verification.
try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.exceptions import InvalidSignature as _CryptoInvalidSignature

    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False

    class _CryptoInvalidSignature(Exception):
        pass

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"

REGRESSION_MODEL_PATH = MODELS_DIR / "extra_trees_regressor.joblib"
CLASSIFICATION_MODEL_PATH = MODELS_DIR / "extra_trees_classifier.joblib"

ARTIFACT_MANIFEST_PATH = Path(
    os.environ.get(
        "CAMPUSPULSE_ARTIFACT_MANIFEST_PATH",
        str(MODELS_DIR / "artifact_manifest.json"),
    )
)

ARTIFACT_MANIFEST_PUBLIC_KEY_PATH = (
    Path(os.environ["CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY"])
    if os.environ.get("CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY")
    else None
)

CAMPUSPULSE_ENV = os.environ.get("CAMPUSPULSE_ENV", "development").strip().lower()
REQUIRE_SIGNATURE_ENFORCEMENT = CAMPUSPULSE_ENV == "production"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logger = logging.getLogger("campuspulse.api")


def _configure_logging() -> None:
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)


_configure_logging()

# Startup warnings
if REQUIRE_SIGNATURE_ENFORCEMENT:
    if ARTIFACT_MANIFEST_PUBLIC_KEY_PATH is None:
        logger.critical(
            "CAMPUSPULSE_ENV=production but CAMPUSPULSE_ARTIFACT_MANIFEST_PUBLIC_KEY "
            "is not set: signature enforcement is required but unavailable; "
            "artifact verification will report unavailable (fail closed)."
        )
    elif not HAS_CRYPTOGRAPHY:
        logger.critical(
            "CAMPUSPULSE_ENV=production but the `cryptography` package is not "
            "installed: manifest signature verification is unavailable; "
            "artifact verification will report unavailable (fail closed)."
        )
    else:
        logger.info(
            "CAMPUSPULSE_ENV=production: manifest signature enforcement enabled."
        )
else:
    if ARTIFACT_MANIFEST_PUBLIC_KEY_PATH is None:
        logger.warning(
            "CAMPUSPULSE_ENV=development: artifact manifest verification uses "
            "hash-only (unsigned) trust. The manifest is NOT authenticated."
        )

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SERVICE_VERSION = "0.5.0"
MIN_COHORT_SIZE = 5
MAX_COHORT_RECORDS = 10_000
MAX_BODY_BYTES = 256 * 1024

VALID_STRESS_LEVELS = ["Low", "Medium", "High", "Very High"]

RESPONSIBLE_AI_DISCLAIMER = (
    "CampusPulse AI provides aggregate, research-grade insights only. It does "
    "not constitute a clinical diagnosis, must not be used to rank "
    "individual students. See docs/governance/RESPONSIBLE_AI.md."
)

# ---------------------------------------------------------------------------
# Phase B — Repeated-query privacy governance
#
# Complementary suppression (L1) neutralizes single-response reconstruction,
# but it does not protect against an adversary who issues many overlapping
# queries across cohorts and dimensions to infer suppressed subgroups via
# differencing or reconstruction. This layer adds query governance:
#   - a whitelist of approved aggregation dimensions,
#   - query normalization + equivalent-query detection,
#   - a per-client/query budget with enforced rejection when exhausted,
#   - a persistent governance state interface (in-memory for Phase B;
#     Redis/DB integration deferred to Phase C),
#   - fail-closed safe behavior when governance state is unavailable.
# ---------------------------------------------------------------------------

APPROVED_DIMENSIONS: frozenset[str] = frozenset({
    "gender",
    "academic_level",
    "country",
    "platform",
    "purpose",
    "stress_level",
})

def _governance_budget() -> int:
    try:
        return max(1, int(os.environ.get("CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET", "1000")))
    except ValueError:
        return 1000


def _governance_window_seconds() -> int:
    try:
        return max(1, int(os.environ.get("CAMPUSPULSE_GOVERNANCE_WINDOW_SECONDS", "3600")))
    except ValueError:
        return 3600

# ---------------------------------------------------------------------------
# Persistent governance state interface
#
# Phase B implements the interface in memory (single-process). Phase C may
# swap in a Redis/DB-backed implementation without changing the call sites.
# ---------------------------------------------------------------------------


class GovernanceState(ABC):
    """Abstract persistent state for repeated-query privacy governance."""

    @abstractmethod
    def record_query(self, client_id: str, query_key: str, now: float) -> None:
        """Record that `client_id` issued `query_key` at time `now`."""
        raise NotImplementedError

    @abstractmethod
    def query_count(self, client_id: str, query_key: str, now: float) -> int:
        """Return the number of times `client_id` issued `query_key` within the
        current rolling window ending at `now`."""
        raise NotImplementedError

    @abstractmethod
    def total_query_count(self, client_id: str, now: float) -> int:
        """Return the total number of queries `client_id` has issued within the
        current rolling window ending at `now` (across all query keys)."""
        raise NotImplementedError

    @abstractmethod
    def is_equivalent_query(self, query_key: str) -> bool:
        """Return True if `query_key` has been seen before (equivalent query
        already recorded)."""
        raise NotImplementedError


class InMemoryGovernanceState(GovernanceState):
    """Process-local, bounded-memory governance state.

    Bounded by evicting stale window entries on each access so memory growth
    is capped by the number of distinct (client, query, window) tuples active
    at once rather than by total query volume.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # client_id -> query_key -> deque of timestamps
        self._timestamps: dict[str, dict[str, deque[float]]] = defaultdict(
            lambda: defaultdict(deque)
        )
        # Set of query keys ever seen (for equivalent-query detection).
        self._seen_query_keys: set[str] = set()

    def _window_seconds(self) -> int:
        """Read window seconds dynamically so env var changes take effect."""
        return _governance_window_seconds()

    def _evict_stale(self, client_id: str, query_key: str, now: float) -> None:
        cutoff = now - self._window_seconds()
        dq = self._timestamps[client_id][query_key]
        while dq and dq[0] < cutoff:
            dq.popleft()
        if not dq:
            self._timestamps[client_id].pop(query_key, None)
            if not self._timestamps[client_id]:
                self._timestamps.pop(client_id, None)

    def record_query(self, client_id: str, query_key: str, now: float) -> None:
        with self._lock:
            self._timestamps[client_id][query_key].append(now)
            self._seen_query_keys.add(query_key)

    def query_count(self, client_id: str, query_key: str, now: float) -> int:
        with self._lock:
            self._evict_stale(client_id, query_key, now)
            return len(self._timestamps.get(client_id, {}).get(query_key, deque()))

    def total_query_count(self, client_id: str, now: float) -> int:
        with self._lock:
            total = 0
            for query_key in list(self._timestamps.get(client_id, {}).keys()):
                self._evict_stale(client_id, query_key, now)
                total += len(self._timestamps[client_id][query_key])
            return total

    def is_equivalent_query(self, query_key: str) -> bool:
        with self._lock:
            return query_key in self._seen_query_keys

    def reset(self) -> None:
        """Reset state for testing."""
        with self._lock:
            self._timestamps.clear()
            self._seen_query_keys.clear()


# Module-level governance state singleton. Swappable for Phase C (Redis/DB).
governance_state: GovernanceState = InMemoryGovernanceState()


def _governance_client_id(request: Request) -> str:
    """Stable client identifier for governance tracking.

    Falls back to the direct peer address (same fail-safe basis as rate
    limiting). Trusted-proxy headers are NOT used here to avoid proxy-spoofing
    of governance identity; rate limiting already handles that boundary.
    """
    return request.client.host if request.client else "unknown"


def _normalize_query(payload: dict) -> str:
    """Normalize an aggregate query into a canonical signature.

    Equivalent queries (same dimensions, same category sets up to ordering,
    same cohort-size band) produce the same key so that repeated/overlapping
    differencing attempts are detected as the same query rather than as
    independent ones.
    """
    records = payload.get("records", []) or []
    # Cohort-size banding: bucket sizes into coarse bands so that adjacent
    # cohort sizes are treated as equivalent queries (prevents band-hopping
    # to evade per-query budgets).
    def band(size: int) -> str:
        if size < MIN_COHORT_SIZE:
            return "<5"
        if size <= 20:
            return "5-20"
        if size <= 100:
            return "21-100"
        if size <= 1000:
            return "101-1000"
        return ">1000"

    dimensions_seen: list[str] = []
    category_signature: list[tuple[str, tuple[str, ...]]] = []
    cohort_bands: list[str] = []

    for record in records:
        size = record.get("cohort_size") if isinstance(record, dict) else None
        cohort_bands.append(band(size) if isinstance(size, int) else "unknown")
        for dim in sorted(APPROVED_DIMENSIONS):
            counts = record.get(f"{dim}_counts") if isinstance(record, dict) else None
            if isinstance(counts, dict) and counts:
                categories = tuple(sorted(str(k) for k in counts.keys()))
                dimensions_seen.append(dim)
                category_signature.append((dim, categories))

    canonical = {
        "dimensions": dimensions_seen,
        "categories": category_signature,
        "cohort_bands": sorted(cohort_bands),
    }
    return json.dumps(canonical, sort_keys=True)


def _enforce_query_governance(request: Request, payload: dict) -> None:
    """Enforce repeated-query governance on an incoming aggregate query.

    Fail-closed: if governance state cannot be consulted, the request is
    rejected with 503 rather than allowed through ungoverned.
    """
    try:
        client_id = _governance_client_id(request)
        query_key = _normalize_query(payload)
        now = time.time()
        budget = _governance_budget()

        # Equivalent-query detection: reject exact-repeat queries beyond the
        # per-query budget.
        per_query = governance_state.query_count(client_id, query_key, now)
        if per_query >= budget:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Query budget exceeded for this query.",
            )

        # Total per-client budget across all queries.
        total = governance_state.total_query_count(client_id, now)
        if total >= budget:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Total query budget exceeded.",
            )

        # Record the query only after it passes enforcement.
        governance_state.record_query(client_id, query_key, now)
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - defensive fail-closed
        logger.exception("Governance enforcement failed, failing closed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Query governance temporarily unavailable.",
        )


# ---------------------------------------------------------------------------
# Configuration (environment-based)
# ---------------------------------------------------------------------------


def _get_api_keys() -> set[str]:
    keys: set[str] = set()
    single = os.environ.get("CAMPUSPULSE_API_KEY", "").strip()
    if single:
        keys.add(single)
    multi = os.environ.get("CAMPUSPULSE_API_KEYS", "")
    for part in multi.split(","):
        part = part.strip()
        if part:
            keys.add(part)
    return keys


def _auth_enabled() -> bool:
    return bool(_get_api_keys())


def _rate_limit_config() -> tuple[int, int]:
    try:
        max_requests = int(os.environ.get("CAMPUSPULSE_RATE_LIMIT_MAX", "60"))
    except ValueError:
        max_requests = 60
    try:
        window_seconds = int(os.environ.get("CAMPUSPULSE_RATE_LIMIT_WINDOW", "60"))
    except ValueError:
        window_seconds = 60
    return max(1, max_requests), max(1, window_seconds)


def _cors_origins() -> list[str]:
    raw = os.environ.get("CAMPUSPULSE_CORS_ORIGINS", "").strip()
    if not raw:
        return []
    return [o.strip() for o in raw.split(",") if o.strip()]


def _trusted_proxies() -> set[str]:
    raw = os.environ.get("CAMPUSPULSE_TRUSTED_PROXIES", "").strip()
    if not raw:
        return set()
    return {p.strip() for p in raw.split(",") if p.strip()}


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
bearer_scheme = HTTPBearer(auto_error=False)


def _constant_time_key_match(presented: str) -> bool:
    matched = False
    for key in _get_api_keys():
        if hmac.compare_digest(presented, key):
            matched = True
    return matched


def require_auth(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> None:
    if not _auth_enabled():
        return
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not _constant_time_key_match(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = threading.Lock()


def _client_ip(request: Request) -> str:
    trusted = _trusted_proxies()
    if trusted:
        x_forwarded_for = request.headers.get("x-forwarded-for")
        x_real_ip = request.headers.get("x-real-ip")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0].strip()
            if ip in trusted:
                return ip
        if x_real_ip:
            ip = x_real_ip.strip()
            if ip in trusted:
                return ip
    return request.client.host if request.client else "unknown"


def _check_rate_limit(request: Request) -> None:
    ip = _client_ip(request)
    max_requests, window_seconds = _rate_limit_config()
    now = time.time()
    with _rate_lock:
        bucket = _rate_buckets[ip]
        while bucket and now - bucket[0] >= window_seconds:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded.",
            )
        bucket.append(now)


# ---------------------------------------------------------------------------
# Request body guard
# ---------------------------------------------------------------------------
async def _body_size_guard(request: Request, call_next):
    # Only limit payload for routes that accept data.
    if request.method in ("POST", "PUT", "PATCH") and request.url.path == "/aggregate/stats":
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > MAX_BODY_BYTES:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request body too large."},
                    )
            except ValueError:
                pass
    return await call_next(request)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class AggregateFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cohort_size: StrictInt = Field(ge=1, le=MAX_COHORT_RECORDS)
    gender_counts: dict[str, StrictInt]
    academic_level_counts: dict[str, StrictInt]
    country_counts: dict[str, StrictInt]
    platform_counts: dict[str, StrictInt]
    purpose_counts: dict[str, StrictInt]
    stress_level_counts: dict[str, StrictInt]
    total_usage_hours: float = Field(ge=0.0)
    total_study_hours: float = Field(ge=0.0)
    total_sleep_hours: float = Field(ge=0.0)
    total_physical_activity_hours: float = Field(ge=0.0)

    @field_validator(
        "gender_counts",
        "academic_level_counts",
        "country_counts",
        "platform_counts",
        "purpose_counts",
        "stress_level_counts",
        mode="before",
    )
    @classmethod
    def _validate_counts(cls, v):
        if not isinstance(v, dict):
            raise ValueError("must be a dict")
        for val in v.values():
            if not isinstance(val, int) or isinstance(val, bool):
                raise ValueError("counts must be int (not bool)")
            if val < 0:
                raise ValueError("counts must be non-negative")
        return v


class AggregateRequest(BaseModel):
    records: list[AggregateFeatures] = Field(min_length=1, max_length=MAX_COHORT_RECORDS)


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="CampusPulse AI — Aggregate Analytics API", version=SERVICE_VERSION)
app.middleware("http")(_body_size_guard)


@app.exception_handler(RequestValidationError)
async def _validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Invalid request payload."},
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
async def root():
    return {
        "service": "CampusPulse AI — Aggregate Analytics API",
        "version": SERVICE_VERSION,
        "responsible_ai_note": RESPONSIBLE_AI_DISCLAIMER,
        "endpoints": ["/health", "/model-info", "/aggregate/stats"],
    }


@app.get("/health")
async def health():
    return {"status": "ok", "auth_enabled": _auth_enabled()}


def _sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_public_key():
    if ARTIFACT_MANIFEST_PUBLIC_KEY_PATH is None:
        return None
    with ARTIFACT_MANIFEST_PUBLIC_KEY_PATH.open("rb") as f:
        pem_data = f.read()
    return serialization.load_pem_public_key(pem_data)


def _verify_manifest_signature(manifest_path: Path, public_key) -> tuple[bool, str]:
    sig_path = manifest_path.with_suffix(manifest_path.suffix + ".sig")
    if not sig_path.exists():
        return False, "No signature file found"
    try:
        with sig_path.open("rb") as f:
            signature = f.read()
        with manifest_path.open("rb") as f:
            manifest_bytes = f.read()
        public_key.verify(
            signature,
            manifest_bytes,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.DIGEST_LENGTH,
            ),
            hashes.SHA256(),
        )
        return True, "Signature valid"
    except Exception as e:
        return False, f"Verification failed: {e}"


def _can_verify_signature() -> bool:
    """Check if signature verification is possible (public key configured and cryptography available)."""
    return ARTIFACT_MANIFEST_PUBLIC_KEY_PATH is not None and HAS_CRYPTOGRAPHY


@app.get("/model-info")
async def model_info():
    reg_present = REGRESSION_MODEL_PATH.exists()
    cls_present = CLASSIFICATION_MODEL_PATH.exists()

    manifest: dict | None = None
    manifest_trusted = False
    if ARTIFACT_MANIFEST_PATH.exists():
        try:
            manifest = json.loads(ARTIFACT_MANIFEST_PATH.read_text(encoding="utf-8"))
        except:
            manifest = None

        if manifest:
            if REQUIRE_SIGNATURE_ENFORCEMENT:
                if _can_verify_signature():
                    pk = _load_public_key()
                    verified, _ = _verify_manifest_signature(ARTIFACT_MANIFEST_PATH, pk)
                    if verified:
                        manifest_trusted = True
            else:
                if ARTIFACT_MANIFEST_PUBLIC_KEY_PATH is not None and not HAS_CRYPTOGRAPHY:
                    # Signature enforcement is configured but cryptography is missing:
                    # fail-closed — do not trust the manifest.
                    manifest_trusted = False
                else:
                    manifest_trusted = True

    def get_status(path, key):
        if not path.exists():
            return "unavailable", None, None
        calc = _sha256_of(path)
        expected = None
        if manifest_trusted and manifest and key in manifest:
            expected = manifest[key].get("sha256")

        status = "unavailable"
        if expected:
            status = "verified" if calc == expected else "mismatch"
        elif manifest_trusted and manifest and key in manifest:
            # Manifest exists and is trusted but no expected hash for this model
            status = "unavailable"
        return status, calc, expected

    reg_status, reg_calc, reg_exp = get_status(REGRESSION_MODEL_PATH, "regression")
    cls_status, cls_calc, cls_exp = get_status(CLASSIFICATION_MODEL_PATH, "classification")

    return {
        "regression": {
            "experiment_id": "EXP-REG-008",
            "artifact_present": reg_present,
            "artifact_sha256": reg_calc,
            "artifact_expected_sha256": reg_exp,
            "artifact_status": reg_status,
        },
        "classification": {
            "experiment_id": "EXP-CLS-007",
            "artifact_present": cls_present,
            "artifact_sha256": cls_calc,
            "artifact_expected_sha256": cls_exp,
            "artifact_status": cls_status,
            "classes": VALID_STRESS_LEVELS,
        },
        "responsible_ai_note": RESPONSIBLE_AI_DISCLAIMER,
    }


def _distribution(counts: dict[str, int], force_suppress: bool = False) -> dict:
    suppressed = force_suppress or any(v < MIN_COHORT_SIZE for v in counts.values())
    if suppressed:
        return {"counts": None, "percentages": None, "suppressed": True}

    total = sum(counts.values())
    percentages = {k: round((v / total) * 100.0, 2) for k, v in counts.items()} if total > 0 else {}
    return {"counts": counts, "percentages": percentages, "suppressed": False}


@app.post("/aggregate/stats", dependencies=[Depends(_check_rate_limit)])
async def aggregate_stats(
    request: Request,
    payload: AggregateRequest,
    _: Annotated[None, Depends(require_auth)],
):
    # Phase B: repeated-query privacy governance (fail-closed).
    _enforce_query_governance(request, payload.model_dump())

    results = []
    for r in payload.records:
        force_suppress = r.cohort_size < MIN_COHORT_SIZE
        results.append({
            "cohort_size": r.cohort_size,
            "gender": _distribution(r.gender_counts, force_suppress=force_suppress),
            "academic_level": _distribution(r.academic_level_counts, force_suppress=force_suppress),
            "country": _distribution(r.country_counts, force_suppress=force_suppress),
            "platform": _distribution(r.platform_counts, force_suppress=force_suppress),
            "purpose": _distribution(r.purpose_counts, force_suppress=force_suppress),
            "stress_level": _distribution(r.stress_level_counts, force_suppress=force_suppress),
            "mean_usage_hours": round(r.total_usage_hours / r.cohort_size, 2),
            "mean_study_hours": round(r.total_study_hours / r.cohort_size, 2),
            "mean_sleep_hours": round(r.total_sleep_hours / r.cohort_size, 2),
            "mean_physical_activity_hours": round(r.total_physical_activity_hours / r.cohort_size, 2),
        })

    if len(results) == 1:
        # Single cohort: return fields at top level for backward compatibility
        single = results[0]
        single["responsible_ai_note"] = RESPONSIBLE_AI_DISCLAIMER
        return single

    return {"cohort_count": len(results), "cohorts": results, "responsible_ai_note": RESPONSIBLE_AI_DISCLAIMER}
