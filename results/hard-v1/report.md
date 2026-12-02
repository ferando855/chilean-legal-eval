# Benchmark: Clasificación de Escritos Judiciales Chilenos (oMLX Local)

- **Run ID:** `hard-v1` · **Dataset:** `data/dataset/hard_normative.jsonl` (N=36) · **Dense index:** `embeddinggemma-2-oQ4e`

## 1. Resultados principales por modelo y condición

| Modelo | Condición | Macro-F1 (IC95%) | Acc Global | Acc Subclase | Acc Estándar | Acc Frontera | Schema OK | Latencia p50 / p95 (ms) | tok/s | Recall@k / Tools |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | `A_closed` | **88.5%** (77.5–97.1) | 88.9% | 75.0% | — | 88.9% | 100.0% | 15465 / 27991 | 33.3 | — |
| `Inkling-2-Mini-oQ6e-mtp` | `B1_rag` | **100.0%** (100.0–100.0) | 100.0% | 100.0% | — | 100.0% | 100.0% | 12983 / 50886 | 21.5 | R=95.8% |
| `Inkling-2-Mini-oQ6e-mtp` | `B2_tools` | **100.0%** (100.0–100.0) | 100.0% | 100.0% | — | 100.0% | 100.0% | 13505 / 32468 | 25.1 | 1.86 calls (R=94.4%) |
| `Inkling-2-Mini-oQ6e-mtp` | `B_oracle` | **100.0%** (100.0–100.0) | 100.0% | 100.0% | — | 100.0% | 100.0% | 8276 / 12811 | 29.2 | R=100.0% |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_closed` | **78.1%** (63.3–88.9) | 77.8% | 55.6% | — | 77.8% | 97.2% | 3047 / 4282 | 45.0 | — |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B1_rag` | **94.3%** (86.0–100.0) | 94.4% | 80.6% | — | 94.4% | 100.0% | 9785 / 12071 | 15.0 | R=95.8% |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B2_tools` | **88.0%** (76.7–97.1) | 88.9% | 58.3% | — | 88.9% | 97.2% | 18507 / 104272 | 8.2 | 0.42 calls (R=16.7%) |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B_oracle` | **94.3%** (86.0–100.0) | 94.4% | 80.6% | — | 94.4% | 100.0% | 9271 / 11440 | 15.1 | R=100.0% |
| `Qwen3.8-27B-oQ4e-mtp` | `A_closed` | **85.2%** (72.1–94.3) | 86.1% | 66.7% | — | 86.1% | 100.0% | 5307 / 7448 | 25.8 | — |
| `Qwen3.8-27B-oQ4e-mtp` | `B1_rag` | **97.1%** (88.9–100.0) | 97.2% | 91.7% | — | 97.2% | 100.0% | 8107 / 13487 | 17.2 | R=95.8% |
| `Qwen3.8-27B-oQ4e-mtp` | `B2_tools` | **97.1%** (88.9–100.0) | 97.2% | 97.2% | — | 97.2% | 100.0% | 32293 / 59647 | 11.3 | 3.39 calls (R=98.6%) |
| `Qwen3.8-27B-oQ4e-mtp` | `B_oracle` | **97.1%** (88.9–100.0) | 97.2% | 91.7% | — | 97.2% | 100.0% | 22114 / 32227 | 5.8 | R=100.0% |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_closed` | **91.5%** (81.9–97.1) | 91.7% | 77.8% | — | 91.7% | 100.0% | 11312 / 19066 | 11.8 | — |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B1_rag` | **97.1%** (88.9–100.0) | 97.2% | 86.1% | — | 97.2% | 100.0% | 14972 / 26671 | 8.8 | R=95.8% |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B2_tools` | **97.1%** (88.9–100.0) | 97.2% | 88.9% | — | 97.2% | 100.0% | 33839 / 54105 | 7.3 | 2.67 calls (R=97.2%) |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B_oracle` | **97.1%** (88.9–100.0) | 97.2% | 86.1% | — | 97.2% | 100.0% | 13836 / 17543 | 9.0 | R=100.0% |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_closed` | **88.2%** (78.3–97.1) | 88.9% | 63.9% | — | 88.9% | 100.0% | 3095 / 4687 | 38.4 | — |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B1_rag` | **94.3%** (86.0–100.0) | 94.4% | 86.1% | — | 94.4% | 100.0% | 4532 / 5461 | 27.0 | R=95.8% |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B2_tools` | **85.5%** (73.6–94.3) | 86.1% | 58.3% | — | 86.1% | 100.0% | 4105 / 20639 | 30.6 | 0.00 calls (R=0.0%) |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B_oracle` | **97.1%** (88.9–100.0) | 97.2% | 88.9% | — | 97.2% | 100.0% | 7607 / 10423 | 15.7 | R=100.0% |

