# Chilean Judicial Benchmark v3.1 · Especificación

La suite v3.1 amplía el benchmark de clasificación de escritos (v1–Sprint 2) a seis tareas judiciales y agrega preguntas derivadas de jurisprudencia administrativa. Tiene 839 ítems congelados por SHA-256 en [`data/v3/manifest.json`](../data/v3/manifest.json), construidos con semillas fijas contra el corpus BCN `be1e24e3e42cb762e4855bac7ae5b54b7a851198298724f2443a777e7d49367f`. Las particiones v1, v2 y Sprint 2 no se modifican. Las desviaciones de sus oros por la actualización del corpus se registran en [`data/dataset/errata.yaml`](../data/dataset/errata.yaml) y se aplican sólo en memoria. [Metodología](methodology.md) · [Auditoría v2](data-audit-v2.md) · [Auditoría v3](../results/audit/v3.md)

```bash
uv run python scripts/check_release.py
uv run python scripts/build_v3_suite.py --check           # archivos en disco = manifiesto congelado
uv run python scripts/build_v3_suite.py --verify-rebuild  # reconstrucción byte a byte idéntica
uv run python scripts/audit_datasets.py --suite v3 --strict --markdown results/audit/v3.md
uv run legal-eval run --dataset data/v3/track_a_classification.jsonl --taxonomy configs/taxonomy_v3.yaml
uv run legal-eval v3-run --tracks B C D E F --conditions A_closed B1_rag
```

## Tracks

| Track | Archivo | N | Qué mide | Oro |
|---|---|---:|---|---|
| A | `track_a_classification.jsonl` | 228 | Clase, subclase y otrosíes de escritos largos interfuero (18 clases y 38 subclases de la [taxonomía v3](../configs/taxonomy_v3.yaml); civil, laboral, familia, penal, constitucional, consumidor, concursal, tributario y administrativo). El 41,7 % no cita ningún artículo. | Plantillas revisadas; cada cita se verifica `valid_vigente` contra BCN. |
| B | `track_b_real_rulings.jsonl` | 166 | Anticipar el sentido, materia y normas de una respuesta de la Dirección del Trabajo a partir de una pregunta generalizada. | Selección de etiquetas de las dos pasadas originales y de referencias normativas. |
| C | `track_c_citation_traps.jsonl` | 240 | Auditar citas: 120 pares control/trampa con artículos derogados, inexistentes, parcialmente derogados, cuerpo legal ambiguo, numeración histórica del CPC e inciso inexistente. | `check_citations` sobre el texto: el par difiere sólo en la mención objetivo. |
| D | `track_d_multihop.jsonl` | 88 | Seguir remisiones expresas en dos saltos, remisiones entre cuerpos legales y reglas de supletoriedad. | Aristas `literal` del grafo de remisiones con destino único y ambos extremos vigentes. |
| E | `track_e_deadlines.jsonl` | 75 | Calcular plazos procesales y sustantivos (46) y abstenerse con `needs_review` cuando el caso lo exige (29). | Motor de plazos con el catálogo verificado de 46 plazos. |
| F | `track_f_pdf_ocr.jsonl` + `pdf/` | 42 | Clasificar escritos entregados como PDF nativo, escaneo limpio (150 dpi) y escaneo degradado (90 dpi, JPEG calidad 30, inclinación de 1,2°). | Texto fuente conocido; WER de extracción más clasificación. |

Los escritos del track F salen de un conjunto propio (semilla 2029), distinto del track A, para que ningún texto se repita entre tracks. La auditoría confirma 0 casi-duplicados entre tracks y entre v3 y las particiones legacy (Jaccard de 5-gramas ≥ 0,80).

## Track B

### Fuentes y exclusiones

Se probó el `robots.txt` de cada fuente candidata antes de cualquier descarga. No se evadió ningún CAPTCHA, inicio de sesión ni bloqueo.

| Fuente | Decisión | Motivo |
|---|---|---|
| Dirección del Trabajo, dt.gob.cl (dictámenes y ordinarios) | **Usada** | `robots.txt` sólo restringe a Googlebot. Son actos administrativos públicos (Ley 20.285, arts. 5 y 7). |
| Poder Judicial, juris.pjud.cl | Excluida | `robots.txt`: `Disallow: /`. |
| Contraloría General, contraloria.cl | Excluida | `robots.txt`: `Disallow: /`. |
| datos.gob.cl | Excluida | `/api/` bloqueado en `robots.txt`. |
| TDLC | Excluida | Los PDF de sentencias están bajo `/wp-content/`, bloqueado. |
| Academia Judicial | Excluida | Los documentos están bajo `/dlm_uploads/`, bloqueado. |
| Tribunal Constitucional | No usada | Permitido, pero las sentencias se sirven por una aplicación dinámica que no se puede enumerar sin automatizar el navegador. |
| CPLT, Tribunales Ambientales | No usadas en esta versión | Permitidos; quedan como ampliación futura. |
| `pablobenavidesj/doctrina-jurisprudencia-chile` (Hugging Face) | No usada | Licencia «other» sin términos claros de redistribución. |

