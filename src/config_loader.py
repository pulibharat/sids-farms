"""Load and save versioned YAML configuration files for BatchGuard (no hard-coded limits)."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml

from src.models import QualityRule, RequiredDocRule

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic"

# On Vercel/Lambda serverless, the project directory is read-only — route writable data to temp dir
_IS_SERVERLESS = bool(
    os.environ.get("VERCEL")
    or os.environ.get("VERCEL_ENV")
    or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
)
_RUNTIME_ROOT = (Path(tempfile.gettempdir()) / "lactaops") if _IS_SERVERLESS else DATA_DIR
RUNTIME_CONFIG_DIR = (
    (_RUNTIME_ROOT / "config") if _IS_SERVERLESS else CONFIG_DIR
)

INCOMING_DIR = _RUNTIME_ROOT / "incoming"
PROCESSED_DIR = _RUNTIME_ROOT / "processed"
REPORTS_DIR = _RUNTIME_ROOT / "reports"
DB_DIR = _RUNTIME_ROOT / "database"
DEFAULT_DB_PATH = DB_DIR / "batchguard.sqlite"


@dataclass
class BatchGuardConfig:
    rules_metadata: Dict[str, Any]
    quality_rules: List[QualityRule]
    doc_policy_metadata: Dict[str, Any]
    required_documents: List[RequiredDocRule]
    integrity_rules: Dict[str, Any]
    scoring_config: Dict[str, Any]

    @property
    def rules_version(self) -> str:
        return str(self.rules_metadata.get("rules_version", "unknown"))

    @property
    def is_verified(self) -> bool:
        return bool(self.rules_metadata.get("is_verified", False))

    @property
    def min_confidence_for_auto_pass(self) -> float:
        return float(
            self.scoring_config.get("extraction_thresholds", {}).get(
                "min_confidence_for_auto_pass", 0.75
            )
        )

    @property
    def min_ocr_confidence(self) -> float:
        return float(
            self.scoring_config.get("extraction_thresholds", {}).get(
                "min_ocr_confidence", 0.70
            )
        )

    @property
    def min_text_chars_for_native_pdf(self) -> int:
        return int(
            self.scoring_config.get("extraction_thresholds", {}).get(
                "min_text_chars_for_native_pdf", 60
            )
        )


def _read_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data if isinstance(data, dict) else {}


def _write_yaml(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(payload, fh, sort_keys=False, allow_unicode=True)


def ensure_data_dirs() -> None:
    """Create required runtime directories if missing."""
    dirs = [INCOMING_DIR, PROCESSED_DIR, REPORTS_DIR, DB_DIR]
    if not _IS_SERVERLESS:
        dirs.append(SYNTHETIC_DIR)
    for directory in dirs:
        directory.mkdir(parents=True, exist_ok=True)


def _resolve_yaml_read_path(filename: str, config_dir: Path | str | None = None) -> Path:
    if config_dir:
        return Path(config_dir) / filename
    override = RUNTIME_CONFIG_DIR / filename
    if _IS_SERVERLESS and override.exists():
        return override
    return CONFIG_DIR / filename


_CONFIG_CACHE: Dict[tuple, BatchGuardConfig] = {}


def load_config(config_dir: Path | str | None = None) -> BatchGuardConfig:
    """Load quality rules, required-document policies, and scoring config from YAML (mtime-cached)."""
    p_rules = _resolve_yaml_read_path("quality_rules.yaml", config_dir)
    p_docs = _resolve_yaml_read_path("document_requirements.yaml", config_dir)
    p_score = _resolve_yaml_read_path("scoring_config.yaml", config_dir)
    cache_key = (
        str(p_rules), p_rules.stat().st_mtime_ns if p_rules.exists() else 0,
        str(p_docs), p_docs.stat().st_mtime_ns if p_docs.exists() else 0,
        str(p_score), p_score.stat().st_mtime_ns if p_score.exists() else 0,
    )
    cached = _CONFIG_CACHE.get(cache_key)
    if cached is not None:
        return cached

    rules_raw = _read_yaml(p_rules)
    doc_raw = _read_yaml(p_docs)
    scoring_raw = _read_yaml(p_score)

    quality_rules = [QualityRule(**item) for item in rules_raw.get("rules", [])]
    required_docs = [
        RequiredDocRule(**item) for item in doc_raw.get("required_documents", [])
    ]

    cfg = BatchGuardConfig(
        rules_metadata=rules_raw.get("metadata", {}),
        quality_rules=quality_rules,
        doc_policy_metadata=doc_raw.get("metadata", {}),
        required_documents=required_docs,
        integrity_rules=doc_raw.get("integrity_rules", {}),
        scoring_config=scoring_raw,
    )
    _CONFIG_CACHE.clear()
    _CONFIG_CACHE[cache_key] = cfg
    return cfg


def _rule_to_dict(rule: QualityRule) -> Dict[str, Any]:
    d = rule.model_dump()
    d["severity"] = rule.severity.value
    # Drop None optional threshold keys for clean YAML
    for k in ("limit_value", "min_value", "max_value"):
        if d.get(k) is None:
            d.pop(k, None)
    if not d.get("allowed_values"):
        d.pop("allowed_values", None)
    return d


def _req_doc_to_dict(req: RequiredDocRule) -> Dict[str, Any]:
    d = req.model_dump()
    d["severity"] = req.severity.value
    return d


def save_quality_rules(
    metadata: Dict[str, Any],
    rules: List[QualityRule],
    config_dir: Path | str | None = None,
) -> None:
    """Persist validated quality rules and metadata back to quality_rules.yaml."""
    cfg_dir = Path(config_dir) if config_dir else RUNTIME_CONFIG_DIR
    payload = {
        "metadata": metadata,
        "rules": [_rule_to_dict(r) for r in rules],
    }
    _write_yaml(cfg_dir / "quality_rules.yaml", payload)


def save_document_requirements(
    metadata: Dict[str, Any],
    required_documents: List[RequiredDocRule],
    integrity_rules: Dict[str, Any],
    config_dir: Path | str | None = None,
) -> None:
    """Persist required-document policies and integrity metadata back to document_requirements.yaml."""
    cfg_dir = Path(config_dir) if config_dir else RUNTIME_CONFIG_DIR
    payload = {
        "metadata": metadata,
        "required_documents": [_req_doc_to_dict(r) for r in required_documents],
        "integrity_rules": integrity_rules,
    }
    _write_yaml(cfg_dir / "document_requirements.yaml", payload)


def save_scoring_config(
    scoring_config: Dict[str, Any],
    config_dir: Path | str | None = None,
) -> None:
    """Persist scoring formulas, status policy, confidence thresholds, and eval settings."""
    cfg_dir = Path(config_dir) if config_dir else RUNTIME_CONFIG_DIR
    _write_yaml(cfg_dir / "scoring_config.yaml", scoring_config)
