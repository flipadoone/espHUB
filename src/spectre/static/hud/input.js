(() => {
  const gpBadge = document.getElementById("gamepad-badge");
  const prevBtn = new Map();

  function pressedOnce(gp, idx) {
    const now = Boolean(gp.buttons[idx] && gp.buttons[idx].pressed);
    const was = Boolean(prevBtn.get(idx));
    prevBtn.set(idx, now);
    return now && !was;
  }

  function setupKeyboard(onMode, onPause, onReset) {
    window.addEventListener("keydown", (ev) => {
      if (ev.target && ["INPUT", "TEXTAREA"].includes(ev.target.tagName)) return;
      if (ev.key === "1") onMode("01");
      else if (ev.key === "2") onMode("02");
      else if (ev.key.toLowerCase() === "p") onPause();
      else if (ev.key.toLowerCase() === "r") onReset();
    });
  }

  function pollGamepad(onMode, onPause) {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    const gp = Array.from(pads).find(Boolean);
    if (gp) {
      gpBadge.textContent = "PS4: CONECTADO";
      gpBadge.classList.add("accent-green");
      if (pressedOnce(gp, 4)) onMode("01"); // L1 -> Radar RF
      if (pressedOnce(gp, 5)) onMode("02"); // R1 -> Honeypot
      if (pressedOnce(gp, 2)) onPause();    // Quadrado -> Pausa
    } else {
      gpBadge.textContent = "PS4: STANDBY";
      gpBadge.classList.remove("accent-green");
    }
    requestAnimationFrame(() => pollGamepad(onMode, onPause));
  }

  window.SpectreInput = {
    init({ onMode, onPause, onReset }) {
      setupKeyboard(onMode, onPause, onReset);
      requestAnimationFrame(() => pollGamepad(onMode, onPause));
    },
  };
})();
