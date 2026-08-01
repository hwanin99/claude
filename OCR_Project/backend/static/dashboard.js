async function loadStats() {
  const res = await fetch("/api/stats");
  const stats = await res.json();

  document.getElementById("statTotal").textContent = stats.total;
  document.getElementById("statAvgTime").textContent =
    stats.avg_ms ? `${stats.avg_ms}ms` : "-";
  document.getElementById("statSuccess").textContent = `${stats.success_rate}%`;
  document.getElementById("statAvgFields").textContent = stats.avg_fields || "-";
}

const STATUS_LABEL = {
  processing: '<span class="badge medium">처리중</span>',
  done: '<span class="badge high">완료</span>',
  error: '<span class="badge low">오류</span>',
};

async function loadHistory() {
  const res = await fetch("/api/documents?limit=100");
  const docs = await res.json();
  const tbody = document.getElementById("historyBody");
  tbody.innerHTML = "";

  docs.forEach((doc) => {
    const tr = document.createElement("tr");
    const created = new Date(doc.created_at).toLocaleString("ko-KR");
    tr.innerHTML = `
      <td>${doc.id}</td>
      <td>${escapeHtml(doc.filename)}</td>
      <td>${STATUS_LABEL[doc.status] || doc.status}</td>
      <td>${doc.field_count ?? "-"}</td>
      <td>${doc.total_ms ? doc.total_ms + "ms" : "-"}</td>
      <td>${created}</td>
    `;
    tbody.appendChild(tr);
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

loadStats();
loadHistory();
setInterval(() => {
  loadStats();
  loadHistory();
}, 5000);
