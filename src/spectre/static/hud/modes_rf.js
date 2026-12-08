(() => {
  window.SpectreRenderers = window.SpectreRenderers || {};

  function drawGrid(ctx, w, h) {
    ctx.strokeStyle = "#1d232d";
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 48) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
    for (let y = 0; y < h; y += 48) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }
  }

  function hashAngle(str) {
    let h = 0;
    for (let i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) >>> 0;
    return (h % 360) * (Math.PI / 180);
  }

  window.SpectreRenderers["01"] = (ctx, w, h, frame, t) => {
    drawGrid(ctx, w, h);
    const p = frame?.payload || {};
    const amps = p.csi_amp || [0.2, 0.4, 0.6, 0.5, 0.3, 0.4, 0.2, 0.1];
    const motion = p.motion ?? 0;
    const cx = w * 0.34;
    const cy = h * 0.52;
    const maxR = Math.min(w, h) * 0.3;

    for (let i = 1; i <= 4; i++) {
      ctx.beginPath();
      ctx.arc(cx, cy, (maxR * i) / 4, 0, Math.PI * 2);
      ctx.strokeStyle = i === 4 && motion > 0.45 ? "#a855f7" : "#2a303c";
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    const pulseR = ((t * 0.14) % 1) * maxR;
    ctx.beginPath();
    ctx.arc(cx, cy, pulseR, 0, Math.PI * 2);
    ctx.strokeStyle = "#00ff88";
    ctx.lineWidth = 3;
    ctx.stroke();

    const bx0 = w * 0.56;
    const bw = Math.min(36, (w * 0.34) / amps.length);
    amps.forEach((v, idx) => {
      const bh = Math.max(8, v * h * 0.36);
      const x = bx0 + idx * (bw + 10);
      const y = h * 0.68 - bh;
      ctx.fillStyle = v > 0.6 ? "#a855f7" : "#00ff88";
      ctx.fillRect(x, y, bw, bh);
    });
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "bold 18px monospace";
    ctx.fillText(`CSI ZONE: ${p.zone || "IDLE"}  |  MOTION: ${(motion * 100).toFixed(0)}%`, bx0, h * 0.25);
  };

  window.SpectreRenderers["02"] = (ctx, w, h, frame, t) => {
    drawGrid(ctx, w, h);
    const p = frame?.payload || {};
    const nets = p.networks || [];
    const devs = p.devices || [];
    const cx = w * 0.30;
    const cy = h * 0.53;
    const r = Math.min(w, h) * 0.31;

    [0.33, 0.66, 1].forEach((k) => {
      ctx.beginPath();
      ctx.arc(cx, cy, r * k, 0, Math.PI * 2);
      ctx.strokeStyle = "#2a303c";
      ctx.stroke();
    });
    const sweep = (t * 0.0022) % (Math.PI * 2);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(sweep) * r, cy + Math.sin(sweep) * r);
    ctx.strokeStyle = "#00ff88";
    ctx.lineWidth = 3;
    ctx.stroke();

    // Roteadores (verde / roxo se Evil Twin)
    nets.forEach((n) => {
      const ang = hashAngle(n.bssid || n.ssid || "ap");
      const dist = Math.min(0.92, Math.max(0.15, (Math.abs(n.rssi) - 30) / 65)) * r;
      const px = cx + Math.cos(ang) * dist;
      const py = cy + Math.sin(ang) * dist;
      ctx.beginPath();
      ctx.arc(px, py, n.evil_twin_flag ? 9 : 6, 0, Math.PI * 2);
      ctx.fillStyle = n.evil_twin_flag ? "#ef4444" : "#00ff88";
      ctx.fill();
      ctx.fillStyle = "#94a3b8";
      ctx.font = "11px monospace";
      ctx.fillText(`${n.ssid} (${n.rssi})`, px + 9, py + 4);
    });

    // Celulares / Clientes ativos (roxo vibrante)
    const clients = devs.filter((d) => d.type === "client");
    clients.forEach((d) => {
      const ang = hashAngle(d.mac_masked || "cli");
      const dist = Math.min(0.92, Math.max(0.12, (Math.abs(d.rssi) - 30) / 65)) * r;
      const px = cx + Math.cos(ang) * dist;
      const py = cy + Math.sin(ang) * dist;
      ctx.beginPath();
      ctx.arc(px, py, 7, 0, Math.PI * 2);
      ctx.fillStyle = "#a855f7";
      ctx.fill();
      ctx.fillStyle = "#e9d5ff";
      ctx.font = "bold 11px monospace";
      ctx.fillText(`${d.mac_masked} (${d.rssi})`, px + 9, py + 4);
    });

    // Painel lateral de leitura
    ctx.fillStyle = "#00ff88";
    ctx.font = "bold 15px monospace";
    ctx.fillText(`ROTEADORES (${nets.length})`, w * 0.56, h * 0.22);
    nets.slice(0, 4).forEach((n, i) => {
      const y = h * 0.26 + i * 36;
      ctx.fillStyle = "#e2e8f0";
      ctx.font = "bold 13px monospace";
      ctx.fillText(`${n.ssid} | CH ${n.ch} | ${n.rssi} dBm`, w * 0.56, y);
    });

    ctx.fillStyle = "#a855f7";
    ctx.font = "bold 15px monospace";
    ctx.fillText(`CELULARES / CLIENTES 2.4GHz (${clients.length})`, w * 0.56, h * 0.54);
    clients.slice(0, 6).forEach((d, i) => {
      const y = h * 0.58 + i * 32;
      ctx.fillStyle = "#e9d5ff";
      ctx.font = "13px monospace";
      ctx.fillText(`${d.mac_masked} | CH ${d.channel} | ${d.rssi} dBm`, w * 0.56, y);
    });
  };
})();
