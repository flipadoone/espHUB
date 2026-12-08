(() => {
  const MODES = [
    ["01", "[01] Sonar Wallhack (CSI)"],
    ["02", "[02] Radar RF / Evil Twin"],
    ["03", "[03] Teremin Visual"],
    ["04", "[04] Honeypot Lab"],
    ["05", "[05] Simulador Offline"],
  ];

  const pinCard = document.getElementById("pin-card");
  const panel = document.getElementById("remote-panel");
  const pinForm = document.getElementById("pin-form");
  const pinInput = document.getElementById("pin-input");
  const pinError = document.getElementById("pin-error");
  const wsPill = document.getElementById("ws-pill");
  const modesGrid = document.getElementById("modes-grid");
  const rangeEl = document.getElementById("intensity-range");
  const rangeVal = document.getElementById("intensity-val");
  const pauseBtn = document.getElementById("pause-btn");
  const resetBtn = document.getElementById("reset-btn");
  const rssiEl = document.getElementById("telem-rssi");
  const summaryEl = document.getElementById("telem-summary");

  let ws = null;
  let activePin = sessionStorage.getItem("spectre_pin") || "";

  MODES.forEach(([id, label]) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn";
    btn.dataset.mode = id;
    btn.textContent = label;
    btn.addEventListener("click", () => sendCmd({ action: "set_mode", mode: id }));
    modesGrid.appendChild(btn);
  });

  function sendCmd(cmd) {
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(cmd));
  }

  function renderState(st) {
    modesGrid.querySelectorAll("button").forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === st.active_mode);
    });
    const pct = Math.round((st.intensity ?? 0.75) * 100);
    rangeEl.value = String(pct);
    rangeVal.textContent = `${pct}%`;
    pauseBtn.textContent = st.paused ? "Retomar" : "Pausar";
  }

  function connectWs(pin) {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${location.host}/ws?role=remote&pin=${encodeURIComponent(pin)}`);
    ws.onopen = () => {
      wsPill.textContent = "SINCRONIZADO";
      wsPill.classList.add("ok");
      pinCard.classList.add("hidden");
      panel.classList.remove("hidden");
    };
    ws.onclose = (ev) => {
      wsPill.textContent = "OFFLINE";
      wsPill.classList.remove("ok");
      if (ev.code === 4001) {
        sessionStorage.removeItem("spectre_pin");
        panel.classList.add("hidden");
        pinCard.classList.remove("hidden");
        pinError.textContent = "PIN inválido ou não configurado.";
      }
    };
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "state") renderState(msg.data);
      if (msg.type === "telemetry") {
        rssiEl.textContent = `${msg.data.rssi} dBm`;
        summaryEl.textContent = `Modo ${msg.data.mode} | Seq #${msg.seq} | ${JSON.stringify(msg.data.payload).slice(0, 72)}`;
      }
    };
  }

  pinForm.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    pinError.textContent = "";
    const pin = pinInput.value.trim();
    const res = await fetch("/api/auth", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin }),
    });
    if (!res.ok) { pinError.textContent = "PIN incorreto."; return; }
    activePin = pin;
    sessionStorage.setItem("spectre_pin", pin);
    connectWs(pin);
  });

  rangeEl.addEventListener("input", () => {
    const val = Number(rangeEl.value);
    rangeVal.textContent = `${val}%`;
    sendCmd({ action: "set_intensity", intensity: val / 100 });
  });
  pauseBtn.addEventListener("click", () => sendCmd({ action: "toggle_pause" }));
  resetBtn.addEventListener("click", () => sendCmd({ action: "reset" }));

  if (activePin) connectWs(activePin);
})();