## 2. Impacto pareado A (Closed-book) → B (Code-augmented) y test de McNemar

| Modelo | Comparación | Helped / Hurt (N1) | Δ Acc N1 | p (N1) | Helped / Hurt (Subclase) | Δ Subclase | p (Subclase) | Neto Estándar / Frontera |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B1_rag` | +4 / -0 (+4) | +11.1 pp | 0.1250 | +9 / -0 (+9) | +25.0 pp | 0.0039 ** | +0 / +4 |
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B2_tools` | +4 / -0 (+4) | +11.1 pp | 0.1250 | +9 / -0 (+9) | +25.0 pp | 0.0039 ** | +0 / +4 |
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B_oracle` | +4 / -0 (+4) | +11.1 pp | 0.1250 | +9 / -0 (+9) | +25.0 pp | 0.0039 ** | +0 / +4 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B1_rag` | +6 / -0 (+6) | +16.7 pp | 0.0312 * | +11 / -2 (+9) | +25.0 pp | 0.0225 * | +0 / +6 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B2_tools` | +4 / -0 (+4) | +11.1 pp | 0.1250 | +3 / -2 (+1) | +2.8 pp | 1.0000 | +0 / +4 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B_oracle` | +7 / -1 (+6) | +16.7 pp | 0.0703 | +12 / -3 (+9) | +25.0 pp | 0.0352 * | +0 / +6 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B1_rag` | +5 / -1 (+4) | +11.1 pp | 0.2188 | +10 / -1 (+9) | +25.0 pp | 0.0117 * | +0 / +4 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B2_tools` | +5 / -1 (+4) | +11.1 pp | 0.2188 | +12 / -1 (+11) | +30.6 pp | 0.0034 ** | +0 / +4 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B_oracle` | +5 / -1 (+4) | +11.1 pp | 0.2188 | +10 / -1 (+9) | +25.0 pp | 0.0117 * | +0 / +4 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B1_rag` | +2 / -0 (+2) | +5.6 pp | 0.5000 | +6 / -3 (+3) | +8.3 pp | 0.5078 | +0 / +2 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B2_tools` | +2 / -0 (+2) | +5.6 pp | 0.5000 | +6 / -2 (+4) | +11.1 pp | 0.2891 | +0 / +2 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B_oracle` | +2 / -0 (+2) | +5.6 pp | 0.5000 | +6 / -3 (+3) | +8.3 pp | 0.5078 | +0 / +2 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B1_rag` | +3 / -1 (+2) | +5.6 pp | 0.6250 | +10 / -2 (+8) | +22.2 pp | 0.0386 * | +0 / +2 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B2_tools` | +0 / -1 (-1) | -2.8 pp | 1.0000 | +0 / -2 (-2) | -5.6 pp | 0.5000 | +0 / -1 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B_oracle` | +3 / -0 (+3) | +8.3 pp | 0.2500 | +10 / -1 (+9) | +25.0 pp | 0.0117 * | +0 / +3 |

## 3. Análisis cualitativo de transiciones (dónde leer los códigos ayuda vs. confunde)

### `Inkling-2-Mini-oQ6e-mtp`
- **`A_vs_B1_rag`** (+4 / -0):
  - *Helped:* `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287', 'CPC:435']); `H06-02` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:304', 'CPC:303', 'CPC:234']); `H07-01` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/otra_ejecutiva` (gold `oposicion_excepciones_ejecutivo/otra_ejecutiva`, norm=['CPC:465', 'CPC:464', 'CPC:904']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515', 'CPC:906'])
- **`A_vs_B2_tools`** (+4 / -0):
  - *Helped:* `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287']); `H06-02` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:304', 'CPC:305', 'CPC:303']); `H07-01` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/otra_ejecutiva` (gold `oposicion_excepciones_ejecutivo/otra_ejecutiva`, norm=['CPC:464']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515'])
- **`A_vs_B_oracle`** (+4 / -0):
  - *Helped:* `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287']); `H06-02` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303', 'CPC:304']); `H07-01` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/otra_ejecutiva` (gold `oposicion_excepciones_ejecutivo/otra_ejecutiva`, norm=['CPC:464', 'CPC:465']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515'])

### `Qwen3.6-35B-A3B-oQ6e-mtp`
- **`A_vs_B1_rag`** (+6 / -0):
  - *Helped:* `H02-02` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:532', 'CPC:530', 'CPC:434']); `H05-03` [borderline]: A=`recurso_ordinario/apelacion` → B=`contestacion_defensa_fondo/excepcion_anomala` (gold `contestacion_defensa_fondo/excepcion_anomala`, norm=['CPC:310', 'CC:1568', 'CPC:305']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/contestacion` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515', 'CPC:906']); `H09-02` [borderline]: A=`recurso_ordinario/reposicion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:149', 'CPC:150'])
