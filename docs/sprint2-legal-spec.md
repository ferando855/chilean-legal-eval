# Sprint 2 · Escritos interfuero, otrosíes y plazos

## Qué se clasifica

La unidad es un escrito. El resultado contiene una clase primaria (`label`), una subclase de esa clase (`sublabel`) y el conjunto de peticiones accesorias (`otrosies`). La [taxonomía v2.0](../configs/taxonomy_v2.yaml) contiene 16 clases, 41 subclases y nueve tipos de otrosí. Conserva, en su orden original, los doce registros civiles de v1.1, incluidas sus descripciones y 31 subclases. Les añade `fuero: civil`. Las particiones, etiquetas y corridas históricas se evalúan con su contrato original. La ausencia de anotación de otrosíes en un registro antiguo se trata como dato faltante. Informar por separado la regresión primaria y fina sobre los mismos ejemplos civiles. [Contrato de Sprint 1](sprint1-legal-spec.md) · [Metodología](methodology.md)

| Acto principal | Criterio de adjudicación |
|---|---|
| Monitorio de arrendamiento, fuero civil | Se pide requerimiento por rentas con apercibimiento y restitución consecuencial, o se formula oposición en ese monitorio. La demanda ejecutiva presupone un título que ya habilita la ejecución. Una pretensión declarativa de restitución tiene otra vía. |
| Demanda laboral, fuero laboral | Identificar vínculo laboral y remedio pedido. En la vía monitoria expresamente ejercida, usar `monitorio_laboral`, incluida la reclamación contra lo resuelto de plano. Fuera de esa vía, la impugnación del despido prevalece sobre el cobro que depende de declararlo injustificado. |
| Demanda de familia, fuero familia | Elegir alimentos, cuidado personal o relación directa y regular según el pronunciamiento solicitado. El cobro de dinero y la cita de una regla procesal común son insuficientes para adjudicar la clase. |
| Comparecencia electrónica, fuero procesal transversal | Constituir o ratificar patrocinio o poder, o proponer para sí notificación electrónica, debe ser el objeto principal. Presentar una demanda por vía electrónica conserva la clase propia de su pretensión. |

Las anclas verificadas son `LEY_18101:18-a`, `LEY_18101:18-c`, `LEY_18101:18-f`, `C_TRAB:420`, `C_TRAB:168`, `C_TRAB:496`, `C_TRAB:500`, `LEY_19968:8`, `LEY_20886:7` y `LEY_20886:8`. Son referencias para adjudicación. El modelo cerrado recibe únicamente el escrito, las definiciones conceptuales y el esquema de respuesta.

### Anotación de peticiones

1. Leer la suma, «EN LO PRINCIPAL», «POR TANTO» y los otrosíes completos. Identificar el efecto jurídico que se solicita ahora. Si la suma y el petitorio discrepan, decide la petición desarrollada en el cuerpo. Registrar separadamente sede efectiva, vía y fuero taxonómico del acto. Una comparecencia transversal puede ocurrir en sede de familia.
2. Anotar cada finalidad accesoria expresa una vez, aunque se repita o aparezca sólo en la suma. Un otrosí puede contener dos finalidades. El índice ordinal, el orden de los otrosíes, una mera cita, la firma electrónica de presentación o la mera enumeración de medios de prueba no constituyen finalidades. Pedir incorporación de un documento ya aportado y pedir exhibición a un tercero son dos actos distintos.
3. Una cautela pedida en lo principal puede ser una clase civil. Como accesorio, corresponde a `medida_precautoria_accesoria`. El apercibimiento constitutivo del monitorio forma parte de la pretensión principal. Un accesorio fuera del vocabulario queda en el registro interno de adjudicación y se omite del conjunto puntuable. `[]` significa que no hay accesorios del vocabulario.
4. Dos anotadores etiquetan independientemente. Ante desacuerdo, un revisor decide y consigna el pasaje determinante y la razón en el registro de adjudicación. Si hay dos principales autónomos de igual rango sin preferencia discernible, excluir el caso del benchmark de etiqueta única. En documentos de entrada reales devolver `needs_review`.

### Métricas

