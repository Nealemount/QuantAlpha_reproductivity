# Artifact Format

`qa-scale summarize` accepts either full QuantaAlpha artifacts or a compact audit
summary.

## Full Artifacts

For full artifacts, point `--artifacts` at a directory containing files such as:

- `all_factors_library_<suffix>.json`
- `all_factors_library_<suffix>_backtest_metrics.json`
- terminal logs that contain factor-load counts and backtest metrics

The parser extracts generated factor records, usable factors loaded by the
backtest, IC, Rank IC, and IR where available.

## Compact Audit Summary

For submission, `artifacts/sample/model_artifacts.json` stores a compact audited
summary extracted from run logs. It is enough to reproduce the report tables
without distributing raw model outputs or large runtime directories.

