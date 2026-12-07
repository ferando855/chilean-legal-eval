# Servidor MCP de legislación chilena

Las seis herramientas consultan el corpus local de LeyChile (BCN). Puedes recuperar artículos, buscar por texto, seguir remisiones y verificar el estado de citas en la versión indexada.

## Instalación y arranque

Desde la raíz del repositorio, instala el extra MCP, que requiere `mcp>=2.0.0`. El repositorio incluye el corpus completo. Para actualizarlo desde LeyChile, ejecuta el segundo comando.

```sh
uv sync --extra mcp
uv run legal-eval ingest --profile full
```

El servidor carga el índice al recibir la primera consulta. Busca `data/codes` en el directorio de trabajo y en los directorios que contienen el paquete. Para elegir otro corpus, usa `--codes-dir /ruta/al/corpus` o la variable `CHILEAN_LEGAL_CODES_DIR`. El argumento prevalece sobre la variable.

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

En `search_statutes`, el campo `warning` de la respuesta indica el uso de BM25 si falta el índice de embeddings o si el índice es incompatible con el corpus. Cada resultado también incluye su propio `warning` cuando corresponde. Por ejemplo, la nota de `C_TRAB:22` describe la entrada en vigencia gradual de la jornada de 40 horas. Con `include_derogated=false` (valor predeterminado) se omiten los artículos derogados íntegramente.

## Límites y errores

| Argumento | Límite |
| --- | --- |
| `query` | Hasta 2.000 caracteres |
| `code`, `article` | Hasta 80 caracteres cada uno |
| `text` (en `check_citations`) | Hasta 20.000 caracteres |
| `top_k` | Entero de 1 a 10 |
| `limit` (en `get_cross_references`) | Entero de 1 a 30 por dirección |

Los argumentos de texto requieren al menos un carácter distinto de espacio. Envía escritos más largos en pasajes completos. El texto de cada artículo se limita a 6.000 caracteres y los extractos de búsqueda a 1.000. La elipsis `…` indica que el texto continúa.

Cada resultado MCP admite hasta **32 KiB de JSON UTF-8**, incluidas la representación estructurada y su copia en texto. Si el límite obliga a recortar listas, la respuesta incluye `"truncated": true` y conserva el orden de las entradas entregadas. En `check_citations`, el resumen cuenta todas las citas detectadas. Cada evaluación conserva sus desplazamientos `start` y `end`. El campo `raw` aparece una vez por intervalo y las notas editoriales una vez por artículo.

Los argumentos inválidos producen `isError: true` con `error.code: "invalid_arguments"` y los campos afectados en `error.fields`. Los fallos internos devuelven `error.code: "internal_error"` y un mensaje genérico. El servidor registra los detalles localmente. La respuesta MCP omite rutas locales, valores rechazados y trazas de Python.
