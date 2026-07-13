document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
        await navigator.clipboard.writeText(button.dataset.copy);
        const original = button.textContent;
        button.textContent = "Copied";
        setTimeout(() => { button.textContent = original; }, 1200);
    });
});

document.querySelectorAll("[data-toggle-secret]").forEach((button) => {
    button.addEventListener("click", () => {
        const secret = button.parentElement.querySelector("[data-secret]");
        const visible = secret.dataset.visible === "true";
        secret.textContent = visible ? "********************************" : secret.dataset.secret;
        secret.dataset.visible = visible ? "false" : "true";
        button.textContent = visible ? "reveal" : "hide";
    });
});

const clock = document.querySelector("[data-clock]");
if (clock) {
    setInterval(() => {
        clock.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    }, 1000);
}

function drawLineChart(canvas) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const labels = JSON.parse(canvas.dataset.labels || "[]");
    const success = JSON.parse(canvas.dataset.success || "[]");
    const failed = JSON.parse(canvas.dataset.failed || "[]");
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    const w = rect.width;
    const h = rect.height;
    const pad = 36;
    const max = Math.max(10, ...success, ...failed);
    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(170,200,230,.16)";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 5; i++) {
        const y = pad + ((h - pad * 2) / 5) * i;
        ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(w - pad, y); ctx.stroke();
    }
    function point(v, i, arr) {
        const x = pad + ((w - pad * 2) / Math.max(1, arr.length - 1)) * i;
        const y = h - pad - (v / max) * (h - pad * 2);
        return [x, y];
    }
    function line(values, color) {
        ctx.strokeStyle = color; ctx.lineWidth = 3; ctx.beginPath();
        values.forEach((v, i) => { const [x, y] = point(v, i, values); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
        ctx.stroke();
        values.forEach((v, i) => { const [x, y] = point(v, i, values); ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill(); });
    }
    line(success, "#28df75");
    line(failed, "#ff4e62");
    ctx.fillStyle = "#9bb2ca";
    ctx.font = "12px Segoe UI";
    labels.forEach((label, i) => { const [x] = point(0, i, labels); ctx.fillText(String(label).slice(5), x - 16, h - 8); });
}

function drawDonut(canvas) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const success = Number(canvas.dataset.success || 0);
    const failed = Number(canvas.dataset.failed || 0);
    const total = Math.max(1, success + failed);
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    const cx = rect.width / 2;
    const cy = rect.height / 2;
    const r = Math.min(cx, cy) - 10;
    ctx.lineWidth = 28;
    ctx.strokeStyle = "#16344f";
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = "#28df75";
    ctx.beginPath(); ctx.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (success / total)); ctx.stroke();
    ctx.strokeStyle = "#ff4e62";
    ctx.beginPath(); ctx.arc(cx, cy, r, -Math.PI / 2 + Math.PI * 2 * (success / total), Math.PI * 1.5); ctx.stroke();
    ctx.fillStyle = "#eef6ff";
    ctx.font = "700 24px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText(String(total), cx, cy - 2);
    ctx.font = "13px Segoe UI";
    ctx.fillStyle = "#9bb2ca";
    ctx.fillText("Total", cx, cy + 20);
}

window.addEventListener("load", () => {
    drawLineChart(document.getElementById("authChart"));
    drawDonut(document.getElementById("statusDonut"));
});
window.addEventListener("resize", () => {
    drawLineChart(document.getElementById("authChart"));
    drawDonut(document.getElementById("statusDonut"));
});