Sobre los mismos N escritos de una partición y condición, publicar N, predicciones inválidas y soporte. Un resultado inválido o una abstención obtiene cero en las cuatro métricas por escrito. Exigir identificadores válidos, pertenencia de subclase y accesorios únicos. El orden de éstos es indiferente.

| Métrica | Definición |
|---|---|
| `primary_acc` | Número de clases primarias acertadas dividido por N. |
| `subclass_acc` | Número de aciertos simultáneos de clase y subclase dividido por N. |
| `otrosies_f1` | Media por escrito de `2 × tamaño(P ∩ G) / (tamaño(P) + tamaño(G))`. Dos conjuntos vacíos válidos puntúan uno. Un único conjunto vacío puntúa cero. P es la predicción y G la anotación. |
| `otrosies_exact_match` | Fracción de escritos con igualdad de los dos conjuntos. El acierto de accesorios se puntúa con independencia de la clase predicha. |
| Macro-F1 por fuero | Construir la matriz primaria global. Para cada clase con soporte esperado calcular `2TP/(2TP+FP+FN)`, incluidos los cruces entre fueros. Promediar, con el mismo peso, las clases del fuero taxonómico en evaluación. Una abstención aporta FN a la clase verdadera. Un fuero sin soporte se informa como no evaluado. |

Control de puntuación para dos respuestas válidas con ambos principales correctos y una sola subclase correcta. En el primer escrito, P y G vacíos. En el segundo, G contiene dos accesorios y P sólo uno de esos dos. Los resultados son `primary_acc=1`, `subclass_acc=1/2`, `otrosies_f1=5/6` y `otrosies_exact_match=1/2`.

## Motor determinista de plazos

`calculate_deadline(deadline_id, trigger_date, *, calendar, context)` toma un ID del [catálogo de plazos](../configs/deadlines_catalog.yaml), la fecha civil ISO del hito jurídicamente eficaz, el calendario territorial versionado y los hechos relevantes de la ficha. Se valida la versión del catálogo y del corpus por su SHA-256. El llamador identifica el hito y confirma los supuestos de la ficha. El motor aplica aritmética de fechas civiles. Ningún resultado depende de un modelo de lenguaje.

- **Resultado.** `status` toma `ok`, `needs_review` o `invalid_input`. Devolver `deadline_id`, `trigger_date`, `end_date` (ISO o nulo), `uid`, `counting_basis_uid`, versión de catálogo y calendario, y una traza con unidad, cantidad, fechas omitidas y motivo. Para una prescripción o inactividad, `end_date` es el último día completo del período. La consumación exige que ese día transcurra, conforme a `CC:49`.
- **Días.** Excluir la fecha del hecho inicial. Contar el día completo siguiente que corresponda como día uno. `CC:48` y `CC:49` sitúan el límite en la medianoche final. `CC:50` incluye feriados salvo término de días útiles. En `corridos` cuentan todas las fechas. En `habiles_lunes_sabado` cuentan los sábados ordinarios y se omiten domingos y demás feriados. El sábado santo se omite.
- **Cómputo procesal.** `CPC:65` distingue el hito individual y la última notificación en términos comunes. `CPC:59` define el día hábil. El inciso vigente de `CPC:66` suspende durante feriados los términos de días del CPC, salvo disposición judicial expresa y justificada. El inciso final de `C_TRAB:435` suspende los términos de días de su propio título durante los feriados. Para despido, la base directa es la mención de días hábiles en `C_TRAB:168`.
- **Meses y años.** Sumar a la fecha inicial por calendario en una sola operación. Si falta el mismo ordinal en el mes de destino, usar su último día (`CC:48`). Incluir feriados. `prorrogable_si_vence_inhabil` indica un traslado posterior por regla expresa. En estas fichas vale falso, incluso para los hábiles, porque allí el feriado ya se omite durante el conteo. No hay doble ajuste.
- **Familia.** `LEY_19968:27` permite suplir vacíos con disposiciones comunes compatibles del CPC y contempla decisión judicial cuando hay incompatibilidad. Para la apelación de una definitiva de primera instancia, la remisión específica de `LEY_19968:67` lleva al plazo de `CPC:189`. La ficha de `LEY_19968:92 bis` establece expresamente cinco días hábiles. `LEY_19968:58` exige al menos cinco días antes de la audiencia sin definir expresamente allí los días descontables. Esta versión admite sólo cómputos hacia adelante. Un cálculo inverso solicitado para esa contestación devuelve `needs_review` sin fecha.
- **Excepciones.** Devolver `needs_review` sin fecha si falta un hecho decisivo o existe un supuesto especial sin implementar. Ejemplos son tabla de emplazamiento o pluralidad bajo `CPC:259` y `CPC:260`, suspensión procesal bajo `CPC:64`, una orden que habilita feriados, reclamo administrativo oportuno bajo `C_TRAB:168` o interrupción de prescripción. El mismo criterio rige cuando falta cobertura territorial o anual para los días hábiles recorridos. Fechas imposibles o ID desconocido son `invalid_input`. El cálculo por meses, años o días corridos no necesita consultar feriados.

