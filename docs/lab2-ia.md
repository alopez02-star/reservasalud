He leído la política de uso de IA de la asignatura.

# Declaración de uso de IA · Lab 2 · E041

## Entrada 1

- **Herramienta:** Claude Code
- **Prompt:**

  Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request.
  Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja)
  y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo.
  [pegué el contenido de src/citas_api/servicio_citas.py en main, 04c1bff]
- **Código recibido:** la revisión completa, sin retocar, en `docs/evidencias/lab2/E8_revision-ia.md`
- **Dónde lo usé:** Parte F, Paso F.2 (revisión) y F.3 (auditoría en `docs/revision-estructural.md`)
- **Propósito:** el Paso F.2 pide una revisión del servicio heredado hecha por una IA para auditarla después en F.3.
- **Qué hace:** la IA revisó `servicio_citas.py` tal como estaba en `main` después del fix de la inyección (`04c1bff`). Ordenó los problemas por gravedad (alta, media y baja) y añadió un apartado de pruebas y otro de estilo y herramientas. Cada problema indica la línea, la regla, la gravedad y una propuesta. Yo clasifiqué 13 comentarios en correctos, discutibles o alucinaciones, cada uno con una prueba. Por ejemplo, el 2.5 es discutible: dice que un `inicio` nulo da un 500, y es cierto para la clase aislada, pero lo probé contra la API y da un 422, porque Pydantic rechaza la petición antes de llegar al servicio. Y el §4 es una alucinación: dice que el módulo no tiene tests, pero en `04c1bff` ya estaban las 33 pruebas de caracterización. No detectó la inyección SQL porque revisó el código ya corregido.
- **Evidencia de ejecución:** E8 y la tabla de auditoría de F.3 en `docs/revision-estructural.md`

## Entrada 2

- **Herramienta:** Claude Code
- **Prompt:**

  1. tengo este repositorio_sql.py con profesionales_de, guardar e historial. me falta
     obtener, actualizar y citas_activas_de con el mismo estilo, consultas fijas con
     parametros con nombre [pegué el fragmento del PDF y puertos.py]
  2. las consultas _CITAS_ACTIVAS_DE y _CITA_POR_ID construyen la Cita igual, se puede
     no repetir ese codigo?
- **Código recibido:** `src/citas_api/adaptadores/repositorio_sql.py`, líneas 66-82 (`_citas`), 95-96 (`citas_activas_de`) y 117-126 (`obtener` y `actualizar`)
- **Dónde lo usé:** Parte G, Paso G.4
- **Propósito:** completar el adaptador SQL del Paso G.4 (`obtener`, `actualizar` y `citas_activas_de`) con el mismo estilo que el fragmento de la guía.
- **Qué hace:** `actualizar` ejecuta `UPDATE citas SET estado = :s WHERE id = :id`. La sentencia es un texto fijo y `:s` e `:id` son parámetros que el driver envía por separado, así que un valor con comillas no puede cambiar la consulta (lo mismo que corregí en la Parte E). En el heredado ponía `'cancelada'` dentro del SQL; ahora el estado viene de la cita (`cita.cancelada()`), así que lo decide el dominio y el repositorio solo lo guarda. Usa `engine.begin()`, que abre una transacción y hace commit al terminar. `_citas` ejecuta una de las dos consultas fijas con el valor en `:v` y, como el `JOIN` trae el profesional en la misma fila, construye cada `Cita` con su `Profesional`. Los alias `pid`, `pnombre` y `pesp` evitan que esas columnas se confundan con las de la cita. `obtener` devuelve la primera cita o `None` si no existe, y entonces `CancelarCita` lanza `CitaNoEncontrada`.
- **Evidencia de ejecución:** E9

## Entrada 3

- **Herramienta:** Claude Code
- **Prompt:**

  ya tengo ReservarCita asi [pegué la clase]. hazme CancelarCita con comprobar_cancelable
  y el mismo texto de SMS que el heredado, y ConsultarHistorial que quite los espacios
  del telefono antes de llamar al repositorio
