# Benchmark: Clasificación de Escritos Judiciales Chilenos (oMLX Local)

- **Run ID:** `test-v1` · **Dataset:** `data/dataset/test.jsonl` (N=120) · **Dense index:** `embeddinggemma-2-oQ4e`

## 1. Resultados principales por modelo y condición

| Modelo | Condición | Macro-F1 (IC95%) | Acc Global | Acc Subclase | Acc Estándar | Acc Frontera | Schema OK | Latencia p50 / p95 (ms) | tok/s | Recall@k / Tools |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | `A_closed` | **100.0%** (100.0–100.0) | 100.0% | 91.7% | 100.0% | 100.0% | 100.0% | 17329 / 41967 | 19.6 | — |
| `Inkling-2-Mini-oQ6e-mtp` | `B1_rag` | **100.0%** (100.0–100.0) | 100.0% | 98.3% | 100.0% | 100.0% | 100.0% | 10573 / 27201 | 23.9 | R=86.4% |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_closed` | **96.6%** (93.0–99.2) | 96.7% | 87.5% | 100.0% | 93.3% | 99.2% | 3147 / 3776 | 44.9 | — |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `B1_rag` | **99.2%** (97.4–100.0) | 99.2% | 95.8% | 100.0% | 98.3% | 99.2% | 4358 / 6205 | 34.6 | R=86.4% |
| `Qwen3.8-27B-oQ4e-mtp` | `A_closed` | **100.0%** (100.0–100.0) | 100.0% | 93.3% | 100.0% | 100.0% | 100.0% | 16333 / 45771 | 8.4 | — |
| `Qwen3.8-27B-oQ4e-mtp` | `B1_rag` | **100.0%** (100.0–100.0) | 100.0% | 96.7% | 100.0% | 100.0% | 100.0% | 39329 / 97825 | 3.4 | R=86.4% |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_closed` | **99.2%** (97.4–100.0) | 99.2% | 92.5% | 100.0% | 98.3% | 100.0% | 4689 / 5790 | 28.2 | — |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `B1_rag` | **99.2%** (97.4–100.0) | 99.2% | 94.2% | 100.0% | 98.3% | 100.0% | 8158 / 11252 | 16.9 | R=86.4% |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_closed` | **98.3%** (95.8–100.0) | 98.3% | 89.2% | 100.0% | 96.7% | 100.0% | 3226 / 4956 | 37.0 | — |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `B1_rag` | **97.7%** (95.1–99.6) | 96.7% | 95.0% | 100.0% | 93.3% | 97.5% | 4784 / 7980 | 24.9 | R=86.4% |

## 2. Impacto pareado A (Closed-book) → B (Code-augmented) y test de McNemar

| Modelo | Comparación | Helped / Hurt (N1) | Δ Acc N1 | p (N1) | Helped / Hurt (Subclase) | Δ Subclase | p (Subclase) | Neto Estándar / Frontera |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | `A_vs_B1_rag` | +0 / -0 (+0) | +0.0 pp | 1.0000 | +8 / -0 (+8) | +6.7 pp | 0.0078 ** | +0 / +0 |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | `A_vs_B1_rag` | +3 / -0 (+3) | +2.5 pp | 0.2500 | +10 / -0 (+10) | +8.3 pp | 0.0019 ** | +0 / +3 |
| `Qwen3.8-27B-oQ4e-mtp` | `A_vs_B1_rag` | +0 / -0 (+0) | +0.0 pp | 1.0000 | +6 / -2 (+4) | +3.3 pp | 0.2891 | +0 / +0 |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | `A_vs_B1_rag` | +1 / -1 (+0) | +0.0 pp | 1.0000 | +6 / -4 (+2) | +1.7 pp | 0.7539 | +0 / +0 |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | `A_vs_B1_rag` | +1 / -3 (-2) | -1.7 pp | 0.6250 | +10 / -3 (+7) | +5.8 pp | 0.0923 | +0 / -2 |

## 3. Análisis cualitativo de transiciones (dónde leer los códigos ayuda vs. confunde)

### `Inkling-2-Mini-oQ6e-mtp`

### `Qwen3.6-35B-A3B-oQ6e-mtp`
- **`A_vs_B1_rag`** (+3 / -0):
  - *Helped:* `C04-B05` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:286', 'CC:69']); `C06-B03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CC:2357', 'CPC:303', 'CC:2358']); `C06-B06` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CPC:304', 'CPC:303', 'CPC:305'])

