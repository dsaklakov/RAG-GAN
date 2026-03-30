# RAG-GAN (OpenAI Hosted RAG)

This project is a Streamlit app implementing an adversarial multi-agent RAG loop using **OpenAI-hosted retrieval only**:
- Responses API
- `file_search` tool
- `vector_store_ids` (LTM + STM)

## Setup

1. Python 3.11 recommended.
2. Install dependencies:

```bash
python -m pip install -U pip
python -m pip install -r requirements.txt
```

3. Configure secrets in `.streamlit/secrets.toml`:

```toml
OPENAI_API_KEY = "<your real key>"
AUTH_SECRET_KEY = "<random long secret>"
```

4. Run:

```bash
python -m streamlit run main.py
```

## Docker (browser-ready local run)

1. Copy environment template and fill values:

```bash
cp .env.example .env
```

2. Start with Docker Compose:

```bash
docker compose up --build
```

3. Open in browser:

```text
http://localhost:8501
```

## Deployment

### Render (example)

This repo includes `render.yaml` using Docker deployment. Push to GitHub and connect the repository in Render.

Set these environment variables in Render:
- `OPENAI_API_KEY`
- `AUTH_SECRET_KEY`

## Connect this local repo to your GitHub remote

```bash
git remote add origin https://github.com/666ghj/MiroFish.git
git push -u origin <your-branch>
```

## Usage

1. Sign up and log in.
2. In **Memory Management**:
   - Create or connect LTM/STM vector stores.
   - Upload files to LTM or STM.
   - Reset STM without touching LTM.
   - Remove selected STM file.
3. In **Agent Prompt Board**:
   - Edit prompts for Agent A, Agent B, PromptRefiner, Synthesizer.
   - Edit model/settings and save.
4. In **Run + Transcript**:
   - Enter query and optional STM notes.
   - Run multi-round A vs B.
   - Review transcript and final answer citations.
   - Export final + transcript JSON.

## Testing / Validation checklist

- Start app: `python -m streamlit run main.py`
- Login/signup succeeds.
- LTM/STM creation and file list works.
- STM reset preserves LTM.
- STM file removal works.
- Multi-round transcript appears.
- Final answer contains citations from annotations.
- Prompt/settings edits persist after restart.
- Export works.
- Restart app and verify IDs/history persistence in `app_state.db`.

## Notes

- No FAISS/torch/transformers local embedding pipeline is used.
- State persistence is SQLite (`app_state.db`).
- Secrets can be loaded from Streamlit secrets or environment variables.
