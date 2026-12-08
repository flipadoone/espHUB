(() => {
  const stage = document.getElementById("hud-stage");
  const canvas = document.getElementById("hud-canvas");
  const ctx = canvas.getContext("2d");
  const sourceBadge = document.getElementById("source-badge");
  const rssiBadge = document.getElementById("rssi-badge");
  const seqBadge = document.getElementById("seq-badge");
  const statusLine = document.getElementById("status-line");
  const pauseBtn = document.getElementById("btn-pause");
  const resetBtn = document.getElementById("btn-reset");
  const modeBtns = Array.from(document.querySelectorAll(".nav-btn[data-mode]"));

  let activeMode = "01";
  let lastFrame = null;
  let paused = false;
  let ws = null;

  function syncCanvasSize() {
    const p = lastFrame?.payload || {};
    const itemCount = activeMode === "01"
      ? (p.networks?.length || 0) + (p.devices?.length || 0)
      : (p.probes?.length || 0);
    const neededHeight = activeMode === "01"
      ? Math.max(620, 320 + itemCount * 30)
      : Math.max(620, 140 + itemCount * 88);
    const targetW = Math.max(960, stage.clientWidth - 2);
    if (canvas.width !== targetW) canvas.width = targetW;
    if (canvas.height !== neededHeight) canvas.height = neededHeight;
  }

  function updateButtons() {
    modeBtns.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === activeMode);
    });
    pauseBtn.textContent = paused ? "[P] RETOMAR" : "[P] PAUSAR";
  }

  function applyState(st) {
    activeMode = ["01", "02"].includes(st.active_mode) ? st.active_mode : "01";
    paused = Boolean(st.paused);
    if (st.telemetry) lastFrame = st.telemetry;
    sourceBadge.textContent = `SRC: ${String(st.source || "simulator").toUpperCase()}`;
    seqBadge.textContent = `SEQ: ${st.frame_seq ?? 0}${paused ? " [PAUSADO]" : ""}`;
    updateButtons();
    syncCanvasSize();
  }

  function sendCommand(cmd) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(cmd));
    }
  }

  function connectWs() {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${location.host}/ws?role=hud`);
    ws.onopen = () => { statusLine.textContent = "WS: SINCRONIZADO (LAN)"; };
    ws.onclose = () => {
      statusLine.textContent = "WS: RECONECTANDO...";
      setTimeout(connectWs, 1200);
    };
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "state") applyState(msg.data);
      if (msg.type === "telemetry") {
        lastFrame = msg.data;
        rssiBadge.textContent = `RSSI: ${msg.data.rssi} dBm`;
        seqBadge.textContent = `SEQ: ${msg.seq ?? 0}`;
        syncCanvasSize();
      }
    };
  }

  function draw(t) {
    ctx.fillStyle = "#161922";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    const fn = window.SpectreRenderers?.[activeMode];
    if (fn) fn(ctx, canvas.width, canvas.height, lastFrame, t);
    requestAnimationFrame(draw);
  }

  modeBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeMode = btn.dataset.mode;
      updateButtons();
      syncCanvasSize();
      sendCommand({ action: "set_mode", mode: activeMode });
    });
  });

  pauseBtn.addEventListener("click", () => sendCommand({ action: "toggle_pause" }));
  resetBtn.addEventListener("click", () => sendCommand({ action: "reset" }));

  window.addEventListener("resize", syncCanvasSize);
  syncCanvasSize();
  updateButtons();
  window.SpectreInput.init({
    onMode: (mode) => sendCommand({ action: "set_mode", mode }),
    onPause: () => sendCommand({ action: "toggle_pause" }),
    onReset: () => sendCommand({ action: "reset" }),
  });
  connectWs();
  requestAnimationFrame(draw);
})();
