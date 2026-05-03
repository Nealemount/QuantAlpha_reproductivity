"""Artifact parsing and reliability summaries for QuantaAlpha scale evaluation."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean
from typing import Any

from .registry import MODEL_REGISTRY, ModelSpec


METRIC_ALIASES = {
    "ic": ("IC", "ic", "metrics.IC"),
    "rank_ic": ("Rank IC", "RankIC", "rank_ic", "rank ic", "metrics.Rank IC"),
    "ir": (
        "IR",
        "information_ratio",
        "Information Ratio",
        "1day.excess_return_with_cost.information_ratio",
        "1day.excess_return_without_cost.information_ratio",
        "metrics.information_ratio",
    ),
}


@dataclass
class ModelArtifactSummary:
    model_id: str
    model: str
    status: str
    library: str
    factors: str
    coverage: str
    ic: float | None
    rank_ic: float | None
    ir: float | None
    outcome: str
    failure_stage: str
    source: str

    @property
    def numeric_coverage(self) -> float | None:
        if not self.coverage.endswith("%"):
            return None
        try:
            return float(self.coverage.rstrip("%")) / 100.0
        except ValueError:
            return None


def _coerce_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _flatten_json(value: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            out[name] = item
            out.update(_flatten_json(item, name))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            out.update(_flatten_json(item, f"{prefix}.{index}" if prefix else str(index)))
    return out


def _pick_metric(data: dict[str, Any], canonical: str) -> float | None:
    flat = _flatten_json(data)
    normalized = {str(k): v for k, v in flat.items()}
    lower = {k.lower(): v for k, v in normalized.items()}
    for alias in METRIC_ALIASES[canonical]:
        if alias in normalized:
            return _coerce_float(normalized[alias])
        if alias.lower() in lower:
            return _coerce_float(lower[alias.lower()])
    return None


def factor_record_count(path: Path) -> int:
    data = json.loads(path.read_text(encoding="utf-8"))
    factors = data.get("factors", data)
    if isinstance(factors, list):
        return len(factors)
    if isinstance(factors, dict):
        return len(factors)
    return 0


def parse_log_counts(path: Path) -> tuple[int | None, int | None]:
    text = path.read_text(encoding="utf-8", errors="replace")
    records = None
    usable = None
    loaded = re.search(r"Loaded factors:\s*Qlib\s+\d+,\s*custom\s+(\d+)", text)
    if loaded:
        records = int(loaded.group(1))
    success = re.search(r"Factor load done:\s*success\s+(\d+),\s*failed\s+(\d+)", text)
    if success:
        usable = int(success.group(1))
    return records, usable


def parse_log_metrics(path: Path) -> dict[str, float | None]:
    text = path.read_text(encoding="utf-8", errors="replace")
    def first(pattern: str) -> float | None:
        match = re.search(pattern, text)
        return float(match.group(1)) if match else None

    return {
        "ic": first(r"Factor Evaluation \(IC\):\s*([-+0-9.eE]+)") or first(r"\bIC:\s*([-+0-9.eE]+)"),
        "rank_ic": first(r"Rank IC:\s*([-+0-9.eE]+)") or first(r"'Rank IC':\s*([-+0-9.eE]+)"),
        "ir": first(r"Strategy Evaluation \(IR\):\s*([-+0-9.eE]+)") or first(r"information_ratio\s+([-+0-9.eE]+)"),
    }


def load_audit_file(path: Path) -> list[ModelArtifactSummary]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for item in payload.get("models", []):
        records = item.get("library_records")
        usable = item.get("usable_factors")
        library_valid = bool(item.get("library_valid"))
        factors = "--" if records in (None, 0) else f"{usable}/{records}"
        coverage = "--"
        if records:
            coverage = f"{100.0 * float(usable or 0) / float(records):.1f}%"
        ic = _coerce_float(item.get("ic"))
        rank_ic = _coerce_float(item.get("rank_ic"))
        ir = _coerce_float(item.get("ir"))
        outcome = item.get("outcome") or (
            f"{ic:.4f} / {rank_ic:.4f} / {ir:.4f}" if ic is not None and rank_ic is not None and ir is not None else item.get("failure_stage", "--")
        )
        rows.append(
            ModelArtifactSummary(
                model_id=str(item["model_id"]),
                model=str(item["model"]),
                status=str(item.get("status", "unknown")),
                library="Yes" if library_valid else "No",
                factors=factors,
                coverage=coverage,
                ic=ic,
                rank_ic=rank_ic,
                ir=ir,
                outcome=outcome,
                failure_stage=str(item.get("failure_stage", "")),
                source=str(item.get("source", path.name)),
            )
        )
    return rows


def _summarize_from_full_artifacts(root: Path) -> list[ModelArtifactSummary]:
    rows: list[ModelArtifactSummary] = []
    logs = list(root.rglob("*.log")) + list(root.rglob("*.out"))
    for spec in MODEL_REGISTRY:
        if not spec.artifact_suffix:
            continue
        factorlibs = list(root.rglob(f"all_factors_library_{spec.artifact_suffix}.json"))
        metrics_files = list(root.rglob(f"all_factors_library_{spec.artifact_suffix}*metrics*.json"))
        matching_logs = [p for p in logs if spec.artifact_suffix in p.name or spec.model_id.replace("-", "_") in p.name]
        records = factor_record_count(factorlibs[0]) if factorlibs else None
        usable = None
        metrics = {"ic": None, "rank_ic": None, "ir": None}

        for log in matching_logs:
            log_records, log_usable = parse_log_counts(log)
            records = records if records is not None else log_records
            usable = usable if usable is not None else log_usable
            log_metrics = parse_log_metrics(log)
            metrics = {key: metrics[key] if metrics[key] is not None else value for key, value in log_metrics.items()}

        for metric_file in metrics_files:
            data = json.loads(metric_file.read_text(encoding="utf-8"))
            for key in metrics:
                metrics[key] = metrics[key] if metrics[key] is not None else _pick_metric(data, key)

        library_valid = bool(factorlibs)
        if not library_valid and spec.status == "failure":
            rows.append(_failure_row(spec, "JSON/schema", spec.result_source))
            continue
        if not library_valid and not metrics_files and not matching_logs:
            continue

        factors = "--" if not records else f"{usable or 0}/{records}"
        coverage = "--" if not records else f"{100.0 * float(usable or 0) / float(records):.1f}%"
        outcome = "factor-load"
        if metrics["ic"] is not None and metrics["rank_ic"] is not None and metrics["ir"] is not None:
            outcome = f"{metrics['ic']:.4f} / {metrics['rank_ic']:.4f} / {metrics['ir']:.4f}"
        rows.append(
            ModelArtifactSummary(
                model_id=spec.model_id,
                model=spec.display_name,
                status="success" if metrics["ic"] is not None else "partial",
                library="Yes" if library_valid else "No",
                factors=factors,
                coverage=coverage,
                ic=metrics["ic"],
                rank_ic=metrics["rank_ic"],
                ir=metrics["ir"],
                outcome=outcome,
                failure_stage="" if metrics["ic"] is not None else "factor-load",
                source="parsed artifacts",
            )
        )
    return rows


def _failure_row(spec: ModelSpec, stage: str, source: str) -> ModelArtifactSummary:
    return ModelArtifactSummary(
        model_id=spec.model_id,
        model=spec.display_name,
        status="failure",
        library="No",
        factors="--",
        coverage="--",
        ic=None,
        rank_ic=None,
        ir=None,
        outcome=stage,
        failure_stage=stage,
        source=source,
    )


def summarize_artifacts(root: Path) -> list[ModelArtifactSummary]:
    audit_files = list(root.rglob("model_artifacts.json"))
    if audit_files:
        return load_audit_file(audit_files[0])
    rows = _summarize_from_full_artifacts(root)
    if rows:
        return rows
    return [
        _failure_row(spec, "JSON/schema", spec.result_source)
        for spec in MODEL_REGISTRY
        if spec.status == "failure"
    ]


def report_outcome_rows(summaries: list[ModelArtifactSummary]) -> list[dict[str, object]]:
    by_id = {row.model_id: row for row in summaries}
    out: list[dict[str, object]] = []
    for spec in MODEL_REGISTRY:
        artifact = by_id.get(spec.model_id)
        ic = artifact.ic if artifact and artifact.ic is not None else spec.report_ic
        ir = artifact.ir if artifact and artifact.ir is not None else spec.report_ir
        out.append(
            {
                "model": spec.display_name,
                "pipeline_status": "Success" if spec.status == "success" else "Failure",
                "ic": f"{ic:.4f}" if ic is not None else "--",
                "ir": f"{ir:.4f}" if ir is not None else "--",
                "failure_note": spec.failure_note,
            }
        )
    return out


def reliability_rows(summaries: list[ModelArtifactSummary]) -> list[dict[str, object]]:
    wanted = {"qwen35-122b-a10b", "llama3-70b", "qwen35-35b-a3b", "gemma4-26b-a4b-it"}
    return [
        {
            "model": row.model,
            "library": row.library,
            "factors": row.factors,
            "coverage": row.coverage,
            "outcome": row.outcome,
        }
        for row in summaries
        if row.model_id in wanted
    ]


def write_json(path: Path, rows: list[dict[str, object]] | list[ModelArtifactSummary]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serializable = [asdict(row) if hasattr(row, "__dataclass_fields__") else row for row in rows]
    path.write_text(json.dumps(serializable, indent=2, ensure_ascii=False), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def mean_metric(rows: list[ModelArtifactSummary], metric: str) -> float | None:
    values = [getattr(row, metric) for row in rows if getattr(row, metric) is not None]
    return mean(values) if values else None

