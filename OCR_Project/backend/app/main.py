import shutil
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import db, pipeline
from app.config import BASE_DIR, UPLOAD_DIR

app = FastAPI(title="문서 이해 자동화 솔루션")

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff",
    ".pdf", ".docx", ".hwpx",
}


@app.on_event("startup")
def on_startup():
    db.init_db()


@app.post("/api/documents")
def upload_document(file: UploadFile, background_tasks: BackgroundTasks):
    ext = Path(file.filename).suffix.lower()
    if ext == ".hwp":
        raise HTTPException(
            status_code=400,
            detail="구버전 HWP(.hwp)는 지원하지 않습니다. 한글에서 '다른 이름으로 저장 > HWPX'로 "
            "저장하거나 PDF로 변환 후 업로드해주세요.",
        )
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="지원하지 않는 파일 형식입니다. (jpg, png, bmp, tiff, pdf, docx, hwpx만 지원)",
        )

    doc_id = db.create_document(file.filename)
    dest_path = UPLOAD_DIR / f"{doc_id}_{uuid.uuid4().hex}{ext}"
    with dest_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    background_tasks.add_task(pipeline.process_document, doc_id, str(dest_path))

    return {"id": doc_id, "status": "processing"}


@app.get("/api/documents")
def list_documents(limit: int = 50):
    return db.list_documents(limit=limit)


@app.get("/api/documents/{doc_id}")
def get_document(doc_id: int):
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="문서를 찾을 수 없습니다.")
    return doc


@app.patch("/api/documents/{doc_id}")
def update_document_fields(doc_id: int, fields: dict):
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="문서를 찾을 수 없습니다.")
    db.update_fields(doc_id, fields)
    return db.get_document(doc_id)


@app.get("/api/stats")
def get_stats():
    return db.get_stats()


static_dir = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
def serve_index():
    return FileResponse(static_dir / "index.html")


@app.get("/dashboard")
def serve_dashboard():
    return FileResponse(static_dir / "dashboard.html")
