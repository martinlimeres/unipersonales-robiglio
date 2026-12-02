#!/usr/bin/env python3
"""
Incorpora resoluciones unipersonales nuevas de la Dra. Robiglio a la base.

USO
  python3 agregar.py CARPETA_CON_PDFS_O_TXT [--aplicar]

Sin --aplicar solo muestra la clasificación propuesta (no modifica nada).
Con --aplicar crea las fichas en textos/, agrega las filas a INDICE.csv y
registra las descartadas en DESCARTADAS.csv.

Pasos que hace:
  1. Convierte los PDF a texto (pdftotext -layout); acepta también .txt.
  2. Detecta duplicados contra la base (mismo registro y sala, y mismo
     expediente o mismo VISTOS) y entre los archivos nuevos.
  3. Clasifica cada resolución:
       BASE   tiene la fórmula del art. 24 bis y la firma (o, si es ilegible,
              el secretario o el estilo) indica a la Dra. Robiglio.
       FUERA  firmada por otro juez, o sin la fórmula del art. 24 bis.
       REVISAR autoría indeterminada.
  4. Imprime un resumen. Los casos REVISAR deben decidirse leyendo la
     resolución (Claude) antes de aplicar; se pueden forzar con
     --incluir ARCHIVO[,ARCHIVO] o --excluir ARCHIVO[,ARCHIVO].
"""
import argparse, csv, difflib, glob, os, re, subprocess, sys, tempfile, unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
TEXTOS = os.path.join(BASE, "textos")
MESES = {m: i + 1 for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def norm(t):
    return re.sub(r"\s+", " ", t)


def low(t):
    return norm(sin_tildes(t).lower())


def letras(t):
    return re.sub(r"[^a-z]", "", low(t))[:300]


def vistos(t):
    m = re.search(r"V\s?I\s?S\s?T\s?[OQ]\s?S?\s?:", t)
    return t[m.end():m.end() + 900] if m else t[:900]


def resuelve(t):
    ms = [m.start() for m in re.finditer(r"RESUELV|resuelv", t)]
    return t[ms[-1]:ms[-1] + 1500] if ms else ""


def datos_nombre(nombre, texto):
    b = nombre.replace("Reg.SIGJ ", "").replace("Reg.", "").replace(".-", "-")
    m = re.search(r"(\d{1,4})[ -](\d{2})(?:\.([AB]))?$", b)
    if not m:
        return None
    num, yy, sala = str(int(m.group(1))), m.group(2), m.group(3)
    if not sala:
        s = re.search(r"sala\s*[“\"'«]?\s*([AB])\s*[”\"'»]", texto[:4000], re.I)
        sala = s.group(1).upper() if s else "?"
    return num, yy, sala


def expediente(raw):
    m = re.search(r"(?:CPE|FSM|FCB|CFP)\s?\d{1,7}/\d{4}(?:/[\dL]+)+/CA\d{1,2}", re.sub(r"\s+", "", raw[:4000]))
    return m.group(0) if m else ""


def leer_base():
    fichas = []
    for f in glob.glob(os.path.join(TEXTOS, "*.md")):
        raw = open(f, encoding="utf-8", errors="ignore").read()
        m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
        meta = dict(l.split(": ", 1) for l in m.group(1).splitlines() if ": " in l)
        cuerpo = norm(raw[m.end():])
        fichas.append(dict(reg=meta["registro"], sala=meta["sala"], exp=meta.get("expediente", ""),
                           vistos=vistos(cuerpo), id=meta["id"]))
    return fichas


def mismo(a, b):
    if a["reg"] != b["reg"] or not (a["sala"] == b["sala"] or "?" in (a["sala"], b["sala"])):
        return False
    if a["exp"] and a["exp"] not in ("", "s/d") and a["exp"] == b["exp"]:
        return True
    return difflib.SequenceMatcher(None, letras(a["vistos"]), letras(b["vistos"])).ratio() > 0.75


PAT = {"Robiglio": r"r\.?\s?[oq]\s?b\s?i\s?g\s?i?\s?i\s?[uo]|r[oq]big|carolina|aroiina|iimeres|bienati|anesini",
       "Hornos": r"h\s?o\s?r\s?n\s?o\s?s|hor(raa|n|fes|mps|fys)|roberto\s+enrique|enrique\s+ho|\benrique\b|ricardo\s+vi|iiermo",
       "Bonzón": r"b\s?o\s?n\s?z\s?o\s?n|juan\s+carios"}


def ocr(x):
    return sin_tildes(x).lower().translate(str.maketrans({"0": "o", "1": "i", "l": "i", "|": "i", "5": "s"}))


def materia(v):
    if re.search(r"excusaci|se excus", v): return "excusación"
    if "recusaci" in v: return "recusación"
    if "inhibi" in v: return "inhibición"
    if re.search(r"11\.?683", v): return "ley 11.683"
    if re.search(r"competencia|incompeten", v): return "competencia"
    if "agencias de viaje" in v: return "agencias de viajes (ley 18.829)"
    if "casacion" in v[:150]: return "recurso de casación"
    return "otra"


def clasificar(r):
    t = ocr(norm(r["texto"]))
    v = low(r["vistos"])[:700] + " " + low(r["texto"][:1500])
    if not re.search(r"24\s*bis", t):
        return "REVISAR", "No se encontró la fórmula del art. 24 bis (¿es unipersonal?)"
    cola = t[-3500:]
    k = cola.find("copia fie")
    zona = cola[:k] if k > 0 else cola
    firm = [j for j, p in PAT.items() if re.search(p, zona)]
    if "Robiglio" in firm and len(firm) > 1:
        return "REVISAR", "Aparecen nombres de más de un juez en la firma (" + ", ".join(firm) + ")"
    if "Robiglio" in firm:
        return "BASE", materia(v)
    if firm:
        return "FUERA", f"Unipersonal firmada por {firm[0]}"
    if "constancia que" in t or len(re.findall(r"\d{1,2}\s?[°ºo]\s?\)\s*que\b", t)) > 2:
        return "REVISAR", "Firma ilegible; el estilo sugiere Hornos o Bonzón"
    return "REVISAR", "Firma ilegible; el estilo sugiere Robiglio (" + materia(v) + ")"


def metadatos(r, tipo):
    t = norm(r["texto"])
    fd = re.search(r"aires\W{0,4}(\d{1,2})?\W{0,6}(?:de\s+)?(" + "|".join(MESES) +
                   r")\s+(?:de\s+|del\s+)?(?:ano\s+)?(20\d{2})", low(t[:6000]))
    fecha = "20" + r["yy"]
    if fd and fd.group(3)[2:] == r["yy"]:
        fecha = f"{fd.group(3)}-{MESES[fd.group(2)]:02d}"
    rl = low(r["res"])
    rev = bool(re.search(r"\brevocar|hacer lugar|\bconceder\b|dejar sin efecto|declarar la nulidad|reducir", rl))
    conf = "confirmar" in rl
    resultado = "confirma" if conf else "revoca" if rev else "dispone (contienda)" if re.search(r"disponer que|continue entendiendo|debera entender|declarar la competencia", rl) else "otro"
    jueces = "Robiglio (unipersonal, art. 24 bis C.P.P.N.)"
    c = re.search(r"caratulad[ao]s?:?\s*[“\"«]?([^”\"»]{5,160})", t[:2500])
    imputado = c.group(1).strip(" ,.") if c else ""
    return fecha, resultado, jueces, imputado


def limpiar(t):
    t = re.sub(r"#\d{6,}#\d{6,}#\d{10,}", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--incluir", default="")
    ap.add_argument("--excluir", default="")
    ap.add_argument("--tipo", action="append", default=[], help="ARCHIVO=tipo para forzar el tipo de una incluida")
    a = ap.parse_args()
    incluir = {x.strip() for x in a.incluir.split(",") if x.strip()}
    excluir = {x.strip() for x in a.excluir.split(",") if x.strip()}
    tipos_forzados = dict(x.split("=", 1) for x in a.tipo)

    tmp = tempfile.mkdtemp()
    nuevos = []
    for f in sorted(glob.glob(os.path.join(a.carpeta, "**", "*"), recursive=True)):
        ext = os.path.splitext(f)[1].lower()
        if ext not in (".pdf", ".txt"):
            continue
        nombre = os.path.splitext(os.path.basename(f))[0]
        if ext == ".pdf":
            out = os.path.join(tmp, nombre + ".txt")
            subprocess.run(["pdftotext", "-layout", f, out], check=False)
            if not os.path.exists(out):
                print(f"ERROR al convertir {f}")
                continue
            raw = open(out, encoding="utf-8", errors="ignore").read()
        else:
            raw = open(f, encoding="utf-8", errors="ignore").read()
        t = norm(raw)
        d = datos_nombre(nombre, t)
        if not d:
            print(f"NOMBRE NO RECONOCIDO (se espera registro-año, p. ej. 185-24 o Reg.185-24.B): {nombre}")
            continue
        num, yy, sala = d
        nuevos.append(dict(archivo=nombre, reg=f"{num}-{yy}", num=num, yy=yy, sala=sala, exp=expediente(raw),
                           vistos=vistos(t), res=resuelve(t), texto=raw))

    base = leer_base()
    resultado = {"BASE": [], "FUERA": [], "REVISAR": [], "DUPLICADA": []}
    vistos_nuevos = []
    for r in nuevos:
        dup = next((b["id"] for b in base if mismo(r, b)), None) or \
            next((n["archivo"] for n in vistos_nuevos if mismo(r, n)), None)
        if dup:
            resultado["DUPLICADA"].append((r, f"ya está como {dup}"))
            continue
        vistos_nuevos.append(r)
        cat, motivo = clasificar(r)
        if r["archivo"] in incluir:
            cat = "BASE"
            if motivo.startswith(("No se", "Firma", "Unipersonal")):
                motivo = tipos_forzados.get(r["archivo"], materia(low(r["vistos"])))
        if r["archivo"] in excluir:
            cat, motivo = "FUERA", "Excluida manualmente: " + motivo
        if r["archivo"] in tipos_forzados:
            motivo = tipos_forzados[r["archivo"]]
        resultado[cat].append((r, motivo))

    for cat in ("BASE", "REVISAR", "FUERA", "DUPLICADA"):
        print(f"\n== {cat}: {len(resultado[cat])}")
        for r, m in resultado[cat]:
            print(f"  {r['archivo']:24s} Sala {r['sala']}  {m}")

    if not a.aplicar:
        print("\n(Simulación: no se modificó nada. Resolver los REVISAR y repetir con --aplicar.)")
        return
    if resultado["REVISAR"]:
        sys.exit("\nHay casos REVISAR sin decidir. Usar --incluir o --excluir antes de --aplicar.")

    indice = os.path.join(BASE, "INDICE.csv")
    filas = list(csv.reader(open(indice, encoding="utf-8-sig"), delimiter=";"))
    ids = {f[0] for f in filas[1:]}
    for r, tipo in resultado["BASE"]:
        fecha, res, jueces, imp = metadatos(r, tipo)
        rid = f"20{r['yy']}-{r['sala']}-{int(r['num']):04d}"
        k = 2
        while rid in ids:
            rid = f"20{r['yy']}-{r['sala']}-{int(r['num']):04d}-{k}"
            k += 1
        ids.add(rid)
        filas.append([rid, r["reg"], r["sala"], fecha, "20" + r["yy"], tipo, res, imp, r["exp"], r["archivo"],
                      "agregar.py", ""])
        cab = (f"---\nid: {rid}\nregistro: {r['reg']}\nsala: {r['sala']}\nfecha: {fecha}\ntipo: {tipo}\n"
               f"otros_temas: -\nresultado: {res}\nimputado: {imp or 's/d'}\njueces: {jueces}\n"
               f"expediente: {r['exp'] or 's/d'}\narchivo_original: {r['archivo']}\n---\n\n")
        open(os.path.join(TEXTOS, rid + ".md"), "w", encoding="utf-8").write(cab + limpiar(r["texto"]) + "\n")
        print(f"  + {rid}")
    cab, cuerpo = filas[0], sorted(filas[1:], key=lambda x: (x[3], x[0]))
    w = csv.writer(open(indice, "w", newline="", encoding="utf-8-sig"), delimiter=";")
    w.writerow(cab)
    w.writerows(cuerpo)
    desc = os.path.join(BASE, "NO_ROBIGLIO.csv")
    with open(desc, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        for r, m in resultado["FUERA"]:
            w.writerow([r["archivo"], "20" + r["yy"], r["sala"], m, "agregar.py"])
    print(f"\nAgregadas {len(resultado['BASE'])}; descartadas {len(resultado['FUERA'])}; "
          f"duplicadas {len(resultado['DUPLICADA'])}. Total en la base: {len(cuerpo)}.")


if __name__ == "__main__":
    main()
