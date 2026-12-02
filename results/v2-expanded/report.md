# Benchmark: Clasificación de Escritos Judiciales Chilenos (oMLX Local)

- **Run ID:** `v2-expanded` · **Dataset:** `data/dataset/v2_expanded.jsonl` (N=72) · **Dense index:** `embeddinggemma-2-oQ4e`

## 1. Resultados principales por modelo y condición

| Modelo | Condición | Macro-F1 (IC95%) | Acc Global | Acc Subclase | Acc Estándar | Acc Frontera | Schema OK | Latencia p50 / p95 (ms) | tok/s | Recall@k / Tools |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | `A_closed` | **98.6%** (95.6–100.0) | 98.6% | 90.3% | — | 100.0% | 100.0% | 16648 / 42263 | 25.9 | — |
| `Inkling-2-Mini-oQ6e-mtp` | `B1_rag` | **100.0%** (100.0–100.0) | 100.0% | 98.6% | — | 100.0% | 100.0% | 17826 / 32660 | 15.7 | R=100.0% |
| `Inkling-2-Mini-oQ6e-mtp` | `B2_tools` | **100.0%** (100.0–100.0) | 100.0% | 98.6% | — | 100.0% | 100.0% | 12153 / 25119 | 25.8 | 1.53 calls (R=98.6%) |
| `Inkling-2-Mini-oQ6e-mtp` | `B_oracle` | **100.0%** (100.0–100.0) | 100.0% | 98.6% | — | 100.0% | 100.0% | 10477 / 22602 | 26.2 | R=100.0% |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_closed` | **90.0%** (81.9–95.8) | 90.3% | 73.6% | — | 87.5% | 100.0% | 3285 / 4707 | 42.3 | — |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B1_rag` | **98.6%** (95.6–100.0) | 98.6% | 91.7% | — | 100.0% | 100.0% | 3631 / 4638 | 38.1 | R=100.0% |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B2_tools` | **100.0%** (100.0–100.0) | 100.0% | 84.7% | — | 100.0% | 100.0% | 4890 / 7720 | 43.6 | 1.99 calls (R=99.3%) |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B_oracle` | **97.2%** (92.7–100.0) | 97.2% | 91.7% | — | 95.8% | 100.0% | 4472 / 6061 | 29.9 | R=100.0% |
| `Qwen3.8-27B-oQ4e-mtp` | `A_closed` | **97.2%** (92.7–100.0) | 97.2% | 87.5% | — | 100.0% | 100.0% | 7172 / 14666 | 18.3 | — |
| `Qwen3.8-27B-oQ4e-mtp` | `B1_rag` | **98.6%** (95.6–100.0) | 98.6% | 97.2% | — | 100.0% | 100.0% | 14914 / 33408 | 9.3 | R=100.0% |
| `Qwen3.8-27B-oQ4e-mtp` | `B2_tools` | **100.0%** (100.0–100.0) | 100.0% | 98.6% | — | 100.0% | 100.0% | 23562 / 33867 | 15.3 | 3.01 calls (R=100.0%) |
| `Qwen3.8-27B-oQ4e-mtp` | `B_oracle` | **98.6%** (95.6–100.0) | 98.6% | 98.6% | — | 100.0% | 100.0% | 8956 / 11435 | 14.6 | R=100.0% |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_closed` | **95.9%** (90.9–100.0) | 95.8% | 86.1% | — | 95.8% | 100.0% | 8964 / 20848 | 13.7 | — |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B1_rag` | **98.6%** (95.6–100.0) | 98.6% | 95.8% | — | 100.0% | 100.0% | 24266 / 70744 | 5.3 | R=100.0% |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B2_tools` | **100.0%** (100.0–100.0) | 100.0% | 98.6% | — | 100.0% | 100.0% | 39049 / 85789 | 7.8 | 3.12 calls (R=100.0%) |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B_oracle` | **98.6%** (95.6–100.0) | 98.6% | 95.8% | — | 100.0% | 100.0% | 4006 / 5134 | 31.1 | R=100.0% |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_closed` | **94.4%** (88.4–98.6) | 94.4% | 80.6% | — | 95.8% | 100.0% | 2984 / 4591 | 38.1 | — |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B1_rag` | **97.2%** (92.9–100.0) | 97.2% | 91.7% | — | 100.0% | 100.0% | 4184 / 7346 | 27.5 | R=100.0% |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B2_tools` | **98.6%** (95.6–100.0) | 98.6% | 88.9% | — | 100.0% | 100.0% | 5652 / 9982 | 27.1 | 1.21 calls (R=85.4%) |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B_oracle` | **98.6%** (95.6–100.0) | 98.6% | 91.7% | — | 100.0% | 100.0% | 3355 / 4081 | 34.2 | R=100.0% |

