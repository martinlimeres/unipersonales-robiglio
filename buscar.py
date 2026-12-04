#!/usr/bin/env python3
"""
Buscador exhaustivo sobre la base de resoluciones de cámara (detenidos).

Recorre el texto COMPLETO de todas las fichas de textos/ (no usa índices ni
muestreo). Tolera tildes, mayúsculas, cortes de línea, guiones de partición y
errores típicos de OCR (1/l/i, 0/o, 5/s, etc.).

USO BÁSICO
  python3 buscar.py "generalizacion abstracta"
  python3 buscar.py "igualdad" "coimputad|consorte" --cerca 600
  python3 buscar.py "entorpec|obstaculiz" --sala B --anio 2024-2026 --tipo excarcel
  python3 buscar.py --considerando 2026-B-0318 8
  python3 buscar.py --ficha 2026-B-0318

TÉRMINOS
  - Cada argumento es un GRUPO. Todos los grupos deben aparecer (Y).
  - Dentro de un grupo, "|" separa alternativas (O):  "coimputad|consorte"
  - Los términos son raíces: "excarcel" encuentra excarcelación, excarcelar...
  - "*" dentro de un término = cualquier cosa corta (hasta 40 caracteres):
        "no puede*trasladarse"
  - Con --cerca N, todos los grupos deben aparecer dentro de una ventana de N
    caracteres (por defecto: en el mismo considerando).

FILTROS (sobre los datos de cada ficha)
  --sala A|B   --anio 2024 o 2021-2023   --tipo texto   --resultado texto
  --juez texto   --imputado texto   --tema texto (etiquetas de temas.py)

SALIDA
  --contexto N   caracteres de contexto alrededor de cada coincidencia (def. 350)
  --completo     muestra el considerando completo de cada coincidencia
  --solo-lista   solo la lista de fichas con cantidad de coincidencias
"""
import argparse, glob, os, re, sys, unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
TEXTOS = os.path.join(BASE, "textos")

# ---------------------------------------------------------------- normalización
def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

OCR = str.maketrans({"1": "i", "l": "i", "|": "i", "!": "i", "í": "i", "ï": "i",
                     "0": "o", "ó": "o", "5": "s", "$": "s", "8": "b"})

def normal(s, ocr=False):
    """Devuelve texto normalizado preservando la longitud 1:1 cuando es posible."""
    s = sin_tildes(s).lower()
    if ocr:
        s = s.translate(OCR)
    return s

def limpiar(texto):
    # une palabras partidas por guion al final de línea y colapsa espacios
    texto = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", texto)
    return re.sub(r"\s+", " ", texto)

# ---------------------------------------------------------------- fichas
def leer_ficha(path):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    meta, cuerpo = {}, raw
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if m:
        for linea in m.group(1).splitlines():
            if ":" in linea:
                k, v = linea.split(":", 1)
                meta[k.strip()] = v.strip()
        cuerpo = raw[m.end():]
    meta["id"] = meta.get("id", os.path.basename(path)[:-3])
    return meta, limpiar(cuerpo)

# "8°) Que, ..." en el voto conjunto y "9°) La regla..." en los votos individuales.
# El OCR a veces convierte "1°)" en "Io)" o "1o)".
CONS = re.compile(r"(?<![\w/.])(\d{1,2}|I)\s?[°ºo]\s?\)\s+(?=[A-ZÁÉÍÓÚÑ“\"])")

def considerandos(texto):
    """Lista de (numero, inicio, fin) de cada considerando."""
    marcas = [(1 if m.group(1) == "I" else int(m.group(1)), m.start()) for m in CONS.finditer(texto)]
    out = []
    for i, (n, ini) in enumerate(marcas):
        fin = marcas[i + 1][1] if i + 1 < len(marcas) else len(texto)
        out.append((n, ini, fin))
    return out

def considerando_de(pos, cons):
    for n, ini, fin in cons:
        if ini <= pos < fin:
            return n, ini, fin
    return None, None, None

# ---------------------------------------------------------------- búsqueda
def patron(grupo, ocr):
    alts = []
    for t in grupo.split("|"):
        orig = t.strip()
        t = normal(orig, ocr)
        if not t:
            continue
        partes = [re.escape(p) for p in t.split("*")]
        pal = r".{0,40}?".join(partes)
        pal = pal.replace(r"\ ", r"\s*")  # tolera espacios extra/faltantes del OCR
        if orig[:1].isdigit():               # números: que no sean parte de otro número
            pal = r"(?<![a-z0-9])" + pal
        if orig[-1:].isdigit():
            pal = pal + r"(?![0-9])"
        alts.append(pal)
    return re.compile("|".join(alts))

def pasa_filtros(meta, a):
    def contiene(campo, val):
        return val is None or normal(val) in normal(meta.get(campo, ""))
    if a.sala and meta.get("sala", "").upper() != a.sala.upper():
        return False
    if a.anio:
        y = int(meta.get("fecha", "0")[:4] or 0)
        if "-" in a.anio:
            d, h = map(int, a.anio.split("-"))
        else:
            d = h = int(a.anio)
        if not d <= y <= h:
            return False
    return (contiene("tipo", a.tipo) or contiene("otros_temas", a.tipo)) and \
        contiene("resultado", a.resultado) and contiene("jueces", a.juez) and \
        contiene("imputado", a.imputado) and contiene("temas", a.tema)

