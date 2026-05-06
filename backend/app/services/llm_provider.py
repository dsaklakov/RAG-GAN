from __future__ import annotations
from typing import Any, Protocol
import os, re, math, hashlib

class LLMProvider(Protocol):
    def generate_json(self, prompt: str, schema: dict[str, Any]) -> dict[str, Any]: ...
    def embed(self, text: str) -> list[float]: ...

class DeterministicProvider:
    """Local MVP provider: deterministic candidate material only, never final answers."""
    def generate_json(self, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        claims = []
        for m in re.finditer(r"ATOM\(([^)]+)\):\s*(.+)", prompt):
            atom_id, text = m.group(1), m.group(2).strip()
            sentence = re.split(r"(?<=[.!?])\s+", text)[0][:500]
            if sentence:
                claims.append({"claim_text": sentence, "candidate_type": "factual", "suggested_source_atom_ids": [atom_id], "reason": "Extracted from retrieved source atom"})
        return {"candidate_claims": claims, "draft_fragments": [], "missing_evidence_questions": []}

    def embed(self, text: str) -> list[float]:
        buckets = [0.0] * 64
        for token in re.findall(r"[\w']+", text.lower()):
            h = int(hashlib.sha256(token.encode()).hexdigest(), 16)
            buckets[h % len(buckets)] += 1.0
        norm = math.sqrt(sum(x*x for x in buckets)) or 1.0
        return [x / norm for x in buckets]


def get_provider() -> LLMProvider:
    # Provider-specific network calls are intentionally isolated here. MVP defaults to deterministic local behavior.
    provider = os.getenv("LLM_PROVIDER", "deterministic").lower()
    if provider not in {"deterministic", "openai", "anthropic"}:
        raise ValueError(f"Unsupported LLM_PROVIDER={provider}")
    return DeterministicProvider()
