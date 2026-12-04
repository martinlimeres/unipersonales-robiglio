#!/usr/bin/env python3
"""
Etiquetas temáticas de las fichas.

Cada tema se detecta por frases típicas en el texto completo de la resolución.
Para evitar etiquetar menciones al pasar, cada tema exige un mínimo de
apariciones (MIN). Las materias (contrabando, tributario, etc.) se detectan en todo el texto.

USO
  python3 temas.py              # muestra cuántas fichas tiene cada tema
  python3 temas.py --aplicar    # escribe la línea "temas:" en cada ficha
                                # y la columna "temas" en INDICE.csv
  python3 temas.py --ficha ID   # muestra los temas de una ficha y por qué

Las etiquetas son una ayuda para filtrar (buscar.py --tema). No reemplazan
la búsqueda en el texto completo: una ficha puede tratar un tema con palabras
que no están en la lista.
"""
import argparse, csv, glob, os, re, sys, unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))

# tema: (expresiones regulares sobre texto sin tildes y en minúsculas, mínimo de apariciones)
TEMAS = {
    # competencia
    "contienda negativa / cuestión de competencia": (r"contienda negativa|cuestion de competencia|conflicto (negativo )?de competencia|trabada la contienda", 2),
    "conexidad / acumulación (arts. 41 y 42 C.P.P.N.)": (r"conexidad|\bconex[oa]s?\b|acumula|art\w*\.? 4[12] del c", 3),
    "regla de la prevención / delito más grave": (r"regla de la prevencion|tribunal que previno|juzgado que previno|quien previno|primero en conocer|delito (mas grave|de mayor gravedad)|pena mas grave|mayor gravedad", 1),
    "lugar de comisión / competencia territorial": (r"lugar (de|en el que se|en que se|donde se) (comision|cometi|produj|consum|desarroll)|competencia territorial|en razon del territorio|territorialmente", 2),
    "domicilio fiscal": (r"domicilio fiscal|domicilio del contribuyente|sede social", 2),
    "competencia material / fuero federal": (r"competencia material|en razon de la materia|fuero federal|justicia federal|tribunales federales|competencia federal|de excepcion", 3),
    "justicia ordinaria / local / provincial": (r"justicia nacional en lo criminal|fuero ordinario|justicia ordinaria|juzgado nacional en lo criminal y correccional|justicia (local|de la ciudad|provincial)|poder judicial de la ciudad|juzgado de garantias", 2),
    "juzgados penal tributario": (r"penal tributario", 2),
    "declinatoria prematura / falta de investigación": (r"prematur|investigacion (suficiente|preliminar)|minima investigacion|precision de los hechos|no se ha investigado|no se encuentra(n)? (suficientemente )?(precisad|determinad|delimitad)", 2),
    "economía procesal / mejor administración de justicia": (r"mejor y mas pronta administracion|economia procesal|buena administracion de justicia|eficaz investigacion|eficiente (investigacion|administracion)", 1),
    "desdoblamiento / separación de causas": (r"desdoblam|investigacion conjunta|separacion de (las )?causas|escindi|extraccion de (testimonios|copias)", 2),
    "rige el cppf / sistema acusatorio": (r"27\.146|codigo procesal penal federal|c\.\s?p\.\s?p\.\s?f|sistema acusatorio|27\.063|27\.482", 2),
    # ley 11.683
    "clausura (ley 11.683)": (r"clausura", 2),
    "multa (ley 11.683)": (r"multa", 3),
    "comprobantes / facturación / controlador fiscal": (r"controlador fiscal|factura|ticket|comprobante", 3),
    "acta de constatación": (r"acta de (constatacion|comprobacion|infraccion)", 1),
    "efecto del recurso (art. 78 ley 11.683)": (r"efecto suspensivo|efecto devolutivo|art\w*\.? 7[78] de la ley 11\.683", 1),
    "graduación / proporcionalidad de la sanción": (r"graduacion|proporcional|razonabilidad|desproporcion|minimo legal|reducir (la sancion|la multa|los dias)", 2),
    "reiteración / antecedentes del contribuyente": (r"reincidencia|reiteracion|antecedentes del contribuyente|registra (otra|una) (infraccion|sancion)|infracciones anteriores", 1),
    "insignificancia / lesividad": (r"insignifican|bagatela|lesividad|ofensividad", 1),
    "inconstitucionalidad": (r"inconstitucional", 1),
    "nulidad": (r"nulidad", 2),
    "derecho de defensa / debido proceso": (r"derecho de defensa|debido proceso|defensa en juicio", 2),
    # apartamiento de jueces
    "temor de parcialidad / prejuzgamiento": (r"temor de parcialidad|imparcialidad|prejuzg|enemistad|amistad intima|interes en el (pleito|resultado)", 1),
}

