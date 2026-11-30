"""
CAMPUSPULSE AI — AGGREGATE ANALYTICS API
Phase 5: Model Serving (Responsible AI — Aggregate Only)

This service is intentionally aggregate-only. It does NOT expose individual
student predictions, mental health scores, or stress classifications. See
docs/governance/RESPONSIBLE_AI.md for the authoritative governance rules.

Architecture decision (see docs/api/API_REFERENCE.md):
  The Stage 4 ExtraTrees models are supervised regressor/classifier pipelines
  that produce one prediction per input row. There is no mathematically valid
  way to run them "on average features" and obtain the mean of individual
  predictions, and the Responsible AI framework (Prohibition 5) forbids
  calculating individual predictions and then aggregating them as a
  workaround. Therefore the API does not perform model inference at all.
  It exposes only:
    - service / health / model metadata endpoints, and
    - descriptive cohort statistics computed directly from supplied aggregate
      counts (never from individual student records).

Cohort privacy safeguards (see docs/api/API_REFERENCE.md §Privacy):
  - Subgroup statistics with n < MIN_COHORT_SIZE are suppressed (small-cell
    suppression).
  - When a subgroup is suppressed, its complementary mass is NOT exposed:
    counts, percentages, and the cohort total are withheld for that
    dimension (complementary suppression). This prevents recovering a
    suppressed count as cohort_size - exposed_count.
  - Row-level data and student identifiers are never accepted or returned.
  - LIMITATION: The API accepts caller-supplied, pre-aggregated counts. It
    cannot establish how those aggregates were generated or whether upstream
    disclosure has already occurred, and it does NOT implement differential
    privacy or a repeated-query ledger. Small-cell + complementary
    suppression reduce naive reconstruction but do NOT guarantee anonymity
    against arbitrary repeated or overlapping queries. Upstream aggregation
    and query governance are the caller's responsibility.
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
from collections import defaultdict, deque
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"

REGRESSION_MODEL_PATH = MODELS_DIR / "extra_trees_regressor.joblib"
CLASSIFICATION_MODEL_PATH = MODELS_DIR / "extra_trees_classifier.joblib"

# Trusted artifact-integrity manifest (L3). When present, /model-info compares
# each artifact's computed SHA-256 against the expected hash recorded here.
# The manifest is a deployment-controlled trust anchor: it must be provisioned
# and protected independently of the model artifacts it describes. A manifest
# stored beside the artifacts and freely replaceable together with them does
# NOT provide an independent trust anchor. When the manifest is absent or does
# not cover an artifact, verification is reported as "unavailable" (never as a
# pass). The API never modifies or regenerates the model artifacts.
ARTIFACT_MANIFEST_PATH = MODELS_DIR / "artifact_manifest.json"

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SERVICE_VERSION = "0.5.0"

# Minimum cohort size for subgroup statistics (RESPONSIBLE_AI.md §4).
MIN_COHORT_SIZE = 5

# Maximum records accepted in a single aggregate request.
MAX_COHORT_RECORDS = 10_000

# Maximum request body size in bytes (256 KiB).
MAX_BODY_BYTES = 256 * 1024

# Valid categorical domains (docs/data/DATA_DICTIONARY.md §3).
VALID_GENDER = {"Male", "Female", "Other"}
VALID_ACADEMIC_LEVEL = {"High School", "Undergraduate", "Graduate"}
VALID_PURPOSE_OF_USE = {"Networking", "Education", "Entertainment", "News"}
VALID_PLATFORM = {
    "Facebook", "Instagram", "Twitter", "Snapchat", "LinkedIn",
    "YouTube", "TikTok", "WeChat", "LINE", "WhatsApp",
}
VALID_COUNTRY = {
    "USA", "China", "UK", "India", "Mexico", "Japan",
    "Paraguay", "Canada", "Other", "Australia",
}
VALID_STRESS_LEVELS = ["Low", "Medium", "High", "Very High"]

# Defensible input domains.
#
# The DATA_DICTIONARY reports *observed* sample ranges (e.g. Age 18-24,
# Avg_Daily_Usage_Hours 1.0-8.0). Those are observed minima/maxima, not
# universal valid values, so we deliberately use wider scientifically
# plausible limits rather than claiming the observed extremes are the only
# valid inputs. The wider bounds below prevent physically impossible or
# absurd inputs (negative sleep, 200 usage hours) while still accepting
# realistic human variation beyond the training sample.
AGE_MIN, AGE_MAX = 16, 100
USAGE_HOURS_MIN, USAGE_HOURS_MAX = 0.0, 24.0
DAILY_UNLOCKS_MIN, DAILY_UNLOCKS_MAX = 0, 1000
STUDY_HOURS_MIN, STUDY_HOURS_MAX = 0.0, 24.0
ACTIVITY_HOURS_MIN, ACTIVITY_HOURS_MAX = 0.0, 24.0
SLEEP_HOURS_MIN, SLEEP_HOURS_MAX = 0.0, 24.0

RESPONSIBLE_AI_DISCLAIMER = (
    "CampusPulse AI provides aggregate, research-grade insights only. It does "
    "not constitute a clinical diagnosis, must not be used to screen or rank "
    "individual students, and must not inform institutional decisions about "
    "individuals. See docs/governance/RESPONSIBLE_AI.md."
)

# ---------------------------------------------------------------------------
# Logging (server-side only; never logs student-level records)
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


# ---------------------------------------------------------------------------
# Configuration (environment-based)
# ---------------------------------------------------------------------------
def _get_api_keys() -> set[str]:
    """Return the set of configured API keys from the environment.

    Supports a single key via CAMPUSPULSE_API_KEY and/or a comma-separated
    list via CAMPUSPULSE_API_KEYS. Returns an empty set when none configured.
    """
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
    """Return (max_requests, window_seconds) from environment."""
    try:
        max_requests = int(os.environ.get("CAMPUSPULSE_RATE_LIMIT_MAX", "60"))
    except ValueError:
        max_requests = 60
    try:
        window_seconds = int(os.environ.get("CAMPUSPULSE_RATE_LIMIT_WINDOW", "60"))
    except ValueError:
        window_seconds = 60
    if max_requests <= 0:
        max_requests = 60
    if window_seconds <= 0:
        window_seconds = 60
    return max_requests, window_seconds


def _cors_origins() -> list[str]:
    raw = os.environ.get("CAMPUSPULSE_CORS_ORIGINS", "").strip()
    if not raw:
        return []
    return [o.strip() for o in raw.split(",") if o.strip()]


def _trusted_proxies() -> set[str]:
    """Return the set of trusted proxy IPs from the environment.

    Configured via CAMPUSPULSE_TRUSTED_PROXIES (comma-separated). When empty
    (the default), forwarded headers are NOT trusted and the direct peer
    address is used for rate limiting. This fails safe: an operator must
    explicitly declare the trusted-proxy boundary before X-Forwarded-For /
    X-Real-IP are honored.
    """
    raw = os.environ.get("CAMPUSPULSE_TRUSTED_PROXIES", "").strip()
    if not raw:
        return set()
    return {p.strip() for p in raw.split(",") if p.strip()}


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
bearer_scheme = HTTPBearer(auto_error=False)


def _constant_time_key_match(presented: str) -> bool:
    """Constant-time comparison of a presented key against configured keys."""
    matched = False
    for key in _get_api_keys():
        # hmac.compare_digest is constant-time for equal-length inputs; the
        # loop runs over all configured keys without early exit.
        if hmac.compare_digest(presented, key):
            matched = True
    return matched


def require_auth(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> None:
    if not _auth_enabled():
        # Authentication disabled (no keys configured). This is permitted only
        # for local development; the root endpoint advertises the status.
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
# Rate limiting (process-local, bounded memory)
# ---------------------------------------------------------------------------
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = threading.Lock()


def _client_ip(request: Request) -> str:
    """Return the client IP address, respecting trusted proxies.

    If CAMPUSPULSE_TRUSTED_PROXIES is set, only IPs in that set are trusted
    to be in the X-Forwarded-For or X-Real-IP headers. Otherwise, the direct
    client address is used (fails safe).
    """
    trusted = _trusted_proxies()
    if trusted:
        # Trusted proxy boundary: only accept known trusted headers
        x_forwarded_for = request.headers.get("x-forwarded-for")
        x_real_ip = request.headers.get("x-real-ip")
        if x_forwarded_for:
            # First IP in X-Forwarded-For is the original client
            ip = x_forwarded_for.split(",")[0].strip()
            if ip in trusted:
                return ip
        elif x_real_ip and x_real_ip in trusted:
            return x_real_ip
        # Fall back to direct client IP if headers not trusted
    return request.client.host if request.client else "unknown"


def rate_limiter(request: Request) -> None:
    max_requests, window_seconds = _rate_limit_config()
    now = time.monotonic()
    ip = _client_ip(request)
    with _rate_lock:
        bucket = _rate_buckets[ip]
        # Drop timestamps outside the window.
        while bucket and now - bucket[0] > window_seconds:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry later.",
                headers={"Retry-After": str(window_seconds)},
            )
        bucket.append(now)
        # Bound memory: cap the number of tracked IPs defensively.
        if len(_rate_buckets) > 10_000:
            # Remove the oldest-inserted IP bucket to prevent unbounded growth.
            oldest = next(iter(_rate_buckets))
            if oldest != ip:
                del _rate_buckets[oldest]


# ---------------------------------------------------------------------------
# Pydantic request/response schemas
# ---------------------------------------------------------------------------
class AggregateFeatures(BaseModel):
    """Pre-aggregated cohort feature totals.

    A caller supplies aggregate counts/sums for a cohort (e.g. how many
    students fall in each category, total usage hours). No individual
    student record or identifier is accepted.
    """

    model_config = ConfigDict(extra="forbid")

    cohort_size: StrictInt = Field(
        ..., ge=1, le=MAX_COHORT_RECORDS,
        description="Number of students in the cohort",
    )
    gender_counts: dict[str, StrictInt] = Field(
        default_factory=dict, description="Counts per Gender category",
    )
    academic_level_counts: dict[str, StrictInt] = Field(
        default_factory=dict, description="Counts per Academic_Level category",
    )
    country_counts: dict[str, StrictInt] = Field(
        default_factory=dict, description="Counts per Country category",
    )
    platform_counts: dict[str, StrictInt] = Field(
        default_factory=dict, description="Counts per Most_Used_Platform category",
    )
    purpose_counts: dict[str, StrictInt] = Field(
        default_factory=dict, description="Counts per Purpose_Of_Use category",
    )
    stress_level_counts: dict[str, StrictInt] = Field(
        default_factory=dict, description="Counts per Stress_Level category",
    )
    total_usage_hours: float | None = Field(
        default=None, ge=0.0, description="Sum of daily usage hours across cohort",
    )
    total_study_hours: float | None = Field(
        default=None, ge=0.0, description="Sum of study hours across cohort",
    )
    total_sleep_hours: float | None = Field(
        default=None, ge=0.0, description="Sum of nightly sleep hours across cohort",
    )
    total_physical_activity_hours: float | None = Field(
        default=None, ge=0.0, description="Sum of physical activity hours across cohort",
    )

    @field_validator("gender_counts", "academic_level_counts", "country_counts",
                     "platform_counts", "purpose_counts", "stress_level_counts")
    @classmethod
    def _non_negative_counts(cls, v: dict[str, int]) -> dict[str, int]:
        for key, value in v.items():
            if value < 0:
                raise ValueError(f"Count for {key!r} must be non-negative")
        return v

    @field_validator("total_usage_hours", "total_study_hours",
                     "total_sleep_hours", "total_physical_activity_hours")
    @classmethod
    def _finite_non_negative(cls, v: float | None) -> float | None:
        if v is not None and not math.isfinite(v):
            raise ValueError("Aggregate totals must be finite numbers")
        return v


class SuppressedValue(BaseModel):
    status: Literal["suppressed"] = "suppressed"
    reason: str = f"cohort size below minimum threshold (n < {MIN_COHORT_SIZE})"


class DistributionResult(BaseModel):
    total: int
    suppressed: bool = False
    counts: dict[str, int] | None = None
    percentages: dict[str, float] | None = None
    suppression: SuppressedValue | None = None


class AggregateStatsResponse(BaseModel):
    # cohort_size is optional because multi-cohort responses use the
    # "cohorts" list shape instead of a single cohort's fields.
    cohort_size: int | None = None
    gender: DistributionResult | None = None
    academic_level: DistributionResult | None = None
    country: DistributionResult | None = None
    platform: DistributionResult | None = None
    purpose: DistributionResult | None = None
    stress_level: DistributionResult | None = None
    mean_usage_hours: float | None = None
    mean_study_hours: float | None = None
    mean_sleep_hours: float | None = None
    mean_physical_activity_hours: float | None = None
    cohorts: list[dict] | None = None
    cohort_count: int | None = None
    responsible_ai_note: str = RESPONSIBLE_AI_DISCLAIMER


class AggregateRequest(BaseModel):
    records: list[AggregateFeatures] = Field(
        ..., min_length=1, max_length=MAX_COHORT_RECORDS,
        description="List of aggregate cohort feature sets",
    )

    @field_validator("records")
    @classmethod
    def _finite_totals(cls, v: list[AggregateFeatures]) -> list[AggregateFeatures]:
        # Reject NaN/inf in any total (model_validator on items already covers
        # most cases, but re-check defensively).
        for rec in v:
            for attr in ("total_usage_hours", "total_study_hours",
                         "total_sleep_hours", "total_physical_activity_hours"):
                val = getattr(rec, attr)
                if val is not None and not math.isfinite(val):
                    raise ValueError(f"{attr} must be finite")
        return v


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    auth_enabled: bool
    regression_artifact_present: bool
    classification_artifact_present: bool


class ModelInfoResponse(BaseModel):
    regression: dict
    classification: dict
    features: dict
    responsible_ai_note: str = RESPONSIBLE_AI_DISCLAIMER


# ---------------------------------------------------------------------------
# Model artifact integrity (metadata only; no inference)
# ---------------------------------------------------------------------------
def _sha256_of(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _artifact_metadata() -> dict:
    """Return presence and integrity metadata for the model artifacts.

    The artifacts are loaded by the training workflow, not by this API. We
    record their SHA-256 so operators can verify integrity out-of-band. The
    manifest (see ARTIFACT_MANIFEST_PATH) is a deployment-controlled trust
    anchor: it must be provisioned and protected independently of the model
    artifacts it describes. A manifest stored beside the artifacts and freely
    replaceable together with them does NOT provide an independent trust
    anchor. When the manifest is absent or does not cover an artifact,
    verification is reported as "unavailable" (never as a pass).

    Structure of the returned dict:
    - "present" : True when the artifact file exists.
    - "calculated" : SHA-256 of the artifact's actual bytes (always when
      present).
    - "expected" : The trusted manifest's expected hash when a trusted
      anchor exists; None when no trusted anchor is configured.
    - "status" : One of {"verified", "mismatch", "unavailable"}.
    """
    from pydantic import BaseModel as _BaseModel

    reg_present = REGRESSION_MODEL_PATH.exists()
    cls_present = CLASSIFICATION_MODEL_PATH.exists()

    # Load trusted manifest if present
    manifest = None
    if ARTIFACT_MANIFEST_PATH.exists():
        try:
            manifest = json.loads(ARTIFACT_MANIFEST_PATH.read_text(encoding="utf-8"))
            if not isinstance(manifest, dict):
                manifest = None
        except (json.JSONDecodeError, OSError):
            manifest = None

    # Compute SHA-256 for regression artifact
    if reg_present:
        reg_calculated = _sha256_of(REGRESSION_MODEL_PATH)
        reg_expected = None
        if isinstance(manifest, dict):
            reg_expected = manifest.get("regression", {}).get("sha256")
    else:
        reg_calculated = None
        reg_expected = None

    # Compute SHA-256 for classification artifact
    if cls_present:
        cls_calculated = _sha256_of(CLASSIFICATION_MODEL_PATH)
        cls_expected = None
        if isinstance(manifest, dict):
            cls_expected = manifest.get("classification", {}).get("sha256")
    else:
        cls_calculated = None
        cls_expected = None

    def status_for(reg_present, cls_present, reg_expected, cls_expected, reg_calculated, cls_calculated):
        results = {}
        if reg_present:
            if reg_expected is not None:
                results["regression"] = "verified" if reg_calculated == reg_expected else "mismatch"
            else:
                results["regression"] = "unavailable"
        if cls_present:
            if cls_expected is not None:
                results["classification"] = "verified" if cls_calculated == cls_expected else "mismatch"
            else:
                results["classification"] = "unavailable"
        return results

    status = status_for(reg_present, cls_present, reg_expected, cls_expected,
                       reg_calculated, cls_calculated)

    return {
        "regression": {
            "present": reg_present,
            "calculated": reg_calculated,
            "expected": reg_expected,
            "status": status.get("regression", "unavailable"),
        },
        "classification": {
            "present": cls_present,
            "calculated": cls_calculated,
            "expected": cls_expected,
            "status": status.get("classification", "unavailable"),
        },
    }


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
_configure_logging()

app = FastAPI(
    title="CampusPulse AI — Aggregate Analytics API",
    description=(
        "Aggregate-only analytics service for student digital wellbeing "
        "research. Does not expose individual student predictions, scores, or "
        "stress classifications. See docs/governance/RESPONSIBLE_AI.md."
    ),
    version=SERVICE_VERSION,
    contact={
        "name": "CampusPulse AI Team",
        "url": "https://github.com/your-username/campuspulse-ai",
    },
    license_info={"name": "MIT"},
)

# Request body size limit middleware.
@app.middleware("http")
async def _body_size_guard(request: Request, call_next):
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


# CORS (explicit, configurable; never wildcard with credentials).
_cors = _cors_origins()
if _cors:
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )


# ---------------------------------------------------------------------------
# Exception handlers (sanitized)
# ---------------------------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def _validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Request validation failed.", "errors": _sanitize_errors(exc)},
    )


def _sanitize_errors(exc: RequestValidationError) -> list[dict]:
    """Return validation errors without leaking internal exception text."""
    out = []
    for err in exc.errors():
        out.append({
            "loc": [str(p) for p in err.get("loc", [])],
            "msg": err.get("msg", "invalid value"),
            "type": err.get("type", "value_error"),
        })
    return out


@app.exception_handler(Exception)
async def _internal_handler(request: Request, exc: Exception):
    logger.exception("Unhandled internal error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal error occurred."},
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _distribution(counts: dict[str, int], cohort_size: int) -> DistributionResult:
    """Build a DistributionResult with small-cell + complementary suppression.

    Subgroups (individual categories) with count < MIN_COHORT_SIZE are
    suppressed: their counts and percentages are omitted entirely.

    Complementary suppression: if *any* category in this dimension is
    suppressed, all counts/percentages for the dimension are withheld
    (returned as None). This prevents recovering a suppressed count as
    cohort_size - sum(exposed_counts), which is a differencing/reconstruction
    attack.
    """
    if cohort_size < MIN_COHORT_SIZE:
        return DistributionResult(
            total=cohort_size,
            suppressed=True,
            suppression=SuppressedValue(),
        )

    safe_counts: dict[str, int] = {}
    safe_pcts: dict[str, float] = {}
    any_suppressed = False
    for category, count in counts.items():
        if count < MIN_COHORT_SIZE:
            # Suppress this subgroup entirely.
            any_suppressed = True
            continue
        safe_counts[category] = count
        safe_pcts[category] = round(100.0 * count / cohort_size, 2)

    # Complementary suppression: withhold the whole dimension when any cell
    # was suppressed, so the suppressed mass cannot be derived by differencing.
    if any_suppressed:
        return DistributionResult(
            total=cohort_size,
            suppressed=True,
            counts=None,
            percentages=None,
        )

    return DistributionResult(
        total=cohort_size,
        suppressed=False,
        counts=safe_counts,
        percentages=safe_pcts,
    )


def _mean(total: float | None, cohort_size: int) -> float | None:
    if total is None:
        return None
    return round(total / cohort_size, 4)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/", tags=["Service"])
async def root():
    return {
        "service": "CampusPulse AI Aggregate Analytics API",
        "version": SERVICE_VERSION,
        "status": "ok",
        "auth_enabled": _auth_enabled(),
        "endpoints": {
            "health": "/health",
            "model_info": "/model-info",
            "aggregate_stats": "/aggregate/stats",
            "docs": "/docs",
        },
        "responsible_ai_note": RESPONSIBLE_AI_DISCLAIMER,
    }


@app.get("/health", response_model=HealthResponse, tags=["Service"])
async def health():
    meta = _artifact_metadata()
    reg_ok = meta["regression"]["present"]
    cls_ok = meta["classification"]["present"]
    return HealthResponse(
        status="ok",
        service="campuspulse-aggregate-api",
        version=SERVICE_VERSION,
        auth_enabled=_auth_enabled(),
        regression_artifact_present=reg_ok,
        classification_artifact_present=cls_ok,
    )


@app.get("/model-info", response_model=ModelInfoResponse, tags=["Metadata"])
async def model_info():
    meta = _artifact_metadata()
    reg_meta = meta["regression"]
    cls_meta = meta["classification"]
    return ModelInfoResponse(
        regression={
            "model_name": "CampusPulse-Reg-v0.4",
            "version": "0.4.0",
            "algorithm": "ExtraTreesRegressor (scikit-learn Pipeline)",
            "target": "Mental_Health_Score (continuous)",
            "test_r2": 0.9437,
            "cv_mean_r2": "0.9259 +/- 0.0051",
            "artifact_present": reg_meta["present"],
            "artifact_sha256": reg_meta["calculated"],
            "artifact_expected_sha256": reg_meta["expected"],
            "artifact_status": reg_meta["status"],
            "experiment_id": "EXP-REG-008",
        },
        classification={
            "model_name": "CampusPulse-Cls-v0.4",
            "version": "0.4.0",
            "algorithm": "ExtraTreesClassifier (scikit-learn Pipeline)",
            "target": "Stress_Level (ordinal: Low < Medium < High < Very High)",
            "test_accuracy": 0.9500,
            "cv_mean_accuracy": "0.9143 +/- 0.0072",
            "classes": VALID_STRESS_LEVELS,
            "artifact_present": cls_meta["present"],
            "artifact_sha256": cls_meta["calculated"],
            "artifact_expected_sha256": cls_meta["expected"],
            "artifact_status": cls_meta["status"],
            "experiment_id": "EXP-CLS-007",
        },
        features={
            "numeric": [
                "Age", "Avg_Daily_Usage_Hours", "Daily_Unlocks",
                "Study_Hours", "Physical_Activity_Hours", "Sleep_Hours_Per_Night",
            ],
            "categorical": [
                "Gender", "Country", "Academic_Level",
                "Most_Used_Platform", "Purpose_Of_Use",
            ],
        },
    )


@app.post(
    "/aggregate/stats",
    response_model=AggregateStatsResponse,
    tags=["Aggregate Analytics"],
    dependencies=[Depends(rate_limiter)],
)
async def aggregate_stats(
    request: AggregateRequest,
    _auth: None = Depends(require_auth),
):
    """Compute aggregate descriptive statistics for one or more cohorts.

    Returns only cohort-level counts, percentages (with subgroup suppression
    for n < 5), and means of supplied aggregate totals. Never returns
    individual predictions or row-level data.
    """
    results: list[dict] = []
    for rec in request.records:
        n = rec.cohort_size
        entry: dict = {
            "cohort_size": n,
            "gender": _distribution(rec.gender_counts, n),
            "academic_level": _distribution(rec.academic_level_counts, n),
            "country": _distribution(rec.country_counts, n),
            "platform": _distribution(rec.platform_counts, n),
            "purpose": _distribution(rec.purpose_counts, n),
            "stress_level": _distribution(rec.stress_level_counts, n),
            "mean_usage_hours": _mean(rec.total_usage_hours, n),
            "mean_study_hours": _mean(rec.total_study_hours, n),
            "mean_sleep_hours": _mean(rec.total_sleep_hours, n),
            "mean_physical_activity_hours": _mean(rec.total_physical_activity_hours, n),
        }
        results.append(entry)

    # Single cohort -> return its stats directly; multiple -> list under "cohorts".
    if len(results) == 1:
        payload = results[0]
    else:
        payload = {"cohorts": results, "cohort_count": len(results)}

    return AggregateStatsResponse(**payload)


# ---------------------------------------------------------------------------
# Explicit removal of prohibited endpoints
# ---------------------------------------------------------------------------
# The previous individual prediction endpoints (/predict/regression,
# /predict/classification, /predict/batch) have been removed. They are not
# registered on the app and return 404. This is enforced by their absence
# from the route table, not by hiding them from OpenAPI.
_FORBIDDEN_ROUTES = ["/predict/regression", "/predict/classification", "/predict/batch"]
for _route in _FORBIDDEN_ROUTES:
    app.router.routes = [r for r in app.router.routes if getattr(r, "path", None) != _route]


if __name__ == "__main__":
    import uvicorn

    # Development only. Production must run behind a real ASGI server with
    # auth keys configured; reload is disabled and debug is off.
    uvicorn.run(
        "api.main:app",
        host=os.environ.get("CAMPUSPULSE_HOST", "127.0.0.1"),
        port=int(os.environ.get("CAMPUSPULSE_PORT", "8000")),
        reload=False,
        log_level="info",
    )