El cliente de [`scripts/fetch_open_sources.py`](../scripts/fetch_open_sources.py) se identifica, revisa `robots.txt` antes de cada URL, espera 2,5 s entre solicitudes y guarda las páginas crudas en `data/real/raw/`, que está en `.gitignore`. Se seleccionaron los 100 documentos más recientes de cada combinación de tipo (dictamen, ordinario) y año (2023–2026): 578 páginas. De ellas, 340 tienen texto utilizable. Las demás publican el pronunciamiento sólo como PDF adjunto. En 2025 se leyó la capa de texto de esos PDF: 129 de 143 eran escaneos firmados sin capa de texto, y no se les aplicó OCR para no introducir errores en el oro. Por eso 2025 tiene pocos ítems y el *holdout* temporal descansa sobre todo en 2026.

### Privacidad y procedencia

La primera versión de B conservaba datos identificatorios a pesar de los filtros. En v3.1 se retiran los 340 textos completos, las consultas literales y las notas libres de las 276 anotaciones. Se conserva la atribución a la [Dirección del Trabajo](https://www.dt.gob.cl/) y la partición de dos años. No se distribuyen enlaces individuales, fechas exactas, títulos, huellas de los originales, entidades consultantes, registros de exclusión individuales ni tablas de correspondencia.

La descarga y el análisis de candidatos se limitan a `data/real/raw/`, excluido de Git. El parser separa encabezados y destinatarios, recorta despedidas y aplica [reglas de redacción](../src/legal_eval/pii.py) a los campos de texto, incluido el título. Se descartan candidatos con coincidencias residuales. Los datos de procedencia y el texto procesado siguen siendo privados. Las expresiones regulares pueden omitir nombres y confundir términos jurídicos con datos personales.

De las 272 consultas originales, se excluyeron 29 por indicios de sumario, causa judicial o RUT en el documento asociado. Se descartaron otras 55 al seleccionar temas que admitían una pregunta general sin reproducir circunstancias particulares. Se redactaron preguntas nuevas a partir de conceptos jurídicos de la consulta y los metadatos. La última selección excluyó 22 preguntas sin un conjunto de etiquetas compartido. Quedaron 166, ordenadas por el texto nuevo, con claves internas nuevas y una anotación por pregunta.

Para evitar combinaciones únicas, se conservaron subconjuntos de etiquetas iguales en al menos dos preguntas de la misma partición. Se priorizaron los conjuntos con más campos y, entre conjuntos del mismo tamaño, las referencias a artículos y el sentido. Se omite el conjunto completo de leyes o artículos si se suprime esa dimensión. La regla se aplica a los metadatos, no al significado del texto. Una materia infrecuente o una copia anterior aún pueden facilitar el enlace con la fuente. No se garantiza anonimato absoluto.

La reconstrucción pública parte de las preguntas y anotaciones congeladas, no de una descarga. [El control de distribución](../scripts/check_release.py) contrasta sus huellas con las aprobadas en [dt_release.py](../src/legal_eval/dt_release.py), comprueba campos, grupos y referencias y compara el archivo de B completo. Revisa también los informes y las rutas de máquina en el árbol. Para cambiar la selección hay que revisar las nuevas preguntas, volver a verificar etiquetas y riesgos de cruce y actualizar expresamente las huellas y manifiestos. Nunca se debe copiar un archivo de candidatos a los datos distribuidos.

### Tarea y etiquetas

El modelo lee solo la pregunta generalizada. Las anotaciones proceden de las consultas originales, con una primera pasada por reglas y una segunda pasada ciega de un agente LLM. No hubo una nueva validación jurídica de las reformulaciones. La generalización puede quitar contexto decisivo, en especial para anticipar el sentido. Los resultados no son directamente comparables con v3.0. Inicia una corrida nueva.

| Campo | Fuente y criterio de puntuación |
|---|---|
| `gold_sentido` | Polaridad del resumen. Exige coincidencia de ambas pasadas y ausencia de problemas de fuente. |
| `gold_materia` | Categoría del encabezado o resumen. Exige coincidencia de ambas pasadas. |
| `gold_laws` | Leyes y códigos de los metadatos originales o, en su defecto, citados al menos dos veces en el análisis. |
| `gold_articles` | Artículos identificados como vigentes en las citas del encabezado o citados al menos dos veces en el análisis. |
| `split` | `dev_2023_2024` u `holdout_2025_2026`, según el período del pronunciamiento. |

Solo se conservan etiquetas puntuables que también pasan el filtro de grupos. Los indicadores de acuerdo en `annotation` señalan si se publica un consenso. Un valor falso puede corresponder a desacuerdo o supresión. No se puede estimar la concordancia original con esta selección. La [segunda pasada minimizada](../data/real/dt/annotations_pass2.jsonl) se enlaza por clave interna.

## Segunda pasada doctrinal de los tracks sintéticos

Un agente independiente verificó contra el texto BCN una muestra estratificada de A, C, D y E, y después la totalidad de las remisiones del track D y de las trampas de numeración histórica e inciso inexistente. Las discrepancias revelaron defectos de construcción, que se corrigieron en el generador y no ítem por ítem:

| Hallazgo | Corrección |
|---|---|
| En la trampa de numeración histórica, la cita antigua podía quedar lejos de la transcripción que la delata. | La cita histórica siempre ocupa el lugar transcrito. |
| Una remisión literal vigente apuntaba a la numeración del Código Civil anterior a la Ley 19.585 (CPC:835 → CC:209). | Lista explícita `STALE_EDGES` con su motivo. Además, dos reglas generales descartan aristas de destino obsoleto: hacia la CPR desde otro cuerpo legal (numeración anterior a la Ley 20.050, p. ej. COT → CPR:75 y CPR:77) y hacia artículos del CPC cuya numeración anterior a 1944 aparece entre paréntesis, desde otro cuerpo legal. |
| Un artículo de origen remitía además a una ley fuera del corpus, con lo que la respuesta única quedaba incompleta. | Se excluyen los orígenes que citan leyes numeradas ausentes del corpus. |
| El verificador resolvía «artículo 3° del decreto con fuerza de ley N° 251» como un artículo del cuerpo legal en curso (LEY_19496:55 → :3). | El parser (versión 4) trata DFL, decretos supremos y decretos numerados como cuerpos externos: la mención queda `not_found`. |
| La supletoriedad de la Ley 19.496 omitía la Ley 15.231. | Oro: `LEY_18287`, `LEY_15231`, `CPC`. |
| «El tribunal habilitó feriados» y «suspensión de común acuerdo» se aplicaban a prescripciones de años, y «varias partes notificadas» a plazos individuales. | Las dos primeras se limitan a plazos de días hábiles judiciales; la tercera, a los términos comunes (CPC:260, Ley 18.101 art. 18-f). |

Rondas de revisión (verificación contra el texto BCN; veredicto conforme / desacuerdo / dudoso):

| Ronda | Ítems | Conformes | Desacuerdos | Dudosos | Resultado |
|---|---:|---:|---:|---:|---|
| Muestra estratificada A, C, D, E | 73 | 64 | 8 | 1 | Correcciones de generador de esta tabla. A: 12/12. |
| Trampas C de numeración histórica e inciso inexistente (todas) | 20 | 20 | 0 | 0 | Sin cambios. |
| Track D completo tras las correcciones | 80 | 71 | 7 | 2 | Reglas generales CPR/CPC y filtro de referencia única. |
| Ítems D de reemplazo (1.ª ronda) | 48 | 44 | 4 | 0 | Regla CPR y corrección del parser de decretos. |
| Ítems D de reemplazo (2.ª ronda) | 30 | 30 | 0 | 0 | Convergencia: se congela sin reponer ítems. |

Los ítems D que quedaron en la suite final pasaron todos por alguna ronda con veredicto conforme, o se regeneraron a partir de una regla corregida y fueron revisados en la ronda siguiente.


## Métricas

El [evaluador B–F](../src/legal_eval/v3_eval.py) es determinista. Desde la versión 2 del evaluador, `parse_rate` mide la proporción de respuestas que cumplen el esquema JSON solicitado y llegan sin error de API. Una respuesta ausente o inválida cuenta como fallo en cada métrica de acierto que corresponda. La WER mide la extracción previa a la respuesta del modelo. El informe también muestra `api_errors`.

| Track | Métricas |
|---|---|
| A | Las de Sprint 2: `primary_acc`, `subclass_acc`, F1 de otrosíes, auditoría de citas, estratos por fuero y por escritos sin cita. |
| B | Exactitud de sentido y materia (sólo oro consensuado), F1 de leyes y de artículos, y las mismas métricas por partición temporal (`@dev_2023_2024`, `@holdout_2025_2026`). |
| C | Exactitud de la marca de problema, *recall* de trampas, tasa de falsas alarmas en controles, estado correcto de la mención objetivo y artículo correcto en numeración histórica. |
| D | Acierto del artículo final, *recall* de la cadena de saltos y F1 de cuerpos supletorios. |
| E | Exactitud de estado (calcular o abstenerse), precisión y *recall* de abstención, fecha exacta en los casos calculables y artículo base. |
| F | WER de extracción por variante y exactitud de clase y subclase sobre el texto extraído. |

El informe indica el denominador de cada métrica de B y F con el sufijo `_n@<partición o variante>`. En B, se requiere un consenso publicado para puntuar en sentido y materia. Para las leyes y los artículos se requiere una referencia de oro no vacía.

| Partición de B | Consultas | Sentido | Materia | Leyes | Artículos |
|---|---:|---:|---:|---:|---:|
| 2023–2024 | 107 | 58 | 65 | 56 | 10 |
| 2025–2026 | 59 | 19 | 41 | 38 | 9 |

La auditoría marca 13 casos de B con `C_TRAB:203` en el oro. El corpus clasifica el artículo completo como parcialmente derogado. En los 13 casos, el verificador clasificó como `valid_vigente` al menos un inciso citado en los metadatos o el análisis del dictamen. La métrica de artículos conserva el identificador del artículo y pierde el detalle del inciso.

En C, el estado de la cita debe corresponder al código, número y sufijo completos. Si el código es ambiguo, se compara sólo el número con su sufijo. Dar varios estados contradictorios para la misma cita invalida el acierto. En D se exige coincidencia exacta del conjunto de artículos finales. En E sólo se acredita la abstención cuando se solicita revisión y la fecha queda en `null`.

El parser de citas v5 usa el nombre explícito que sigue a «C.T.» entre paréntesis. Si falta, consulta el contexto anterior del mismo pasaje. Ante menciones de los códigos del Trabajo y Tributario marca `ambiguous_code`. Si no hay antecedentes, conserva el alias del catálogo para el Código del Trabajo.

### Reanudación

Repite `v3-run` con el mismo `--run-id` para completar una corrida. El evaluador comprueba las huellas del corpus, las tareas, la taxonomía y los PDF solicitados. También verifica la versión del evaluador, el manifiesto y la configuración de modelos y parámetros. Al reanudar puede reparar una última línea interrumpida. Si hay duplicados, daños internos o cambios incompatibles, se detiene. Las corridas anteriores sin versión sólo se pueden retomar si contienen exclusivamente registros compatibles de B. Sus parámetros originales no quedaron registrados y se deben verificar aparte.

Línea base de extracción del track F, sin modelo: `pdftotext` si hay capa de texto; si no, `pdftoppm` a 300 dpi más Tesseract `spa`. Los PDF congelados se generaron con pypdf 7.3.0 y Poppler 26.10.0 (`pdftoppm`), y la línea base usó Tesseract 5.5.4. Con otras versiones, la reconstrucción puede producir PDF con otros bytes aunque el texto sea el mismo; `--check` compara los archivos congelados, no los regenera.

| Variante | WER medio | WER máximo |
|---|---:|---:|
| PDF nativo | 0,000 | 0,000 |
| Escaneo limpio | 0,005 | 0,008 |
| Escaneo degradado | 0,036 | 0,049 |

## Corpus BCN v2.0

El corpus pasó de 10 a 21 cuerpos legales: se agregaron CPR, CP, CPP, Ley 19.496, Ley 18.287, Ley 20.720, Ley 19.880, DL 830, Ley 14.908, Ley 19.947 y Ley 17.322. Tiene 9.608 artículos: 8.714 vigentes, 823 derogados y 71 parcialmente derogados. Cada código tiene centinelas, 0 colisiones de `idParte` y 91 `canonical_cross_refs`. El catálogo de plazos pasó de 18 a 46 plazos verificados con extracto literal, entre ellos días hábiles de lunes a viernes para la Ley 19.880 y el Código Tributario.
