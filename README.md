# QuantaAlpha Model-Scale Evaluation Harness

This repository is a controlled reproduction of QuantaAlpha plus an original
evaluation harness for testing how model scale affects factor-mining reliability.
We keep QuantaAlpha's factor-mining and Qlib backtest logic fixed, then add our
own model registry, OpenAI-compatible endpoint checks, artifact parsers, and
stage-level reliability summaries.

Upstream QuantaAlpha is not presented as our own code. It is used as the
reproduced base system and should be installed or cloned under
`external/QuantaAlpha`.

## Quickstart

```bash
python -m quantaalpha_scale_eval validate --offline
python -m quantaalpha_scale_eval models
python -m quantaalpha_scale_eval summarize --artifacts artifacts/sample --out-dir outputs/qa_scale
```

The sample artifact summary reproduces the report's reliability table without
requiring reviewers to download model weights or Yale runtime caches.

## Install For Development

```bash
python -m pip install -e .
qa-scale validate --offline
```

The package uses only the Python standard library. Full QuantaAlpha experiments
still require the upstream QuantaAlpha environment, Qlib data, and a working LLM
endpoint.

## Endpoint Smoke Test

For an OpenAI-compatible endpoint:

```bash
qa-scale check-endpoint \
  --model llama3-70b \
  --base-url "$OPENAI_BASE_URL" \
  --api-key "$OPENAI_API_KEY"
```

The registry supplies the default served-model name. Pass `--served-model` only
when the running endpoint uses a different alias. The check asks the model for
one restricted factor JSON object and verifies the required fields before
QuantaAlpha is launched.

## QuantaAlpha Smoke Files

Generate a minimal one-loop QuantaAlpha smoke configuration:

```bash
qa-scale run-smoke --model llama3-70b --quanta-root external/QuantaAlpha
```

By default this writes the config and `.env` file and prints the QuantaAlpha
command. Add `--execute` only when the upstream environment, data, and endpoint
are ready.

If this folder is kept inside the course project root and the upstream clone is
outside it, use:

```bash
qa-scale run-smoke --model llama3-70b --quanta-root ../external/QuantaAlpha
```

## Table Reproduction

```bash
qa-scale summarize --artifacts artifacts/sample --out-dir outputs/qa_scale
```

Outputs:

- `outputs/qa_scale/model_outcomes.csv`
- `outputs/qa_scale/reliability_summary.csv`
- JSON versions of both tables

The reliability summary reports whether a factor library exists, how many
generated factors are usable by the backtest, usable factor coverage, and
financial metrics only when the backtest stage is reached.
