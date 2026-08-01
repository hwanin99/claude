import time
from pathlib import Path

from app import convert, db, llm, ocr
from app.config import UPLOAD_DIR

TEXT_ONLY_HINTS = {
    ".docx": "MS Word 문서(.docx)에서 추출한 텍스트",
    ".hwpx": "한글(HWPX) 문서에서 추출한 텍스트",
}


def process_document(doc_id: int, file_path: str):
    total_start = time.time()
    try:
        ext = Path(file_path).suffix.lower()

        if ext in TEXT_ONLY_HINTS:
            # born-digital 문서: OCR 없이 텍스트를 직접 추출해 구조화한다.
            if ext == ".docx":
                text = convert.extract_docx_text(file_path)
            else:
                text = convert.extract_hwpx_text(file_path)
            fields, llm_ms = llm.structure_text(text, TEXT_ONLY_HINTS[ext])
            ocr_ms = 0
        else:
            if ext == ".pdf":
                image_path = convert.pdf_first_page_to_image(file_path, UPLOAD_DIR)
            else:
                image_path = file_path

            ocr_elements, ocr_ms = ocr.extract_text_layout(image_path)
            fields, llm_ms = llm.structure_document(image_path, ocr_elements)

        total_ms = int((time.time() - total_start) * 1000)
        db.complete_document(doc_id, fields, ocr_ms, llm_ms, total_ms)
    except Exception as e:
        db.fail_document(doc_id, str(e))
        raise
