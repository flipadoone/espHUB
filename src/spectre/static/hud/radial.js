(() => {
  const MODES = [
    { id: "01", short: "CSI", label: "Sonar Wallhack (CSI)" },
    { id: "02", short: "RADAR", label: "Radar RF / Evil Twin" },
    { id: "03", short: "TEREMIN", label: "Teremin Visual" },
    { id: "04", short: "HONEY", label: "Honeypot Lab" },
    { id: "05", short: "SIM", label: "Simulador Offline" },
  ];

  const svg = document.getElementById("radial-svg");
  const overlay = document.getElementById("radial-overlay");
  const codeEl = document.getElementById("radial-code");
  const labelEl = document.getElementById("radial-label");

  let isOpen = false;
  let activeIdx = 0;
  let hoverIdx = 0;
  let onSelect = () => {};

  function polar(r, deg) {
    const rad = ((deg - 90) * Math.PI) / 180;
    return [r * Math.cos(rad), r * Math.sin(rad)];
  }

  function wedgePath(rIn, rOut, a0, a1) {
    const [x0, y0] = polar(rOut, a0);
    const [x1, y1] = polar(rOut, a1);
    const [x2, y2] = polar(rIn, a1);
    const [x3, y3] = polar(rIn, a0);
    return `M${x0} ${y0} A${rOut} ${rOut} 0 0 1 ${x1} ${y1} L${x2} ${y2} A${rIn} ${rIn} 0 0 0 ${x3} ${y3} Z`;
  }

  function render() {
    const step = 360 / MODES.length;
    svg.innerHTML = "";
    MODES.forEach((m, idx) => {
      const a0 = idx * step - step / 2 + 2;
      const a1 = (idx + 1) * step - step / 2 - 2;
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      const isHover = idx === hoverIdx;
      const isActive = idx === activeIdx;
      path.setAttribute("d", wedgePath(78, 198, a0, a1));
      path.setAttribute("fill", isHover ? "#233730" : "#1d222b");
      path.setAttribute("stroke", isHover ? "#00ff88" : isActive ? "#a855f7" : "#3a4252");
      path.setAttribute("stroke-width", isHover ? "3" : "1.8");
      path.style.cursor = "pointer";
      path.addEventListener("click", () => { hoverIdx = idx; confirm(); });
      svg.appendChild(path);

      const [lx, ly] = polar(140, idx * step);
      const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
      txt.setAttribute("x", lx);
      txt.setAttribute("y", ly);
      txt.setAttribute("text-anchor", "middle");
      txt.setAttribute("dominant-baseline", "middle");
      txt.setAttribute("fill", isHover ? "#00ff88" : "#e2e8f0");
      txt.setAttribute("font-size", "13");
      txt.setAttribute("font-weight", "700");
      txt.textContent = `${m.id} ${m.short}`;
      svg.appendChild(txt);
    });
    codeEl.textContent = MODES[hoverIdx].id;
    labelEl.textContent = MODES[hoverIdx].label;
  }

  function open() { isOpen = true; hoverIdx = activeIdx; overlay.classList.add("open"); render(); }
  function close() { isOpen = false; overlay.classList.remove("open"); }
  function toggle() { isOpen ? close() : open(); }
  function step(delta) { hoverIdx = (hoverIdx + delta + MODES.length) % MODES.length; render(); }
  function selectByAngle(dx, dy) {
    if (Math.hypot(dx, dy) < 0.35) return;
    const deg = ((Math.atan2(dy, dx) * 180) / Math.PI + 90 + 360) % 360;
    hoverIdx = Math.round(deg / (360 / MODES.length)) % MODES.length;
    render();
  }
  function confirm() { activeIdx = hoverIdx; close(); onSelect(MODES[activeIdx].id); }
  function setActive(id) {
    const idx = MODES.findIndex((m) => m.id === id);
    if (idx >= 0) { activeIdx = idx; hoverIdx = idx; render(); }
  }

  window.SpectreModes = MODES;
  window.SpectreRadial = {
    open, close, toggle, step, selectByAngle, confirm, setActive,
    isOpen: () => isOpen,
    onSelect: (fn) => { onSelect = fn; },
  };
  render();
})();
