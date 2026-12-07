// Si algo falla, el botón y el vídeo se quedan ocultos: la landing funciona igual.
fetch("/api/public/config")
  .then((res) => (res.ok ? res.json() : null))
  .then((config) => {
    const number = config?.whatsapp_number;
    if (!/^\d{6,15}$/.test(number ?? "")) return;
    const link = document.querySelector("#whatsapp");
    link.href = `https://wa.me/${number}`;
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
