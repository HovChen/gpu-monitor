const state = {
  gpus: [],
  config: null,
  token: localStorage.getItem("gpuMonitorToken") || "",
};

const $ = (id) => document.getElementById(id);

function apiHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  return headers;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { ...apiHeaders(), ...(options.headers || {}) },
  });
  const data = await response.json();
  if (!response.ok || data.ok === false) {
    throw new Error(data.error || `HTTP ${response.status}`);
  }
  return data;
}

function percent(value, total) {
  if (!Number.isFinite(value) || !Number.isFinite(total) || total <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((value / total) * 100)));
}

function fmtSeconds(seconds) {
  seconds = Number(seconds || 0);
  if (seconds < 60) return `${seconds}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
  return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`;
}

function renderSnapshot(snapshot) {
  if (!snapshot.ok) {
    $("summary").textContent = "采集失败";
    $("gpuGrid").innerHTML = `<div class="error">${snapshot.error || "nvidia-smi 采集失败"}</div>`;
    return;
  }

  state.gpus = snapshot.gpus || [];
  const free = state.gpus.filter((gpu) => gpu.free_now).length;
  const idle = state.gpus.filter((gpu) => gpu.is_idle).length;
  const busy = state.gpus.length - free;
  const updated = new Date((snapshot.timestamp || Date.now() / 1000) * 1000).toLocaleTimeString();
  $("summary").textContent = `${state.gpus.length} 张 GPU，${free} 张当前空闲，${idle} 张达到通知阈值，更新于 ${updated}`;

  $("statusStrip").innerHTML = `
    <div class="metric"><span>GPU 总数</span><strong>${state.gpus.length}</strong></div>
    <div class="metric"><span>当前空闲</span><strong>${free}</strong></div>
    <div class="metric"><span>忙碌</span><strong>${busy}</strong></div>
    <div class="metric"><span>通知阈值</span><strong>${snapshot.thresholds?.idle_for_seconds || 0}s</strong></div>
  `;

  $("gpuGrid").innerHTML = state.gpus.map(renderGpuCard).join("");
  updateGpuOptions();
}

function renderGpuCard(gpu) {
  const memPercent = percent(gpu.memory_used_mb, gpu.memory_total_mb);
  const util = gpu.utilization_gpu_percent ?? 0;
  const busyClass = util >= 80 || memPercent >= 80 ? "hot" : "";
  const statusText = gpu.is_idle ? "可通知" : gpu.free_now ? "空闲中" : "使用中";
  const statusClass = gpu.free_now ? "free" : "busy";
  const idleText = gpu.free_now ? fmtSeconds(gpu.idle_for_seconds) : "-";

  return `
    <article class="gpu-card ${gpu.free_now ? "idle" : ""}">
      <div class="gpu-title">
        <div>
          <h3>GPU ${gpu.index}</h3>
          <p>${gpu.name || ""}</p>
        </div>
        <span class="badge ${statusClass}">${statusText}</span>
      </div>
      <div class="bar-row">
        <div class="bar-label"><span>利用率</span><strong>${util}%</strong></div>
        <div class="bar"><div class="${busyClass}" style="width:${util}%"></div></div>
      </div>
      <div class="bar-row">
        <div class="bar-label"><span>显存</span><strong>${gpu.memory_used_mb ?? "-"} / ${gpu.memory_total_mb ?? "-"} MB</strong></div>
        <div class="bar"><div class="${busyClass}" style="width:${memPercent}%"></div></div>
      </div>
      <div class="details">
        <div class="detail"><span>温度</span><strong>${gpu.temperature_c ?? "-"} C</strong></div>
        <div class="detail"><span>进程</span><strong>${gpu.process_count ?? 0}</strong></div>
        <div class="detail"><span>连续空闲</span><strong>${idleText}</strong></div>
        <div class="detail"><span>UUID</span><strong>${String(gpu.uuid || "").slice(-8)}</strong></div>
      </div>
      <button class="card-action secondary" onclick="selectGpu('${gpu.index}')">订阅 GPU ${gpu.index}</button>
    </article>
  `;
}

