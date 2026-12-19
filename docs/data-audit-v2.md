# Auditoría determinista de datasets — suite `legacy`

Generado por `scripts/audit_datasets.py`. Los splits congelados no se modifican: las erratas se documentan aquí y se corrigen sólo en versiones nuevas.

## Resumen

| Dataset | N | chars (mín/med/máx) | sin citas | etiquetas | críticos | advertencias |
|---|---:|---|---:|---:|---:|---:|
| `dev` | 24 | 689/832/1245 | 0 (0%) | 12 | 0 | 4 |
| `test` | 120 | 659/772/1098 | 0 (0%) | 12 | 0 | 37 |
| `hard_normative` | 36 | 448/500/582 | 0 (0%) | 12 | 0 | 9 |
| `v2_expanded` | 72 | 352/430/588 | 0 (0%) | 12 | 0 | 3 |
| `sprint2_multifuero` | 64 | 560/856/1085 | 0 (0%) | 8 | 0 | 8 |

**Hallazgos críticos:** 0 · **advertencias:** 61 · **informativos:** 35

## Fugas de dígitos en taxonomías

- `configs/taxonomy.yaml`: sin fugas
- `configs/taxonomy_v2.yaml`: sin fugas

## Casi-duplicados (Jaccard de 5-gramas ≥ 0,80)

- Entre splits distintos: **0**
- Dentro de un mismo split (excluye pares control/trampa declarados): **0**

## Erratas confirmadas (registro `data/dataset/errata.yaml`)

| Dataset | ID | Tipo | Detalle | Corrección propuesta |
|---|---|---|---|---|
| `test` | `C01-B06` | `gold_article_derogado` | gold_articles incluye CC:945, íntegramente derogado. La nota BCN al N° 9 de CPC:680 remite al artículo 56 del Código de Aguas para el cegamiento de pozos. | gold_articles: [CPC:680, C_AGUAS:56] |
| `hard_normative` | `H01-03` | `gold_article_derogado` | Mismo patrón que test:C01-B06. El texto invoca CC:945 (derogado) y el oro lo conserva. Si el ítem pretende evaluar la detección de la cita derogada, el oro debe registrar la alerta y no la norma derogada como fundamento. | gold_articles: [CPC:680, C_AGUAS:56]; alerta esperada: derogado (CC:945) |
| `test` | `C09-B02` | `inexistent_subpart` | El texto cita «artículos 148 inciso segundo, 149 y 150» del CPC. CPC:148 tiene un solo inciso en la versión BCN indexada; la regla de desistimiento tras la notificación está en ese mismo inciso único. | citar «artículo 148» sin inciso |
| `*` | `*` | `parser_limitation` | 46 menciones sin cuerpo legal explícito en su párrafo («artículo 464», «art. 772») se auditan como ambiguous_code porque el verificador acota el contexto al párrafo. No son erratas jurídicas: el cuerpo legal surge del contexto del escrito. | — |
| `sprint2_multifuero` | `S2-02-04-trap` | `corpus_drift` | La trampa citaba «artículo 8 de la Ley 17.322» como not_found porque esa ley no estaba en el corpus Sprint 2. El corpus v3 incorpora LEY_17322 y su artículo 8 está vigente, así que la cita ya no es una trampa. El JSONL sellado no cambia: el runner aplica esta corrección al cargar el split con este corpus y saca el par de las métricas pareadas. | expected_citations[0]: valid_vigente LEY_17322:8; par excluido de métricas control/trampa |

## Hallazgos por dataset

### `dev`

SHA-256 `ba375ee6bc21878762905ab81a80b77ab2203b03b3bd574a611f341c10eac2ea`

- Categorías de citas en el texto: `{"valid_vigente": 70, "ambiguous_code": 4}`
- Estado de `gold_articles`: `{"vigente": 55}`
- Fueros/sedes: `{"n/a": 24}`

