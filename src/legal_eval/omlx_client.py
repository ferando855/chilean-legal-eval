"""OpenAI-compatible oMLX HTTP client with preflight probes, structured output header checks,
tool-calling support, and exact latency/throughput telemetry.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx


def resolve_omlx_api_key(env_var: str = "OMLX_API_KEY") -> str:
    """Resolve API key from environment or ~/.omlx/env.zsh without ever logging it."""
    val = os.environ.get(env_var, "").strip()
    if val:
        return val
    env_zsh = Path.home() / ".omlx" / "env.zsh"
    if env_zsh.exists():
        for line in env_zsh.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if f"{env_var}=" in line:
                raw = line.split("=", 1)[1].strip()
                return raw.strip('"').strip("'")
    settings_path = Path.home() / ".omlx" / "settings.json"
    if settings_path.exists():
        try:
            cfg = json.loads(settings_path.read_text(encoding="utf-8"))
            key = (cfg.get("auth") or {}).get("api_key") or ""
            if key:
                return str(key)
        except Exception:
            pass
    return ""


@dataclass(slots=True)
class ChatResult:
    content: str
    tool_calls: list[dict[str, Any]]
    finish_reason: str | None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float
    decode_tok_s: float | None
    warning_header: str | None
    reasoning_content: str | None = None
    raw_status: int = 200
    error: str | None = None


@dataclass(slots=True)
class PreflightReport:
    model_id: str
    plain_ok: bool
    schema_ok: bool
    schema_warning: str | None
    schema_valid_json: bool
    tools_ok: bool
    tools_called: list[str] = field(default_factory=list)
    plain_latency_ms: float = 0.0
    notes: list[str] = field(default_factory=list)


class OMLXClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000/v1",
        api_key: str | None = None,
        timeout_seconds: float = 180.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key if api_key is not None else resolve_omlx_api_key()
        self.timeout_seconds = timeout_seconds
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        self._client = httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=httpx.Timeout(timeout_seconds, connect=10.0),
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> OMLXClient:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def list_models(self) -> list[dict[str, Any]]:
        r = self._client.get("/models")
        r.raise_for_status()
        return r.json().get("data") or []

    def models_status(self) -> dict[str, Any]:
        r = self._client.get("/models/status")
        r.raise_for_status()
        return r.json()

    def embed_texts(
        self, model: str, texts: list[str], batch_size: int = 16, max_retries: int = 3
    ) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            last_err: Exception | None = None
            for attempt in range(max_retries):
                try:
                    r = self._client.post("/embeddings", json={"model": model, "input": batch})
                    r.raise_for_status()
                    body = r.json()
                    if "data" not in body:
                        raise RuntimeError(f"Unexpected embeddings response: {str(body)[:300]}")
                    data = sorted(body["data"], key=lambda x: x["index"])
                    vectors.extend([item["embedding"] for item in data])
                    last_err = None
                    break
                except Exception as exc:
                    last_err = exc
                    if attempt + 1 < max_retries:
                        time.sleep(2.0 * (attempt + 1))
            if last_err is not None:
                raise last_err
        return vectors

    def chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 512,
        temperature: float = 0.0,
        seed: int | None = 42,
        response_format: dict[str, Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> ChatResult:
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if seed is not None:
            payload["seed"] = seed
        if response_format is not None:
            payload["response_format"] = response_format
        if tools:
            payload["tools"] = tools
            if tool_choice is not None:
                payload["tool_choice"] = tool_choice
        if extra_body:
            payload.update(extra_body)

        t0 = time.perf_counter()
        last_exc: Exception | None = None
        resp: httpx.Response | None = None
        for attempt in range(3):
            try:
                resp = self._client.post("/chat/completions", json=payload)
                if resp.status_code in {429, 502, 503, 504} and attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                if resp.status_code == 200 and attempt < 2:
                    try:
                        preview_body = resp.json()
                        preview_choice = (preview_body.get("choices") or [{}])[0]
                        preview_msg = preview_choice.get("message") or {}
                        if not (preview_msg.get("content") or "").strip() and not (preview_msg.get("tool_calls") or []):
                            time.sleep(1.5 * (attempt + 1))
                            continue
                    except Exception:
                        pass
                last_exc = None
                break
            except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError) as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
            except Exception as exc:
                last_exc = exc
                break

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if last_exc is not None or resp is None:
            return ChatResult(
                content="",
                tool_calls=[],
                finish_reason="exception",
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                latency_ms=elapsed_ms,
                decode_tok_s=None,
                warning_header=None,
                raw_status=0,
                error=f"{type(last_exc).__name__}: {last_exc}" if last_exc else "no_response",
            )

        try:
            warning = resp.headers.get("warning") or resp.headers.get("Warning")
            if resp.status_code >= 400:
                return ChatResult(
                    content="",
                    tool_calls=[],
                    finish_reason="error",
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=elapsed_ms,
                    decode_tok_s=None,
                    warning_header=warning,
                    raw_status=resp.status_code,
                    error=resp.text[:500],
                )
            body = resp.json()
            choice = (body.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            content = msg.get("content") or ""
            reasoning_content = msg.get("reasoning_content") or msg.get("reasoning")
            tool_calls = msg.get("tool_calls") or []
            finish_reason = choice.get("finish_reason")
            usage = body.get("usage") or {}
            pt = int(usage.get("prompt_tokens") or 0)
            ct = int(usage.get("completion_tokens") or 0)
            tt = int(usage.get("total_tokens") or (pt + ct))
            tok_s = (ct / (elapsed_ms / 1000.0)) if ct > 0 and elapsed_ms > 0 else None
            return ChatResult(
                content=content,
                tool_calls=tool_calls,
                finish_reason=finish_reason,
                prompt_tokens=pt,
                completion_tokens=ct,
                total_tokens=tt,
                latency_ms=elapsed_ms,
                decode_tok_s=tok_s,
                warning_header=warning,
                reasoning_content=reasoning_content,
                raw_status=resp.status_code,
            )
        except Exception as exc:
            return ChatResult(
                content="",
                tool_calls=[],
                finish_reason="exception",
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                latency_ms=elapsed_ms,
                decode_tok_s=None,
                warning_header=None,
                raw_status=0,
                error=f"{type(exc).__name__}: {exc}",
            )

    def probe_model(
        self,
        model_id: str,
        extra_body: dict[str, Any] | None = None,
        max_tokens: int = 256,
    ) -> PreflightReport:
        notes: list[str] = []

        # 1) Plain chat probe
        r1 = self.chat_completion(
            model=model_id,
            messages=[{"role": "user", "content": "Responde únicamente con la palabra OK."}],
            max_tokens=max(64, max_tokens // 2),
            temperature=0.0,
            extra_body=extra_body,
        )
        plain_ok = r1.raw_status == 200 and bool(r1.content.strip())
        if not plain_ok:
            notes.append(f"plain failed: status={r1.raw_status} err={r1.error} finish={r1.finish_reason}")

        # 2) Structured JSON schema probe
        probe_schema = {
            "type": "json_schema",
            "json_schema": {
                "name": "probe_schema",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string", "enum": ["a", "b"]},
                        "confidence": {"type": "number"},
                    },
                    "required": ["label", "confidence"],
                    "additionalProperties": False,
                },
            },
        }
        r2 = self.chat_completion(
            model=model_id,
            messages=[
                {
                    "role": "user",
                    "content": 'Devuelve JSON estricto con label="a" y confidence=0.9.',
                }
            ],
            max_tokens=max_tokens,
            temperature=0.0,
            response_format=probe_schema,
            extra_body=extra_body,
        )
        schema_valid_json = False
        if r2.raw_status == 200 and r2.content:
            try:
                parsed = json.loads(r2.content)
                schema_valid_json = (
                    isinstance(parsed, dict)
                    and parsed.get("label") in {"a", "b"}
                    and isinstance(parsed.get("confidence"), (int, float))
                )
            except Exception:
                schema_valid_json = False
        schema_ok = r2.raw_status == 200 and schema_valid_json
        if r2.warning_header:
            notes.append(f"schema Warning header: {r2.warning_header}")
        if not schema_ok:
            notes.append(
                f"schema failed: status={r2.raw_status} finish={r2.finish_reason} "
                f"content={r2.content[:120]!r} err={r2.error}"
            )

        # 3) Tool calling probe
        probe_tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_article",
                    "description": "Obtiene el texto oficial de un artículo de un código chileno.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string", "enum": ["CC", "CPC", "COT"]},
                            "article": {"type": "string"},
                        },
                        "required": ["code", "article"],
                    },
                },
            }
        ]
        r3 = self.chat_completion(
            model=model_id,
            messages=[
                {
                    "role": "user",
                    "content": "Usa la herramienta get_article para consultar el artículo 464 del CPC.",
                }
            ],
            max_tokens=max_tokens,
            temperature=0.0,
            tools=probe_tools,
            tool_choice="auto",
            extra_body=extra_body,
        )
        called_names = [
            (tc.get("function") or {}).get("name", "")
            for tc in (r3.tool_calls or [])
        ]
        tools_ok = r3.raw_status == 200 and "get_article" in called_names
        if not tools_ok:
            notes.append(
                f"tools failed: status={r3.raw_status} finish={r3.finish_reason} "
                f"called={called_names} content={r3.content[:120]!r} err={r3.error}"
            )

        return PreflightReport(
            model_id=model_id,
            plain_ok=plain_ok,
            schema_ok=schema_ok,
            schema_warning=r2.warning_header,
            schema_valid_json=schema_valid_json,
            tools_ok=tools_ok,
            tools_called=called_names,
            plain_latency_ms=round(r1.latency_ms, 1),
            notes=notes,
        )
