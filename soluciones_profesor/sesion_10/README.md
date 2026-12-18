# Sesión 10. Soluciones del profesor

Consulta el análisis en [PDF](../../sesion_10_multiagente_frameworks/Analisis_sesion_10.pdf) o [Word](../../sesion_10_multiagente_frameworks/Analisis_sesion_10.docx) para seguir las llamadas y comprobar las respuestas.

1. El [servidor MCP](s10_ej1_servidor_mcp.py) expone tres herramientas y un índice.
2. Ejecuta el [cliente MCP](s10_ej2_cliente_mcp.py) para que arranque el servidor y consulte la documentación.
3. El [grafo de LangGraph](s10_ej3_multiagente.py) usa el buscador local. Comprueba si el revisor aprobó el borrador o se alcanzó el límite de revisiones.
4. En la [matriz de decisión](s10_ej4_matriz_decision.py), cambia un peso cada vez y compara la clasificación.

Los ejemplos 2 y 3 utilizan el modelo configurado en el curso. Para comprobar el flujo con respuestas simuladas, ejecuta `python -m pytest sesion_10_multiagente_frameworks/tests -q` desde la raíz.