### `Qwen3.8-27B-oQ4e-mtp`

### `Qwen3.8-Flash-Next-oQ4e-mtp`
- **`A_vs_B1_rag`** (+1 / -1):
  - *Helped:* `C04-B05` [borderline]: A=`gestion_preparatoria/reconocer_firma_confesar_deuda` → B=`medida_prejudicial_o_precautoria/prejudicial_preparatoria` (gold `medida_prejudicial_o_precautoria/prejudicial_preparatoria`, norm=['CPC:273', 'CPC:286', 'CC:69'])
  - *Hurt:* `C11-B02` [borderline]: A=`recurso_ordinario/reposicion` → B=`incidente_nulidad_procesal/vicio_procedimiento` (gold `recurso_ordinario/reposicion`, norm=['CPC:181', 'CPC:261', 'CPC:806'])

### `gemma-4-26B-A4B-it-oQ6e-mtp`
- **`A_vs_B1_rag`** (+1 / -3):
  - *Helped:* `C06-B03` [borderline]: A=`contestacion_defensa_fondo/excepcion_anomala` → B=`excepcion_dilatoria/otra_dilatoria` (gold `excepcion_dilatoria/otra_dilatoria`, norm=['CC:2357', 'CPC:303', 'CC:2358'])
  - *Hurt:* `C07-B03` [borderline]: A=`oposicion_excepciones_ejecutivo/otra_ejecutiva` → B=`None/None` (gold `oposicion_excepciones_ejecutivo/otra_ejecutiva`, norm=['CPC:464', 'CPC:459', 'CC:1684']); `C07-B04` [borderline]: A=`oposicion_excepciones_ejecutivo/falta_requisitos_titulo` → B=`None/None` (gold `oposicion_excepciones_ejecutivo/falta_requisitos_titulo`, norm=['CPC:464', 'CPC:434', 'CPC:234']); `C07-B05` [borderline]: A=`oposicion_excepciones_ejecutivo/otra_ejecutiva` → B=`None/None` (gold `oposicion_excepciones_ejecutivo/otra_ejecutiva`, norm=['CPC:464', 'CPC:3', 'CPC:438'])

## 4. Top confusiones y tasa de alucinación de citas

- `Inkling-2-Mini-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 256 citas) · confusiones: ninguna
- `Inkling-2-Mini-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 264 citas) · confusiones: ninguna
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 258 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (2), `excepcion_dilatoria`→`contestacion_defensa_fondo` (2)
- `Qwen3.6-35B-A3B-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 274 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-27B-oQ4e-mtp` · `A_closed`: citas alucinadas=0.0% (de 253 citas) · confusiones: ninguna
- `Qwen3.8-27B-oQ4e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 250 citas) · confusiones: ninguna
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `A_closed`: citas alucinadas=0.0% (de 263 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
- `Qwen3.8-Flash-Next-oQ4e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 266 citas) · confusiones: `recurso_ordinario`→`incidente_nulidad_procesal` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `A_closed`: citas alucinadas=0.0% (de 255 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1), `excepcion_dilatoria`→`contestacion_defensa_fondo` (1)
- `gemma-4-26B-A4B-it-oQ6e-mtp` · `B1_rag`: citas alucinadas=0.0% (de 241 citas) · confusiones: `medida_prejudicial_o_precautoria`→`gestion_preparatoria` (1)
