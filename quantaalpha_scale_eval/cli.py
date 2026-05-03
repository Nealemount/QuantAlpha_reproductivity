"""Command line interface for the QuantaAlpha scale-evaluation harness."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .artifacts import (
    reliability_rows,
    report_outcome_rows,
    summarize_artifacts,
    write_csv,
    write_json,
)
from .endpoint import check_endpoint
from .registry import get_model, model_rows
from .runner import execute_smoke, prepare_smoke_files


def _print_rows(rows: list[dict[str, object]]) -> None:
    if not rows:
        print("(no rows)")
        return
    columns = list(rows[0].keys())
    widths = {
        col: max(len(col), *(len(str(row.get(col, ""))) for row in rows))
        for col in columns
    }
    print("  ".join(col.ljust(widths[col]) for col in columns))
    print("  ".join("-" * widths[col] for col in columns))
    for row in rows:
        print("  ".join(("--" if row.get(col) is None else str(row.get(col, ""))).ljust(widths[col]) for col in columns))


def cmd_models(args: argparse.Namespace) -> int:
    rows = model_rows()
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        _print_rows(rows)
    return 0


def cmd_check_endpoint(args: argparse.Namespace) -> int:
    spec = get_model(args.model)
    result = check_endpoint(
        model=args.served_model or spec.served_model,
        base_url=args.base_url,
        api_key=args.api_key,
        timeout=args.timeout,
        temperature=args.temperature,
    )
    payload = {
        "model_id": spec.model_id,
        "served_model": args.served_model or spec.served_model,
        "ok": result.ok,
        "status": result.status,
        "elapsed_seconds": round(result.elapsed_seconds, 3),
        "payload": result.payload,
        "raw_text": result.raw_text,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if result.ok else 2


def cmd_summarize(args: argparse.Namespace) -> int:
    artifact_root = Path(args.artifacts).resolve()
    out_dir = Path(args.out_dir).resolve()
    summaries = summarize_artifacts(artifact_root)
    reliability = reliability_rows(summaries)
    outcomes = report_outcome_rows(summaries)

    write_json(out_dir / "artifact_summaries.json", summaries)
    write_json(out_dir / "model_outcomes.json", outcomes)
    write_json(out_dir / "reliability_summary.json", reliability)
    write_csv(out_dir / "model_outcomes.csv", outcomes)
    write_csv(out_dir / "reliability_summary.csv", reliability)

    print(f"Wrote summaries to {out_dir}")
    print("")
    print("Reliability summary:")
    _print_rows(reliability)
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    root = Path(args.project_root).resolve()
    quanta_root = Path(args.quanta_root).resolve()
    checks: list[tuple[str, str, bool]] = []
    checks.append(("package", "quantaalpha_scale_eval importable", True))
    checks.append(("registry", "seven report models registered", len(model_rows()) == 7))
    checks.append(("sample_artifacts", "artifacts/sample/model_artifacts.json exists", (root / "artifacts/sample/model_artifacts.json").exists()))
    if args.offline:
        checks.append(("quantaalpha", "offline mode skips upstream QuantaAlpha path check", True))
        checks.append(("data", "offline mode skips CSI 300 data path check", True))
    else:
        checks.append(("quantaalpha", f"upstream QuantaAlpha exists at {quanta_root}", (quanta_root / "pyproject.toml").exists()))
        checks.append(("qlib_data", "CSI 300 Qlib calendar path exists", (quanta_root / "data/qlib/cn_data/calendars").exists()))

    ok = True
    for name, message, passed in checks:
        ok = ok and passed
        print(f"{'PASS' if passed else 'FAIL'} {name}: {message}")
    return 0 if ok else 1


def cmd_run_smoke(args: argparse.Namespace) -> int:
    files = prepare_smoke_files(
        model_id=args.model,
        quanta_root=Path(args.quanta_root).resolve(),
        out_dir=Path(args.out_dir).resolve(),
        base_url=args.base_url,
        api_key=args.api_key,
        direction=args.direction,
    )
    print(f"Wrote smoke config: {files.config_path}")
    print(f"Wrote smoke env:    {files.env_path}")
    print("Command:")
    print(" ".join(files.command))
    if not args.execute:
        print("Dry run only. Pass --execute to launch upstream QuantaAlpha.")
        return 0
    return execute_smoke(files, Path(args.quanta_root).resolve())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qa-scale")
    sub = parser.add_subparsers(dest="command", required=True)

    models = sub.add_parser("models", help="List evaluated models and result sources.")
    models.add_argument("--json", action="store_true")
    models.set_defaults(func=cmd_models)

    endpoint = sub.add_parser("check-endpoint", help="Validate an OpenAI-compatible model endpoint.")
    endpoint.add_argument("--model", required=True, help="Registry model id, e.g. llama3-70b.")
    endpoint.add_argument("--served-model", default="", help="Actual served model name if different from registry display name.")
    endpoint.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "http://localhost:11434/v1"))
    endpoint.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", "ollama"))
    endpoint.add_argument("--timeout", type=int, default=900)
    endpoint.add_argument("--temperature", type=float, default=0.2)
    endpoint.set_defaults(func=cmd_check_endpoint)

    summarize = sub.add_parser("summarize", help="Summarize saved QuantaAlpha artifacts into report tables.")
    summarize.add_argument("--artifacts", default="artifacts/sample")
    summarize.add_argument("--out-dir", default="outputs/qa_scale")
    summarize.set_defaults(func=cmd_summarize)

    validate = sub.add_parser("validate", help="Check package, artifact, and optional QuantaAlpha paths.")
    validate.add_argument("--offline", action="store_true", help="Skip external QuantaAlpha/data checks.")
    validate.add_argument("--project-root", default=".")
    validate.add_argument("--quanta-root", default="external/QuantaAlpha")
    validate.set_defaults(func=cmd_validate)

    smoke = sub.add_parser("run-smoke", help="Generate and optionally run a minimal QuantaAlpha smoke experiment.")
    smoke.add_argument("--model", required=True)
    smoke.add_argument("--quanta-root", default="external/QuantaAlpha")
    smoke.add_argument("--out-dir", default="outputs/qa_scale_smoke")
    smoke.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "http://localhost:11434/v1"))
    smoke.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", "ollama"))
    smoke.add_argument("--direction", default="Discover robust CSI 300 alpha factors using price, volume, volatility, momentum, mean reversion, and liquidity signals.")
    smoke.add_argument("--execute", action="store_true", help="Actually invoke upstream QuantaAlpha. Default only writes files and prints the command.")
    smoke.set_defaults(func=cmd_run_smoke)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyError as exc:
        print(str(exc), file=sys.stderr)
        return 2
