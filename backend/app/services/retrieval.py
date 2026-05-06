from __future__ import annotations
import math, re
from backend.app.models.schemas import AwarenessState, Document, SourceAtom
from backend.app.services.llm_provider import LLMProvider


def terms(text: str) -> set[str]:
    return {t for t in re.findall(r"[\w']+", text.lower()) if len(t) > 2}

def cosine(a: list[float], b: list[float]) -> float:
    return sum(x*y for x, y in zip(a, b)) / ((math.sqrt(sum(x*x for x in a)) or 1) * (math.sqrt(sum(y*y for y in b)) or 1))

def retrieve(query: str, rt: AwarenessState, docs: list[Document], atoms: list[SourceAtom], provider: LLMProvider, top_k: int = 8) -> tuple[list[SourceAtom], list[dict]]:
    allowed_doc_ids = {d.id for d in docs}
    q_terms, q_emb = terms(query), provider.embed(query)
    scored = []
    trace = []
    for atom in atoms:
        if atom.document_id not in allowed_doc_ids or atom.source_class not in rt.allowed_source_classes:
            continue
        lexical = len(q_terms & terms(atom.text)) / max(len(q_terms), 1)
        semantic = cosine(q_emb, provider.embed(atom.text))
        score = (0.65 * lexical) + (0.35 * semantic)
        if score > 0:
            copy = atom.model_copy(update={"score": round(score, 4)})
            scored.append(copy)
            trace.append({"source_atom_id": atom.id, "score": round(score, 4), "lexical": lexical, "semantic": semantic})
    return sorted(scored, key=lambda a: a.score, reverse=True)[:top_k], sorted(trace, key=lambda x: x["score"], reverse=True)[:top_k]
