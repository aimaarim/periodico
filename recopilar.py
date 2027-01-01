"""Lee las fuentes de fuentes.json y guarda las noticias por día en datos/."""
import calendar, hashlib, html, json, os, re, time, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import feedparser

BASE = Path(__file__).parent
DATOS = BASE / "datos"
MADRID = ZoneInfo("Europe/Madrid")
URGENTE = re.compile(r"última hora|urgente|dimit|moción de censura|elecciones anticipadas|estado de alarma|atentado|terremoto|invasión|declara la guerra|golpe de estado", re.I)

def limpiar(texto, maximo):
    t = re.sub(r"<[^>]+>", " ", html.unescape(texto or ""))
    t = " ".join(html.unescape(t).split())
    return t if len(t) <= maximo else t[:maximo].rsplit(" ", 1)[0] + "…"

def leer_json(ruta, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto

def guardar(ruta, dato):
    ruta.write_text(json.dumps(dato, ensure_ascii=False, indent=0), encoding="utf-8")

def descargar(url):
    pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (lector RSS personal)"})
    with urllib.request.urlopen(pet, timeout=25) as r:
        return r.read(5_000_000)

def noticias_de(fuente, contenido, ahora):
    for e in feedparser.parse(contenido).entries[:60]:
        url, titulo = e.get("link", ""), limpiar(e.get("title"), 250)
        if not titulo or not url.startswith(("https://", "http://")):
            continue
        marca = e.get("published_parsed") or e.get("updated_parsed")
        fecha = datetime.fromtimestamp(calendar.timegm(marca), timezone.utc) if marca else ahora
        fecha = min(fecha, ahora)
        if ahora - fecha > timedelta(days=3):
            continue
        medio, texto = fuente["medio"], limpiar(e.get("summary"), 600)
        if medio == "Google Noticias":
            # Este buscador no da resumen: solo titular, medio original y enlace.
            medio = e.get("source", {}).get("title", medio)
            texto = ""
        yield {"id": hashlib.sha1(url.encode()).hexdigest()[:16], "titulo": titulo, "texto": texto,
               "url": url, "medio": medio, "ambito": fuente["ambito"], "seccion": fuente["seccion"],
               "fecha": fecha.astimezone(MADRID).isoformat(timespec="minutes"),
               "urgente": bool(URGENTE.search(titulo))}

def avisar_movil(nuevas):
    tema = os.environ.get("NTFY_TEMA")
    if not tema:
        return
    for n in [x for x in nuevas if x["urgente"]][:5]:
        cuerpo = json.dumps({"topic": tema, "title": n["medio"], "message": n["titulo"], "click": n["url"]}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", data=cuerpo), timeout=15)
        except OSError as err:
            print("Aviso no enviado:", err)

def main():
    DATOS.mkdir(exist_ok=True)
    ahora = datetime.now(timezone.utc)
    dias, nuevas, fallos = {}, [], []
    primera_vez = not list(DATOS.glob("20*.json"))
    for f in json.loads((BASE / "fuentes.json").read_text(encoding="utf-8")):
        try:
            lista = list(noticias_de(f, descargar(f["url"]), ahora))
            if not lista:
                raise ValueError("sin noticias recientes")
        except Exception as err:  # una fuente caída no debe parar el resto
            fallos.append(f'{f["medio"]} ({f["seccion"]})')
            print("FALLO", f["url"], err)
            continue
        for n in lista:
            dia = n["fecha"][:10]
            if dia not in dias:
                dias[dia] = {x["id"]: x for x in leer_json(DATOS / f"{dia}.json", [])}
            if n["id"] not in dias[dia]:
                dias[dia][n["id"]] = n
                nuevas.append(n)
    for dia, items in dias.items():
        guardar(DATOS / f"{dia}.json", sorted(items.values(), key=lambda x: x["fecha"], reverse=True))
    guardar(DATOS / "indice.json", {
        "dias": sorted((p.stem for p in DATOS.glob("20*.json")), reverse=True),
        "actualizado": ahora.astimezone(MADRID).isoformat(timespec="minutes"),
        "fallos": fallos})
    if not primera_vez:
        avisar_movil(nuevas)
    print(f"{len(nuevas)} noticias nuevas, {len(fallos)} fuentes con fallo")

if __name__ == "__main__":
    main()
