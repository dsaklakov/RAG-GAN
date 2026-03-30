import json
import os
from typing import Dict

import streamlit as st

from agent.auth import generate_session_token, login, signup
from agent.prompts import DEFAULT_PROMPTS, DEFAULT_SETTINGS
from orchestrator.runner import run_multi_agent_loop
from persistence.db import (
    add_file_manifest,
    add_run_history,
    get_json_config,
    init_db,
    list_run_history,
    record_stm_reset,
    set_json_config,
)
from storage.openai_stores import (
    client_from_key,
    create_vector_store,
    delete_store_file,
    list_store_files,
    upload_files_to_store,
)

st.set_page_config(page_title="RAG-GAN (OpenAI Hosted)", layout="wide")
init_db()


PLACEHOLDER_SECRET_VALUES = {
    "",
    "<your real key>",
    "<valid key>",
    "replace_me",
}


def load_prompts() -> Dict[str, str]:
    return get_json_config("prompts", DEFAULT_PROMPTS.copy())


def save_prompts(prompts: Dict[str, str]) -> None:
    set_json_config("prompts", prompts)


def load_settings() -> Dict[str, str]:
    settings = DEFAULT_SETTINGS.copy()
    settings.update(get_json_config("run_settings", {}))
    return settings


def save_settings(settings: Dict[str, str]) -> None:
    set_json_config("run_settings", settings)


def load_store_ids() -> Dict[str, str]:
    return {
        "ltm": get_json_config("vector_store_ids", {}).get("ltm", ""),
        "stm": get_json_config("vector_store_ids", {}).get("stm", ""),
    }


def save_store_ids(ltm: str, stm: str) -> None:
    set_json_config("vector_store_ids", {"ltm": ltm, "stm": stm})


def auth_gate() -> str:
    if st.session_state.get("username"):
        return st.session_state["username"]

    st.title("RAG-GAN Login / Signup")
    auth_tab_login, auth_tab_signup = st.tabs(["Login", "Signup"])

    with auth_tab_login:
        u = st.text_input("Username", key="login_user")
        p = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            if login(u, p):
                st.session_state["username"] = u.strip()
                st.session_state["session_token"] = generate_session_token()
                st.success("Logged in.")
                st.rerun()
            else:
                st.error("Invalid credentials.")

    with auth_tab_signup:
        u2 = st.text_input("New username", key="signup_user")
        p2 = st.text_input("New password", type="password", key="signup_pass")
        if st.button("Create account"):
            if not u2.strip() or not p2.strip():
                st.error("Username and password are required.")
            elif signup(u2, p2):
                st.success("Account created. Please log in.")
            else:
                st.error("Username already exists.")

    st.stop()


