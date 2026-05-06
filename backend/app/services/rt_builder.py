from __future__ import annotations
from backend.app.models.schemas import ArtifactType, AwarenessState, Mode, SourceClass, UserRequest

LEGAL = [SourceClass.uploaded_pdf, SourceClass.court_email, SourceClass.court_filing, SourceClass.settlement_document, SourceClass.poa, SourceClass.payment_record]
PERSONAL = [SourceClass.uploaded_pdf, SourceClass.uploaded_doc, SourceClass.uploaded_image, SourceClass.court_email, SourceClass.court_filing, SourceClass.settlement_document, SourceClass.poa, SourceClass.payment_record, SourceClass.financial_statement]
RESEARCH = [SourceClass.uploaded_pdf, SourceClass.uploaded_doc, SourceClass.web_source]


def build_rt(req: UserRequest, available_document_ids: list[str]) -> AwarenessState:
    q = req.raw_text.strip()
    mode = req.mode
    output = req.requested_output_type
    if mode == Mode.legal:
        output = ArtifactType.PinnedLegalDraft if "draft" in q.lower() else ArtifactType.PinnedTimeline if "timeline" in q.lower() else ArtifactType.PinnedAnswer
        rt = AwarenessState(request_id=req.id, task_summary=f"Answer legal factual request from uploaded legal sources: {q}", criterion="legal factual answer from uploaded sources only", allowed_source_classes=LEGAL, allowed_documents=req.attachments or available_document_ids, forbidden_moves=["invent procedural status", "invent legal conclusion", "give legal advice as attorney", "use unrelated case materials", "cite law without source", "convert draft into filing without authorization"], required_pins=["SourcePin", "RelevancePin", "ScopePin"], output_type=output, abstain_conditions=["no source found", "only weak semantic match found", "conflicting sources without resolution"], risk_level="high")
    elif mode == Mode.research:
        rt = AwarenessState(request_id=req.id, task_summary=f"Synthesize uploaded research material: {q}", criterion="research synthesis from uploaded papers and notes", allowed_source_classes=RESEARCH, allowed_documents=req.attachments or available_document_ids, forbidden_moves=["invent study result", "hide inference", "cite uncited paper"], required_pins=["SourcePin", "RelevancePin", "ScopePin"], output_type=ArtifactType.PinnedResearchSummary, abstain_conditions=["no source found", "source gap for requested claim"], risk_level="medium")
    elif mode == Mode.current_fact:
        rt = AwarenessState(request_id=req.id, task_summary=f"Answer current fact using authoritative tool only: {q}", criterion="current fact must come from deterministic tool/source pin", allowed_source_classes=[SourceClass.clock_api], allowed_documents=[], forbidden_moves=["answer from model memory", "invent current time"], required_pins=["TimeSourcePin", "RelevancePin"], output_type=ArtifactType.PinnedAnswer, abstain_conditions=["clock tool unavailable", "missing TimeSourcePin"], risk_level="medium")
    else:
        rt = AwarenessState(request_id=req.id, task_summary=f"Answer from uploaded personal documents: {q}", criterion="personal memory answer from uploaded_by_user sources only", allowed_source_classes=PERSONAL, allowed_documents=req.attachments or available_document_ids, forbidden_moves=["answer from model memory", "use unowned documents", "invent facts"], required_pins=["SourcePin", "RelevancePin", "ScopePin"], output_type=ArtifactType.PinnedAnswer, abstain_conditions=["no source found", "source gap for requested fact"], risk_level="low")
    return rt.with_hash()
