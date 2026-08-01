# 📄 OCR Project — 문서 이해 자동화 솔루션

사전 설정이나 모델 학습 없이, **어떤 문서든 업로드하면 핵심 필드를 자동으로 구조화**해주는 문서 이해 프로토타입입니다.

금융·보험처럼 문서 양식이 다양하고 신규 양식이 자주 추가되는 산업군을 타겟으로, 문서 종류마다 템플릿을 설정하거나 모델을 재학습할 필요 없이 즉시 대응하는 것을 목표로 합니다.

## ✨ 핵심 아이디어

**OCR + LLM 하이브리드 파이프라인**을 채택했습니다.

| 방식 | 역할 |
|---|---|
| OCR (PaddleOCR) | 문서 이미지에서 텍스트와 레이아웃(좌표)을 저비용으로 1차 추출 |
| LLM (Claude API) | OCR 결과 + 원본 이미지를 함께 보고, 문서 종류에 상관없이 zero-shot으로 핵심 필드/값을 JSON으로 구조화 |

표·작은 글씨·숫자가 밀집된 문서는 전용 OCR이 더 정확하고 저렴하지만, "이 텍스트가 어떤 의미의 필드인지" 해석하는 건 OCR만으로 불가능합니다. 그래서 OCR로 텍스트를 뽑고 LLM이 의미를 구조화하는 2단계로 나눴습니다.

## 🔄 처리 흐름

```
문서 업로드 (이미지/PDF/DOCX/HWPX)
        │
        ▼
  ┌─────────────────┐   이미지 계열(jpg/png/pdf 등)
  │  파일 형식 분기   │──────────────┐
  └─────────────────┘              │
        │ DOCX/HWPX                ▼
        │ (born-digital)     PaddleOCR
        │ 텍스트 직접 추출     텍스트+좌표 추출
        │                          │
        └──────────┬───────────────┘
                    ▼
        Claude API (멀티모달, zero-shot)
        "핵심 필드를 JSON으로 구조화해줘"
                    │
                    ▼
          SQLite에 결과 + 처리 메타데이터 저장
                    │
                    ▼
        웹 UI에서 결과 확인 · 직접 수정 (human-in-the-loop)
```

## 📁 디렉토리 구조

```
OCR_Project/
├── PLAN.md                    # 기획 스펙 (배경, 아키텍처 결정, 리스크)
└── backend/
    ├── app/
    │   ├── main.py             # FastAPI 앱, API 라우트 정의
    │   ├── config.py           # 환경변수/경로 설정
    │   ├── ocr.py               # PaddleOCR 텍스트+레이아웃 추출
    │   ├── convert.py           # PDF→이미지, DOCX/HWPX 텍스트 추출
    │   ├── llm.py                # Claude API 호출, zero-shot 필드 구조화
    │   ├── pipeline.py          # 업로드→OCR/변환→LLM→저장 파이프라인 오케스트레이션
    │   └── db.py                  # SQLite 저장/조회 (문서 이력, 통계)
    ├── static/
    │   ├── index.html            # 업로드 & 결과 확인 콘솔
    │   ├── dashboard.html        # 처리 현황 대시보드
    │   ├── app.js / dashboard.js
    │   └── style.css
    ├── requirements.txt
    ├── .env.example              # 환경변수 예시 (실제 키는 .env에 별도 보관, git 미포함)
    └── .gitignore
```

## 🛠 기술 스택

- **백엔드**: Python + FastAPI
- **OCR 엔진**: PaddleOCR (한글 지원, 오픈소스)
- **구조화 엔진**: Claude API (멀티모달, zero-shot 필드 추출)
- **DB**: SQLite (로컬 프로토타입 수준의 처리 이력 저장)
- **프론트엔드**: 빌드 도구 없는 단일 페이지 웹앱 (HTML/CSS/JS, FastAPI가 정적 파일로 서빙)

## 🚀 시작하기

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # .env를 열어 ANTHROPIC_API_KEY 입력
uvicorn app.main:app --reload
```

브라우저에서 확인:
- `http://localhost:8000` — 업로드 & 결과 확인
- `http://localhost:8000/dashboard` — 처리 현황 대시보드

## 📡 API 예시

**문서 업로드**
```bash
curl -X POST http://localhost:8000/api/documents \
  -F "file=@invoice.pdf"
```
```json
{ "id": 1, "status": "processing" }
```

**결과 조회**
```bash
curl http://localhost:8000/api/documents/1
```
```json
{
  "id": 1,
  "filename": "invoice.pdf",
  "status": "done",
  "fields_json": "{\"청구인\": \"홍길동\", \"청구금액\": \"1,250,000원\", \"청구일자\": \"2026-07-15\", \"_document_type\": \"보험 청구서\"}",
  "field_count": 3,
  "ocr_ms": 842,
  "llm_ms": 2130,
  "total_ms": 2972
}
```

**처리 현황 통계**
```bash
curl http://localhost:8000/api/stats
```
```json
{
  "total": 24,
  "done": 22,
  "errors": 2,
  "avg_ms": 3105,
  "avg_fields": 6.4,
  "success_rate": 91.7
}
```

## 지원 파일 형식

`JPG` · `PNG` · `BMP` · `TIFF` · `PDF` · `DOCX` · `HWPX`

> DOCX/HWPX는 OCR 없이 원본 텍스트를 직접 추출해 구조화하고, 나머지 이미지 계열은 OCR을 거칩니다. 구버전 `.hwp`는 지원하지 않으며, 한글에서 HWPX로 저장하거나 PDF로 변환 후 업로드해야 합니다.

## ⚠️ 알려진 한계 및 리스크

- **LLM 환각**: 문서에 없는 값을 생성할 가능성 → 결과 확인/수정 UX로 완화
- **OCR 정확도**: 스캔 품질이 낮거나 손글씨가 섞인 문서에서 인식률 저하 가능
- **민감정보(PII)**: 금융/보험 문서 특성상 개인정보 포함 가능 — 현재는 로컬 처리로 외부 유출 리스크를 최소화한 프로토타입 단계이며, 프로덕션 전환 시 별도 보안/컴플라이언스 설계 필요
- 자세한 배경과 의사결정 근거는 [PLAN.md](./PLAN.md) 참고
---
<img width="1834" height="951" alt="image" src="https://github.com/user-attachments/assets/4cbb296e-5061-498f-ba25-da44c59e5389" />
