import os
import shutil
import tempfile
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from rag import answer_query, delete_document, ingest_file, list_documents

app = FastAPI(title="DocLens Assistant", version="1.0.0")
app.mount("/static", StaticFiles(directory="static"), name="static")


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)


class Citation(BaseModel):
    index: int
    filename: str
    page: int
    snippet: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]
    guardrail_triggered: bool


@app.get("/")
def serve_ui():
    return FileResponse("static/index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/documents")
def get_documents():
    return {"documents": list_documents()}


@app.post("/api/ingest")
async def upload_document(file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        chunks_added = ingest_file(tmp_path, file.filename)
    finally:
        os.remove(tmp_path)

    if chunks_added == 0:
        raise HTTPException(status_code=400, detail="Could not extract readable text from this file.")

    return {"filename": file.filename, "chunks_added": chunks_added}

@app.delete("/api/documents/{filename}")
def remove_document(filename: str):
    delete_document(filename)
    return {"deleted": filename}

@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    return answer_query(req.query)

