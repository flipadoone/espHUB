(() => {
  window.SpectreRenderers = window.SpectreRenderers || {};

  window.SpectreRenderers["03"] = (ctx, w, h, frame) => {
    const p = frame?.payload || {};
    const wave = p.waveform || [0, 0.3, -0.3, 0.5, -0.5, 0];
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "bold 22px monospace";
    ctx.fillText(`FREQ: ${p.freq_hz ?? 440} Hz   PROX: ${p.prox_cm ?? 20} cm`, w * 0.1, h * 0.2);

    ctx.beginPath();
    wave.forEach((val, idx) => {
      const x = w * 0.1 + (idx / Math.max(1, wave.length - 1)) * (w * 0.8);
      const y = h * 0.54 - val * (h * 0.22);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = "#00ff88";
    ctx.lineWidth = 4;
    ctx.stroke();

    ctx.fillStyle = "#a855f7";
    ctx.fillRect(w * 0.1, h * 0.8, (p.amp ?? 0.5) * w * 0.8, 14);
  };

  window.SpectreRenderers["04"] = (ctx, w, h, frame) => {
    const probes = frame?.payload?.probes || [];
    ctx.fillStyle = "#00ff88";
    ctx.font = "bold 20px monospace";
    ctx.fillText("HONEYPOT LAB // PROBES MASCARADOS", w * 0.1, h * 0.22);

    probes.forEach((pr, idx) => {
      const y = h * 0.32 + idx * 96;
      ctx.fillStyle = "#1d222b";
      ctx.strokeStyle = "#a855f7";
      ctx.lineWidth = 2;
      ctx.fillRect(w * 0.1, y, w * 0.8, 72);
      ctx.strokeRect(w * 0.1, y, w * 0.8, 72);
      ctx.fillStyle = "#e2e8f0";
      ctx.font = "bold 17px monospace";
      ctx.fillText(`MAC: ${pr.client_mac_masked}  ->  SSID: ${pr.ssid_target}`, w * 0.12, y + 32);
      ctx.fillStyle = "#00ff88";
      ctx.font = "14px monospace";
      ctx.fillText(`HITS DETECTADOS: ${pr.hits}`, w * 0.12, y + 54);
    });
  };

  window.SpectreRenderers["05"] = (ctx, w, h, frame) => {
    const p = frame?.payload || {};
    ctx.fillStyle = "#a855f7";
    ctx.font = "bold 20px monospace";
    ctx.fillText(`CENARIO: ${p.scenario || "SANDBOX_OFFLINE"}`, w * 0.1, h * 0.22);

    ctx.fillStyle = "#e2e8f0";
    ctx.font = "16px monospace";
    ctx.fillText(`NOISE FLOOR: ${p.noise_floor ?? -90} dBm   CARGA SIM: ${Math.round((p.sim_load ?? 0.5) * 100)}%`, w * 0.1, h * 0.28);

    ctx.fillStyle = "#2a303c";
    ctx.fillRect(w * 0.1, h * 0.32, w * 0.8, 18);
    ctx.fillStyle = "#00ff88";
    ctx.fillRect(w * 0.1, h * 0.32, (p.sim_load ?? 0.5) * w * 0.8, 18);

    (p.events || []).forEach((ev, idx) => {
      ctx.fillStyle = idx % 2 === 0 ? "#00ff88" : "#8b95a5";
      ctx.font = "15px monospace";
      ctx.fillText(`> ${ev}`, w * 0.1, h * 0.46 + idx * 32);
    });
  };
})();
