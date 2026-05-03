# Reproducibility Notes

## Source Code Accessibility

The first-party code is the `quantaalpha_scale_eval` package and the scripts and
docs in this repository. Upstream QuantaAlpha should be cloned or installed as a
pinned external dependency under `external/QuantaAlpha`; its source is not copied
into our package.

## Computing Infrastructure

We used two execution settings:

- Windows workstation for repository setup, data placement, local Ollama wrapper
  tests, and 27B-scale local model preparation.
- Yale Bouchet HPC for completed large-model runs, using separate Conda
  environments for QuantaAlpha/Qlib and model serving. Llama 3.3-70B and
  Qwen3.5-122B-A10B were served locally on compute nodes through
  OpenAI-compatible endpoints.

## Dataset

The experiments use the CSI 300 Qlib dataset and QuantaAlpha's required factor
source HDF5 files. The public repository excludes large data files; setup
instructions should place them under the upstream QuantaAlpha data directories.

## Hyperparameters

The main reduced loop keeps the QuantaAlpha framework fixed across models: two
research directions, short hypothesis-to-factor-to-backtest loops, evolutionary
mutation and crossover, one factor per accepted hypothesis, expression
complexity and redundancy gates, and a common Qlib backtest configuration. The
smoke config uses one direction and one short loop.

## Metrics

We report two layers of metrics:

- stage-level reliability: valid factor library, usable factor count, generated
  factor records, and usable factor coverage;
- financial performance: IC, Rank IC, and IR only when the model reaches the
  backtest stage.

Models that fail before factor-library generation are treated as
pipeline-compatibility failures rather than low-IC models.

## AI Use And Prompts

AI assistance was used for planning, debugging, code organization, and report
polishing. The team reviewed and finalized the experimental design, code changes,
result interpretation, and written conclusions.