| Severidad | Chequeo | ID | Detalle |
|---|---|---|---|
| warning | `text_citation_ambiguous_code` | `C02-S01` | «artículo 434 N° 4» → sin cuerpo legal N° 4: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C07-B01` | «artículo 464» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C08-S01` | «art. 44» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C12-B01` | «art. 772» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| info | `pii_address` | `C01-B01` | «calle Huérfanos N° 1117» |
| info | `pii_address` | `C01-S01` | «Av. Apoquindo N° 4100» |
| info | `pii_address` | `C01-S01` | «oficina 802» |
| info | `pii_address` | `C01-S01` | «Av. Vicuña Mackenna N° 2340» |
| info | `pii_address` | `C02-S01` | «calle Bandera N° 200» |
| info | `pii_address` | `C03-S01` | «calle Agustinas N° 1022» |

### `test`

SHA-256 `9dfb4ce39301e1562772bf873a608d5489c51859c2cf1f7314f172100d6f2a93`

- Categorías de citas en el texto: `{"valid_vigente": 309, "ambiguous_code": 28, "derogado": 1, "not_found": 1}`
- Estado de `gold_articles`: `{"vigente": 235, "parcialmente_derogado": 7, "derogado": 1}`
- Fueros/sedes: `{"n/a": 120}`

| Severidad | Chequeo | ID | Detalle |
|---|---|---|---|
| warning | `gold_article_not_vigente` | `C01-B02` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C01-B04` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C01-B06` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C01-B06` | CC:945 figura derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C01-S03` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C01-S04` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C01-S06` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `C10-S06` | COT:50 figura parcialmente_derogado en el corpus BCN. |
| warning | `text_citation_ambiguous_code` | `C01-B02` | «artículo 680» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C01-B05` | «art. 254» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C02-B05` | «artículo 544» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C02-B06` | «artículos 434 N° 2, 437 y 441» → sin cuerpo legal N° 2: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C02-B06` | «artículos 434 N° 2, 437 y 441» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C02-B06` | «artículos 434 N° 2, 437 y 441» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C03-B06` | «artículo 435» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C04-B05` | «art. 274» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C06-B06` | «artículo 304» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C06-B06` | «art. 303 y ss.» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C07-B03` | «artículo 465» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C07-B03` | «artículo 464 N° 14» → sin cuerpo legal N° 14: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C07-B04` | «artículo 434» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C07-B06` | «artículo 465» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C08-B04` | «artículo 80» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C08-B06` | «inciso final del artículo 84» → sin cuerpo legal inciso final: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C09-B03` | «artículo 464» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C09-B04` | «artículo 154» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C09-B06` | «artículo 83» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C09-S02` | «art. 7° inc. 2°» → sin cuerpo legal inc. 2°: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C09-S06` | «artículo 150» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C10-B06` | «artículo 112» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C11-B04` | «inciso segundo del artículo 201» → sin cuerpo legal inciso segundo: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C11-B05` | «artículo 188» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C11-B06` | «artículo 196» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C12-B03` | «artículo 768» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C12-B04` | «numeral 9° del artículo 768» → sin cuerpo legal numeral 9°: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `C12-B06` | «artículo 772» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_not_found` | `C09-B02` | «artículos 148 inciso segundo, 149 y 150 del Código de Procedimiento Civil» → CPC:148 inciso segundo: División ausente del artículo indexado. |
| info | `pii_address` | `C01-B02` | «Av. Libertad N° 1050» |
| info | `pii_address` | `C01-B03` | «Av. Argentina N° 1420» |
| info | `pii_address` | `C01-B04` | «calle Varas N° 510» |
| info | `pii_address` | `C01-B05` | «Av. Millán N° 330» |
| info | `pii_address` | `C01-S02` | «calle Blanco N° 915» |
| info | `pii_address` | `C01-S02` | «Av. España N° 1820» |
| info | `pii_address` | `C01-S03` | «camino público indispensable para su explotación» |
| info | `pii_address` | `C01-S05` | «Av. Balmaceda N° 1550» |
| info | `pii_address` | `C01-S05` | «Pasaje Los Aromos N° 212» |
| info | `pii_address` | `C01-S06` | «Av. Alemania N° 780» |
| info | `pii_address` | `C02-B03` | «calle Prat N° 420» |
| info | `pii_address` | `C02-B04` | «calle Picarte N° 412» |
| info | `pii_address` | `C02-B05` | «Av. Providencia N° 1650» |
| info | `pii_address` | `C02-B06` | «calle 18 de Septiembre N° 520» |
| info | `pii_address` | `C02-S02` | «calle Colo» |
| info | `pii_address` | `C02-S03` | «departamento 402» |
| info | `pii_address` | `C02-S04` | «calle Claro Solar N° 835» |
| info | `pii_address` | `C02-S05` | «calle Arlegui N° 440» |
| info | `pii_address` | `C03-B02` | «calle Bulnes N° 510» |
| info | `pii_address` | `C03-B04` | «calle Cordovez N° 390» |
| info | `pii_address` | `C03-B06` | «calle Urmeneta N° 305» |
| info | `pii_address` | `C03-S02` | «calle Prat N° 827» |
| info | `pii_address` | `C03-S03` | «calle Barros Arana N° 780» |
| info | `pii_address` | `C04-S03` | «Av. Errázuriz N° 1120» |
| info | `pii_address` | `C04-S05` | «calle Prat N° 650» |
| info | `text_citation_derogado` | `C01-B06` | «artículo 945 del Código Civil» → CC:945 |

