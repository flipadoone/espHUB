(() => {
  const canvas = document.getElementById("hud-canvas");
  const ctx = canvas.getContext("2d");
  const modeBadge = document.getElementById("mode-badge");
  const sourceBadge = document.getElementById("source-badge");
  const rssiBadge = document.getElementById("rssi-badge");
  const seqBadge = document.getElementById("seq-badge");
  const statusLine = document.getElementById("status-line");

  let activeMode = "01";
  let lastFrame = null;
  let paused = false;
  let ws = null;

  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }

  function applyState(st) {
    activeMode = st.active_mode || activeMode;
    paused = Boolean(st.paused);
    if (st.telemetry) lastFrame = st.telemetry;
    const m = window.SpectreModes.find((item) => item.id === activeMode);
    modeBadge.textContent = m ? `[${m.id}] ${m.label.toUpperCase()}` : `[${activeMode}]`;
    sourceBadge.textContent = `SRC: ${String(st.source || "simulator").toUpperCase()}`;
    seqBadge.textContent = `SEQ: ${st.frame_seq ?? 0}${paused ? " [PAUSADO]" : ""}`;
    window.SpectreRadial.setActive(activeMode);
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
        activeMode = msg.data.mode || activeMode;
        rssiBadge.textContent = `RSSI: ${msg.data.rssi} dBm`;
        seqBadge.textContent = `SEQ: ${msg.seq ?? 0}`;
      }
    };
  }

  function draw(t) {
    ctx.fillStyle = "#12151b";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    const fn = window.SpectreRenderers?.[activeMode];
    if (fn) fn(ctx, canvas.width, canvas.height, lastFrame, t);
    requestAnimationFrame(draw);
  }

  window.addEventListener("resize", resize);
  resize();
  window.SpectreRadial.onSelect((mode) => sendCommand({ action: "set_mode", mode }));
  window.SpectreInput.init({
    onMode: (mode) => sendCommand({ action: "set_mode", mode }),
    onPause: () => sendCommand({ action: "toggle_pause" }),
  });
  connectWs();
  requestAnimationFrame(draw);
})();
