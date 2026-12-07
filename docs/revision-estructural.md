# Revisión estructural de `servicio_citas.py` y auditoría de la revisión con IA (Parte F)

## F.1 · Mi revisión estructural

Las líneas son las de `main` en `04c1bff`, después del fix de la Parte E.

| Smell o principio | Dónde (línea) | Severidad | Comentario con Conventional Comments |
|---|---|---|---|
| SRP | `ServicioCitas` (29–198) | Alta | `issue (blocking):` esta clase hace demasiado: valida, decide qué profesional se asigna, guarda en PostgreSQL, manda el SMS y encima responde con errores HTTP. Son cinco motivos para tocarla. Yo la dividiría en dominio, casos de uso y adaptadores (ADR-0001). |
| DIP | `__init__` (35), `reservar` (80, 131), `cancelar` (153, 155, 172) | Alta | `issue (blocking):` el servicio se fabrica él mismo lo que necesita: `create_engine`, `smtplib.SMTP` y `datetime.now()`. Así no puedo cambiarlos por dobles en las pruebas. Sin Docker no se prueba nada, y la regla de las 24 h no se puede comprobar de forma fiable (Parte E.4). Propongo puertos para el repositorio, el notificador y el reloj, y que se los pasen desde fuera. |
| OCP · dos fuentes de verdad | `DURACIONES` (15) frente a `reservar` (88–91) | Media | `issue (non-blocking):` la duración está en `DURACIONES`, pero también escrita a mano en un `if esp == "cardiologia"` con 45 y 30. Si mañana llega una especialidad de 60 minutos hay que cambiar los dos sitios, y si solo tocas el diccionario, `/especialidades` dirá 60 y la cita durará 30. Calcularía `fin` con `DURACIONES[esp]`. |
| DRY · código duplicado | `reservar` (122–134) y `cancelar` (163–175) | Media | `suggestion (non-blocking):` el envío del SMS (crear el `EmailMessage`, poner remitente y destinatario, abrir `smtplib.SMTP`, enviar y cerrar) está copiado en los dos métodos. Se podría dejar en un solo notificador (un adaptador SMTP) con un método por cada tipo de aviso. |
| Capa que conoce HTTP | `reservar` (70–111), `cancelar` (150–156) | Media | `issue (non-blocking):` la lógica de negocio lanza `HTTPException` de FastAPI, así que el dominio queda pegado al framework web. No se podría reutilizar desde otro sitio, por ejemplo un proceso por lotes. Haría excepciones de dominio propias y dejaría que la capa API las traduzca a 404, 409 y 422. |
| Consultas N+1 | `historial` (186–191) | Baja | `nitpick (non-blocking):` por cada cita del historial se hace otra consulta para sacar el nombre del profesional. Con un JOIN bastaría una sola. Con pocos datos no importa, no hay prisa. |

Las dos primeras filas bloquean porque son las que impiden probar sin infraestructura (RC-3 del plan). La primera es el ejemplo que da la guía.

## F.3 · Auditoría de la revisión de la IA

La revisión completa de la IA, sin retocar, está en [`E8_revision-ia.md`](evidencias/lab2/E8_revision-ia.md).

Las comprobaciones se hicieron el 07/12/2026 sobre el código de `main` en `04c1bff`, contra la API local (con datos ficticios) y con las pruebas de caracterización de la Parte E. El guion de comprobación no va al repositorio.

