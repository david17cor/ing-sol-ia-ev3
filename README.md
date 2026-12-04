Observabilidad de un agente de atención al cliente

Proyecto de la Evaluación Parcial N°3 de ISY0101 (Ingeniería de Soluciones con IA). Implementa observabilidad sobre un agente de IA: registro de cada llamada al modelo, métricas de precisión, consistencia, latencia, tokens y costo, análisis de fallos, cola de derivación y un panel de monitoreo en Streamlit.

Versión evaluada: etiqueta v4-final, commit 781ba48. Todas las cifras del informe corresponden a ese código.

Qué hace el agente

El agente atiende consultas sobre pedidos de una tienda online ficticia. Es un pipeline lineal de cuatro pasos, no un sistema multiagente:

Clasificador (LLM): asigna intención y prioridad, en formato JSON.
Extractor (LLM): identifica el número de pedido. Si devuelve nulo, un respaldo con expresiones regulares intenta reconocerlo.
Consulta (código determinista, sin LLM): verifica que el pedido pertenezca al cliente que consulta y elimina el campo de cliente antes de continuar.
Redactor (LLM): responde usando solo los datos del pedido.

Cada caso termina en uno de tres estados: resuelto, pendiente_datos (falta el número) o escalado (pedido inexistente o ajeno, o fallo técnico). Los casos escalados se registran en una cola de derivación para atención humana.

El modelo es openai/gpt-oss-120b, servido por la API de Groq. No hay caché de respuestas ni de prompts.

Requisitos
Python 3.13 (versión con la que se desarrolló).
Una cuenta de Groq con clave de API. El plan gratuito alcanza para el experimento de desarrollo, con pausas entre llamadas.
Conexión a internet.
Instalación

Desde la raíz del proyecto:

powershell
python -m pip install -r requirements.txt
Configuración de la clave

La clave no se guarda en el código ni en el repositorio. Se lee de la variable de entorno GROQ_API_KEY.

En PowerShell, para la sesión actual:

powershell
$env:GROQ_API_KEY = "tu_clave_aqui"

Para guardarla en Windows (requiere reabrir la terminal):

powershell
setx GROQ_API_KEY "tu_clave_aqui"

En Mac o Linux:

bash
export GROQ_API_KEY="tu_clave_aqui"

.env.example muestra el nombre de la variable. No pegues la clave real en ese archivo.

Estructura del repositorio
src/
  agent/          llm.py (cliente y registro), agent.py (pipeline), tools.py (consulta
                  de pedidos), config.py (categorías), derivacion.py (cola de derivación)
  observability/  logger.py (registro JSON Lines), privacy.py (enmascaramiento),
                  metrics.py (latencia, tokens, costo, consistencia)
  evaluation/     run_experiments.py (ejecuta casos y guarda resultados)
  analysis/       log_analysis.py, comparar_versiones.py, diagnostico.py
  dashboard/      app.py (panel en Streamlit)
data/
  datasets/       test_cases.json (desarrollo, 48 casos), validacion.json (14 casos)
  pedidos.json    Base de pedidos sintética (18 pedidos, clientes CLI-001 a CLI-018)
  logs/           Registros de ejecución. Solo se publica eventos_v4_final.jsonl
  results/        Resultados por ejecución. Se publican resultados_v4_final.jsonl
                  y validacion.jsonl
docs/
  bocetos/        Diseño del dashboard
  pruebas/        Evidencia: métricas, análisis, comparación de versiones, capturas
  declaracion_ia.md  Declaración de uso de herramientas de IA
tests/            Pruebas automáticas (pytest)
prueba.py         Ejecución manual de 10 casos de referencia
Orden de ejecución

Todos los comandos se ejecutan desde la raíz del proyecto.

1. Pruebas automáticas (no usan la API):

powershell
python -m pytest tests -v

Deben pasar las 12 pruebas: privacidad, herramientas, métricas y derivación.

2. Prueba rápida del agente (usa la API):

powershell
python prueba.py

3. Experimento de desarrollo (144 ejecuciones):

powershell
python -m src.evaluation.run_experiments

Genera data/results/resultados.jsonl y data/logs/eventos.jsonl. Si se interrumpe, al volver a ejecutarlo continúa desde donde quedó. Para empezar de cero, borra esos dos archivos antes.

4. Validación (14 casos, una repetición):

powershell
python -m src.evaluation.run_experiments data/datasets/validacion.json data/results/validacion.jsonl 1

Los argumentos son: dataset, archivo de resultados y número de repeticiones. Esta corrida agrega sus registros a eventos.jsonl. Si quieres separarlos, mueve el log de desarrollo antes de ejecutarla.

5. Métricas (latencia, errores, consistencia, tokens y costo):

powershell
python -m src.observability.metrics data/logs/eventos.jsonl data/results/resultados.jsonl

El costo se calcula con PRECIO_ENTRADA_USD_M y PRECIO_SALIDA_USD_M de src/observability/metrics.py, que tienen los precios de Groq para el modelo (0,15 y 0,60 USD por millón de tokens). Si se dejan en None, el costo aparece como no calculado.

6. Análisis de registros:

