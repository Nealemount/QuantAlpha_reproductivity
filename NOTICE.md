# Notice And Attribution

This project builds on QuantaAlpha:

- Upstream repository: https://github.com/QuantaAlpha/QuantaAlpha
- Upstream role: reproduced base system for factor mining, factor execution, and
  Qlib backtesting.

Our original contribution is not a reimplementation of the QuantaAlpha mining
algorithm. It is a model-scale evaluation and reproducibility harness around the
base system:

- a registry for the evaluated model families and result sources;
- OpenAI-compatible endpoint checks for API, Ollama, and vLLM serving;
- reduced-loop and smoke-test configuration generation;
- artifact parsing for factor-library, factor-load, and backtest stages;
- reliability metrics that separate JSON/schema compatibility from IC, Rank IC,
  and IR financial performance.

Large model weights, private Yale runtime caches, CSI 300 data files, and raw
QuantaAlpha generated workspaces are excluded from the public repository.

