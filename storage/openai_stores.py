import io
import time
from typing import Any, Dict, List, Optional

from openai import OpenAI


def client_from_key(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key)


def create_vector_store(client: OpenAI, name: str) -> str:
    store = client.vector_stores.create(name=name)
    return store.id


def list_store_files(client: OpenAI, vector_store_id: str) -> List[Dict[str, Any]]:
    items = client.vector_stores.files.list(vector_store_id=vector_store_id, limit=100)
    output: List[Dict[str, Any]] = []
    for item in items.data:
        output.append(
            {
                "id": item.id,
                "status": getattr(item, "status", "unknown"),
                "file_id": item.file_id,
                "created_at": getattr(item, "created_at", None),
            }
        )
    return output


def upload_files_to_store(client: OpenAI, vector_store_id: str, uploads: List[Any]) -> List[Dict[str, Any]]:
    statuses: List[Dict[str, Any]] = []
    for up in uploads:
        content = up.getvalue()
        file_obj = io.BytesIO(content)
        file_obj.name = up.name
        new_file = client.files.create(file=file_obj, purpose="assistants")
        vs_file = client.vector_stores.files.create(vector_store_id=vector_store_id, file_id=new_file.id)

        final_status = getattr(vs_file, "status", "in_progress")
        for _ in range(30):
            polled = client.vector_stores.files.retrieve(vector_store_id=vector_store_id, file_id=new_file.id)
            final_status = getattr(polled, "status", "unknown")
            if final_status in {"completed", "failed", "cancelled"}:
                break
            time.sleep(1)

        statuses.append(
            {
                "filename": up.name,
                "openai_file_id": new_file.id,
                "status": final_status,
            }
        )
    return statuses


def delete_store_file(client: OpenAI, vector_store_id: str, file_id: str) -> bool:
    client.vector_stores.files.delete(vector_store_id=vector_store_id, file_id=file_id)
    return True


def run_file_search_response(
    client: OpenAI,
    model: str,
    prompt: str,
    vector_store_ids: List[str],
    max_num_results: int,
    temperature: float,
) -> Any:
    return client.responses.create(
        model=model,
        temperature=temperature,
        input=prompt,
        tools=[
            {
                "type": "file_search",
                "vector_store_ids": [vs for vs in vector_store_ids if vs],
                "max_num_results": max_num_results,
            }
        ],
    )


def extract_output_text(response: Any) -> str:
    text_parts: List[str] = []
    for item in getattr(response, "output", []):
        if getattr(item, "type", None) == "message":
            for c in getattr(item, "content", []):
                if getattr(c, "type", None) == "output_text":
                    text_parts.append(getattr(c, "text", ""))
    return "\n".join([t for t in text_parts if t]).strip()


def extract_citations(response: Any) -> List[Dict[str, str]]:
    citations: List[Dict[str, str]] = []
    for item in getattr(response, "output", []):
        if getattr(item, "type", None) != "message":
            continue
        for c in getattr(item, "content", []):
            anns = getattr(c, "annotations", [])
            for ann in anns:
                if getattr(ann, "type", "") != "file_citation":
                    continue
                file_id = getattr(ann, "file_id", "unknown_file")
                filename = getattr(ann, "filename", "unknown_name")
                index = f"{getattr(ann, 'start_index', '?')}-{getattr(ann, 'end_index', '?')}"
                citations.append(
                    {
                        "file_id": file_id,
                        "filename": filename,
                        "index_range": index,
                        "rendered": f"[{filename} | {file_id} | quote {index}]",
                    }
                )
    return citations
