"""OpenAI-compatible endpoint checks for QuantaAlpha factor JSON."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EndpointCheck:
    ok: bool
    status: str
    elapsed_seconds: float
    payload: dict[str, Any] | None = None
    raw_text: str = ""


def _post_json(url: str, payload: dict[str, Any], api_key: str, timeout: int) -> tuple[int, str]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def extract_json(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`").strip()
        if stripped.lower().startswith("json"):
            stripped = stripped[4:].strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start >= 0 and end > start:
        stripped = stripped[start : end + 1]
    parsed = json.loads(stripped)
    if not isinstance(parsed, dict):
        raise ValueError("Model response JSON is not an object.")
    return parsed


def check_endpoint(
    model: str,
    base_url: str,
    api_key: str,
    timeout: int = 900,
    temperature: float = 0.2,
) -> EndpointCheck:
    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    prompt = (
        "Return only valid JSON for one QuantaAlpha factor candidate. "
        "Required keys: factor_name, hypothesis, expression, rationale. "
        "The expression must use operator-style syntax over fields such as "
        "$open, $high, $low, $close, $volume, or $vwap. Do not include markdown."
    )
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You produce valid JSON for quantitative alpha mining."},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": 512,
        "response_format": {"type": "json_object"},
        "stream": False,
    }
    started = time.time()
    try:
        status, raw = _post_json(endpoint, payload, api_key, timeout)
        if status >= 400 and "response_format" in raw:
            payload.pop("response_format", None)
            status, raw = _post_json(endpoint, payload, api_key, timeout)
    except (TimeoutError, urllib.error.URLError) as exc:
        return EndpointCheck(False, f"endpoint connection failure: {exc}", time.time() - started)

    elapsed = time.time() - started
    if status >= 400:
        return EndpointCheck(False, f"HTTP {status}", elapsed, raw_text=raw[:4000])

    try:
        outer = json.loads(raw)
        content = outer["choices"][0]["message"]["content"]
        factor = extract_json(content)
    except Exception as exc:
        return EndpointCheck(False, f"unparseable JSON response: {exc}", elapsed, raw_text=raw[:4000])

    if "reason" in factor and "rationale" not in factor:
        factor["rationale"] = factor["reason"]
    required = {"factor_name", "hypothesis", "expression", "rationale"}
    missing = sorted(required - set(factor))
    if missing:
        return EndpointCheck(False, f"missing required keys: {missing}", elapsed, payload=factor)

    expression = str(factor["expression"])
    if "$" not in expression or "(" not in expression:
        return EndpointCheck(False, "expression does not look like a QuantaAlpha factor expression", elapsed, payload=factor)

    return EndpointCheck(True, "valid restricted factor JSON", elapsed, payload=factor)

