const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const statusCard = document.getElementById("statusCard");
const resultCard = document.getElementById("resultCard");
const statusMessage = document.getElementById("statusMessage");
const fieldsBody = document.getElementById("fieldsBody");
const docType = document.getElementById("docType");
const saveBtn = document.getElementById("saveBtn");
const resetBtn = document.getElementById("resetBtn");
const toast = document.getElementById("toast");

let currentDocId = null;
let currentFields = null;
let pollTimer = null;

function showToast(msg) {
  toast.textContent = msg;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2200);
}

function setStep(stepId, state) {
  const el = document.getElementById(stepId);
  el.classList.remove("active", "done", "error");
  if (state) el.classList.add(state);
}

function resetUI() {
  statusCard.classList.add("hidden");
  resultCard.classList.add("hidden");
  ["step-upload", "step-ocr", "step-llm", "step-done"].forEach((id) => setStep(id, null));
  fileInput.value = "";
  currentDocId = null;
  currentFields = null;
  if (pollTimer) clearInterval(pollTimer);
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files.length) {
    fileInput.files = e.dataTransfer.files;
    handleUpload(e.dataTransfer.files[0]);
  }
});
fileInput.addEventListener("change", () => {
  if (fileInput.files.length) handleUpload(fileInput.files[0]);
});

async function handleUpload(file) {
  resultCard.classList.add("hidden");
  statusCard.classList.remove("hidden");
  setStep("step-upload", "active");
  statusMessage.textContent = "업로드 중...";

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/documents", { method: "POST", body: formData });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "업로드 실패");
    }
    const data = await res.json();
    currentDocId = data.id;
    setStep("step-upload", "done");
    setStep("step-ocr", "active");
    statusMessage.textContent = "OCR 및 구조화 처리 중... (문서 종류에 따라 수 초~수십 초 소요)";
    pollTimer = setInterval(pollStatus, 1500);
  } catch (e) {
    setStep("step-upload", "error");
    statusMessage.textContent = "오류: " + e.message;
  }
}

async function pollStatus() {
  if (!currentDocId) return;
  const res = await fetch(`/api/documents/${currentDocId}`);
  if (!res.ok) return;
  const doc = await res.json();

  if (doc.status === "processing") {
    setStep("step-ocr", "done");
    setStep("step-llm", "active");
    return;
  }

  clearInterval(pollTimer);

  if (doc.status === "error") {
    setStep("step-llm", "error");
    statusMessage.textContent = "처리 실패: " + (doc.error || "알 수 없는 오류");
    return;
  }

  setStep("step-ocr", "done");
  setStep("step-llm", "done");
  setStep("step-done", "done");
  statusMessage.textContent = `완료 (총 ${doc.total_ms}ms, OCR ${doc.ocr_ms}ms, 구조화 ${doc.llm_ms}ms)`;
  renderResult(doc);
}

function renderResult(doc) {
  const fields = JSON.parse(doc.fields_json || "{}");
  currentFields = fields;
  const docTypeVal = fields._document_type || "";
  docType.textContent = docTypeVal ? `문서 종류: ${docTypeVal}` : "";

  fieldsBody.innerHTML = "";
  Object.entries(fields).forEach(([name, value]) => {
    if (name === "_document_type") return;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${escapeHtml(name)}</td>
      <td><input type="text" data-field="${escapeHtml(name)}" value="${escapeHtml(value)}" /></td>
      <td><span class="badge medium">추출됨</span></td>
    `;
    fieldsBody.appendChild(tr);
  });

  resultCard.classList.remove("hidden");
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

saveBtn.addEventListener("click", async () => {
  const inputs = fieldsBody.querySelectorAll("input[data-field]");
  const updated = { _document_type: currentFields._document_type || "" };
  inputs.forEach((input) => {
    updated[input.dataset.field] = input.value;
  });

  const res = await fetch(`/api/documents/${currentDocId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(updated),
  });

  if (res.ok) {
    showToast("저장되었습니다");
  } else {
    showToast("저장 실패");
  }
});

resetBtn.addEventListener("click", resetUI);