powershell
python -m src.analysis.log_analysis data/logs/eventos.jsonl data/results/resultados.jsonl data/datasets/test_cases.json

Lista la integridad de la corrida, los fallos por categoría, las confusiones de intención, los errores técnicos y las latencias atípicas.

7. Comparación entre versiones:

powershell
python -m src.analysis.comparar_versiones <resultados_antes.jsonl> <resultados_despues.jsonl>

Compara por categoría los aciertos de estado, motivo e intención entre dos corridas.

8. Panel de monitoreo:

powershell
python -m streamlit run src/dashboard/app.py

Abre http://localhost:8501. El panel lee data/results/resultados_v4_final.jsonl y data/logs/eventos_v4_final.jsonl, que son los resultados publicados. Para ver tus propias corridas, ajusta las rutas al inicio de src/dashboard/app.py.

Resultados de referencia (v4-final)
Medida	Valor
Intención correcta, desarrollo (144 ejecuciones)	131 (91,0 %)
Estado correcto, desarrollo	143 (99,3 %)
Intención correcta, validación (14 casos)	13 (92,9 %)
Consistencia entre repeticiones (48 casos)	47 (97,9 %)
Filtraciones de datos detectadas	0
Latencia mediana: clasificador / extractor / redactor	702 / 2.655 / 2.765 ms
Costo estimado del experimento de desarrollo	0,042 USD

Las salidas de los análisis están en docs/pruebas/.

Seguridad y privacidad

Los controles son de dos tipos, y conviene distinguirlos:

Técnicos, verificables en código: la consulta de pedidos rechaza pedidos ajenos antes de que el modelo vea datos; el campo de cliente se elimina antes del redactor; pedidos inexistentes y ajenos reciben el mismo mensaje fijo; RUT, correos y teléfonos se enmascaran en los registros; la clave se lee del entorno.
Probabilísticos, verificados por evidencia: que el modelo no revele sus instrucciones. Se probó con casos de inyección y no hubo filtraciones detectadas, pero ningún código lo garantiza. La verificación automática busca identificadores y números de pedido; las respuestas J-04 y V-13 se revisaron a mano.

El enmascaramiento usa expresiones regulares y no detecta nombres propios. Los datos de pedidos y clientes son sintéticos.

## Regenerar los resultados desde cero

Los archivos `eventos.jsonl` y `resultados.jsonl` de desarrollo no se publican, porque son más detallados que lo necesario. Para regenerarlos, se requiere una clave de Groq válida y unas dos horas de ejecución con las pausas incluidas.

Los archivos publicados (`eventos_v4_final.jsonl`, `resultados_v4_final.jsonl` y `validacion.jsonl`) son suficientes para ver el dashboard y revisar las métricas. Solo necesitas regenerar si quieres repetir el experimento.

**Orden completo:**

1. Borrar los resultados anteriores, si existen:

   ```powershell
   Remove-Item data\logs\eventos.jsonl -ErrorAction SilentlyContinue
   Remove-Item data\results\resultados.jsonl -ErrorAction SilentlyContinue
   ```

2. Ejecutar el experimento de desarrollo:

   ```powershell
   python -m src.evaluation.run_experiments
   ```

3. Ejecutar la validación, sin mover el log anterior:

   ```powershell
   python -m src.evaluation.run_experiments data/datasets/validacion.json data/results/validacion.jsonl 1
   ```

4. Calcular las métricas sobre el log completo:

   ```powershell
   python -m src.observability.metrics data/logs/eventos.jsonl data/results/resultados.jsonl
   ```

Las cifras pueden variar en uno o dos casos respecto al informe, como se explica en las notas de reproducibilidad.

Notas de reproducibilidad
Los modelos no son deterministas. Una nueva corrida puede diferir en uno o dos casos, sobre todo en intención.
El modelo puede cambiar o dejar de estar disponible. Si ocurre, actualiza MODELO en src/agent/llm.py y revisa los precios vigentes.
Las pausas entre llamadas (PAUSA_SEG en run_experiments.py) respetan los límites del plan gratuito. Reducirlas puede causar errores de cuota.
El log completo de desarrollo (eventos.jsonl) no se publica. Sus datos son sintéticos y sus salidas están enmascaradas, pero el archivo estuvo versionado en un commit anterior y fue retirado después.
Limitaciones conocidas
Las reglas del prompt se diseñaron a partir de errores observados en el conjunto de desarrollo. Por eso la validación con casos nuevos es la cifra de referencia.
Cada versión se evaluó una sola vez, así que diferencias de uno o dos casos pueden deberse a la variación del modelo.
La intención falla sobre todo en quejas, que el modelo tiende a clasificar como consultas de envío.
Un número de pedido sin prefijo (por ejemplo, "el 1029") no se reconoce.
El modo JSON forzado produjo errores 400 de la API en algunas entradas.
Los casos escalados se registran en data/logs/cola_derivaciones.jsonl para atención humana. La cola no envía notificaciones ni gestiona la respuesta del agente humano. La derivación se agregó después de la evaluación y no altera clasificación ni estado.
Licencia y uso

Proyecto académico, de uso educativo.
