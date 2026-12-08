// Si algo falla, el botón y el vídeo se quedan ocultos: la landing funciona igual.
fetch("/api/public/config")
  .then((res) => (res.ok ? res.json() : null))
  .then((config) => {
    const bot = config?.telegram_bot;
    if (!/^\w{5,32}$/.test(bot ?? "")) return;
    const link = document.querySelector("#telegram");
    link.href = `https://t.me/${bot}`;
    link.querySelector("small").textContent = `@${bot}`;
    link.hidden = false;
  })
  .catch(() => {});

const VIDEO = "/static/img/anuncio.mp4";
fetch(VIDEO, { method: "HEAD" })
  .then((res) => {
    if (!res.ok) return;
    document.querySelector("#video video").src = VIDEO;
    document.querySelector("#video").hidden = false;
  })
  .catch(() => {});
