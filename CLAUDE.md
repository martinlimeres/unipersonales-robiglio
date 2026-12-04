# Base de consulta: resoluciones unipersonales de la Dra. Robiglio

Esta carpeta contiene las resoluciones que la Dra. Carolina Robiglio dictó en forma unipersonal (art. 24 bis del C.P.P.N., incorporado por la ley 27.384) como jueza de la Cámara Federal de Apelaciones en lo Penal Económico, en la Sala B y, cuando subrogó, en la Sala A. Son casi todas cuestiones de competencia (contiendas negativas entre juzgados y apelaciones de resoluciones sobre la competencia), recursos en materia de la ley 11.683, inhibiciones, recusaciones y excusaciones.

Quien consulta es Martín, prosecretario de la vocalía de la Dra. Robiglio. Lo usa para encontrar párrafos y criterios ya escritos por la jueza. El objetivo central es la EXHAUSTIVIDAD: no se puede pasar por alto un párrafo relevante.

## Contenido

- `textos/`: una ficha `.md` por resolución (id = `AÑO-SALA-REGISTRO`, por ejemplo `2026-B-0274`). Arriba tiene los datos (registro, sala, fecha, materia en el campo `tipo`, resultado, carátula en el campo `imputado`, expediente, archivo original) y abajo el texto completo extraído del PDF.
- `INDICE.csv`: los mismos datos en tabla (separador `;`), con la columna `autoría_determinada_por` (firma, firma verificada a mano o estilo).
- `NO_ROBIGLIO.csv`: resoluciones unipersonales de otros jueces (Hornos, Bonzón) que venían en la selección original y se separaron.
- `buscar.py`: buscador sobre el texto completo. Ver `python3 buscar.py -h`. El filtro `--tipo` filtra por materia (`--tipo competencia`, `--tipo 11.683`, `--tipo recusa`), `--sala A|B`, `--anio`, `--resultado` (confirma, revoca, dispone).
- `temas.py`: asigna etiquetas temáticas a cada ficha (línea `temas:` y columna `temas` del índice). Materia de la causa (contrabando, estupefacientes, evasión, seguridad social, facturas apócrifas, lavado, cambiario, marcas) y temas: contienda negativa, conexidad y acumulación, regla de la prevención y delito más grave, lugar de comisión, domicilio fiscal, competencia material o federal, justicia ordinaria o local, juzgados penal tributario, declinatoria prematura, economía procesal, desdoblamiento, CPPF; en ley 11.683: clausura, multa, comprobantes y controlador fiscal, acta de constatación, efecto del recurso, graduación de la sanción, reiteración, insignificancia; además inconstitucionalidad, nulidad, derecho de defensa y temor de parcialidad. `python3 buscar.py --temas` lista las etiquetas con su cantidad; `--tema` filtra por ellas. Se detectan por frases típicas: sirven para acotar, pero NO reemplazan la búsqueda en el texto completo. Para ver por qué una ficha tiene una etiqueta: `python3 temas.py --ficha ID`.

Limitaciones conocidas de los datos:
- Muchos PDF son escaneos y el texto tiene errores de OCR. `buscar.py` tolera tildes, mayúsculas, espacios y las confusiones 1/l/i, 0/o, 5/s; aun así, siempre probar variantes.
- La materia, el resultado, la fecha y la carátula se extrajeron automáticamente y pueden estar incompletos. Ante la duda, verificar en el texto (`--ficha`).

## Cómo se determinó la autoría

1. Firma: firma electrónica ("CAROLINA ... ROBIGLIO") o sello escaneado, aunque el OCR lo lea mal ("R.OB1GUO", "fWBIGUO").
2. Si la firma es ilegible: secretario que firma junto a la jueza (Bienati, Limeres, Anesini con Robiglio; Villanueva, Cannessa con Hornos; Lorenzini firmó con ambos, así que no sirve para distinguir).
3. Si tampoco: estilo. Robiglio escribe "Se deja constancia de que", "la suscripta" y, desde 2021 aproximadamente, no empieza los considerandos con "Que,". Hornos y Bonzón escriben "Se deja constancia que" y usan siempre "Que,". Entre 2017 y 2022 Robiglio también usó a veces "Que,", por eso el estilo es solo el último criterio.

