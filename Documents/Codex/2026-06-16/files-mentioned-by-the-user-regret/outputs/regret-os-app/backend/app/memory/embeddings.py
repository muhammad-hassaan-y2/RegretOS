from __future__ import annotations

import hashlib
import json
import math
from typing import Any

from app.core.config import settings


def _serialize_context(decision: dict[str, Any], baseline_snapshot: dict[str, Any]) -> str:
    payload = {
        "decision": decision,
        "baseline_snapshot": baseline_snapshot,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _deterministic_embedding(text: str, dimensions: int) -> list[float]:
    buckets = [0.0 for _ in range(dimensions)]
    tokens = [token.strip(".,;:!?()[]{}").lower() for token in text.split()]
    for token in tokens:
        if not token:
            continue
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:2], "big") % dimensions
        sign = -1.0 if digest[2] % 2 else 1.0
        buckets[index] += sign
    magnitude = math.sqrt(sum(value * value for value in buckets)) or 1.0
    return [round(value / magnitude, 6) for value in buckets]


def _fit_dimensions(vector: list[float], dimensions: int) -> list[float]:
    if len(vector) == dimensions:
        return vector
    if len(vector) > dimensions:
        return vector[:dimensions]
    return vector + [0.0 for _ in range(dimensions - len(vector))]


def _gemini_embedding_text(text: str) -> str:
    return f"task: sentence similarity | query: {text}"


def _embed_with_gemini(text: str) -> list[float]:
    from google import genai

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.embed_content(
        model=settings.gemini_embedding_model,
        contents=_gemini_embedding_text(text),
    )
    embeddings = getattr(response, "embeddings", None)
    if embeddings:
        values = getattr(embeddings[0], "values", None)
        if values is not None:
            return _fit_dimensions([float(item) for item in values], settings.embedding_dimensions)
    embedding = getattr(response, "embedding", None)
    values = getattr(embedding, "values", None) if embedding is not None else None
    if values is None:
        raise RuntimeError("Gemini embedding response did not include vector values.")
    return _fit_dimensions([float(item) for item in values], settings.embedding_dimensions)


def _embed_with_openai(text: str) -> list[float]:
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.embeddings.create(model=settings.embedding_model, input=text)
    return _fit_dimensions(list(response.data[0].embedding), settings.embedding_dimensions)


def embed_decision_context(decision: dict[str, Any], baseline_snapshot: dict[str, Any]) -> list[float]:
    """Embed the full decision context.

    Durable user memory lives in Postgres. This function only creates the vector used to retrieve
    episodic memory. In development and tests, a deterministic fallback keeps the app runnable when
    a live provider key is absent; production should set GEMINI_API_KEY and use Gemini embeddings.
    """

    text = _serialize_context(decision, baseline_snapshot)
    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        try:
            return _embed_with_gemini(text)
        except Exception:
            if settings.environment == "production":
                raise
    if settings.ai_provider == "openai" and settings.openai_api_key:
        try:
            return _embed_with_openai(text)
        except Exception:
            if settings.environment == "production":
                raise
    return _deterministic_embedding(text, settings.embedding_dimensions)


def embed_memory_attachment(title: str, content_text: str, source_metadata: dict[str, Any]) -> list[float]:
    text = _serialize_context(
        {"title": title, "content_text": content_text, "source_metadata": source_metadata},
        {"memory_type": "attachment"},
    )
    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        try:
            return _embed_with_gemini(text)
        except Exception:
            if settings.environment == "production":
                raise
    if settings.ai_provider == "openai" and settings.openai_api_key:
        try:
            return _embed_with_openai(text)
        except Exception:
            if settings.environment == "production":
                raise
    return _deterministic_embedding(text, settings.embedding_dimensions)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    limit = min(len(left), len(right))
    dot = sum(left[index] * right[index] for index in range(limit))
    left_mag = math.sqrt(sum(value * value for value in left[:limit])) or 1.0
    right_mag = math.sqrt(sum(value * value for value in right[:limit])) or 1.0
    return dot / (left_mag * right_mag)
