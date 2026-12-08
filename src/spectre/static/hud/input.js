(() => {
  const gpBadge = document.getElementById("gamepad-badge");
  const prevBtn = new Map();
  let lastStickStep = 0;

  function pressedOnce(gp, idx) {
    const now = Boolean(gp.buttons[idx] && gp.buttons[idx].pressed);
    const was = Boolean(prevBtn.get(idx));
    prevBtn.set(idx, now);
    return now && !was;
  }

  function setupKeyboard(onMode, onPause) {
    window.addEventListener("keydown", (ev) => {
      const radial = window.SpectreRadial;
      if (ev.key === "Tab" || ev.key === " ") {
        ev.preventDefault();
        radial.toggle();
      } else if (ev.key === "Escape" && radial.isOpen()) {
        radial.close();
      } else if (ev.key === "Enter" && radial.isOpen()) {
        radial.confirm();
      } else if (["ArrowRight", "ArrowDown", "d", "s"].includes(ev.key) && radial.isOpen()) {
        radial.step(1);
      } else if (["ArrowLeft", "ArrowUp", "a", "w"].includes(ev.key) && radial.isOpen()) {
        radial.step(-1);
      } else if (["1", "2", "3", "4", "5"].includes(ev.key)) {
        onMode(`0${ev.key}`);
      } else if (ev.key.toLowerCase() === "p") {
        onPause();
      }
    });
  }

  function pollGamepad(onPause) {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    const gp = Array.from(pads).find(Boolean);
    if (gp) {
      gpBadge.textContent = "PS4: CONECTADO";
      gpBadge.classList.add("accent-green");
      const radial = window.SpectreRadial;

      if (pressedOnce(gp, 4) || pressedOnce(gp, 9)) radial.toggle();
      if (pressedOnce(gp, 2)) onPause();
      if (radial.isOpen()) {
        radial.selectByAngle(gp.axes[0] || 0, gp.axes[1] || 0);
        const now = performance.now();
        if (now - lastStickStep > 180) {
          if (gp.buttons[15]?.pressed) { radial.step(1); lastStickStep = now; }
          if (gp.buttons[14]?.pressed) { radial.step(-1); lastStickStep = now; }
        }
        if (pressedOnce(gp, 0)) radial.confirm();
        if (pressedOnce(gp, 1)) radial.close();
      }
    } else {
      gpBadge.textContent = "PS4: STANDBY";
      gpBadge.classList.remove("accent-green");
    }
    requestAnimationFrame(() => pollGamepad(onPause));
  }

  window.SpectreInput = {
    init({ onMode, onPause }) {
      setupKeyboard(onMode, onPause);
      requestAnimationFrame(() => pollGamepad(onPause));
    },
  };
})();