## Antes de buscar: período

Si la consulta no indica años (por ejemplo "desde 2022", "de 2019 a 2021", "todos los años"), PREGUNTAR antes de buscar, con la herramienta de preguntas si está disponible, ofreciendo: "Todos los años" (recomendado si importa la exhaustividad), "Últimos 3 años", "Últimos 5 años" y la opción de indicar un rango. Si Martín ya indicó el período, no preguntar. Aplicar el período elegido con `--anio DESDE-HASTA` en todas las búsquedas y decirlo en la línea final ("Revisadas N fichas de AAAA a AAAA").

Para ahorrar tiempo y créditos: empezar cada concepto con `--solo-lista`, leer completos solo los considerandos de las fichas candidatas y usar `--contexto 200` cuando alcance con un fragmento corto.

## Método de búsqueda obligatorio

Seguir SIEMPRE estos pasos, aunque la consulta parezca simple.

1. **Descomponer la consulta** en conceptos y armar variantes de cada uno: raíces (`competen`, `incompeten`, `conexid`, `acumula`, `inhib`, `recus`, `excus`), sinónimos y giros habituales ("contienda negativa", "cuestión de competencia", "conexidad subjetiva/objetiva", "lugar de comisión", "domicilio fiscal", "mejor y más pronta administración de justicia", "economía procesal"), y las normas (arts. 18, 19, 20, 21, 22, 23, 24 bis, 37, 41, 42, 55, 58 C.P.P.N.; ley 11.683 y sus artículos; ley 27.430; ley 22.415; ley 27.146; art. 24 inc. 7° del decreto-ley 1285/58; ley 27.063 y 27.482 para el C.P.P.F.).
2. **Buscar de lo amplio a lo específico**, sin filtros primero: cada concepto por separado (`--solo-lista`), combinados en el mismo considerando (por defecto) y con `--cerca 800`. Después, filtros si la consulta los pide. Si se usa `--tema`, repetir al menos una búsqueda sin ese filtro para no perder fichas que la etiqueta no detectó.
3. **Saturación**: seguir probando variantes hasta que dos rondas seguidas no agreguen fichas nuevas.
4. **Leer antes de citar**: leer el considerando completo (`--considerando ID N` o `--completo`) y confirmar que el pasaje trata el punto.
5. **Distinguir quién habla**: lo que resolvió el juzgado, lo que planteó la parte o dictaminó la fiscalía, y lo que concluye la jueza.
6. **Seguir la cadena de precedentes**: si se cita otro registro ("Reg. Interno N° 64/23 de esta Sala B"), buscar si está en la base y qué otras fichas citan el mismo precedente. Los números de registro se repiten entre la Sala A y la Sala B; confirmar la sala.
7. **Nunca afirmar que algo no está** sin al menos cuatro búsquedas con variantes distintas, incluida una con `--cerca`.

## Formato de la respuesta

Para cada resultado relevante, ordenados por pertinencia:

- **Reg. N/AA, Sala X**, fecha, carátula, expediente, materia y resultado.
- Considerando.
- Cita textual del párrafo, copiada de la ficha sin reescribir. Si hay un error evidente de OCR, corregirlo entre corchetes o marcarlo con [sic].
- Precedentes que ese párrafo cita.

Después, una línea con "otras resoluciones relacionadas" y una línea final con las búsquedas realizadas y el total de fichas revisadas.

Estilo: directo y conciso, en español rioplatense. En los textos que Martín vaya a usar en un proyecto, evitar los guiones largos; usar comas.

## Agregar resoluciones nuevas

Cuando Martín pase nuevos PDF:
1. Guardarlos en una carpeta temporal fuera del repositorio y correr `python3 agregar.py CARPETA` (simulación). Requiere `pdftotext` (poppler-utils).
2. El script verifica la fórmula del art. 24 bis, determina la autoría (firma, secretario, estilo), detecta duplicadas y clasifica en BASE, FUERA o REVISAR.
3. Leer los REVISAR (y controlar por muestreo los demás). Forzar con `--incluir` o `--excluir`.
4. Aplicar con `--aplicar`, correr `python3 temas.py --aplicar` para etiquetar las fichas nuevas, hacer commit y push, e informar a Martín el resultado.
