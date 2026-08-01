import base64
import json
import mimetypes
import time

import anthropic

from app.config import ANTHROPIC_API_KEY, CLAUDE_MODEL

FIELD_SCHEMA = {
    "type": "object",
    "properties": {
        "document_type": {
            "type": "string",
            "description": "문서 종류에 대한 한글 추정 (예: 보험 청구서, 급여명세서, 세금계산서 등)",
        },
        "fields": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "필드명 (한글)"},
                    "value": {"type": "string", "description": "추출된 값"},
                    "confidence": {
                        "type": "string",
                        "enum": ["high", "medium", "low"],
                    },
                },
                "required": ["name", "value", "confidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["document_type", "fields"],
    "additionalProperties": False,
}

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


def structure_document(image_path: str, ocr_elements: list):
    """OCR 결과와 원본 이미지를 함께 LLM에 전달해 zero-shot으로 필드를 구조화한다.

    Returns:
        (fields_dict, elapsed_ms) — fields_dict: {name: value, ...}
    """
    media_type = mimetypes.guess_type(image_path)[0] or "image/png"
    with open(image_path, "rb") as f:
        image_b64 = base64.standard_b64encode(f.read()).decode("utf-8")

    ocr_text = "\n".join(
        f"- \"{el['text']}\" (신뢰도: {el['confidence']})" for el in ocr_elements
    )

    prompt = (
        "다음은 문서 이미지에서 OCR로 추출한 텍스트 목록이다. "
        "이미지와 OCR 텍스트를 함께 참고하여, 이 문서에서 의미 있는 핵심 필드와 값을 "
        "추출해줘. 문서 종류는 사전에 정의되어 있지 않으므로, 문서를 보고 스스로 "
        "적절한 필드를 판단해야 한다.\n\n"
        f"[OCR 추출 텍스트]\n{ocr_text}"
    )

    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": image_b64,
            },
        },
        {"type": "text", "text": prompt},
    ]
    return _call_structuring(content)


def structure_text(text: str, doc_hint: str = ""):
    """OCR/이미지 없이, 문서에서 직접 추출된 텍스트만으로 zero-shot 구조화한다.

    DOCX, HWPX 등 born-digital 문서(스캔이 아닌 원본 텍스트 문서)에 사용한다.

    Returns:
        (fields_dict, elapsed_ms)
    """
    prompt = (
        "다음은 문서 파일에서 직접 추출한 전체 텍스트다"
        + (f" ({doc_hint})" if doc_hint else "")
        + ". 이 텍스트를 보고 문서에서 의미 있는 핵심 필드와 값을 추출해줘. "
        "문서 종류는 사전에 정의되어 있지 않으므로, 텍스트를 보고 스스로 적절한 "
        "필드를 판단해야 한다.\n\n"
        f"[문서 텍스트]\n{text}"
    )
    content = [{"type": "text", "text": prompt}]
    return _call_structuring(content)


def _call_structuring(content: list):
    client = _get_client()
    start = time.time()
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        output_config={"format": {"type": "json_schema", "schema": FIELD_SCHEMA}},
        messages=[{"role": "user", "content": content}],
    )
    elapsed_ms = int((time.time() - start) * 1000)

    text = next(b.text for b in response.content if b.type == "text")
    parsed = json.loads(text)

    fields = {item["name"]: item["value"] for item in parsed.get("fields", [])}
    fields["_document_type"] = parsed.get("document_type", "")

    return fields, elapsed_ms
