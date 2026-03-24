from typing import Any, Dict, List

from storage.openai_stores import extract_citations, extract_output_text, run_file_search_response


def _resolve_store_order(ltm_id: str, stm_id: str) -> List[str]:
    ordered = []
    if ltm_id:
        ordered.append(ltm_id)
    if stm_id:
        ordered.append(stm_id)
    return ordered


def run_multi_agent_loop(
    client,
    query: str,
    stm_notes: str,
    prompts: Dict[str, str],
    settings: Dict[str, Any],
    ltm_id: str,
    stm_id: str,
) -> Dict[str, Any]:
    max_iterations = int(settings.get("max_iterations", 2))
    vector_store_ids = _resolve_store_order(ltm_id, stm_id)  # LTM precedence by ordering.
    transcript: Dict[str, Any] = {"rounds": [], "final": {}}

    current_prompt_a = prompts["agent_a"]
    current_prompt_b = prompts["agent_b"]

    for round_idx in range(max_iterations):
        shared_context = f"User Query:\n{query}\n\nSTM Notes:\n{stm_notes}\n"

        resp_a = run_file_search_response(
            client=client,
            model=settings["model"],
            prompt=f"{current_prompt_a}\n\n{shared_context}",
            vector_store_ids=vector_store_ids,
            max_num_results=int(settings["max_num_results"]),
            temperature=float(settings["temperature_a"]),
        )
        out_a = extract_output_text(resp_a)

        resp_b = run_file_search_response(
            client=client,
            model=settings["model"],
            prompt=(
                f"{current_prompt_b}\n\n"
                f"Critique Agent A below and offer alternatives:\n{out_a}\n\n{shared_context}"
            ),
            vector_store_ids=vector_store_ids,
            max_num_results=int(settings["max_num_results"]),
            temperature=float(settings["temperature_b"]),
        )
        out_b = extract_output_text(resp_b)

        resp_r = run_file_search_response(
            client=client,
            model=settings["model"],
            prompt=(
                f"{prompts['prompt_refiner']}\n\n"
                f"Current Agent A prompt:\n{current_prompt_a}\n\n"
                f"Current Agent B prompt:\n{current_prompt_b}\n\n"
                "Update each prompt in plain text under headers 'A:' and 'B:'."
            ),
            vector_store_ids=vector_store_ids,
            max_num_results=int(settings["max_num_results"]),
            temperature=float(settings["temperature_refiner"]),
        )
        out_r = extract_output_text(resp_r)

        if "A:" in out_r and "B:" in out_r:
            split = out_r.split("B:", 1)
            a_part = split[0].replace("A:", "").strip()
            b_part = split[1].strip()
            if a_part:
                current_prompt_a = a_part
            if b_part:
                current_prompt_b = b_part

        evidence_summary = f"Round {round_idx + 1}: Retrieved against stores {vector_store_ids}."

        transcript["rounds"].append(
            {
                "round": round_idx + 1,
                "evidence_summary": evidence_summary,
                "agent_a_output": out_a,
                "agent_b_output": out_b,
                "prompt_refiner_output": out_r,
                "citations_a": extract_citations(resp_a),
                "citations_b": extract_citations(resp_b),
            }
        )

        if out_a.strip() and out_a.strip() == out_b.strip():
            transcript["convergence_reason"] = f"Converged at round {round_idx + 1} (identical outputs)."
            break

    synthesis_prompt = (
        f"{prompts['synthesizer']}\n\n"
        f"User Query:\n{query}\n\n"
        f"Round transcript:\n{transcript['rounds']}\n\n"
        "Provide the best final answer using only retrieved evidence."
    )

    resp_s = run_file_search_response(
        client=client,
        model=settings["model"],
        prompt=synthesis_prompt,
        vector_store_ids=vector_store_ids,
        max_num_results=int(settings["max_num_results"]),
        temperature=float(settings["temperature_synth"]),
    )

    final_answer = extract_output_text(resp_s)
    final_citations = extract_citations(resp_s)

    transcript["final"] = {
        "draft": final_answer,
        "final_answer": final_answer,
        "citations": final_citations,
    }
    return transcript