## 2. Impacto pareado A (Closed-book) → B (Code-augmented) y test de McNemar

| Modelo | Comparación | Helped / Hurt (N1) | Δ Acc N1 | p (N1) | Helped / Hurt (Subclase) | Δ Subclase | p (Subclase) | Neto Estándar / Frontera |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B1_rag` | +1 / -0 (+1) | +1.4 pp | 1.0000 | +6 / -0 (+6) | +8.3 pp | 0.0312 * | +0 / +0 |
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B2_tools` | +1 / -0 (+1) | +1.4 pp | 1.0000 | +6 / -0 (+6) | +8.3 pp | 0.0312 * | +0 / +0 |
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B_oracle` | +1 / -0 (+1) | +1.4 pp | 1.0000 | +6 / -0 (+6) | +8.3 pp | 0.0312 * | +0 / +0 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B1_rag` | +6 / -0 (+6) | +8.3 pp | 0.0312 * | +16 / -3 (+13) | +18.1 pp | 0.0044 ** | +0 / +3 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B2_tools` | +7 / -0 (+7) | +9.7 pp | 0.0156 * | +14 / -6 (+8) | +11.1 pp | 0.1153 | +0 / +3 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B_oracle` | +6 / -1 (+5) | +6.9 pp | 0.1250 | +16 / -3 (+13) | +18.1 pp | 0.0044 ** | +0 / +2 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B1_rag` | +1 / -0 (+1) | +1.4 pp | 1.0000 | +7 / -0 (+7) | +9.7 pp | 0.0156 * | +0 / +0 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B2_tools` | +2 / -0 (+2) | +2.8 pp | 0.5000 | +8 / -0 (+8) | +11.1 pp | 0.0078 ** | +0 / +0 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B_oracle` | +1 / -0 (+1) | +1.4 pp | 1.0000 | +8 / -0 (+8) | +11.1 pp | 0.0078 ** | +0 / +0 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B1_rag` | +2 / -0 (+2) | +2.8 pp | 0.5000 | +8 / -1 (+7) | +9.7 pp | 0.0391 * | +0 / +1 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B2_tools` | +3 / -0 (+3) | +4.2 pp | 0.2500 | +10 / -1 (+9) | +12.5 pp | 0.0117 * | +0 / +1 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B_oracle` | +2 / -0 (+2) | +2.8 pp | 0.5000 | +8 / -1 (+7) | +9.7 pp | 0.0391 * | +0 / +1 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B1_rag` | +3 / -1 (+2) | +2.8 pp | 0.6250 | +12 / -4 (+8) | +11.1 pp | 0.0768 | +0 / +1 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B2_tools` | +3 / -0 (+3) | +4.2 pp | 0.2500 | +10 / -4 (+6) | +8.3 pp | 0.1796 | +0 / +1 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B_oracle` | +3 / -0 (+3) | +4.2 pp | 0.2500 | +12 / -4 (+8) | +11.1 pp | 0.0768 | +0 / +1 |

## 3. Análisis cualitativo de transiciones (dónde leer los códigos ayuda vs. confunde)

### `Inkling-2-Mini-oQ6e-mtp`
- **`A_vs_B1_rag`** (+1 / -0):
  - *Helped:* `V2-C06-05` [strict_normative]: A=`oposicion_excepciones_ejecutivo/falta_requisitos_titulo` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303', 'CC:2350', 'CC:2372'])
- **`A_vs_B2_tools`** (+1 / -0):
  - *Helped:* `V2-C06-05` [strict_normative]: A=`oposicion_excepciones_ejecutivo/falta_requisitos_titulo` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303'])
- **`A_vs_B_oracle`** (+1 / -0):
  - *Helped:* `V2-C06-05` [strict_normative]: A=`oposicion_excepciones_ejecutivo/falta_requisitos_titulo` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303'])

### `Qwen3.6-35B-A3B-oQ6e-mtp`
- **`A_vs_B1_rag`** (+6 / -0):
  - *Helped:* `V2-C02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:533', 'CPC:530', 'CPC:540']); `V2-C02-05` [strict_normative]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/obligacion_dar` (gold `demanda_ejecutiva/obligacion_dar`, norm=['CPC:434', 'CPC:711', 'CPC:704']); `V2-C06-01` [borderline]: A=`inhabilidad_o_competencia_organica/competencia_organica` → B=`excepcion_dilatoria/incompetencia` (gold `excepcion_dilatoria/incompetencia`, norm=['CPC:303', 'CPC:706', 'CPC:316']); `V2-C06-05` [strict_normative]: A=`contestacion_defensa_fondo/contestacion` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303', 'CC:2350', 'CC:2372'])
