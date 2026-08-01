import time

_ocr_engine = None


def _get_engine():
    global _ocr_engine
    if _ocr_engine is None:
        from paddleocr import PaddleOCR

        _ocr_engine = PaddleOCR(
            lang="korean",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=True,
            enable_mkldnn=False,
        )
    return _ocr_engine


def extract_text_layout(image_path: str):
    """이미지에서 텍스트와 레이아웃(위치) 정보를 추출한다.

    Returns:
        (elements, elapsed_ms) — elements: [{text, confidence, bbox}, ...]
    """
    engine = _get_engine()
    start = time.time()
    results = engine.predict(input=str(image_path))
    elapsed_ms = int((time.time() - start) * 1000)

    elements = []
    for res in results:
        texts = res.get("rec_texts", []) if hasattr(res, "get") else []
        scores = res.get("rec_scores", []) if hasattr(res, "get") else []
        polys = res.get("rec_polys", []) if hasattr(res, "get") else []
        for i, text in enumerate(texts):
            bbox = polys[i]
            bbox = bbox.tolist() if hasattr(bbox, "tolist") else bbox
            score = scores[i] if i < len(scores) else None
            elements.append(
                {
                    "text": text,
                    "confidence": round(float(score), 4) if score is not None else None,
                    "bbox": bbox,
                }
            )
    return elements, elapsed_ms
