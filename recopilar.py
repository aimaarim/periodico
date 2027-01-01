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

# Filtro de temas: solo política, geopolítica, economía y sociedad.
DESCARTAR_URL = re.compile(r"/(deportes?|sport|sports|futbol|cultura|culture|gente|people|famosos|loc|television|tv|corazon|estilo|moda|lifestyle|gastronomia|viajes|motor|tecnologia|ciencia|loteria|horoscopo|ocio|cine|musica)/", re.I)
DESCARTAR = re.compile(r"\b(fútbol|futbol|football|liga|champions|real madrid|barça|atlético|tenis|baloncesto|fórmula 1|motogp|mundial de|olímpic|lotería|sorteo|horóscopo|receta|famos[oa]s?|celebrit|influencer|reality|eurovisión|netflix|película|concierto|festival|cabalgata|campanadas|belén viviente)", re.I)
TEMAS = re.compile(r"\b("
    # política
    r"gobiern|govern|presidente|president|primer ministro|prime minister|ministr|minister|parlament|parliament|congreso|congress|senado|senate|diputad|diputación|alcald|ayuntamiento|pleno|concejal|consell|cabildo|mancomunidad|xunta|generalitat|junta de|consejer|elecci|election|electoral|votaci|vote|partido|psoe|\bpp\b|vox\b|sumar\b|podemos\b|junts|erc\b|pnv|bildu|investidura|coalici|oposici|decreto|ley\b|leyes\b|reforma|tribunal|supremo|constitucional|juez|fiscal|court|corrupci|"
    # geopolítica
    r"guerra|war\b|conflict|militar|military|ejército|army|otan|nato\b|onu\b|united nations|consejo de seguridad|ue\b|unión europea|european union|eu\b|diplom|embajad|sancion|sanction|aranceles|tariff|frontera|border|ataque|attack|strike|bombard|misil|missile|dron|drone|alto el fuego|ceasefire|acuerdo|tratado|treaty|cumbre|summit|ucrania|ukraine|rusia|russia|china|taiw|gaza|israel|palestin|irán|iran\b|eeuu|ee\. ?uu|estados unidos|trump|putin|cuba|venezuela|marruecos|"
    # economía
    r"econom|inflaci|inflation|ipc\b|pib\b|gdp|empleo|paro\b|desemple|salario|smi\b|pensi[oó]n|pensiones|impuest|tax|presupuest|budget|deuda|debt|déficit|banco central|bce\b|tipos de interés|bolsa|mercados|markets|petróleo|oil\b|energ|exportaci|importaci|autónomos|hacienda|"
    # sociedad
    r"vivienda|alquiler|housing|sanidad|hospital|educaci|universidad|migra|refugiad|refugee|huelga|sindicat|manifestaci|protest|pobreza|desigualdad|derechos|rights|violencia machista|violencia de género|igualdad|dependencia|natalidad|demograf|clima|climate|incendio|inundaci|terremoto|earthquake|dana\b|atentado"
    r")", re.I)

def relevante(n):
    texto = n["titulo"] + " " + n.get("texto", "")
    if DESCARTAR_URL.search(n["url"]) or DESCARTAR.search(n["titulo"]):
        return False
    if n["medio"] == "BOE":
        return bool(re.match(r"(Ley|Real Decreto)", n["titulo"]))
    return bool(TEMAS.search(texto))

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
        for n in filter(relevante, lista):
            dia = n["fecha"][:10]
            if dia not in dias:
                dias[dia] = {x["id"]: x for x in leer_json(DATOS / f"{dia}.json", [])}
            if n["id"] not in dias[dia]:
                dias[dia][n["id"]] = n
                nuevas.append(n)
    for dia, items in dias.items():
        guardar(DATOS / f"{dia}.json", sorted(items.values(), key=lambda x: x["fecha"], reverse=True))
    for ruta in DATOS.glob("20*.json"):  # limpia también lo ya guardado
        antes = leer_json(ruta, [])
        despues = [n for n in antes if relevante(n)]
        if len(despues) != len(antes):
            guardar(ruta, despues)
    guardar(DATOS / "indice.json", {
        "dias": sorted((p.stem for p in DATOS.glob("20*.json")), reverse=True),
        "actualizado": ahora.astimezone(MADRID).isoformat(timespec="minutes"),
        "fallos": fallos})
    if not primera_vez:
        avisar_movil(nuevas)
    print(f"{len(nuevas)} noticias nuevas, {len(fallos)} fuentes con fallo")

if __name__ == "__main__":
    main()
