# Servidor MCP de legislación chilena

El servidor MCP ofrece ocho herramientas. Puedes recuperar artículos, buscar por texto, seguir remisiones, verificar citas en la versión indexada de LeyChile (BCN), consultar fichas procesales y calcular plazos.

## Instalación y arranque

Desde la raíz del repositorio, instala el extra MCP, que requiere `mcp>=2.0.0`. El repositorio incluye el corpus completo. Para actualizarlo desde LeyChile, ejecuta el segundo comando.

```sh
uv sync --extra mcp
uv run legal-eval ingest --profile full
```

El servidor carga el índice al recibir la primera consulta que lo necesita. El inventario de herramientas y `list_deadlines` funcionan con el catálogo empaquetado. Busca `data/codes` en el directorio de trabajo y en los directorios que contienen el paquete. Para elegir otro corpus, usa `--codes-dir /ruta/al/corpus` o la variable `CHILEAN_LEGAL_CODES_DIR`. El argumento prevalece sobre la variable.

```sh
uv run --extra mcp chilean-legal-mcp
```

El comando anterior espera mensajes MCP por `stdio`. Para usar Streamable HTTP, arráncalo y conecta el cliente a `http://127.0.0.1:8765/mcp`. La dirección predeterminada es la interfaz local.

```sh
uv run --extra mcp chilean-legal-mcp --transport streamable-http --host 127.0.0.1 --port 8765
```

## Configuración de clientes

En los ejemplos reemplaza `/ruta/a/chilean-legal-eval` por la ruta absoluta del repositorio. Si la aplicación se abre sin el `PATH` de tu terminal, reemplaza `uv` por la ruta que devuelve `command -v uv`.

### Claude Desktop y Cursor