ESPECIALES = {}

MATERIAS = {
    "contrabando (ley 22.415)": r"contrabando|22\.415|codigo aduanero",
    "estupefacientes (ley 23.737)": r"estupefaciente|23\.737",
    "régimen penal tributario (evasión)": r"24\.769|27\.430|evasion|regimen penal tributario",
    "recursos de la seguridad social": r"seguridad social|aportes|previsional",
    "facturas apócrifas": r"facturas? (apocrifa|falsa)|apocrif",
    "lavado de activos": r"lavado de (activos|dinero)",
    "régimen penal cambiario": r"19\.359|24\.144|regimen penal cambiario",
    "marcas (ley 22.362)": r"22\.362|marcas registradas|ley de marcas",
}

# La materia se busca en todo el texto (MATERIA_LIMITE = 0) y exige MATERIA_MIN apariciones.
MATERIA_LIMITE = 0
MATERIA_MIN = 2




def normal(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", s)


def separar(raw):
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    return (m.group(1), raw[m.end():]) if m else ("", raw)


BOILERPLATE = []


def detectar(cuerpo):
    t = normal(cuerpo)
    for b in BOILERPLATE:
        t = re.sub(b, " ", t)
    temas, motivo = [], {}
    for tema, (pat, minimo) in TEMAS.items():
        hits = [m.group(0) for m in re.finditer(pat, t)]
        if tema in ESPECIALES:
            ok = bool(re.search(ESPECIALES[tema], t))
        else:
            ok = len(hits) >= minimo
        if ok:
            temas.append(tema)
            motivo[tema] = sorted(set(hits))[:5]
    cab = t[:MATERIA_LIMITE] if MATERIA_LIMITE else t
    materias = [m for m, pat in MATERIAS.items() if len(re.findall(pat, cab)) >= MATERIA_MIN]
    return temas, materias, motivo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--ficha")
    a = ap.parse_args()
    fichas = sorted(glob.glob(os.path.join(BASE, "textos", "*.md")))
    if a.ficha:
        fichas = [os.path.join(BASE, "textos", a.ficha + ".md")]
    conteo, por_id = {}, {}
    for f in fichas:
        raw = open(f, encoding="utf-8").read()
        meta, cuerpo = separar(raw)
        temas, materias, motivo = detectar(cuerpo)
        fid = os.path.basename(f)[:-3]
        por_id[fid] = (temas, materias)
        for x in temas + materias:
            conteo[x] = conteo.get(x, 0) + 1
        if a.ficha:
            print(f"{fid}\n  materia: {', '.join(materias) or '-'}")
            for tma in temas:
                print(f"  {tma}: {', '.join(motivo[tma])}")
        if a.aplicar:
            linea = "temas: " + (" | ".join(materias + temas) or "-")
            meta = re.sub(r"\ntemas: .*", "", "\n" + meta).lstrip("\n")
            meta = meta.replace("\notros_temas:", "\n" + linea + "\notros_temas:", 1) if "\notros_temas:" in "\n" + meta else meta + "\n" + linea
            open(f, "w", encoding="utf-8").write("---\n" + meta + "\n---\n" + cuerpo)
    if not a.ficha:
        print(f"Fichas: {len(fichas)}")
        for k, v in sorted(conteo.items(), key=lambda x: -x[1]):
            print(f"  {v:4d}  {k}")
    if a.aplicar:
        ruta = os.path.join(BASE, "INDICE.csv")
        filas = list(csv.reader(open(ruta, encoding="utf-8-sig"), delimiter=";"))
        cab = filas[0]
        if "temas" not in cab:
            cab.append("temas")
            for fl in filas[1:]:
                fl.append("")
        i = cab.index("temas")
        for fl in filas[1:]:
            if fl[0] in por_id:
                tm, ma = por_id[fl[0]]
                fl[i] = " | ".join(ma + tm)
        csv.writer(open(ruta, "w", newline="", encoding="utf-8-sig"), delimiter=";").writerows(filas)
        print("Aplicado en fichas e INDICE.csv")


if __name__ == "__main__":
    main()