- **Código recibido:** `src/citas_api/aplicacion/citas.py:35-61` (`CancelarCita`, `ConsultarHistorial`)
- **Dónde lo usé:** Parte G, Paso G.3
- **Propósito:** los dos casos de uso que el Paso G.3 manda escribir siguiendo el patrón de `ReservarCita`.
- **Qué hace:** `CancelarCita` recibe el repositorio, el notificador y el reloj por el constructor. Al cancelar, primero busca la cita y, si no existe, lanza `CitaNoEncontrada` (la API responde 404). Después `comprobar_cancelable` lanza `OperacionNoPermitida` (409) si ya estaba cancelada, si ya pasó o si faltan menos de 24 horas. Si todo va bien, guarda la cita como cancelada y luego envía el SMS con el mismo texto que el heredado; el SMS va al final para no avisar de una cancelación que no se ha guardado. La hora sale del reloj inyectado y no de `datetime.now()`, por eso se puede probar a cualquier hora. `ConsultarHistorial` quita los espacios del teléfono antes de buscar, igual que el heredado, para que `"600 111 222"` encuentre las citas de `"600111222"`.
- **Evidencia de ejecución:** E9 y E10b

## Entrada 4

- **Herramienta:** Claude Code
- **Prompt:**

  con estos dobles [pegué dobles.py] quiero probar la regla de las 24 horas de CancelarCita
  con valores limite: 24h y 1 min, exactamente 24h y 23h 59min. la regla usa
  inicio - ahora < 24h. como lo hago con parametrize y un reloj fijo distinto en cada caso?
- **Código recibido:** `tests/unit/test_casos_de_uso.py` (`cancelar_a_las` y `test_regla_de_las_24_horas`)
- **Dónde lo usé:** Parte G, Paso G.7
- **Propósito:** probar la regla de las 24 horas, que en la Parte E no se podía probar de forma determinista, con sus valores límite.
- **Qué hace:** `cancelar_a_las` crea un `CancelarCita` con un `RelojFijo`, así que yo elijo qué hora es «ahora». Pongo «ahora» en el inicio de la cita menos la antelación de cada caso. La regla rechaza si faltan menos de 24 h (`<`, no `<=`): con 24 h y 1 min y con exactamente 24 h se cancela; con 23 h 59 min lanza `OperacionNoPermitida`, la cita sigue activa y solo hay un SMS, el de la reserva. Como no usa base de datos ni el reloj real, da lo mismo el día o la hora en que se ejecute.
- **Evidencia de ejecución:** E10a y E10b

## Entrada 5

- **Herramienta:** Claude Code
- **Prompt:**

  tengo que convertir estas dos tablas de particion de equivalencia y valores limite en
  una prueba parametrizada de pytest con ids legibles tipo "07:45", "08:00", mas una prueba
  de fin de semana [pegué conftest.py con dia_laborable y solicitud, y las dos tablas]
- **Código recibido:** `tests/caracterizacion/test_horario.py`
- **Dónde lo usé:** Parte E, Paso E.3
- **Propósito:** convertir las tablas de partición de equivalencia y valores límite del Paso E.3 en una prueba parametrizada.
- **Qué hace:** cada tupla `(hora, minuto, detalle)` es un caso que pytest ejecuta por separado. Si `detalle` es `None` la reserva debe aceptarse (201); si no, debe rechazarse con un 422 y ese mensaje. Hay un caso por clase (06:00 antes de abrir, 12:00 dentro, 21:00 después, 10:10 que no es múltiplo de 15) y tres por cada límite (07:45, 08:00 y 08:15; 19:15, 19:30 y 19:45). 08:00 y 19:30 son válidos porque la condición usa `<` para la apertura y `>` para el cierre. `ids=` hace que pytest muestre la hora en el nombre, por ejemplo `test_hora_de_inicio[07:45]`. Para el sábado, `5 - d.weekday()` da los días que faltan hasta el sábado, que es el día 5 de la semana. La última prueba fija que una cita de cardiología a las 19:30 termina a las 20:15 y se acepta; no lo corrijo porque es una prueba de caracterización.
- **Evidencia de ejecución:** E6

## Entrada 6

- **Herramienta:** Claude Code (Claude Opus 5.5), la misma revisión de la entrada 1
- **Prompt:**

  Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request.
  Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja)
  y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo.
  [pegué el contenido de src/citas_api/servicio_citas.py en main, 04c1bff]

  (es el mismo prompt de la entrada 1: el código sale de la propuesta 1.8 de esa revisión, la E8)
- **Código recibido:**

  ```python
  url = os.environ["DATABASE_URL"]
  ```
