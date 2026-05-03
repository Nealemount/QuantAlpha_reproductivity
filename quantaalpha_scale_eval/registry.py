"""Registry of report models and their reproducibility roles."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    display_name: str
    backend: str
    role: str
    status: str
    result_source: str
    served_model: str
    artifact_suffix: str | None = None
    report_ic: float | None = None
    report_ir: float | None = None
    failure_note: str = ""


MODEL_REGISTRY: tuple[ModelSpec, ...] = (
    ModelSpec(
        model_id="gpt-5.2",
        display_name="GPT-5.2",
        backend="remote-api",
        role="reported-baseline",
        status="success",
        result_source="QuantaAlpha-style benchmark row reported in project slides",
        served_model="gpt-5.2",
        report_ic=0.1501,
        report_ir=3.3251,
        failure_note="Frontier-model benchmark reported by QuantaAlpha-style run.",
    ),
    ModelSpec(
        model_id="qwen3-235b",
        display_name="Qwen3-235B",
        backend="remote-or-vllm",
        role="reported-baseline",
        status="success",
        result_source="project slide result",
        served_model="qwen3-235b-a22b-fp8",
        report_ic=0.1252,
        report_ir=2.6114,
        failure_note="Large open model sustains the pipeline with lower performance.",
    ),
    ModelSpec(
        model_id="deepseek-v3.2",
        display_name="DeepSeek-V3.2",
        backend="remote-or-vllm",
        role="reported-baseline",
        status="success",
        result_source="project slide result",
        served_model="deepseek-v3.2",
        report_ic=0.1338,
        report_ir=2.8797,
        failure_note="Large model sustains the pipeline and remains near the benchmark.",
    ),
    ModelSpec(
        model_id="qwen35-122b-a10b",
        display_name="Qwen3.5-122B-A10B",
        backend="yale-ollama",
        role="completed-yale-run",
        status="success",
        result_source="Yale artifact audit",
        served_model="qwen3.5:122b",
        artifact_suffix="qwen35_122b_a10b",
        report_ic=0.0444,
        report_ir=0.8601,
        failure_note="Stable loop, but much weaker factor/strategy performance.",
    ),
    ModelSpec(
        model_id="llama3-70b",
        display_name="Llama 3.3-70B",
        backend="yale-ollama",
        role="completed-yale-run",
        status="success",
        result_source="Yale artifact audit",
        served_model="llama3:70b",
        artifact_suffix="llama3_70b",
        report_ic=0.0379,
        report_ir=0.4986,
        failure_note="Stable loop, but weak performance relative to larger models.",
    ),
    ModelSpec(
        model_id="qwen35-35b-a3b",
        display_name="Qwen3.5-35B-A3B",
        backend="local-or-ollama",
        role="small-model-failure",
        status="failure",
        result_source="local setup and failure-mode audit",
        served_model="qwen35-35b-a3b",
        artifact_suffix="qwen35_35b_a3b",
        failure_note="Could not stably generate restricted factor JSON.",
    ),
    ModelSpec(
        model_id="gemma4-26b-a4b-it",
        display_name="Gemma 4-26B-A4B-IT",
        backend="local-or-ollama",
        role="small-model-failure",
        status="failure",
        result_source="local setup and failure-mode audit",
        served_model="gemma4-26b-a4b-it",
        artifact_suffix="gemma4_26b_a4b_it",
        failure_note="Could not stably generate restricted factor JSON.",
    ),
)


def get_model(model_id: str) -> ModelSpec:
    normalized = model_id.lower()
    for spec in MODEL_REGISTRY:
        if spec.model_id == normalized or spec.display_name.lower() == normalized:
            return spec
    choices = ", ".join(spec.model_id for spec in MODEL_REGISTRY)
    raise KeyError(f"Unknown model '{model_id}'. Available models: {choices}")


def model_rows() -> list[dict[str, object]]:
    return [
        {
            "model_id": spec.model_id,
            "model": spec.display_name,
            "backend": spec.backend,
            "role": spec.role,
            "status": spec.status,
            "result_source": spec.result_source,
            "served_model": spec.served_model,
            "artifact_suffix": spec.artifact_suffix or "",
            "report_ic": spec.report_ic,
            "report_ir": spec.report_ir,
            "note": spec.failure_note,
        }
        for spec in MODEL_REGISTRY
    ]