- **`A_vs_B2_tools`** (+7 / -0):
  - *Helped:* `V2-C02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:533', 'CPC:434']); `V2-C02-05` [strict_normative]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/obligacion_dar` (gold `demanda_ejecutiva/obligacion_dar`, norm=['CPC:434']); `V2-C04-04` [adversarial_distractor]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CC:1545']); `V2-C06-01` [borderline]: A=`inhabilidad_o_competencia_organica/competencia_organica` → B=`excepcion_dilatoria/incompetencia` (gold `excepcion_dilatoria/incompetencia`, norm=['CPC:303'])
- **`A_vs_B_oracle`** (+6 / -1):
  - *Helped:* `V2-C02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:533']); `V2-C02-05` [strict_normative]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/obligacion_dar` (gold `demanda_ejecutiva/obligacion_dar`, norm=['CPC:434']); `V2-C06-01` [borderline]: A=`inhabilidad_o_competencia_organica/competencia_organica` → B=`excepcion_dilatoria/incompetencia` (gold `excepcion_dilatoria/incompetencia`, norm=['CPC:303']); `V2-C06-05` [strict_normative]: A=`contestacion_defensa_fondo/contestacion` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303'])
  - *Hurt:* `V2-C11-01` [borderline]: A=`recurso_ordinario/hecho` → B=`recurso_extraordinario/queja` (gold `recurso_ordinario/hecho`, norm=['CPC:189', 'CPC:203'])

### `Qwen3.8-27B-oQ4e-mtp`
- **`A_vs_B1_rag`** (+1 / -0):
  - *Helped:* `V2-C09-06` [strict_normative]: A=`recurso_ordinario/apelacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150', 'CPC:257'])
- **`A_vs_B2_tools`** (+2 / -0):
  - *Helped:* `V2-C04-04` [adversarial_distractor]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CC:1545', 'CPC:274']); `V2-C09-06` [strict_normative]: A=`recurso_ordinario/apelacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150', 'CPC:149'])
- **`A_vs_B_oracle`** (+1 / -0):
  - *Helped:* `V2-C09-06` [strict_normative]: A=`recurso_ordinario/apelacion` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150'])

### `Qwen3.8-Flash-Next-oQ4e-mtp`
- **`A_vs_B1_rag`** (+2 / -0):
  - *Helped:* `V2-C02-05` [strict_normative]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/obligacion_dar` (gold `demanda_ejecutiva/obligacion_dar`, norm=['CPC:434', 'CPC:711', 'CPC:704']); `V2-C11-02` [borderline]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`recurso_ordinario/reposicion` (gold `recurso_ordinario/reposicion`, norm=['CPC:181', 'CPC:914', 'CPC:37'])
- **`A_vs_B2_tools`** (+3 / -0):
  - *Helped:* `V2-C02-05` [strict_normative]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/obligacion_dar` (gold `demanda_ejecutiva/obligacion_dar`, norm=['CPC:434', 'CPC:533', 'CPC:729']); `V2-C04-04` [adversarial_distractor]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CC:1545', 'CPC:272']); `V2-C11-02` [borderline]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`recurso_ordinario/reposicion` (gold `recurso_ordinario/reposicion`, norm=['CPC:181', 'CPC:914', 'CPC:212'])
