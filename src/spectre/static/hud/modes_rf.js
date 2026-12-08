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
    const nets = frame?.payload?.networks || [];
    const cx = w * 0.32;
    const cy = h * 0.52;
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

    nets.forEach((n, idx) => {
      const ang = idx * 2.1 + 0.5;
      const dist = Math.min(0.92, Math.max(0.2, Math.abs(n.rssi) / 100)) * r;
      const px = cx + Math.cos(ang) * dist;
      const py = cy + Math.sin(ang) * dist;
      ctx.beginPath();
      ctx.arc(px, py, n.evil_twin_flag ? 10 : 7, 0, Math.PI * 2);
      ctx.fillStyle = n.evil_twin_flag ? "#a855f7" : "#00ff88";
      ctx.fill();

      const rowY = h * 0.3 + idx * 66;
      ctx.fillStyle = n.evil_twin_flag ? "#a855f7" : "#00ff88";
      ctx.font = "bold 16px monospace";
      const tag = n.evil_twin_flag ? " [EVIL TWIN!]" : "";
      ctx.fillText(`${n.ssid}${tag}`, w * 0.56, rowY);
      ctx.fillStyle = "#8b95a5";
      ctx.font = "14px monospace";
      ctx.fillText(`CH ${n.ch} | ${n.rssi} dBm | ${n.bssid}`, w * 0.56, rowY + 22);
    });
  };
})();
