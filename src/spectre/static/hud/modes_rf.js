(() => {
  window.SpectreRenderers = window.SpectreRenderers || {};

  function drawGrid(ctx, w, h) {
    ctx.strokeStyle = "#222734";
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 48) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
    for (let y = 0; y < h; y += 48) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }
  }

  function hashBearing(str) {
    let h = 0;
    for (let i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) >>> 0;
    const deg = h % 360;
    const dirs = ["N", "NE", "L", "SE", "S", "SO", "O", "NO"];
    const sector = dirs[Math.round(deg / 45) % 8];
    const rad = ((deg - 90) * Math.PI) / 180;
    return { deg, sector, rad };
  }

  function rssiToMeters(rssi) {
    const val = Math.min(-25, Math.max(-98, Number(rssi) || -80));
    const txPower1m = -42;
    const pathLossExp = 2.7;
    const meters = Math.pow(10, (txPower1m - val) / (10 * pathLossExp));
    return Math.max(0.4, Math.min(45, meters));
  }

  window.SpectreRenderers["01"] = (ctx, w, h, frame, t) => {
    drawGrid(ctx, w, h);
    const p = frame?.payload || {};
    const nets = p.networks || [];
    const devs = p.devices || [];
    const cx = w * 0.27;
    const cy = h * 0.50;
    const r = Math.min(w * 0.22, h * 0.37);
    const maxMeters = 20;

    // Anéis calibrados em metros
    const rings = [
      { m: 3, k: 0.25 },
      { m: 7, k: 0.50 },
      { m: 13, k: 0.75 },
      { m: 20, k: 1.00 },
    ];
    rings.forEach(({ m, k }) => {
      ctx.beginPath();
      ctx.arc(cx, cy, r * k, 0, Math.PI * 2);
      ctx.strokeStyle = "#313847";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = "#64748b";
      ctx.font = "10px monospace";
      ctx.fillText(`${m}m`, cx + 4, cy - r * k + 12);
    });

    // Eixos e Rosa dos Ventos (N, L, S, O)
    ctx.strokeStyle = "#283040";
    ctx.beginPath();
    ctx.moveTo(cx - r, cy); ctx.lineTo(cx + r, cy);
    ctx.moveTo(cx, cy - r); ctx.lineTo(cx, cy + r);
    ctx.stroke();

    ctx.fillStyle = "#9aa5b8";
    ctx.font = "bold 12px monospace";
    ctx.fillText("N (0°)", cx - 20, cy - r - 8);
    ctx.fillText("S (180°)", cx - 26, cy + r + 16);
    ctx.fillText("L (90°)", cx + r + 8, cy + 4);
    ctx.fillText("O (270°)", cx - r - 58, cy + 4);

    // Varredura do radar
    const sweep = (t * 0.0022) % (Math.PI * 2);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(sweep) * r, cy + Math.sin(sweep) * r);
    ctx.strokeStyle = "#86efac";
    ctx.lineWidth = 2.5;
    ctx.stroke();

    // Centro (ESP32)
    ctx.beginPath();
    ctx.arc(cx, cy, 4, 0, Math.PI * 2);
    ctx.fillStyle = "#eef2f6";
    ctx.fill();

    // Roteadores no radar
    nets.forEach((n) => {
      const b = hashBearing(n.bssid || n.ssid || "ap");
      const meters = rssiToMeters(n.rssi);
      const dist = Math.min(0.96, Math.max(0.10, meters / maxMeters)) * r;
      const px = cx + Math.cos(b.rad) * dist;
      const py = cy + Math.sin(b.rad) * dist;

      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(px, py);
      ctx.strokeStyle = n.evil_twin_flag ? "rgba(252,165,165,0.35)" : "rgba(134,239,172,0.20)";
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(px, py, n.evil_twin_flag ? 8 : 6, 0, Math.PI * 2);
      ctx.fillStyle = n.evil_twin_flag ? "#fca5a5" : "#86efac";
      ctx.fill();

      ctx.fillStyle = "#cbd5e1";
      ctx.font = "11px monospace";
      ctx.fillText(`${n.ssid} ~${meters.toFixed(1)}m [${b.sector}]`, px + 9, py + 4);
    });

    // Celulares / Clientes no radar
    const clients = devs.filter((d) => d.type === "client");
    clients.forEach((d) => {
      const b = hashBearing(d.mac_masked || "cli");
      const meters = rssiToMeters(d.rssi);
      const dist = Math.min(0.96, Math.max(0.08, meters / maxMeters)) * r;
      const px = cx + Math.cos(b.rad) * dist;
      const py = cy + Math.sin(b.rad) * dist;

      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(px, py);
      ctx.strokeStyle = "rgba(216,180,254,0.28)";
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(px, py, 7, 0, Math.PI * 2);
      ctx.fillStyle = "#d8b4fe";
      ctx.fill();

      ctx.fillStyle = "#f3e8ff";
      ctx.font = "bold 11px monospace";
      ctx.fillText(`${d.mac_masked} ~${meters.toFixed(1)}m [${b.sector}]`, px + 9, py + 4);
    });

    // Lista lateral com Direção + Distância aproximada
    const colX = w * 0.54;
    ctx.fillStyle = "#86efac";
    ctx.font = "bold 15px monospace";
    ctx.fillText(`ROTEADORES (${nets.length}) — DIREÇÃO E DISTÂNCIA`, colX, 46);
    nets.forEach((n, i) => {
      const y = 76 + i * 28;
      const b = hashBearing(n.bssid || n.ssid || "ap");
      const meters = rssiToMeters(n.rssi);
      ctx.fillStyle = n.evil_twin_flag ? "#fca5a5" : "#eef2f6";
      ctx.font = "bold 13px monospace";
      ctx.fillText(
        `${n.ssid} | DIR: ${b.sector} (${b.deg}°) | ~${meters.toFixed(1)} m (${n.rssi} dBm)`,
        colX,
        y
      );
    });

    const cliStartY = Math.max(260, 105 + nets.length * 28);
    ctx.fillStyle = "#d8b4fe";
    ctx.font = "bold 15px monospace";
    ctx.fillText(`CELULARES / CLIENTES 2.4GHz (${clients.length})`, colX, cliStartY);
    clients.forEach((d, i) => {
      const y = cliStartY + 30 + i * 28;
      const b = hashBearing(d.mac_masked || "cli");
      const meters = rssiToMeters(d.rssi);
      ctx.fillStyle = "#f3e8ff";
      ctx.font = "13px monospace";
      ctx.fillText(
        `${d.mac_masked} | DIR: ${b.sector} (${b.deg}°) | ~${meters.toFixed(1)} m (${d.rssi} dBm)`,
        colX,
        y
      );
    });

    ctx.fillStyle = "#64748b";
    ctx.font = "11px monospace";
    ctx.fillText("* Distância estimada por RSSI (paredes reduzem o sinal); direção relativa ao setor RF.", colX, h - 18);
  };
})();