- **`A_vs_B2_tools`** (+4 / -0):
  - *Helped:* `H02-02` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:532', 'CPC:434']); `H05-03` [borderline]: A=`recurso_ordinario/apelacion` → B=`contestacion_defensa_fondo/contestacion` (gold `contestacion_defensa_fondo/excepcion_anomala`, norm=[]); `H07-03` [borderline]: A=`contestacion_defensa_fondo/contestacion` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515']); `H11-01` [borderline]: A=`recurso_extraordinario/casacion_forma` → B=`recurso_ordinario/apelacion` (gold `recurso_ordinario/hecho`, norm=[])
- **`A_vs_B_oracle`** (+7 / -1):
  - *Helped:* `H02-02` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:532']); `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287']); `H05-03` [borderline]: A=`recurso_ordinario/apelacion` → B=`contestacion_defensa_fondo/excepcion_anomala` (gold `contestacion_defensa_fondo/excepcion_anomala`, norm=['CPC:310', 'CC:1568']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/contestacion` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515'])
  - *Hurt:* `H03-03` [borderline]: A=`gestion_preparatoria/notificacion_protesto_o_titulo` → B=`medida_prejudicial_o_precautoria/prejudicial_probatoria` (gold `gestion_preparatoria/notificacion_protesto_o_titulo`, norm=['CPC:438', 'CPC:439'])

### `Qwen3.8-27B-oQ4e-mtp`
- **`A_vs_B1_rag`** (+5 / -1):
  - *Helped:* `H02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:532', 'CPC:530', 'CPC:434']); `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287', 'CPC:435']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515', 'CPC:906']); `H09-02` [borderline]: A=`recurso_ordinario/apelacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:149', 'CPC:150'])
  - *Hurt:* `H03-03` [borderline]: A=`gestion_preparatoria/notificacion_protesto_o_titulo` → B=`demanda_ejecutiva/obligacion_dar` (gold `gestion_preparatoria/notificacion_protesto_o_titulo`, norm=['CPC:438', 'CPC:761', 'CPC:486'])
- **`A_vs_B2_tools`** (+5 / -1):
  - *Helped:* `H02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:532', 'CPC:434']); `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515']); `H09-02` [borderline]: A=`recurso_ordinario/apelacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:149', 'CPC:150'])
  - *Hurt:* `H06-02` [borderline]: A=`excepcion_dilatoria/otra_dilatoria` → B=`contestacion_defensa_fondo/excepcion_anomala` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:304', 'CPC:303', 'CPC:305'])
- **`A_vs_B_oracle`** (+5 / -1):
  - *Helped:* `H02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:532']); `H04-01` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:287']); `H07-03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`oposicion_excepciones_ejecutivo/prescripcion_ejecutiva` (gold `oposicion_excepciones_ejecutivo/prescripcion_ejecutiva`, norm=['CPC:464', 'CC:2515']); `H09-02` [borderline]: A=`recurso_ordinario/apelacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150'])
  - *Hurt:* `H03-03` [borderline]: A=`gestion_preparatoria/notificacion_protesto_o_titulo` → B=`demanda_ejecutiva/obligacion_dar` (gold `gestion_preparatoria/notificacion_protesto_o_titulo`, norm=['CPC:438', 'CPC:439'])

### `Qwen3.8-Flash-Next-oQ4e-mtp`
- **`A_vs_B1_rag`** (+2 / -0):
  - *Helped:* `H01-01` [borderline]: A=`incidente_termino_anormal/abandono_procedimiento` → B=`demanda_declarativa/sumaria` (gold `demanda_declarativa/sumaria`, norm=['CPC:680', 'CC:2515', 'CPC:435']); `H09-03` [borderline]: A=`contestacion_defensa_fondo/contestacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:151', 'CPC:314', 'CPC:316'])