En Claude Desktop, usa `~/Library/Application Support/Claude/claude_desktop_config.json` en macOS o `%APPDATA%\Claude\claude_desktop_config.json` en Windows. En Cursor, usa `.cursor/mcp.json` dentro del proyecto. Si ya tienes otros servidores, incorpora `chilean-legal` dentro de `mcpServers`. Reinicia el cliente para que lea la configuración. [Configuración de clientes en el SDK de MCP](https://py.sdk.modelcontextprotocol.io/get-started/real-host/)

```json
{
  "mcpServers": {
    "chilean-legal": {
      "command": "uv",
      "args": ["--directory", "/ruta/a/chilean-legal-eval", "run", "--extra", "mcp", "chilean-legal-mcp"]
    }
  }
}
```

### Codex CLI

Agrega esta tabla a `~/.codex/config.toml`. En la interfaz de Codex, `/mcp` muestra los servidores activos. [Configuración MCP de Codex](https://learn.chatgpt.com/docs/extend/mcp?surface=cli#configure-with-configtoml)

```toml
[mcp_servers.chilean-legal]
command = "uv"
args = ["--directory", "/ruta/a/chilean-legal-eval", "run", "--extra", "mcp", "chilean-legal-mcp"]
```

### oMLX

Guarda este archivo como `mcp.json` en el directorio desde el que arrancas oMLX. Usa una instalación de oMLX con soporte MCP. [Configuración de oMLX](https://github.com/jundot/omlx/blob/v0.6.4/omlx/mcp/config.py)

```json
{
  "servers": {
    "chilean-legal": {
      "transport": "stdio",
      "command": "uv",
      "args": ["--directory", "/ruta/a/chilean-legal-eval", "run", "--extra", "mcp", "chilean-legal-mcp"]
    }
  }
}
```

```sh
omlx serve --mcp-config mcp.json
```

Si tu instalación requiere indicar el directorio de modelos, agrega `--model-dir ~/models`.

### T3 Code

En el entorno donde vive el repositorio, abre **Settings → Tools → MCP servers** y agrega `chilean-legal` como servidor `stdio`. Usa `uv` como comando y pega el siguiente arreglo en los argumentos, con un elemento por argumento. Abre una sesión de agente en ese entorno para usar las herramientas. [Servidores MCP en T3 Code](https://t3.codes/docs/tools)

```json
["--directory", "/ruta/a/chilean-legal-eval", "run", "--extra", "mcp", "chilean-legal-mcp"]
```

Desde la raíz del repo el comando equivalente es `uv run --extra mcp chilean-legal-mcp`.

## Ejemplos de llamadas

Cada fila muestra el nombre de la herramienta y los argumentos JSON que recibe. Los identificadores y estados de los ejemplos corresponden al corpus del sprint. [Casos de aceptación del corpus](sprint1-legal-spec.md)

| Herramienta | Argumentos | Resultado esperado |
| --- | --- | --- |
| `list_statutes` | `{}` | `statutes` enumera los cuerpos con `fuero`, `scope`, `fecha_version` y recuentos por estado. Por ejemplo, `LEY_20886` tiene fuero `procesal_transversal`, cubre el Título I (arts. 1 a 11) y tiene fecha de versión `2021-12-11`. |
| `get_article` | `{"code":"CPC","article":"768","include_refs":true}` | Devuelve `CPC:768`, su texto, sus notas, el enlace BCN y hasta diez remisiones salientes. Una búsqueda sin coincidencia devuelve `found: false`. |
| `search_statutes` | `{"query":"art. 680 N° 9 del CPC","expand_refs":true,"include_derogated":true}` | `results` incluye `CPC:680` por cita y `C_AGUAS:56` y `CC:945` por remisión. `expand_graph_hops=1` también activa la expansión de un salto. `include_derogated` incorpora artículos derogados íntegramente. |
| `get_cross_references` | `{"code":"CPC","article":"768","direction":"outgoing","limit":10}` | `outgoing` incluye la remisión del art. 768 N° 5 al art. 170 del CPC. |
| `get_neighbor_articles` | `{"code":"CPC","article":"768","window":2}` | `articles` devuelve el artículo y hasta dos vecinos a cada lado, en el orden del corpus. |
| `check_citations` | `{"text":"El escrito invoca el art. 945 del Código Civil."}` | `citations` incluye `CC:945` con `status` igual a `derogado`, el intervalo de caracteres de la mención y su enlace oficial cuando esté disponible. |
| `list_deadlines` | `{"fuero":"familia","code":"CPC"}` | `deadlines` incluye la ficha `ltf_apelacion_sentencia_definitiva`, con el hito, la unidad, la cantidad, las bases legales y los supuestos. Ambos filtros son opcionales y se aplican conjuntamente. |
| `calculate_deadline` | `{"deadline_id":"cpc_reposicion_ordinaria","start_date":"2026-03-30"}` | `status` es `ok` y `due_date` es `2026-04-07`. Devuelve el enlace BCN de `CPC:181`, la base de cómputo `CPC:66` y las fechas omitidas. |

En `search_statutes`, el campo `warning` de la respuesta indica el uso de BM25 si falta el índice de embeddings o si el índice es incompatible con el corpus. Cada resultado también incluye su propio `warning` cuando corresponde. Por ejemplo, la nota de `C_TRAB:22` describe la entrada en vigencia gradual de la jornada de 40 horas. Con `include_derogated=false` (valor predeterminado) se omiten los artículos derogados íntegramente.

## Plazos procesales

Usa el `id` de una ficha y la fecha civil `start_date` del hito jurídicamente eficaz. Con `context` omitido se aplican los supuestos ordinarios declarados en la ficha. Indica `ordinary_case_confirmed: false` si falta verificar un hecho decisivo. Puedes señalar excepciones con los campos booleanos de `context`.

| Campo | Cuándo usarlo |
| --- | --- |
| `outside_jurisdiction`, `multiple_parties` | Notificación o requerimiento en otro territorio, o pluralidad que puede alterar el emplazamiento o el hito común. |
| `procedural_suspension`, `court_includes_holidays` | Suspensión del procedimiento u orden judicial expresa que habilita feriados. |
| `administrative_claim` | Reclamo oportuno ante la Inspección del Trabajo en un plazo de caducidad por despido. |
| `prescription_interrupted`, `prescription_suspended` | Interrupción o suspensión de la prescripción. |
| `special_case` | Otro supuesto que exige revisar la regla de la ficha ordinaria. |

La revisión devuelve `status: "needs_review"`, `requires_manual_review: true`, `due_date: null` y los motivos en `review_reasons`. Puedes enviar `LEY_19968:58` como ID especial para obtener ese resultado al consultar por el cómputo inverso desde una audiencia preparatoria. Una discrepancia entre el SHA-256 del corpus y el del catálogo también exige revisión.

El calendario incluido cubre los feriados nacionales recurrentes de 2024 a 2030. Los días hábiles incluyen los sábados ordinarios y excluyen los domingos y feriados. Confirma los feriados territoriales y extraordinarios que apliquen. Para agregarlos, envía `calendar` con `version`, `scope`, `covered_years` y `additional_holidays`. Cada feriado adicional tiene `date`, `name`, `source` y `scope`. Usa una lista vacía si verificaste que no hay feriados adicionales aplicables. Si un cómputo hábil atraviesa un año sin cobertura, la fecha queda nula y se indica el motivo. Los plazos por días corridos, meses y años se calculan por aritmética civil. [Reglas y casos de aceptación del Sprint 2](sprint2-legal-spec.md) · [Feriado del solsticio de 2024](https://www.gob.cl/noticias/dia-de-los-pueblos-originarios-feriado-solsticio-invierno/)

`due_date` y `end_date` indican el último día completo del período. La traza registra cada fecha omitida una vez, incluso si un feriado coincide con un domingo. `skipped_sundays` contiene los domingos y `skipped_holidays` contiene los feriados omitidos de lunes a sábado. `counted_days` indica los días computados o, para plazos por meses y años, los días civiles transcurridos hasta el fin del período.

## Límites y errores

| Argumento | Límite |
| --- | --- |
| `query` | Hasta 2.000 caracteres |
| `code`, `article`, `fuero`, `deadline_id` | Hasta 80 caracteres cada uno |
| `start_date` y fechas del calendario | Fecha civil válida con formato `YYYY-MM-DD` |
| `calendar.covered_years`, `calendar.additional_holidays` | Hasta 32 años y 128 feriados adicionales |
| `text` (en `check_citations`) | Hasta 20.000 caracteres |
| `top_k` | Entero de 1 a 10 |
| `limit` (en `get_cross_references`) | Entero de 1 a 30 por dirección |

Los argumentos de texto requieren al menos un carácter distinto de espacio. Envía escritos más largos en pasajes completos. El texto de cada artículo se limita a 6.000 caracteres y los extractos de búsqueda a 1.000. La elipsis `…` indica que el texto continúa.

Cada resultado MCP admite hasta **32 KiB de JSON UTF-8**, incluidas la representación estructurada y su copia en texto. Si el límite obliga a recortar listas, la respuesta incluye `"truncated": true` y conserva el orden de las entradas entregadas. En `check_citations`, el resumen cuenta todas las citas detectadas. Cada evaluación conserva sus desplazamientos `start` y `end`. El campo `raw` aparece una vez por intervalo y las notas editoriales una vez por artículo.

Los argumentos inválidos producen `isError: true` con `error.code: "invalid_arguments"` y los campos afectados en `error.fields`. Los fallos internos devuelven `error.code: "internal_error"` y un mensaje genérico. El servidor registra los detalles localmente. La respuesta MCP omite rutas locales, valores rechazados y trazas de Python.