function updateGpuOptions() {
  const select = $("gpuSelect");
  const current = select.value;
  select.innerHTML = state.gpus.map((gpu) => `<option value="${gpu.index}">GPU ${gpu.index}</option>`).join("");
  if (state.gpus.some((gpu) => String(gpu.index) === current)) select.value = current;
}

function selectGpu(index) {
  $("gpuSelect").value = index;
  $("subscribeForm").scrollIntoView({ behavior: "smooth", block: "center" });
}

async function loadSubscriptions() {
  const data = await api("/api/subscriptions");
  const rows = data.subscriptions || [];
  if (!rows.length) {
    $("subscriptions").innerHTML = `<div class="empty">还没有订阅。</div>`;
    return;
  }
  $("subscriptions").innerHTML = rows.map(renderSubscription).join("");
}

function renderSubscription(sub) {
  const last = sub.last_notified_at ? new Date(sub.last_notified_at * 1000).toLocaleString() : "尚未通知";
  const error = sub.last_error ? `<div class="row-meta error">${sub.last_error}</div>` : "";
  return `
    <div class="row">
      <div>
        <div class="row-title">GPU ${sub.gpu_index} -> ${sub.channel}</div>
        <div class="row-meta">${sub.target || ".env 默认目标"} · 冷却 ${sub.cooldown_seconds}s · ${last}</div>
        ${error}
      </div>
      <button class="secondary" onclick="deleteSubscription(${sub.id})">删除</button>
    </div>
  `;
}

async function loadEvents() {
  const data = await api("/api/events");
  const rows = data.events || [];
  if (!rows.length) {
    $("events").innerHTML = `<div class="empty">还没有通知记录。</div>`;
    return;
  }
  $("events").innerHTML = rows.map((event) => {
    const when = new Date(event.created_at * 1000).toLocaleString();
    return `
      <div class="row">
        <div>
          <div class="row-title">${event.ok ? "发送成功" : "发送失败"} · GPU ${event.gpu_index} · ${event.channel}</div>
          <div class="row-meta">${when} · ${event.error || event.title}</div>
        </div>
      </div>
    `;
  }).join("");
}

async function deleteSubscription(id) {
  await api(`/api/subscriptions/${id}`, { method: "DELETE" });
  await loadSubscriptions();
}

async function loadConfig() {
  const data = await api("/api/config");
  state.config = data;
  $("tokenPanel").classList.toggle("hidden", !data.token_required);
}

async function refreshAll() {
  try {
    const snapshot = await api("/api/gpus");
    renderSnapshot(snapshot);
    await Promise.all([loadSubscriptions(), loadEvents()]);
  } catch (error) {
    $("summary").textContent = "连接失败";
    $("gpuGrid").innerHTML = `<div class="error">${error.message}</div>`;
    if (error.message === "unauthorized") $("tokenPanel").classList.remove("hidden");
  }
}

$("subscribeForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    gpu_index: $("gpuSelect").value,
    channel: $("channelSelect").value,
    target: $("targetInput").value,
    cooldown_seconds: Number($("cooldownInput").value || 3600),
  };
  await api("/api/subscriptions", { method: "POST", body: JSON.stringify(payload) });
  $("targetInput").value = "";
  await loadSubscriptions();
});

$("saveTokenButton").addEventListener("click", async () => {
  state.token = $("tokenInput").value.trim();
  localStorage.setItem("gpuMonitorToken", state.token);
  await initialize();
});

$("refreshButton").addEventListener("click", refreshAll);

async function initialize() {
  $("tokenInput").value = state.token;
  try {
    await loadConfig();
  } catch (error) {
    if (error.message === "unauthorized") $("tokenPanel").classList.remove("hidden");
  }
  await refreshAll();
}

initialize();
setInterval(refreshAll, 5000);
