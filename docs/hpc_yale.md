# Yale/Bouchet HPC Reproduction Notes

These notes are intentionally generic and do not include private SSH keys,
personal Duo workflow details, or user-specific absolute paths.

## Project Layout

Use one project-scoped root directory:

```bash
export QA_PROJECT_ROOT=/path/to/project/QuantaAlpha
export QA_REPO=$QA_PROJECT_ROOT/external/QuantaAlpha
export QA_RUNTIME=$QA_PROJECT_ROOT/runtime
export QA_MODEL_CACHE=$QA_PROJECT_ROOT/models
export QA_CACHE=$QA_PROJECT_ROOT/cache
```

Keep Conda environments, model caches, logs, and generated artifacts under the
project root.

## Environment Split

Use separate environments:

- `quantaalpha`: upstream QuantaAlpha, Qlib, pandas, tables, and backtest tools.
- `vllm` or Ollama runtime: model serving layer.

Expose the model through an OpenAI-compatible chat-completion endpoint, then set
`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `CHAT_MODEL`, and `REASONING_MODEL` for the
QuantaAlpha process.

## Smoke Sequence

1. Request a short GPU allocation suitable for the model.
2. Start the model server and wait until `/v1/models` responds.
3. Run `qa-scale check-endpoint` to validate restricted factor JSON.
4. Run `qa-scale run-smoke --execute` with a one-loop smoke config.
5. Save logs, generated factor libraries, and backtest metrics under a dedicated
   smoke directory.

Full large-model runs should not be launched unless the expected queue time,
runtime, and GPU allocation are acceptable for the project budget.

