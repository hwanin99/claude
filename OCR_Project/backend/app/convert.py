import zipfile
from pathlib import Path

import pypdfium2 as pdfium
from docx import Document

PDF_RENDER_SCALE = 200 / 72  # 200 DPI


def pdf_first_page_to_image(pdf_path: str, out_dir: Path) -> str:
    """PDF 첫 페이지를 이미지(PNG)로 렌더링하고 저장된 경로를 반환한다."""
    pdf = pdfium.PdfDocument(pdf_path)
    try:
        if len(pdf) == 0:
            raise ValueError("PDF에 페이지가 없습니다.")
        page = pdf[0]
        bitmap = page.render(scale=PDF_RENDER_SCALE)
        pil_image = bitmap.to_pil()
        out_path = out_dir / f"{Path(pdf_path).stem}_page1.png"
        pil_image.save(out_path)
        return str(out_path)
    finally:
        pdf.close()


def extract_docx_text(docx_path: str) -> str:
    """DOCX에서 문단과 표의 텍스트를 순서대로 추출한다."""
    doc = Document(docx_path)
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    text = "\n".join(parts)
    if not text.strip():
        raise ValueError("DOCX에서 추출할 텍스트가 없습니다.")
    return text


def extract_hwpx_text(hwpx_path: str) -> str:
    """HWPX(zip 컨테이너) 내부의 미리보기 텍스트(Preview/PrvText.txt)를 추출한다."""
    with zipfile.ZipFile(hwpx_path) as z:
        if "Preview/PrvText.txt" not in z.namelist():
            raise ValueError("HWPX 파일에서 미리보기 텍스트를 찾을 수 없습니다.")
        text = z.read("Preview/PrvText.txt").decode("utf-8")
    if not text.strip():
        raise ValueError("HWPX에서 추출할 텍스트가 없습니다.")
    return text
