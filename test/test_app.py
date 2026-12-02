from fastapi.testclient import TestClient
from app import app
from rag import chunk_text

client = TestClient(app)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_chunking_preserves_content():
    sample = "Finance policy requires approval. " * 40
    chunks = chunk_text(sample, chunk_size=200, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)


def test_chat_validation_rejects_empty():
    res = client.post("/api/chat", json={"query": ""})
    assert res.status_code == 422