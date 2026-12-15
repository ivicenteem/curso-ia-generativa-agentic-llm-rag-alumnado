# Respuestas de los ejercicios de la sesión 8

## Ejercicio 1. Agente ReAct

Según el catálogo, `red_base` cuesta 35 € al mes, el balanceador 25 € y cada máquina `t3.medium` 36 €. El total esperado es **132 € al mes** (35 + 25 + 2 × 36), por debajo del límite de 800 € para `pre`. El tipo de máquina está permitido por la política.

No pude comprobar la respuesta del modelo real: al ejecutar el agente, el servidor local rechazó la conexión. La traza solo contiene el inicio, sin decisiones ni llamadas a herramientas, así que no puedo señalar un paso de la traza donde empiece un error del agente.

## Ejercicio 2. Planificar y ejecutar

La ejecución con el modelo real tampoco pudo completarse porque el servidor local no estaba disponible. En las pruebas con el LLM falso se validó un plan con una herramienta conocida y `sintetizar` recibió `Paso 1 (ok): 240`; la respuesta simulada fue `Total: 240 €`.

La validación comprueba que haya pasos, que no se supere el máximo, que las herramientas existan y que los números estén en orden. Eso no garantiza que todos sean ejecutables ni resuelve dependencias entre pasos: se ejecutan con los argumentos definidos en el plan y no se insertan automáticamente resultados anteriores. La síntesis se basa en los resultados, pero el prompt por sí solo no garantiza que el modelo no añada información; hay que verificar que cada afirmación salga de ellos.

## Ejercicio 3. Memoria y estado

Las pruebas comprobaron que cuatro palabras dan una estimación de 6 tokens y que la memoria ventana descarta el mensaje inicial del asistente para empezar con uno del usuario. Al superar el umbral, la memoria resumen conservó los dos últimos mensajes y guardó el resumen simulado `Iván pidió un entorno pre de faro.`

En el estado de petición, al añadir el proyecto `faro`, el entorno `pre` y los recursos `vm_linux` y `red_base`, el único campo obligatorio pendiente fue `centro_coste`. El resumen del estado fue: `proyecto=faro · entorno=pre · centro_coste=? · recursos=vm_linux, red_base · aprobada=no`.

## Ejercicio 4. Guardarraíles

Al ejecutar el ejemplo de guardarraíles, se detectaron `ignorar_instrucciones` y `exfiltracion`; se ocultaron el DNI, el teléfono, la matrícula y el correo. La lista blanca rechazó `aplicar_terraform` con `Herramienta no permitida: aplicar_terraform`. La confirmación humana está cubierta por las pruebas con callbacks que aceptan o rechazan la acción.

No pude ejecutar el ejemplo de inyección indirecta con el modelo real porque el servidor local rechazó la conexión, así que no puedo afirmar qué respondió en esa ejecución el sistema ingenuo o el defensivo. La defensa por prompt intenta tratar el correo como dato y advertir de la manipulación, pero **no confiaría solo en ella**: puede fallar. La lista blanca, los permisos mínimos y la confirmación humana deben impedir que una instrucción escondida pueda aprobar o ejecutar acciones.

## Verificación

`python -m pytest sesion_08_planificacion_memoria/tests/test_s08_ejercicios.py -v`: **20 pruebas pasaron**.