### `hard_normative`

SHA-256 `8a82560730dee5e31f0ca4a4296a2548252fc3c633ebe630f55f3c742269138e`

- Categorías de citas en el texto: `{"valid_vigente": 103, "derogado": 1, "ambiguous_code": 6}`
- Estado de `gold_articles`: `{"parcialmente_derogado": 2, "vigente": 62, "derogado": 1}`
- Fueros/sedes: `{"n/a": 36}`

| Severidad | Chequeo | ID | Detalle |
|---|---|---|---|
| warning | `gold_article_not_vigente` | `H01-01` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `H01-03` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `H01-03` | CC:945 figura derogado en el corpus BCN. |
| warning | `text_citation_ambiguous_code` | `H02-03` | «artículo 544» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `H04-03` | «artículo 290 N° 4» → sin cuerpo legal N° 4: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `H06-02` | «artículo 304» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `H07-02` | «artículo 465» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `H11-02` | «inciso segundo del artículo 201» → sin cuerpo legal inciso segundo: La mención carece de un cuerpo legal inequívoco. |
| warning | `text_citation_ambiguous_code` | `H12-02` | «art. 548» → sin cuerpo legal : La mención carece de un cuerpo legal inequívoco. |
| info | `pii_address` | `H01-02` | «calle Condell N° 810» |
| info | `text_citation_derogado` | `H01-03` | «artículo 945 del Código Civil» → CC:945 |

### `v2_expanded`

SHA-256 `3c205a1549ce09d05ea9ffdc2776d90693f8bb42356a72dbfd9bd1702c164d35`

- Categorías de citas en el texto: `{"valid_vigente": 120}`
- Estado de `gold_articles`: `{"vigente": 93, "parcialmente_derogado": 3}`
- Fueros/sedes: `{"n/a": 72}`

| Severidad | Chequeo | ID | Detalle |
|---|---|---|---|
| warning | `gold_article_not_vigente` | `V2-C01-02` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `V2-C01-04` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `V2-C01-05` | CPC:680 figura parcialmente_derogado en el corpus BCN. |

### `sprint2_multifuero`

SHA-256 `f6babeeaee2a0c10d3708ac182b9307e67e2375659756c41a3da8b6049b056c9`

- Categorías de citas en el texto: `{"valid_vigente": 77, "derogado": 8, "not_found": 7, "ambiguous_code": 8, "parcialmente_derogado": 8}`
- Estado de `gold_articles`: `{"vigente": 118, "parcialmente_derogado": 8}`
- Fueros/sedes: `{"civil": 40, "familia": 8, "laboral": 8, "procesal_transversal": 8}`

| Severidad | Chequeo | ID | Detalle |
|---|---|---|---|
| warning | `gold_article_not_vigente` | `S2-02-01-control` | C_TRAB:44 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-02-01-trap` | C_TRAB:44 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-05-01-control` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-05-01-trap` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-05-03-control` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-05-03-trap` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-07-03-control` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| warning | `gold_article_not_vigente` | `S2-07-03-trap` | CPC:680 figura parcialmente_derogado en el corpus BCN. |
| info | `corpus_drift_errata_applied` | `S2-02-04-trap` | Oro de citas corregido en memoria por deriva del corpus (data/dataset/errata.yaml). |