def buscar(a):
    fichas = sorted(glob.glob(os.path.join(TEXTOS, "*.md")))
    revisadas, resultados = 0, []
    for path in fichas:
        meta, texto = leer_ficha(path)
        if not pasa_filtros(meta, a):
            continue
        revisadas += 1
        cons = considerandos(texto)
        hits = []
        for ocr in (False, True):
            norm = normal(texto, ocr)
            pats = [patron(g, ocr) for g in a.grupos]
            if a.grupos == [""]:
                hits.append(0)
                break
            primeras = [[m.start() for m in p.finditer(norm)] for p in pats]
            if not all(primeras):
                continue
            for pos in primeras[0]:
                if a.cerca:
                    ok = all(any(abs(q - pos) <= a.cerca for q in lst) for lst in primeras[1:])
                else:
                    n, ini, fin = considerando_de(pos, cons)
                    if n is None:
                        ini, fin = max(0, pos - 1500), pos + 1500
                    ok = all(any(ini <= q < fin for q in lst) for lst in primeras[1:])
                if ok:
                    hits.append(pos)
        # deduplicar posiciones cercanas
        hits = sorted(set(hits))
        dedup = []
        for h in hits:
            if not dedup or h - dedup[-1] > 200:
                dedup.append(h)
        if dedup:
            resultados.append((meta, texto, cons, dedup))
    return revisadas, len(fichas), resultados

# ---------------------------------------------------------------- salida
def cabecera(meta):
    return (f"[{meta['id']}] Reg. {meta.get('registro','?')} Sala {meta.get('sala','?')} | "
            f"{meta.get('fecha','?')} | {meta.get('tipo','?')} | {meta.get('resultado','?')} | "
            f"{meta.get('imputado','?')} | jueces: {meta.get('jueces','?')} | "
            f"exp. {meta.get('expediente','?')} | archivo: {meta.get('archivo_original','?')}")

def mostrar(a, revisadas, total, resultados):
    print(f"# Fichas revisadas: {revisadas} de {total} | con coincidencias: {len(resultados)} "
          f"| coincidencias totales: {sum(len(r[3]) for r in resultados)}")
    print(f"# Búsqueda: {' Y '.join(a.grupos)}" + (f" (dentro de {a.cerca} caracteres)" if a.cerca else " (mismo considerando)"))
    print()
    for meta, texto, cons, hits in resultados:
        print(cabecera(meta) + f" | {len(hits)} coincidencia/s")
        if a.solo_lista:
            continue
        vistos = set()
        for h in hits:
            n, ini, fin = considerando_de(h, cons)
            etiqueta = f"cons. {n}°" if n else "fuera de considerandos (vistos/resuelve)"
            if a.completo and n:
                if n in vistos:
                    continue
                vistos.add(n)
                print(f"  -- {etiqueta} --\n  {texto[ini:fin].strip()}\n")
            else:
                s, e = max(0, h - a.contexto), min(len(texto), h + a.contexto)
                print(f"  -- {etiqueta} --\n  ...{texto[s:e].strip()}...\n")
        print()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("grupos", nargs="*")
    ap.add_argument("--cerca", type=int)
    ap.add_argument("--sala"); ap.add_argument("--anio"); ap.add_argument("--tipo")
    ap.add_argument("--resultado"); ap.add_argument("--juez"); ap.add_argument("--imputado")
    ap.add_argument("--tema")
    ap.add_argument("--temas", action="store_true", help="lista las etiquetas temáticas disponibles y cuántas fichas tiene cada una")
    ap.add_argument("--contexto", type=int, default=350)
    ap.add_argument("--completo", action="store_true")
    ap.add_argument("--solo-lista", action="store_true")
    ap.add_argument("--considerando", nargs=2, metavar=("ID", "N"))
    ap.add_argument("--ficha", metavar="ID")
    a = ap.parse_args()

    if a.ficha or a.considerando:
        fid = a.ficha or a.considerando[0]
        path = os.path.join(TEXTOS, fid + ".md")
        if not os.path.exists(path):
            sys.exit(f"No existe la ficha {fid}")
        meta, texto = leer_ficha(path)
        print(cabecera(meta)); print()
        if a.ficha:
            print(texto)
        else:
            n = int(a.considerando[1])
            sel = [c for c in considerandos(texto) if c[0] == n]
            if not sel:
                sys.exit(f"No encontré el considerando {n} (puede estar mal reconocido por OCR; usá --ficha)")
            for _, ini, fin in sel:
                print(texto[ini:fin].strip()); print()
        return
    if a.temas:
        import collections
        c = collections.Counter()
        for path in glob.glob(os.path.join(TEXTOS, "*.md")):
            meta, _ = leer_ficha(path)
            for x in meta.get("temas", "").split(" | "):
                if x and x != "-":
                    c[x] += 1
        for k, v in c.most_common():
            print(f"{v:5d}  {k}")
        return
    if not a.grupos and a.tema:
        a.grupos = [""]
    if not a.grupos:
        ap.print_help(); return
    mostrar(a, *buscar(a))

if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        pass
