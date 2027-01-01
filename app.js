const $ = s => document.querySelector(s);
let indice, todas = [], ambito = "", limite = 60, vistas = new Set(), pendientes = null, sw = null;

const json = async ruta => {
  const r = await fetch(ruta + "?t=" + Date.now(), { cache: "no-store" });
  if (!r.ok) throw new Error(r.status);
  return r.json();
};
const el = (tag, texto, clase) => {
  const e = document.createElement(tag);
  if (texto) e.textContent = texto;   // textContent: nunca se inserta HTML externo
  if (clase) e.className = clase;
  return e;
};

function pintar() {
  const q = $("#buscar").value.toLowerCase(), sec = $("#seccion").value;
  const lista = todas.filter(n => (!ambito || n.ambito === ambito) && (!sec || n.seccion === sec) &&
    (!q || (n.titulo + " " + n.texto + " " + n.medio).toLowerCase().includes(q)));
  const cont = $("#noticias");
  cont.replaceChildren(...lista.slice(0, limite).map(n => {
    const a = el("article");
    const meta = el("div", `${n.medio} · ${n.seccion} · ${n.fecha.slice(11, 16)}`, "meta");
    if (n.urgente) meta.prepend(el("span", "DESTACADO ", "urgente"));
    const enlace = el("a", "Leer la noticia completa");
    if (/^https?:\/\//.test(n.url)) enlace.href = n.url;
    enlace.target = "_blank"; enlace.rel = "noopener noreferrer";
    a.append(meta, el("h2", n.titulo), el("p", n.texto || "Desarrollo disponible en el medio original."), enlace);
    return a;
  }));
  if (!lista.length) cont.append(el("p", "No hay noticias con estos filtros."));
  $("#mas").hidden = lista.length <= limite;
}

function secciones() {
  const actual = $("#seccion").value;
  const s = [...new Set(todas.map(n => n.seccion))].sort();
  $("#seccion").replaceChildren(new Option("Todas las secciones", ""), ...s.map(x => new Option(x, x)));
  $("#seccion").value = s.includes(actual) ? actual : "";
}

async function cargarDia(dia) {
  try { todas = await json(`datos/${dia}.json`); }
  catch { todas = []; }
  todas.forEach(n => vistas.add(n.id));
  pendientes = null; $("#nuevas").hidden = true; limite = 60;
  secciones(); pintar();
}

function estado() {
  $("#estado").textContent = "Actualizado: " + indice.actualizado.slice(0, 16).replace("T", " ");
  $("#fallos").textContent = indice.fallos.length ? "Fuentes sin respuesta: " + indice.fallos.join(", ") : "";
  $("#fecha").min = indice.dias.at(-1); $("#fecha").max = indice.dias[0];
}

async function comprobar() {
  try {
    indice = await json("datos/indice.json"); estado();
    const hoy = indice.dias[0], lista = await json(`datos/${hoy}.json`);
    const nuevas = lista.filter(n => !vistas.has(n.id));
    if (!nuevas.length) return;
    nuevas.forEach(n => vistas.add(n.id));
    if ($("#fecha").value === hoy) pendientes = lista;
    $("#nuevas").textContent = `${nuevas.length} noticias nuevas: mostrar`;
    $("#nuevas").hidden = false;
    if (sw && Notification.permission === "granted") {
      const n = nuevas.find(x => x.urgente) || nuevas[0];
      sw.showNotification(n.medio, { body: n.titulo, tag: n.id });
    }
  } catch (e) { console.warn(e); }
}

$("#ambitos").onclick = e => {
  if (!e.target.dataset || e.target.dataset.a === undefined) return;
  ambito = e.target.dataset.a; limite = 60;
  document.querySelectorAll("#ambitos button").forEach(b => b.classList.toggle("activo", b === e.target));
  pintar();
};
$("#fecha").onchange = e => e.target.value && cargarDia(e.target.value);
$("#seccion").onchange = () => { limite = 60; pintar(); };
$("#buscar").oninput = () => { limite = 60; pintar(); };
$("#mas").onclick = () => { limite += 60; pintar(); };
$("#nuevas").onclick = () => {
  if (pendientes) { todas = pendientes; secciones(); pintar(); $("#nuevas").hidden = true; }
  else { $("#fecha").value = indice.dias[0]; cargarDia(indice.dias[0]); }
  scrollTo(0, 0);
};
$("#avisos").onclick = async () => {
  if (!("Notification" in window) || !sw) return alert("Este navegador no permite avisos aquí.");
  const p = await Notification.requestPermission();
  $("#avisos").textContent = p === "granted" ? "Avisos activados" : "Avisos bloqueados";
};

(async () => {
  if ("serviceWorker" in navigator) {
    await navigator.serviceWorker.register("sw.js").catch(() => {});
    navigator.serviceWorker.ready.then(r => {
      sw = r;
      if (window.Notification?.permission === "granted") $("#avisos").textContent = "Avisos activados";
    });
  }
  try {
    indice = await json("datos/indice.json"); estado();
    $("#fecha").value = indice.dias[0];
    await cargarDia(indice.dias[0]);
  } catch { $("#estado").textContent = "Todavía no hay noticias. Ejecuta el recopilador (ver LEEME)."; }
  setInterval(comprobar, 60000);
})();