- **Dónde lo usé:** `src/citas_api/api/app.py`, commit `638a8e0` (PR #28, Issue #27)
- **Propósito:** quitar del código el usuario y la contraseña de la base de datos, que SonarQube marcó como vulnerabilidad (S6698) en el primer análisis de `main` y que ya proponía el punto 1.8 de la revisión de la E8 (Issue #29).
- **Qué hace:** antes se usaba `os.environ.get("DATABASE_URL", ...)` con una URL por defecto que llevaba `reservasalud:reservasalud`, es decir, credenciales en el código fuente. Con `.get`, si la variable no está definida se usa ese valor por defecto y la API se conecta a otra base sin avisar. Con `os.environ["DATABASE_URL"]`, si falta la variable se lanza un `KeyError` y la API no arranca, así que el fallo se ve enseguida. Por eso la variable tiene que estar definida donde se arranca la API: en `compose.yaml` para el contenedor y en `tests/caracterizacion/conftest.py`, que le pone un valor para las pruebas.
- **Evidencia de ejecución:** pipeline del PR #28 en verde ([ejecución](https://github.com/alopez02-star/reservasalud/actions/runs/47851664320)) y pipeline de `main` después de fusionar, también en verde ([ejecución](https://github.com/alopez02-star/reservasalud/actions/runs/47852317883))

## Entrada 7

- **Herramienta:** Claude Code
- **Prompt:**

  el pre-commit me falla con gitleaks: leaks found: 1, RuleID generic-api-key en
  sonar-project.properties linea 3. es la clave del proyecto de sonarcloud
  (alopez02-star_reservasalud), no es un secreto. como lo ignoro solo para esa linea
  sin usar --no-verify ni desactivar gitleaks? [pegué la salida completa del pre-commit]
- **Código recibido:**

  ```
  sonar-project.properties:generic-api-key:3
  ```
- **Dónde lo usé:** Parte I, Paso I.1, `.gitleaksignore` (PR #24)
- **Propósito:** que Gitleaks dejara de bloquear el commit por un falso positivo sin desactivarlo ni saltarme el hook con `--no-verify`.
- **Qué hace:** la línea `sonar-project.properties:generic-api-key:3` le dice a Gitleaks que ignore el hallazgo de la regla `generic-api-key` en la línea 3 de ese archivo. La regla saltó por la palabra «key» de `sonar.projectKey` y porque el valor parece aleatorio, pero es el identificador público del proyecto en SonarQube Cloud, no un secreto. Solo se ignora ese hallazgo: lo comprobé poniendo un token falso `ghp_…` en otro archivo y el commit se siguió bloqueando. Como incluye el número de línea, si esa línea se mueve habría que actualizarla.
- **Evidencia de ejecución:** E12a (Gitleaks bloquea un secreto real; el falso positivo ya no)

## Entrada 8

- **Herramienta:** Claude Code
- **Prompt:**

  tengo este esqueleto de parametrize con una fila [pegué el esqueleto]. me faltan cinco filas:
  paciente vacio, telefono corto, telefono con guiones, fecha ilegible y fecha pasada. los mensajes
  de error estan en servicio_citas.py [pegué reservar]. como pongo la fecha pasada para que no
  dependa del dia en que se ejecute?
- **Código recibido:** `tests/caracterizacion/test_reservar.py:71-119` (cinco filas del `parametrize` y el caso de las 10:15)
- **Dónde lo usé:** Parte E, Paso E.2
- **Propósito:** completar las cinco filas que faltaban del esqueleto parametrizado del Paso E.2 y fijar el caso de las 10:15.
- **Qué hace:** cada fila cambia un solo campo de una solicitud válida y comprueba que la API responde 422 con el mensaje exacto y que no envía ningún SMS. Las seis filas son especialidad desconocida, paciente vacío, teléfono corto, teléfono con guiones, fecha ilegible y fecha pasada. La fecha pasada la calculo como «ayer» a partir de `datetime.now()`, así siempre está en el pasado, se ejecute el día que se ejecute. Los `ids` hacen que cada caso salga con un nombre legible, por ejemplo `telefono-con-guiones`. La última prueba fija que una cita de cardiología a las 10:00 y otra a las 10:15 van a la misma profesional, aunque la primera dura hasta las 10:45, porque el código solo compara la hora de inicio y no el solapamiento. Lo dejé tal cual, con un comentario y un Issue, porque una prueba de caracterización fija lo que pasa hoy y la corrección va en otro cambio.
- **Evidencia de ejecución:** E6

## Entrada 9

- **Herramienta:** Claude Code
- **Prompt:**

  tengo que caracterizar cancelar y el historial: 204 con sms, cancelar dos veces 409,
  inexistente 404, una cancelada libera el hueco, historial ordenado con estado, sin citas
  lista vacia y /especialidades. como hago la de que libera el hueco si hay dos dermatologos?
  [pegué conftest.py y test_reservar.py]
- **Código recibido:** `tests/caracterizacion/test_cancelar_historial.py`
- **Dónde lo usé:** Parte E, Paso E.4
- **Propósito:** escribir las siete pruebas mínimas que pide el Paso E.4.
- **Qué hace:** la primera cancela una cita con antelación y comprueba el 204 y el SMS «Cita cancelada» con su destinatario y su texto exacto; antes de cancelar vacío el buzón para no contar el SMS de la reserva. Después compruebo que cancelar dos veces da 409 y que cancelar una cita que no existe da 404, con sus mensajes. Para ver que una cita cancelada libera el hueco, ocupo a los dos dermatólogos a la misma hora, cancelo la primera cita y la nueva reserva va al Dr. Pablo Santos. Las otras comprueban que el historial sale ordenado por fecha y con el estado de cada cita, que un paciente sin citas recibe una lista vacía y que `/especialidades` devuelve las tres con su duración. La regla de las 24 horas no la caractericé aquí porque la prueba no sería determinista.
- **Evidencia de ejecución:** E6

## Entrada 10

- **Herramienta:** Claude Code
- **Prompt:**

  tengo que pasar el envio de SMS de este servicio a un adaptador NotificadorSMTP que reciba
  host y puerto en el constructor y tenga enviar(telefono, asunto, texto), usando
  with smtplib.SMTP para que cierre la conexion aunque falle
  [pegué el bloque de envío de servicio_citas.py y el Protocol Notificador de puertos.py]
- **Código recibido:** `src/citas_api/adaptadores/notificador_smtp.py`
- **Dónde lo usé:** Parte G, Paso G.4
- **Propósito:** sacar el envío de SMS del servicio a un adaptador que cumpla el puerto `Notificador` (Paso G.4).
- **Qué hace:** `NotificadorSMTP` guarda el host y el puerto que recibe en el constructor. `enviar` construye el correo con el remitente, el asunto y el texto, y lo dirige al teléfono sin el `+` en `@sms.reservasalud.test`, porque la pasarela (Mailpit) convierte cada correo en un SMS. El `with smtplib.SMTP(...)` cierra la conexión aunque el envío falle, cosa que el heredado no hacía, y `timeout=10` evita que se quede esperando si el servidor no responde.
- **Evidencia de ejecución:** E9

## Entrada 11

- **Herramienta:** Claude Code
- **Prompt:**

  1. con estos dobles [pegué dobles.py y las dos pruebas de ejemplo de la guía] me faltan:
     sin profesionales libres lanza SinDisponibilidad y no envia sms, cancelar una cita
     inexistente y una pasada. como compruebo que no se ha enviado ningun sms nuevo si antes
     ya hubo dos reservas?
  2. y para test_api.py, como monto la app con crear_app y los dobles sin levantar docker?
     quiero ver que los errores salen como 404, 422 y 409
- **Código recibido:** `tests/unit/test_casos_de_uso.py:61-139` (salvo la regla de las 24 h) y `tests/unit/test_api.py`
- **Dónde lo usé:** Parte G, Paso G.7
- **Propósito:** escribir las pruebas mínimas que pide el Paso G.7, además de las dos de ejemplo de la guía, y comprobar que la API traduce bien los errores.
- **Qué hace:** en `test_casos_de_uso.py` pruebo los casos de error de reservar y cancelar sin base de datos. Para ver que sin profesionales libres no se envía ningún SMS, ocupo a los dos dermatólogos, guardo una copia de los mensajes enviados con `list(...)` y compruebo que después de la tercera reserva, que lanza `SinDisponibilidad`, la lista no ha cambiado. Para la cita pasada pongo el reloj un día después del inicio y compruebo que se rechaza y que la cita sigue activa. Las demás comprueban que una cita inexistente lanza `CitaNoEncontrada`, que no se puede cancelar dos veces, que una cita cancelada libera la franja y que el historial encuentra las citas aunque el teléfono lleve espacios. Uso un repositorio en memoria con estado y compruebo resultados, no qué métodos se llamaron. En `test_api.py` monto la aplicación con `crear_app` y los dobles, y con `TestClient` hago peticiones sin servidor ni Docker. Compruebo que cada error de dominio sale con su código y su mensaje: 404 si la cita no existe, 422 si los datos no son válidos y 409 si no hay profesionales libres.
- **Evidencia de ejecución:** E10a y E10b

## Entrada 12

- **Herramienta:** Claude Code
- **Prompt:**

  trivy me tumba el job G1 con 4 CVE altas en python-multipart 0.0.17 y dependabot propone
  subirla a 0.0.31. el codigo no tiene formularios ni subida de archivos. que diferencia hay
  entre actualizarla, quitarla o aceptar el riesgo? [pegué la tabla de trivy]
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte I, Paso I.4, decisión de la ADR-0003
- **Propósito:** entender las opciones ante las cuatro CVE altas que bloqueaban G1 antes de escribir la ADR-0003.
- **Qué hace:** la IA me explicó que antes de decidir hay que comprobar si la dependencia se usa, y las tres salidas posibles: eliminarla, actualizarla o aceptar el riesgo documentándolo. Lo comprobé yo: el `grep` en `src/` no encontró formularios ni subida de archivos, `pip show` no mostraba ningún paquete que la necesitara y había entrado con el commit «wip justificantes». Con eso decidí eliminarla y escribí la ADR-0003.
- **Evidencia de ejecución:** ADR-0003 (`docs/adr/0003-eliminar-python-multipart.md`) y las evidencias E13a/E13b del gate G1 (Trivy en rojo con `python-multipart`, en verde tras eliminarla)

## Entrada 13

- **Herramienta:** Claude Code
- **Prompt:**

  ruff check src me da B904 en servicio_citas.py:79. que significa y por que es un problema?
  [pegué el bloque try/except]
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte C, aviso B904 de `ruff check src`
- **Propósito:** entender el único aviso que dio `ruff check src` en la Parte C.
- **Qué hace:** la explicación fue que B904 avisa de que se lanza una excepción nueva dentro de un `except` sin encadenarla. Sin `from`, el traceback lo presenta como un segundo error que ocurrió por accidente mientras se manejaba el primero. Con `raise ... from exc` queda claro que la nueva excepción la causa la original, y con `from None` se oculta a propósito. En el código refactorizado ya está resuelto: `modelos.py` hace `raise DatosNoValidos("Fecha no válida") from exc`.
- **Evidencia de ejecución:** no aplica

## Entrada 14

- **Herramienta:** Claude Code
- **Prompt:**

  ruff format --check me dice "Would reformat: src/citas_api/main.py" pero no me dice que
  linea esta mal. como veo que cambiaria? [pegué main.py]
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte G, Paso G.5, `ruff format --check` sobre `main.py`
- **Propósito:** saber por qué el formateador rechazaba el `main.py` nuevo, si `--check` no decía qué línea fallaba.
- **Qué hace:** me explicó que `--check` solo indica qué archivo reformatearía y que `ruff format --diff` enseña el cambio sin aplicarlo. El cambio era una línea en blanco entre la documentación del módulo y el primer `import`. Lo arreglé con `ruff format` y volví a pasar `--check` para confirmarlo.
- **Evidencia de ejecución:** no aplica

## Entrada 15

- **Herramienta:** Claude Code
- **Prompt:**

  hago gh run view 47850057294 --log-failed | grep sql-construida-con-cadenas para la
  evidencia y no sale nada, pero en github veo que semgrep ha fallado. por que?
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte I, Paso I.6, evidencia E14a
- **Propósito:** entender por qué el `grep` sobre el log de la ejecución no encontraba el fallo de Semgrep.
- **Qué hace:** me explicó que `gh run view --log-failed` solo devuelve el log cuando ha terminado la ejecución completa; con otros jobs aún en marcha, el `grep` no encuentra nada aunque Semgrep ya haya fallado. Descarté esa primera evidencia, esperé a que terminara la ejecución y repetí la E14a.
- **Evidencia de ejecución:** no aplica

## Entrada 16

- **Herramienta:** Claude Code
- **Prompt:**

  hago curl localhost:8000/citas como dice la guia y me da connection refused, pero
  docker compose ps dice que la api esta running. que pasa? [pegué la salida de docker compose ps]
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte B, puertos de la API y Mailpit (evidencia E3)
- **Propósito:** entender por qué la API no respondía en el puerto 8000 que indica la guía.
- **Qué hace:** me explicó que en `compose.yaml` cada puerto va como «equipo:contenedor». La API escucha en el 8000 dentro del contenedor, pero en mi equipo está publicada en el 18000, y Mailpit en el 18025. Es el puerto estándar más 10000, para no chocar con servicios que ya tenga instalados. Lo anoté como errata en la bitácora y usé 18000 en la orden de la E3.
- **Evidencia de ejecución:** no aplica

## Entrada 17

- **Herramienta:** Claude Code
- **Prompt:**

  pongo from sqlalchemy import text en dominio/modelos.py para la prueba de fuego de G0 y el
  commit falla, pero luego miro el archivo y el import ya no esta. quiero que lo bloquee
  import-linter, no ruff [pegué la salida del pre-commit]
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte I, Paso I.6, prueba de fuego de la E12b
- **Propósito:** conseguir que la prueba de fuego de la E12b la bloqueara import-linter y no Ruff.
- **Qué hace:** me explicó que en el pre-commit Ruff se ejecuta antes que import-linter y con `--fix`. Como el import de prueba no se usaba (regla F401), Ruff lo borraba y, cuando le tocaba a import-linter, ya no había nada que bloquear. Con `# noqa: F401` Ruff ignora esa regla en esa línea, y entonces import-linter rompió dos contratos. Aprendí que hay que mirar qué hook bloquea el commit, no solo que no se cree.
- **Evidencia de ejecución:** E12b (G0: import-linter bloquea el import prohibido)

## Entrada 18

- **Herramienta:** Claude Code
- **Prompt:**

  en el PR de los gates sonarqube estaba en verde, pero al fusionar el analisis de main
  suspende el quality gate por una vulnerabilidad S6698 en api/app.py, que no toque en ese PR.
  por que no salio en el PR? [pegué el aviso de sonarqube y las líneas de app.py]
- **Código recibido:** no aplica
- **Dónde lo usé:** Parte I, hallazgo S6698 de SonarQube en `main` (Issue #27, PR #28)
- **Propósito:** entender por qué el gate de SonarQube (G2) pasó en el PR #24 y suspendió después en `main`.
- **Qué hace:** me explicó que el análisis de un PR solo evalúa el código que cambia ese PR, y `api/app.py` no estaba en el #24. El análisis de `main` revisa la rama entera, y ahí apareció la vulnerabilidad S6698: la URL por defecto de la base de datos llevaba usuario y contraseña. Era lo mismo que proponía la revisión de la E8. Lo corregí en el Issue #27 y el PR #28 (entrada 6) y después `main` quedó en verde y con 0 vulnerabilidades.
- **Evidencia de ejecución:** PR #28 e Issue #27 (corrección del S6698); el análisis de `main` quedó en verde con 0 vulnerabilidades (pipeline en la entrada 6)

## Entrada 19

- **Herramienta:** Claude Code
- **Prompt:**

  1. como escribo con conventional comments una pregunta en un PR sobre de donde sale
     el umbral de 10 segundos del riesgo RC-3 del plan de calidad? que no bloquee
  2. y una sugerencia en el PR de la inyeccion para que no vuelvan los f-strings dentro de
     text(...), algo como una regla de semgrep
- **Código recibido:** no aplica (texto de los comentarios de revisión de la cuenta Tubolimones y de mis respuestas como autor)
- **Dónde lo usé:** Parte F, Paso F.4 (comentarios de los PR #12, #15, #16 y #30 de la bitácora) y revisiones de los PR #18, #20, #22, #24 y #28
- **Propósito:** escribir mis comentarios de revisión con el formato de Conventional Comments y publicarlos desde la cuenta revisora.
- **Qué hace:** yo decidí qué preguntar en cada PR (#12 y #16) y la IA me ayudó con la etiqueta y la redacción. La etiqueta va al principio del comentario: `question:` sirve para pedir una aclaración sin exigir un cambio, así que no bloquea la fusión del PR, y `suggestion:` propone una mejora que el autor puede aceptar o dejar para más adelante. Del texto propuesto quité la parte que daba la solución en la pregunta del PR #12, porque quería que el autor explicara de dónde salía el umbral. Como el grupo es impar, por indicación del profesor el revisor de mis PR es mi segunda cuenta, Tubolimones. Claude Code redactó en inglés los comentarios de esa cuenta en los PR #12, #15, #16, #18, #20, #22, #24, #28 y #30, y mis respuestas como autor, y los publicó desde la terminal con `gh`, cambiando entre mi cuenta y la de Tubolimones. También publicó las aprobaciones de Tubolimones.
- **Evidencia de ejecución:** los comentarios de revisión (Conventional Comments) y sus respuestas en esos PR; los de F.4 están enlazados en la tabla de la bitácora
