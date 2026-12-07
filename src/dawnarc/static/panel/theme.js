// Antes de pintar, para que no parpadee el tema claro.
let theme = null;
try { theme = localStorage.getItem("dawnarc.theme"); } catch { /* sin localStorage */ }
document.documentElement.dataset.theme = theme ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