- **`A_vs_B2_tools`** (+2 / -0):
  - *Helped:* `H01-01` [borderline]: A=`incidente_termino_anormal/abandono_procedimiento` → B=`demanda_declarativa/sumaria` (gold `demanda_declarativa/sumaria`, norm=['CPC:680', 'CC:2515', 'CPC:467']); `H09-03` [borderline]: A=`contestacion_defensa_fondo/contestacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:151', 'CPC:150', 'CPC:152'])
- **`A_vs_B_oracle`** (+2 / -0):
  - *Helped:* `H01-01` [borderline]: A=`incidente_termino_anormal/abandono_procedimiento` → B=`demanda_declarativa/sumaria` (gold `demanda_declarativa/sumaria`, norm=['CPC:680', 'CC:2515']); `H09-03` [borderline]: A=`contestacion_defensa_fondo/contestacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:151'])

### `gemma-4-26B-A4B-it-oQ6e-mtp`
- **`A_vs_B1_rag`** (+3 / -1):
  - *Helped:* `H09-02` [borderline]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:149', 'CPC:150']); `H09-03` [borderline]: A=`medida_prejudicial_o_precautoria/precautoria` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:151', 'CPC:314', 'CPC:316']); `H12-02` [borderline]: A=`incidente_termino_anormal/abandono_procedimiento` → B=`recurso_extraordinario/queja` (gold `recurso_extraordinario/queja`, norm=['COT:548', 'COT:545', 'COT:575'])
  - *Hurt:* `H06-02` [borderline]: A=`excepcion_dilatoria/otra_dilatoria` → B=`contestacion_defensa_fondo/excepcion_anomala` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:304', 'CPC:303', 'CPC:234'])
- **`A_vs_B2_tools`** (+0 / -1):
  - *Hurt:* `H06-02` [borderline]: A=`excepcion_dilatoria/otra_dilatoria` → B=`contestacion_defensa_fondo/excepcion_anomala` (gold `excepcion_dilatoria/otra_dilatoria`, norm=[])
- **`A_vs_B_oracle`** (+3 / -0):
  - *Helped:* `H09-02` [borderline]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150']); `H09-03` [borderline]: A=`medida_prejudicial_o_precautoria/precautoria` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:151']); `H12-02` [borderline]: A=`incidente_termino_anormal/abandono_procedimiento` → B=`recurso_extraordinario/queja` (gold `recurso_extraordinario/queja`, norm=['COT:545', 'COT:548'])

## 4. Top confusiones y tasa de alucinación de citas

- `Inkling-2-Mini-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 66 citas) · confusiones: `oposicion_excepciones_ejecutivo`→`contestacion_defensa_fondo` (2), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `Inkling-2-Mini-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 69 citas) · confusiones: ninguna
- `Inkling-2-Mini-oQ6e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 69 citas) · confusiones: ninguna
- `Inkling-2-Mini-oQ6e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 65 citas) · confusiones: ninguna
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 66 citas) · confusiones: `demanda_ejecutiva`→`gestion_preparatoria` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `contestacion_defensa_fondo`→`recurso_ordinario` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 68 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 68 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1), `incidente_termino_anormal`→`demanda_declarativa` (1), `incidente_termino_anormal`→`gestion_preparatoria` (1)
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 67 citas) · confusiones: `gestion_preparatoria`→`medida_prejudicial_o_precautoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `A_closed`: citas alucinadas=0.0% (de 66 citas) · confusiones: `demanda_ejecutiva`→`demanda_declarativa` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `oposicion_excepciones_ejecutivo`→`contestacion_defensa_fondo` (1), `incidente_termino_anormal`→`contestacion_defensa_fondo` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 64 citas) · confusiones: `gestion_preparatoria`→`demanda_ejecutiva` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 68 citas) · confusiones: `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 66 citas) · confusiones: `gestion_preparatoria`→`demanda_ejecutiva` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `A_closed`: citas alucinadas=0.0% (de 66 citas) · confusiones: `demanda_declarativa`→`incidente_termino_anormal` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `incidente_termino_anormal`→`contestacion_defensa_fondo` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 67 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 68 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 65 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 65 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `incidente_termino_anormal`→`medida_prejudicial_o_precautoria` (1), `incidente_termino_anormal`→`incidente_nulidad_procesal` (1), `recurso_extraordinario`→`incidente_termino_anormal` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 63 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 65 citas) · confusiones: `incidente_termino_anormal`→`incidente_nulidad_procesal` (2), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1), `recurso_extraordinario`→`incidente_termino_anormal` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 63 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
