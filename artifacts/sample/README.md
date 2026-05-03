# Sample Artifacts

This directory stores a compact audit summary extracted from the Yale and local
experiment logs. It is intentionally small enough to include in the submission
repository. Full model caches, Qlib data, factor HDF5 files, and raw factor
libraries are excluded because they are large runtime artifacts.

Run:

```bash
python -m quantaalpha_scale_eval summarize --artifacts artifacts/sample --out-dir outputs/qa_scale
```

The generated `reliability_summary.csv` reproduces the artifact-level table in
the report.

