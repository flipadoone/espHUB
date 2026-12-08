(() => {
  window.SpectreRenderers = window.SpectreRenderers || {};

  window.SpectreRenderers["02"] = (ctx, w, h, frame) => {
    const probes = frame?.payload?.probes || [];
    ctx.fillStyle = "#86efac";
    ctx.font = "bold 18px monospace";
    ctx.fillText(`HONEYPOT LAB // PROBE REQUESTS DETECTADOS (${probes.length})`, 36, 46);

    if (probes.length === 0) {
      ctx.fillStyle = "#9aa5b8";
      ctx.font = "14px monospace";
      ctx.fillText("Aguardando pacotes Probe Request 2.4 GHz...", 36, 86);
      return;
    }

    probes.forEach((pr, idx) => {
      const y = 74 + idx * 84;
      ctx.fillStyle = "#1f2430";
      ctx.strokeStyle = "#d8b4fe";
      ctx.lineWidth = 2;
      ctx.fillRect(36, y, w - 72, 68);
      ctx.strokeRect(36, y, w - 72, 68);
      ctx.fillStyle = "#eef2f6";
      ctx.font = "bold 16px monospace";
      ctx.fillText(`MAC: ${pr.client_mac_masked}  ->  SSID: ${pr.ssid_target}`, 54, y + 28);
      ctx.fillStyle = "#86efac";
      ctx.font = "14px monospace";
      ctx.fillText(`HITS DETECTADOS: ${pr.hits}`, 54, y + 50);
    });
  };
})();
