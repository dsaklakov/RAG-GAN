from backend.app.db import connect, init_db
from backend.app.services.ingestion import ingest_bytes

EXAMPLES = {
    "bergen_court_email.txt": ("court_email", b"Bergen case 13014: The court did not see a POA in the file. Please resend the POA through eCourts."),
    "research_note.txt": ("uploaded_doc", b"Awareness RAG separates candidate generation from pinned artifact compilation. Raw model output is non-renderable."),
}

if __name__ == "__main__":
    with connect() as conn:
        init_db(conn)
        for name, (source_class, data) in EXAMPLES.items():
            doc, atoms = ingest_bytes(conn, name, data, source_class)
            print(f"seeded {doc.id} {doc.filename} atoms={len(atoms)}")