def require_client():
    api_key = st.secrets.get("OPENAI_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip()
    if api_key.lower() in PLACEHOLDER_SECRET_VALUES:
        st.error("OPENAI_API_KEY missing/placeholder in .streamlit/secrets.toml")
        st.stop()
    return client_from_key(api_key)


username = auth_gate()
client = require_client()

st.title("RAG-GAN Control Board (OpenAI Hosted RAG)")
st.caption(f"Signed in as: {username}")

if st.button("Logout"):
    st.session_state.clear()
    st.rerun()

if st.button("Clear current transcript"):
    st.session_state.pop("last_transcript", None)
    st.rerun()

prompts = load_prompts()
settings = load_settings()
store_ids = load_store_ids()

section1, section2, section3 = st.tabs([
    "1) Memory Management",
    "2) Agent Prompt Board",
    "3) Run + Transcript",
])

with section1:
    st.subheader("Current vector stores")
    c1, c2 = st.columns(2)
    c1.info(f"LTM vector_store_id: {store_ids['ltm'] or 'Not connected'}")
    c2.info(f"STM vector_store_id: {store_ids['stm'] or 'Not connected'}")

    with st.expander("Create or connect LTM/STM", expanded=True):
        ltm_existing = st.text_input("Connect existing LTM ID", value=store_ids["ltm"])
        stm_existing = st.text_input("Connect existing STM ID", value=store_ids["stm"])

        cc1, cc2, cc3 = st.columns(3)
        if cc1.button("Save connected IDs"):
            save_store_ids(ltm_existing.strip(), stm_existing.strip())
            st.success("Saved vector store IDs.")
            st.rerun()

        if cc2.button("Create new LTM"):
            new_id = create_vector_store(client, "RAG-GAN-LTM")
            save_store_ids(new_id, store_ids["stm"])
            st.success(f"Created LTM: {new_id}")
            st.rerun()

        if cc3.button("Create new STM"):
            new_id = create_vector_store(client, "RAG-GAN-STM")
            save_store_ids(store_ids["ltm"], new_id)
            st.success(f"Created STM: {new_id}")
            st.rerun()

    if st.button("Reset STM (fresh store)"):
        old_stm = store_ids["stm"]
        new_stm = create_vector_store(client, "RAG-GAN-STM-RESET")
        save_store_ids(store_ids["ltm"], new_stm)
        record_stm_reset(old_stm, new_stm, username)
        st.success("STM reset complete; LTM unchanged.")
        st.rerun()

    st.divider()
    target = st.radio("Upload target", options=["LTM", "STM"], horizontal=True)
    uploads = st.file_uploader("Upload files", accept_multiple_files=True)
    if st.button("Upload selected files"):
        target_key = "ltm" if target == "LTM" else "stm"
        target_id = load_store_ids()[target_key]
        if not target_id:
            st.error(f"No {target} vector_store_id configured.")
        elif not uploads:
            st.warning("No files selected.")
        else:
            statuses = upload_files_to_store(client, target_id, uploads)
            for s in statuses:
                add_file_manifest(
                    local_name=s["filename"],
                    target_store=target,
                    vector_store_id=target_id,
                    openai_file_id=s["openai_file_id"],
                    status=s["status"],
                    metadata={"uploaded_by": username},
                )
                if s["status"] == "completed":
                    st.success(f"{s['filename']} indexed ({s['openai_file_id']}).")
                else:
                    st.error(f"{s['filename']} status: {s['status']}")

    st.divider()
    st.subheader("List files per store")
    lcol, scol = st.columns(2)
    ltm_files = []
    stm_files = []
    if store_ids["ltm"]:
        ltm_files = list_store_files(client, store_ids["ltm"])
        if ltm_files:
            lcol.dataframe(ltm_files, use_container_width=True)
        else:
            lcol.caption("No LTM files found.")
    if store_ids["stm"]:
        stm_files = list_store_files(client, store_ids["stm"])
        if stm_files:
            scol.dataframe(stm_files, use_container_width=True)
        else:
            scol.caption("No STM files found.")

    st.subheader("Remove selected STM file")
    stm_file_ids = [f["file_id"] for f in stm_files]
    selected = st.selectbox("STM file_id", options=[""] + stm_file_ids)
    if st.button("Remove STM file"):
        if not store_ids["stm"]:
            st.error("STM store missing.")
        elif not selected:
            st.warning("No STM file selected.")
        else:
            delete_store_file(client, store_ids["stm"], selected)
            st.success(f"Removed STM file {selected}")
            st.rerun()

with section2:
    st.subheader("Editable prompts")
    prompts["agent_a"] = st.text_area("Agent A", value=prompts["agent_a"], height=110)
    prompts["agent_b"] = st.text_area("Agent B", value=prompts["agent_b"], height=110)
    prompts["prompt_refiner"] = st.text_area("PromptRefiner", value=prompts["prompt_refiner"], height=110)
    prompts["synthesizer"] = st.text_area("Synthesizer", value=prompts["synthesizer"], height=110)

    st.subheader("Run settings")
    settings["model"] = st.text_input("model", value=settings["model"])
    settings["max_iterations"] = st.number_input("max iterations", min_value=2, max_value=6, value=int(settings["max_iterations"]))
    settings["temperature_a"] = st.slider("temperature A", 0.0, 1.0, float(settings["temperature_a"]))
    settings["temperature_b"] = st.slider("temperature B", 0.0, 1.0, float(settings["temperature_b"]))
    settings["temperature_refiner"] = st.slider("temperature PromptRefiner", 0.0, 1.0, float(settings["temperature_refiner"]))
    settings["temperature_synth"] = st.slider("temperature Synthesizer", 0.0, 1.0, float(settings["temperature_synth"]))
    settings["max_num_results"] = st.number_input("max_num_results", min_value=1, max_value=30, value=int(settings["max_num_results"]))

    if st.button("Save prompts + settings"):
        save_prompts(prompts)
        save_settings(settings)
        st.success("Saved.")

with section3:
    st.subheader("Run multi-agent adversarial loop")
    query = st.text_area("User query", height=120)
    stm_notes = st.text_area("Optional STM notes", height=80)

    if st.button("Run"):
        if not query.strip():
            st.error("Query required.")
        elif not store_ids["ltm"] and not store_ids["stm"]:
            st.error("At least one vector store ID is required.")
        else:
            with st.spinner("Running A vs B with PromptRefiner and Synthesizer..."):
                transcript = run_multi_agent_loop(
                    client=client,
                    query=query,
                    stm_notes=stm_notes,
                    prompts=prompts,
                    settings=settings,
                    ltm_id=store_ids["ltm"],
                    stm_id=store_ids["stm"],
                )

            st.session_state["last_transcript"] = transcript
            final_answer = transcript["final"].get("final_answer", "")
            add_run_history(username, query, transcript, final_answer)

    transcript = st.session_state.get("last_transcript")
    if transcript:
        for r in transcript.get("rounds", []):
            with st.expander(f"Round {r['round']}", expanded=False):
                st.write("Evidence summary:", r["evidence_summary"])
                st.write("Agent A output:", r["agent_a_output"])
                st.write("Agent B output:", r["agent_b_output"])
                st.write("PromptRefiner output:", r["prompt_refiner_output"])
                if r.get("citations_a"):
                    st.write("Agent A citations:", [x["rendered"] for x in r["citations_a"]])
                if r.get("citations_b"):
                    st.write("Agent B citations:", [x["rendered"] for x in r["citations_b"]])

        st.subheader("Final answer")
        st.write(transcript.get("final", {}).get("final_answer", ""))
        final_cites = transcript.get("final", {}).get("citations", [])
        if final_cites:
            st.write("Citations:", [x["rendered"] for x in final_cites])

        export_payload = {
            "final": transcript.get("final", {}),
            "transcript": transcript,
        }
        st.download_button(
            label="Export final + transcript",
            data=json.dumps(export_payload, indent=2),
            file_name="rag_gan_transcript.json",
            mime="application/json",
        )

    st.divider()
    st.subheader("Recent run history")
    for h in list_run_history(10):
        with st.expander(f"Run #{h['id']} - {h['created_at']}"):
            st.write("Query:", h["query_text"])
            st.write("Final:", h["final_answer"])
