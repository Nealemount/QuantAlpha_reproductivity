#!/usr/bin/env bash
set -euo pipefail

: "${QA_PROJECT_ROOT:?Set QA_PROJECT_ROOT to the project directory on the cluster.}"
: "${QA_MODEL_ID:=llama3-70b}"
: "${QA_QUANTA_ROOT:=$QA_PROJECT_ROOT/external/QuantaAlpha}"

cd "$QA_PROJECT_ROOT"
python -m quantaalpha_scale_eval validate --project-root "$QA_PROJECT_ROOT" --quanta-root "$QA_QUANTA_ROOT"
python -m quantaalpha_scale_eval check-endpoint --model "$QA_MODEL_ID"
python -m quantaalpha_scale_eval run-smoke --model "$QA_MODEL_ID" --quanta-root "$QA_QUANTA_ROOT" --execute