| Comentario de la IA (resumido) | Clasificación | Prueba que lo demuestra |
|---|---|---|
| 1.1 El solapamiento solo detecta citas con la misma hora de inicio (cardiología 10:00 y 10:15 van a la misma profesional) | Correcto | La consulta compara `inicio = :i` (L99-106). Lo fija `tests/caracterizacion/test_reservar.py:101` (Parte E) y está abierto como Issue #13 |
| 1.3 Cualquiera puede cancelar cualquier cita conociendo el id (IDOR) | Correcto | `cancelar` (L143-161) solo recibe el `id`, que es un `SERIAL` (L52); la API no pide nada más para cancelar |
| 1.6 y 1.7 La clase hace demasiado y el constructor crea sus propias dependencias | Correcto | Coincide con mis filas SRP y DIP de la F.1 (L29-38: `create_engine`, `crear_tablas()` y el SMTP dentro del `__init__`). Lo resolví en el refactor del PR #18 |
| 1.8 Credenciales en el código como valor por defecto de `DATABASE_URL` | Correcto | L31-34 de `04c1bff`. SonarQube Cloud lo marcó como S6698 (BLOCKER) y suspendió el gate de `main`; corregido en el PR #28 |
| 2.1 Un `inicio` con zona horaria acaba en 500 | Correcto | Comprobado contra la API: `inicio` = `2026-12-10T10:00:00+01:00` devuelve 500 (comparación de un datetime con zona con `datetime.now()` sin zona, L80) |
| 2.2 Cardiología a las 19:30 acaba a las 20:15, fuera de horario | Discutible | El código lo acepta (L86) y la caracterización lo fija (`test_horario.py:27`), pero el README dice que los **inicios** van de 08:00 a 19:30, no que la consulta cierre a las 20:00. La propia IA pide confirmarlo con negocio: es una duda de requisitos, no un bug demostrado |
| 2.3 Las duraciones están duplicadas en `DURACIONES` y en un `if/else` | Correcto | `DURACIONES` (L15) frente a L88-91. Es mi fila OCP de la F.1 |
| 2.5 Un teléfono numérico o un `inicio` nulo acaban en 500 | Discutible | Es cierto para la clase aislada, pero no para la aplicación: comprobado contra la API, los dos casos devuelven 422 porque la validación de la petición los rechaza antes de llegar al servicio. La IA solo vio un archivo y supuso el resto |
| 2.6 `+34600111222` y `600111222` se guardan como pacientes distintos | Correcto | Comprobado contra la API: reservo con `+34600999333` y el historial de `600999333` no muestra esa cita |
| 2.9 Consultas N+1 en el historial | Correcto | L188-191, una consulta por cita. Es mi fila N+1 de la F.1 (yo le puse severidad baja y la IA media) |
| Baja, L84: no se comprueban los microsegundos | Correcto | L84 solo mira `inicio.minute % 15` e `inicio.second` |
| §4 «El módulo no tiene tests, y el docstring (L3-4) lo reconoce» | Alucinación | En `04c1bff` ya existen las pruebas de caracterización (`tests/caracterizacion/`, 33 casos). El docstring L3-4 dice «nadie se atreve a tocarlo», no que no haya tests |
| §5 «Añadir `ruff` (reglas E, F, I, B, UP…)» | Alucinación | Ruff ya está configurado en `pyproject.toml` (L22-28) con las reglas E, F, W, I, B y UP; hoy además se ejecuta en el pre-commit y en G1 |

## Comparación de las dos revisiones

- **Lo que encontré yo y la IA también:** SRP, DIP (dependencias creadas dentro del servicio), duración duplicada, envío de SMS duplicado, `HTTPException` en la lógica de negocio y consultas N+1. Todo lo de mi tabla aparece también en la suya.
- **Lo que encontró la IA y yo no:** el control de acceso en `cancelar` e `historial` (1.3 y 1.4), las condiciones de carrera (1.2 y 2.7), el SMS enviado después del commit (1.5), la zona horaria (2.1), la normalización del teléfono (2.6) y las credenciales por defecto (1.8). El solapamiento (1.1) ya lo conocía por la Parte E, pero no lo puse en la F.1 porque no es un problema de estructura.
- **Lo que encontré yo y la IA no:** nada nuevo; mis seis filas están en su revisión. Tampoco menciona la inyección SQL del historial, pero es normal: en `04c1bff` ya estaba corregida.
- **Conclusión:** la IA cubre mucho más que yo, sobre todo en seguridad y concurrencia, pero solo vio un archivo y no el repositorio. Por eso se equivoca en lo que depende del contexto: dice que no hay tests, propone añadir Ruff, que ya está, y da por hecho un 500 que la API no devuelve. De 13 comentarios que comprobé, 2 son alucinaciones y 2 son discutibles. Sirve como lista de cosas que revisar, pero cada afirmación hay que comprobarla contra el código y la aplicación en marcha antes de abrir un Issue.
