# Servidor MCP de InfraPilot

[`servidor.py`](servidor.py) ofrece las herramientas del reto a cualquier cliente MCP (un IDE, un asistente de escritorio u otro agente). Es el entregable «Servidor MCP» de la práctica 10. Parte del ejercicio `s10_ej1_servidor_mcp.py` y usa el SDK de MCP 2.x (`MCPServer`), probado con `mcp 2.3.0`.

En el proyecto final, MCP es opcional: el agente sigue llamando a sus herramientas directamente.

## Cómo se arranca

Instalad las dependencias con `pip install -r infrapilot/requirements.txt`. El servidor usa stdio: **lo lanza el cliente**, un proceso por cliente. Si lo ejecutáis a mano, se queda esperando mensajes:

```bash
python infrapilot/mcp/servidor.py
```

Configuración para un cliente que use el formato `mcpServers` (VS Code usa `servers` en `.vscode/mcp.json`). Las rutas tienen que ser absolutas, y el Python, el del entorno virtual:

```json
{
  "mcpServers": {
    "infrapilot": {
      "command": "C:\\ruta\\al\\repo\\.venv\\Scripts\\python.exe",
      "args": ["C:\\ruta\\al\\repo\\infrapilot\\mcp\\servidor.py"],
      "env": { "INFRAPILOT_RESPONSABLE": "nombre.apellido@atlantica.example" }
    }
  }
}
```

- **`INFRAPILOT_RESPONSABLE`** es la persona que figura como responsable y solicitante. La fija quien arranca el servidor, nunca el modelo. Sin ella vale `por_confirmar`.
- **`buscar_documentacion`** necesita Ollama con `embeddinggemma` y el índice creado. Las demás herramientas funcionan sin modelo ni red.
- **`python -m mcp.servidor` no funciona:** `mcp` es también el nombre del SDK. Por eso esta carpeta no debe tener `__init__.py`.

## Herramientas

| Herramienta | Qué hace | Restricciones de los argumentos | ¿Con efectos? |
| --- | --- | --- | --- |
| `buscar_documentacion` | Busca en la documentación interna | `consulta` de 3 a 300 caracteres; `k` entre 1 y 8 (por defecto, 3) | No |
| `consultar_catalogo` | Ficha de un módulo o catálogo completo | `modulo`: `Literal` con los 6 módulos | No |
| `estimar_coste` | Coste mensual con el detalle por recurso | Al menos un recurso; `cantidad` y `nodos` de 1 a 20; `tipo_instancia` y `clase` con patrón | No |
| `validar_peticion` | Comprueba la política ATL-INF-006 | `entorno`: `Literal` (`dev`, `pre`, `pro`); `centro_coste`, `region` y `proyecto` con patrón | No |
| `registrar_solicitud_cambio` | Deja una solicitud **pendiente** de aprobación | `resumen` de 10 a 500 caracteres; `plan_marcha_atras` de 10 a 2.000 | **Sí** |

- **Mismo contrato que el agente.** El servidor no copia los modelos Pydantic: delega en el `Registro` de [`agente/asistente.py`](../agente/asistente.py). Si cambia el contrato, cambia en los dos sitios.
- **Única diferencia:** `k`. En el agente son siempre 3 fragmentos y `k` se rechaza; aquí lo elige el cliente.
- **Todos los modelos llevan `extra="forbid"`:** un campo que no existe se rechaza, no se ignora.
- **`tipo_instancia` y `region` admiten valores no permitidos por la política** (`g5.xlarge`, `us-east-1`) a propósito: así `validar_peticion` explica el incumplimiento y da la alternativa.

## Errores

Vuelven con `is_error = true` y un texto que empieza por `ERROR: `. Ejemplos reales:

| Situación | Texto |
| --- | --- |
| Entorno mal escrito | `ERROR: argumentos no válidos: entorno: Input should be 'dev', 'pre' or 'pro'. Corrígelos y vuelve a intentarlo.` |
| Registrar sin validar | `ERROR: primero valida una petición conforme con validar_peticion; no se ha registrado ninguna solicitud.` |
| Ollama caído | `ERROR: ServicioNoDisponible: … (tras 3 intentos)` |

## La acción con efectos

`registrar_solicitud_cambio` se expone con **confirmación humana** mediante *elicitation* de MCP: el servidor pide al cliente que pregunte a la persona. Solo registra si se cumple todo esto:

1. **Los argumentos son válidos.** No admite `terraform`: lo genera el código a partir de la petición validada.
2. **La última llamada a `validar_peticion` de la sesión fue conforme.** Si la última falló o no es conforme, la anterior ya no vale. Sin validación conforme ni siquiera se pregunta.
3. **El cliente admite elicitation con formulario.** Si no, se rechaza.
4. **La persona acepta y marca la casilla.** Rechazar, cancelar o aceptar sin marcarla cuenta como un no.
5. **La petición no ha cambiado mientras la persona decidía.** Con el protocolo `2025-11-25` y anteriores se rechaza; con `2026-07-28` se vuelve a preguntar con los datos actuales.

La persona ve los datos validados (proyecto, entorno, región, centro de coste, recursos, coste y quién aprueba), el solicitante, el resumen y el plan de marcha atrás. Después de registrar hay que volver a validar, así que repetir la llamada no duplica la solicitud.

Ninguna herramienta aplica Terraform. La solicitud se guarda en `salidas/solicitudes_cambio.jsonl`, en la raíz del repositorio, con estado `pendiente_aprobacion`.

## Limitaciones

- **Hay que confiar en el cliente.** El servidor no puede comprobar que haya contestado una persona: un cliente que acepte solo se salta la confirmación. Usad solo clientes que muestren la pregunta.
- **No ve la petición original.** El agente comprueba que el proyecto, el centro de coste o el tipo de máquina salen del texto de la persona; el servidor solo recibe los argumentos. Por eso la confirmación enseña todos los datos.
- **No tiene los guardarraíles de entrada y salida del agente** (inyecciones, datos personales, importes sin respaldo). Le corresponden al cliente.
- **Solo stdio.** La última validación se guarda en el proceso: servirlo por HTTP a varios clientes la compartiría entre ellos. Haría falta separar las sesiones y autenticarlas.

## Pruebas

[`tests/test_mcp_servidor.py`](../tests/test_mcp_servidor.py) usa un cliente MCP real, en memoria y por stdio, sin modelo ni red. Cubre la lista de herramientas, las llamadas correctas, los argumentos rechazados y las restricciones de la acción con efectos, en las dos versiones del protocolo. Desde `infrapilot/`:

```bash
python -m pytest tests/test_mcp_servidor.py -v
```