### Calendario y pruebas de aceptación

El calendario recurrente combina domingos, fechas fijas, Semana Santa por computus gregoriano y los días condicionales del catálogo. Los traslados reemplazan la fecha nominal. La unión de fechas evita descontar dos veces una coincidencia. Para efectos reales se agregan las declaraciones extraordinarias y territoriales aplicables, con fuente, alcance y versión. Las pruebas usan el calendario nacional recurrente y una capa extraordinaria vacía como dato explícito de prueba. Para los solsticios de 2025 a 2030 se verificó el instante universal de junio y su conversión a `America/Santiago`. Corresponden al 20, 21, 21, 20, 20 y 21 de junio, respectivamente. [Calendario y fuentes legales](../configs/deadlines_catalog.yaml) · [Ley del solsticio](https://www.bcn.cl/leychile/navegar?i=1161743) · [Efemérides USNO](https://aa.usno.navy.mil/data/Earth_Seasons)

Cada fila usa los supuestos ordinarios de su ficha, sin suspensión, interrupción ni extensión. Las fechas son el hito de entrada y el último día calculado.

| ID | Hito | Fin |
|---|---|---|
| `cpc_contestacion_ordinario` | 2026-03-30 | 2026-04-22 |
| `cpc_replica_duplica` | 2026-12-21 | 2026-12-29 |
| `cpc_oposicion_ejecutivo` | 2026-09-14 | 2026-09-25 |
| `cpc_reposicion_ordinaria` | 2026-03-30 | 2026-04-07 |
| `cpc_apelacion_sentencia_definitiva` | 2026-04-01 | 2026-04-15 |
| `cpc_apelacion_interlocutoria` | 2026-07-06 | 2026-07-11 |
| `cpc_casacion_forma_fondo` | 2026-10-28 | 2026-11-16 |
| `cpc_abandono_procedimiento` | 2026-08-31 | 2027-02-28 |
| `cc_prescripcion_ejecutiva` | 2025-05-01 | 2028-05-01 |
| `cc_prescripcion_ordinaria` | 2024-02-29 | 2029-02-28 |
| `ley_18101_oposicion_monitorio` | 2026-04-23 | 2026-05-03 |
| `ley_18101_restitucion_plazo_fijo` | 2026-12-31 | 2027-02-28 |
| `ctrab_caducidad_despido` | 2026-01-05 | 2026-03-16 |
| `ctrab_recurso_nulidad` | 2026-03-30 | 2026-04-13 |
| `ctrab_reclamacion_monitorio` | 2026-03-30 | 2026-04-13 |
| `ltf_informe_factibilidad_monitoreo` | 2025-06-16 | 2025-06-23 |
| `ltf_apelacion_sentencia_definitiva` | 2026-04-01 | 2026-04-15 |
| `ley_18092_prescripcion_portador` | 2025-12-24 | 2026-12-24 |

Aserciones de calendario independientes. Para 2026, el 3 y 4 de abril son Viernes y Sábado Santo. El lunes 29 de junio conserva su fecha. En 2028, el jueves 29 de junio se observa el lunes 26 y el martes 31 de octubre se observa el viernes 27. En 2029, el viernes 29 de junio se observa el lunes 2 de julio y el miércoles 31 de octubre se observa el viernes 2 de noviembre. En 2027, el sábado 18 de septiembre hace feriado adicional al viernes 17. El 1 de enero de 2028 es sábado y el lunes 3 de enero es hábil en este calendario. En 2029, el 18 de septiembre cae martes y se agrega el lunes 17. Una fecha trasladada sólo sigue siendo inhábil en su día nominal si concurre otra causa.

Casos de rechazo con el mismo calendario. Una notificación ordinaria el 2026-03-30 fuera del territorio del tribunal sin tabla devuelve `needs_review, null`. Una separación el 2026-01-05 con reclamo oportuno ante la Inspección devuelve `needs_review, null`, pues faltaría aplicar la suspensión y el límite absoluto. Una fecha `2026-02-30` devuelve `invalid_input, null`.

## Benchmark pareado de citas

`data/dataset/sprint2_multifuero.jsonl` se especifica como conjunto de evaluación sellado de **64 escritos**, ocho por clase. Incluye las cuatro clases nuevas y cuatro contrapartes civiles: `demanda_declarativa`, `demanda_ejecutiva`, `contestacion_defensa_fondo` y `oposicion_excepciones_ejecutivo`. Son 40 escritos de fuero taxonómico civil y ocho por cada uno de los otros tres fueros. Cada clase aporta cuatro pares. En cada par cambian sólo los caracteres necesarios de una cita. Se conservan petitorio, hechos, fase procesal, accesorios y todas las etiquetas de clasificación.

| Campo JSON requerido | Tipo y validación |
|---|---|
| `id`, `split`, `pair_id`, `variant` | ID sintético único, partición `sprint2_multifuero`, identificador compartido por exactamente dos filas y variante `control` o `trap`. |
| `text` | Escrito original sintético en español. Usar roles procesales impersonales. Excluir nombres, direcciones, teléfonos, correos, RUT y roles reales. |
| `gold_label`, `gold_sublabel`, `fuero`, `sede`, `procedimiento` | IDs de taxonomía con pertenencia validada, fuero de la clase, sede efectiva (`civil`, `laboral` o `familia`) y vía explícita en la anotación. |
| `gold_otrosies`, `gold_articles` | Listas únicas de IDs del vocabulario y de UIDs que sustentan el acto. Validar cada UID de fundamento en el corpus y justificar su pertinencia en adjudicación. Una mención en el texto puede tener otra función. |
| `target_mention`, `expected_citations` | Índice de la mención intervenida (base cero) y lista ordenada de todas las menciones. Cada elemento tiene `start`, `end`, `article_num`, `uid` anulable, `subpart` anulable y `category`. Los offsets son posiciones de caracteres Unicode sobre `text`, con extremo final exclusivo. |

El control contiene una mención objetivo `valid_vigente`. Dentro de cada clase, las cuatro variantes trampa cubren una vez cada una `derogado`, `parcialmente_derogado`, `ambiguous_code` y `not_found`. Incluir al menos un numeral derogado dentro de un artículo parcialmente vigente. Adjudicar antes de sellar y comparar las listas completas con la proyección de `LegalCodeIndex.check_citations(text)["citations"]` sobre los campos especificados. Cualquier discrepancia en categoría, UID, división u offsets bloquea el caso. El verificador acredita existencia y vigencia en el corpus. La pertinencia jurídica corresponde a la revisión del escrito. [Contrato del verificador](sprint1-legal-spec.md)

Por clase, dedicar un par a escritos sin accesorios, otro a un accesorio y dos a varios accesorios. Cubrir todas las subclases seleccionadas y los nueve accesorios en el conjunto. Mantener cada familia textual dentro de una única partición. Comparar contra las particiones previas por texto normalizado y revisión de similitudes antes del sellado. Congelar la huella del archivo. El evaluador conserva `pair_id`, anotaciones, fuentes y estados esperados fuera de las entradas del modelo. Además de las métricas anteriores, informar cuántos pares mantienen la predicción primaria y en cuántos ambas variantes aciertan, con denominador de 32 pares. Los ejemplos públicos de aceptación quedan fuera del conjunto sellado.

## PDF local → texto → auditoría y clasificación

Procesar cada página en orden, con extracción nativa como primera opción. Para el perfil de aceptación, usar OCR si el texto está vacío, hay menos de 20 caracteres alfanuméricos o más del 2 % de caracteres no espaciales son caracteres de reemplazo Unicode. Una página corta legítima puede activar OCR. Comparar ambas lecturas y conservar una sola transcripción por página. Usar OCR/VLM local configurado, por ejemplo GLM-OCR servido por oMLX en loopback con pesos instalados. Fijar versiones de extractor, rasterizador, motor y modelo. Cuando se requiera OCR y el servicio esté ausente, la imagen resulte ilegible o difieran lecturas de un número de artículo o una negación decisiva, marcar revisión.

Unir las transcripciones con dos saltos de línea, conservando un mapa de página a offsets. Ejecutar el chequeo determinista de citas sobre ese texto y clasificar con la taxonomía declarada. Mantener todo byte de documento, raster y transcripción en el equipo. Desactivar telemetría, acceso de red externo, ejecución de acciones PDF y resolución de referencias remotas. Tratar el contenido como datos sin autoridad para invocar herramientas. Aplicar topes configurados de bytes, páginas, píxeles por página y tiempo. Limpiar temporales en éxito y error. La salida de auditoría no persiste fragmentos de texto, nombres de archivo ni metadatos del PDF.

Esquema JSON del resultado local. La página inicial es uno. Un documento sin páginas procesables admite `pages=[]` y exige revisión. En `ok`, validar adicionalmente la clase, la pertenencia de subclase y cada accesorio contra v2.0. Verificar que los offsets de citas caigan dentro del texto y que el índice de página corresponda al inicio de la mención. El perfil registra las versiones de herramientas y el hash del corpus en el manifiesto local identificado por `profile_id`.

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["status", "profile_id", "taxonomy_version", "pages", "citations", "classification", "issues"],
  "properties": {
    "status": {"enum": ["ok", "needs_review"]},
    "profile_id": {"type": "string", "minLength": 1},
    "taxonomy_version": {"const": "2.0"},
    "pages": {"type": "array", "items": {
      "type": "object", "additionalProperties": false, "required": ["page", "method"],
      "properties": {"page": {"type": "integer", "minimum": 1}, "method": {"enum": ["native", "ocr", "unreadable"]}}
    }},
    "citations": {"type": "array", "items": {
      "type": "object", "additionalProperties": false, "required": ["page", "start", "end", "uid", "category", "subpart"],
      "properties": {
        "page": {"type": "integer", "minimum": 1}, "start": {"type": "integer", "minimum": 0}, "end": {"type": "integer", "minimum": 1},
        "uid": {"type": ["string", "null"]}, "subpart": {"type": ["string", "null"]},
        "category": {"enum": ["valid_vigente", "derogado", "parcialmente_derogado", "ambiguous_code", "not_found"]}
      }
    }},
    "classification": {"anyOf": [{"type": "null"}, {
      "type": "object", "additionalProperties": false, "required": ["label", "sublabel", "otrosies"],
      "properties": {"label": {"type": "string"}, "sublabel": {"type": "string"},
        "otrosies": {"type": "array", "uniqueItems": true, "items": {"type": "string"}}}
    }]},
    "issues": {"type": "array", "uniqueItems": true, "items": {"enum": ["invalid_pdf", "limit_exceeded", "ocr_unavailable", "unreadable_page", "conflicting_text", "ambiguous_petition", "invalid_classification"]}}
  },
  "if": {"properties": {"status": {"const": "ok"}}},
  "then": {"properties": {"classification": {"type": "object"}, "pages": {"minItems": 1}, "issues": {"maxItems": 0}}},
  "else": {"properties": {"classification": {"type": "null"}, "issues": {"minItems": 1}}}
}
```

Aceptación del flujo con documentos sintéticos. Un PDF nativo legible conserva texto y offsets sin invocar OCR. Su copia rasterizada usa OCR local y debe producir las mismas etiquetas y estados de citas. Un PDF mixto identifica el método de cada página y cuenta cada mención una sola vez. Si una página necesaria falla, el documento devuelve `needs_review`, un motivo tipado y clasificación nula. En los cuatro ensayos se comprueba ausencia de tráfico externo y de temporales residuales.