- **`A_vs_B_oracle`** (+2 / -0):
  - *Helped:* `V2-C02-05` [strict_normative]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`demanda_ejecutiva/obligacion_dar` (gold `demanda_ejecutiva/obligacion_dar`, norm=['CPC:434']); `V2-C11-02` [borderline]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`recurso_ordinario/reposicion` (gold `recurso_ordinario/reposicion`, norm=['CPC:181'])

### `gemma-4-26B-A4B-it-oQ6e-mtp`
- **`A_vs_B1_rag`** (+3 / -1):
  - *Helped:* `V2-C02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:533', 'CPC:530', 'CPC:540']); `V2-C06-05` [strict_normative]: A=`oposicion_excepciones_ejecutivo/otra_ejecutiva` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303', 'CC:2350', 'CC:2372']); `V2-C09-06` [strict_normative]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150', 'CPC:257'])
  - *Hurt:* `V2-C03-05` [strict_normative]: A=`gestion_preparatoria/notificacion_protesto_o_titulo` → B=`demanda_ejecutiva/obligacion_dar` (gold `gestion_preparatoria/notificacion_protesto_o_titulo`, norm=['CC:1377', 'CC:1376', 'CC:1374'])
- **`A_vs_B2_tools`** (+3 / -0):
  - *Helped:* `V2-C02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:533']); `V2-C06-05` [strict_normative]: A=`oposicion_excepciones_ejecutivo/otra_ejecutiva` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303']); `V2-C09-06` [strict_normative]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150'])
- **`A_vs_B_oracle`** (+3 / -0):
  - *Helped:* `V2-C02-02` [borderline]: A=`demanda_declarativa/ordinaria` → B=`demanda_ejecutiva/hacer_no_hacer` (gold `demanda_ejecutiva/hacer_no_hacer`, norm=['CPC:530', 'CPC:533']); `V2-C06-05` [strict_normative]: A=`oposicion_excepciones_ejecutivo/otra_ejecutiva` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:303']); `V2-C09-06` [strict_normative]: A=`incidente_nulidad_procesal/vicio_procedimiento` → B=`incidente_termino_anormal/desistimiento_demanda` (gold `incidente_termino_anormal/desistimiento_demanda`, norm=['CPC:148', 'CPC:150'])

## 4. Top confusiones y tasa de alucinación de citas

- `Inkling-2-Mini-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 115 citas) · confusiones: `excepcion_dilatoria`→`oposicion_excepciones_ejecutivo` (1)
- `Inkling-2-Mini-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 120 citas) · confusiones: ninguna
- `Inkling-2-Mini-oQ6e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 119 citas) · confusiones: ninguna
- `Inkling-2-Mini-oQ6e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 104 citas) · confusiones: ninguna
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `A_closed`: citas alucinadas=0.9% (de 117 citas) · confusiones: `demanda_ejecutiva`→`demanda_declarativa` (1), `demanda_ejecutiva`→`gestion_preparatoria` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 134 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B2_tools`: citas alucinadas=0.9% (de 116 citas) · confusiones: ninguna
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 108 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `recurso_ordinario`→`recurso_extraordinario` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `A_closed`: citas alucinadas=0.0% (de 111 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `incidente_termino_anormal`→`recurso_ordinario` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 116 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 125 citas) · confusiones: ninguna
- `Qwen3.8-27B-oQ4e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 104 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `A_closed`: citas alucinadas=0.8% (de 119 citas) · confusiones: `demanda_ejecutiva`→`gestion_preparatoria` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `recurso_ordinario`→`incidente_nulidad_procesal` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 120 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 147 citas) · confusiones: ninguna
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 105 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 114 citas) · confusiones: `demanda_ejecutiva`→`demanda_declarativa` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`oposicion_excepciones_ejecutivo` (1), `incidente_termino_anormal`→`incidente_nulidad_procesal` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 114 citas) · confusiones: `gestion_preparatoria`→`demanda_ejecutiva` (1), `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B2_tools`: citas alucinadas=0.0% (de 117 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B_oracle`: citas alucinadas=0.0% (de 105 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
