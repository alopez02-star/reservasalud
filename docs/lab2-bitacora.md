# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Las cifras que pide la guía se copian aquí; el anexo de evidencias las referencia.

## Sesión 1 (Partes 0 a C)

### Parte 0 · Equipo

Versiones comprobadas en Ubuntu 24.04 (WSL2):

- `python3 --version` → Python 3.12.3
- `git --version` → git 2.43.0
- `gh --version` → gh 2.106.0
- `make --version` → GNU Make 4.3
- `docker --version` → Docker 29.8.2
- `docker compose version` → Docker Compose v5.5.1

`docker ps -a --filter name=oralab-26ai`:

```
CONTAINER ID   IMAGE                                                COMMAND                  CREATED       STATUS                    PORTS                    NAMES
e38ca20e9401   container-registry.oracle.com/database/free:latest   "/bin/bash -c $SCRIP…"   6 weeks ago   Exited (255) 5 days ago   0.0.0.0:1521->1521/tcp   oralab-26ai
```

En la lista aparece oralab-26ai con estado Exited (255) 5 days ago: es el contenedor que creé en Bases de Datos con Docker Desktop, y está parado, no borrado. Que Ubuntu lo vea significa que usa el Docker de Docker Desktop a través de WSL, y por eso no instalo Docker Engine dentro de Ubuntu: ese otro Docker ocultaría este contenedor.

**Docker Compose:** tengo la versión 5.5.1, que cumple el mínimo de la 2.x. La guía pide la 2.x o posterior porque `docker compose` (plugin, con espacio) sustituyó al antiguo `docker-compose` (v1), que ya no tiene soporte. Lo necesita el `compose.yaml` del proyecto, que usa `healthcheck` y `depends_on` con `condition: service_healthy` para que la API espere a que PostgreSQL esté sano.


### Parte A · Repositorio en GitHub

- Repositorio público `alopez02-star/reservasalud`, con los 15 commits del equipo fundador y la etiqueta `lab2-inicio`.
- Cambios por Issue → rama → PR: #2 (plantilla de PR), #4 (Dependabot) y #6 (carpeta de evidencias, E1, E2 y E2b).
- Revisor: la cuenta `Tubolimones`
- Regla `main protegida` activa, sin excepciones. El push directo a `main` queda rechazado (E2, GH013, salida 1).

**A.7 · Política de uso de IA.** Copiar una función de una IA y declararlo bien no te cuesta nada: ejecutas el código, explicas con tus palabras qué hace, dices para qué lo usaste y adjuntas el código y el prompt. Que un agente haga tus commits sí te cuesta. Con el descuento D2 se resta el 35 % de la nota o 3 puntos, lo que sea mayor, y eso pasa aunque entiendas todo. Un 8,0 se queda en 5,0. En los dos casos, después, la nota se multiplica por el factor del control de autoría.

Creo que la política los separa porque en uno sigues tú al mando y en el otro no. Si copias una función, la lees, la pruebas y decides tú meterla en el repositorio. Si el agente hace el commit, es él quien decide qué entra, y tú solo le diste la orden.

Además, un commit es la prueba de que una persona hizo ese cambio y se hizo responsable de él. Si el historial lo escribe un agente, ya no enseña cómo trabajaste tú. Por eso el descuento no depende de si lo entiendes: lo que se pierde es la prueba de que fuiste tú.

Copiar de la documentación o de un foro es normal en la profesión, y la asignatura no lo penaliza. Lo que quiere ver es que entiendes lo que metes en tu proyecto y que sabes de dónde viene.

Es lo mismo que hacías en el Lab 1 con la SBOM: saber el origen de cada dependencia para poder revisarla. Declarar de dónde sale un fragmento de código es aplicar esa misma idea al código. Se trata de que se pueda seguir quién hizo qué, y no de prohibir la IA.

### Parte B · Puesta en marcha

**Errata de la guía:** los puertos reales son 18000 (API y `/docs`) y 18025 (Mailpit), no 8000 y 8025
(`compose.yaml` usa «estándar + 10000»). Lo he tenido en cuenta en la orden de la E3.

**B.1.** `make entorno` y `make arrancar` correctos. Los tres contenedores arriba (PostgreSQL y Mailpit en
estado healthy). `GET /salud` → `{"estado":"ok"}`.

**B.2.** Reserva 1 desde el formulario de `/docs`: respuesta 201, cardiología de 10:00 a 10:45. Reserva 2 e
historial con curl. Tres SMS visibles en Mailpit (E3: `E3_20261206T234201Z.txt`). Fechas usadas: 14/12 y 15/12/2026.

**B.3 · Reglas de negocio** (leídas en `servicio_citas.py`)

`reservar`:

- Especialidad que no es cardiología, dermatología ni medicina general → 422 «Especialidad desconocida»
- Falta paciente o teléfono → 422 «Faltan datos del paciente»
- Teléfono con menos de 9 dígitos o con caracteres que no son dígitos → 422 «Teléfono no válido»
- Fecha ilegible → 422 «Fecha no válida»
- Fecha anterior a ahora → 422 «No se puede reservar en el pasado»
- Sábado o domingo → 422 «La consulta no abre en fin de semana»
- Minutos distintos de 00, 15, 30 o 45 → 422 «Las citas empiezan cada 15 minutos»
- Antes de las 08:00 o después de las 19:30 → 422 «Fuera del horario de consulta»
- Todos los profesionales de la especialidad ocupados a esa hora → 409 «No hay profesionales libres»
- Duración: 45 min en cardiología, 30 min en las demás. Se asigna el primer profesional libre por orden de id.

`cancelar`:

- La cita no existe → 404 «La cita no existe»
- Ya estaba cancelada → 409 «La cita ya estaba cancelada»
- La cita ya ha pasado → 409 «La cita ya ha pasado»
- Faltan menos de 24 horas → 409 «Solo se puede cancelar con 24 horas de antelación»

Rechazos que probé en `/docs` (`POST /citas`):

1. Sábado: `{"especialidad":"cardiologia","paciente":"Paciente Prueba","telefono":"600123456","inicio":"2026-12-19T10:00:00"}`
   → 422 «La consulta no abre en fin de semana».
2. Hora que no es múltiplo de 15: el mismo cuerpo con `"inicio":"2026-12-14T10:10:00"` → 422 «Las citas empiezan cada 15 minutos».
3. Teléfono demasiado corto: el mismo cuerpo con `"telefono":"12345"` y `"inicio":"2026-12-14T10:00:00"` → 422 «Teléfono no válido».

Tres motivos distintos, los tres con el mismo código 422: la API distingue el error por el mensaje, no por el código.
(Los 409 de `cancelar` y de «No hay profesionales libres» no los he probado aún: los caracterizaré en la Parte E.)

**B.4 · Mapa de componentes**

Me han salido **tres** flechas rojas: de `ServicioCitas` a PostgreSQL (`create_engine` y el SQL), a Mailpit
(`smtplib.SMTP`) y al reloj del sistema (`datetime.now()`). Como `ServicioCitas` crea él mismo esas
dependencias, no puedo probar `reservar` sin Docker: necesita un PostgreSQL y un servidor SMTP reales, y las reglas
de fecha dependen de la hora a la que se ejecute la prueba.

Dibujo (a pasar a papel o a VS Code; las flechas con `==>` van en rojo):

```
navegador / curl --> main.py --> ServicioCitas ==> PostgreSQL      (create_engine + SQL)
                                      |        ==> Mailpit (SMTP)  (smtplib.SMTP)
                                      |        ==> reloj del sistema (datetime.now())
```

Las flechas del navegador a `main.py` y de `main.py` a `ServicioCitas` son Python puro y van en negro.

### Parte C · Diagnóstico

**C.1 · SonarQube Cloud, línea base de `main`** (proyecto `alopez02-star_reservasalud`, código nuevo: Previous version; E4)

| Medida | Valor | Qué me dice |
|---|---|---|
| Lines of Code | 431 | El proyecto es pequeño: cualquier cifra de deuda hay que leerla en relación con ese tamaño. |
| Maintainability rating y número de issues | A; 35 issues (28 de mantenibilidad y 7 de seguridad) | La nota A engaña: 27 de los 28 son de los scripts de shell del laboratorio; en el código Python solo hay uno, y es crítico (complejidad cognitiva 18 en `reservar`, máximo 15). |
| Technical Debt | 89 min (1 h 29 min) | Lo que SonarQube estima que costaría corregir los problemas de mantenibilidad. |
| Technical Debt Ratio | 0,7 % | Deuda frente al coste estimado de escribir el código de nuevo; por debajo del 5 % da la nota A. |
| Security issues y Security Hotspots | 7 vulnerabilidades (3 bloqueantes) y 0 hotspots | Las bloqueantes son la inyección SQL en `historial()` y la contraseña de PostgreSQL escrita en `compose.yaml` y en `servicio_citas.py`. Que la nota de mantenibilidad sea A no dice nada de la seguridad. |
| Duplications | 0,0 % | No hay código copiado y pegado. |

**C.2 · Ruff y complejidad ciclomática**

`ruff check src` encuentra un único problema: B904 en `servicio_citas.py:79` (se lanza `HTTPException` dentro de un `except ValueError` sin `from err` ni `from None`).

V(G) de `cancelar`, a mano:

1. Pregunta: cuántos caminos independientes tiene `cancelar` y cuántas pruebas necesita como mínimo.
2. Datos: los predicados de `cancelar`. No tiene `for`, `while` ni `except`; el `with` no es una decisión y los `raise` son consecuencia de un `if`.
3. Fórmula: V(G) = P + 1.
4. Sustitución: hay 4 `if` (la cita no existe, ya cancelada, ya ha pasado, menos de 24 horas), así que P = 4 y V(G) = 4 + 1 = 5.
5. Comprobación: Ruff da `cancelar` con 5, igual que mi cálculo.
6. Interpretación: `cancelar` necesita al menos 5 pruebas. Sin controlar el reloj puedo escribir de forma fiable 3: la cita que no existe, la cita ya cancelada y la cancelación correcta de una cita lejana. Las otras 2 («ya ha pasado» y «menos de 24 horas») comparan con `datetime.now()`: una cita en el pasado no se puede crear con `reservar`, y una cita a menos de 24 horas depende de la hora a la que se ejecute la prueba.

Ruff para el resto de funciones de `servicio_citas.py`: `reservar` 13, `cancelar` 5, `crear_tablas` 3, `historial` 2 (`__init__` 1). En `main.py` todas las funciones tienen V(G) 1.

Umbral que propondría para el código nuevo: V(G) máxima de 10, que es el valor por defecto de Ruff y el límite clásico de McCabe. Con 10 una función todavía se puede probar con un número razonable de casos; `reservar`, con 13, ya lo supera y es la que más cuesta probar.

**C.3 · Hotspots y bus factor**

| Archivo | Cambios (commits) | Suma de V(G) de sus funciones | Cambios × V(G) |
|---|---|---|---|
| `src/citas_api/servicio_citas.py` | 10 | 24 (13 + 5 + 3 + 2 + 1) | 240 |
| `src/citas_api/main.py` | 3 | 5 (5 funciones de V(G) 1) | 15 |

El hotspot es `servicio_citas.py`: 240 frente a 15, 16 veces la puntuación de `main.py`. Es el archivo que más cambia y el más complejo a la vez.

Bus factor: de los 10 commits que tocan `servicio_citas.py`, 8 son de Marta Ruiz (80 %) y 2 de Óscar Lema. Casi todo el conocimiento del archivo más delicado está en una sola persona: si Marta se va o no está disponible, nadie más conoce bien las reglas de negocio, y cualquier cambio será más lento y más arriesgado.

Conventional Commits: 4 de los 15 mensajes del equipo fundador siguen el formato (`chore:`, `feat(dominio):`, `docs:` y `fix:`). Los otros 11 son mensajes libres, como «hotfix horario hasta 19:30» o «wip justificantes».

**C.4 · Ratio de deuda técnica**

1. Pregunta: qué proporción del coste de escribir citas-api habría que invertir para eliminar su deuda técnica, y qué calificación le corresponde.
2. Datos (C.1): L = 431 líneas; D = 89 min (1 h 29 min, menos de un día, así que no hay que convertir días de 8 h); c = 30 min/línea.
3. Fórmula: Ratio = D / (c × L).
4. Sustitución: Ratio = 89 min / (30 min/línea × 431 líneas) = 89 / 12 930 = 0,0069 = 0,69 %.
5. Comprobación: redondeado da 0,7 %, igual que el Technical Debt Ratio de SonarQube (`sqale_debt_ratio` = 0.7 en la E4). Está entre 0 % (sin deuda) y 100 % (tan caro como rehacerlo).
6. Interpretación: 0,69 % es menor que el 5 %, así que la calificación de mantenibilidad es A. Esa A no refleja el miedo del equipo a tocar el código. Lo que he visto en C.2 y C.3 dice lo contrario: `reservar` tiene V(G) 13, `servicio_citas.py` es un hotspot 16 veces mayor que `main.py`, el 80 % de sus cambios son de una sola persona y `ServicioCitas` no se puede probar sin Docker. Además, 27 de los 28 problemas que suman esa deuda están en los scripts de shell, no en el código de la aplicación. El ratio solo cuenta reglas de code smells, no el diseño ni el historial, por eso hace falta combinar varias métricas.

**C.5 · Inyección SQL en el historial**

`historial()` construye la consulta con una f-string: `f" WHERE telefono = '{tel}' ORDER BY inicio"`. El teléfono llega de la URL y se pega dentro del SQL sin parámetros.

Prueba contra mi API local (puerto 18000, no 8000):

- `curl -s "localhost:18000/pacientes/600111333/citas"` devuelve 1 cita, la del paciente pedido.
- `curl -s "localhost:18000/pacientes/x'%20OR%20'1'='1/citas"` devuelve las 3 citas de la base de datos, de pacientes distintos.

Cualquiera puede leer las citas de todos los pacientes: son datos de salud, categoría especial del RGPD.

Lo he documentado en un aviso de seguridad privado (Security, Advisories, borrador), sin el ataque detallado.

Severidad asignada: crítica. Por CVSS 3.1 lo demostrado (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N) da 7,5, alta, pero la subo a crítica porque no hace falta autenticarse, el ataque es trivial y lo que se filtra son datos de salud de terceros, cuya fuga obliga a notificar a la autoridad de protección de datos.

Plazo según el plan de ReservaSalud (crítica 48 h, alta 7 días): 48 horas.

SonarQube sí la detectó en C.1: es una vulnerabilidad de severidad Blocker, regla `pythonsecurity:S3649` («SQL Injection via HTTP request»), en `servicio_citas.py:179`. Pero quedaba escondida: el proyecto sale con nota A en mantenibilidad y la vulnerabilidad es solo una de las 7 de seguridad, junto a avisos menores como el de STARTTLS. Si solo miras la nota, no la ves.

## Sesión 2 (Partes D a F)

### Parte D · Plan de ACS v0.1

- Plan `docs/quality/PLAN-ACS.md` en versión 0.1 con los requisitos RC-1 a RC-6, los gates G0 a G6 y la línea base de la Parte C. ADR-0001: arquitectura hexagonal.
- PR #12 (Issue #11). Tubolimones preguntó (`question:`) de dónde sale el umbral de 10 s de RC-3; respondí que es un límite holgado que mediré en la Parte G (G.8). Fusionado.

### Parte E · Pruebas de caracterización

Suite de caracterización en `tests/caracterizacion/` (PR #15), con la prueba de seguridad: 33 casos en verde después de corregir la inyección (E6).

**E.2 · Cardiología 10:00 y 10:15.** La cita de las 10:15 se asigna a la misma profesional que la de las 10:00, aunque se solapan 30 minutos: la comprobación de «ocupado» solo compara la hora de inicio. Lo he fijado en una prueba con un comentario y lo he descrito en el Issue #13. No se corrige en este laboratorio.

**E.3 · Partición de equivalencia y valores límite**

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
|---|---|---|
| Antes de la apertura | No válida (422 «Fuera del horario de consulta») | 06:00 |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | 12:00 |
| Después del último inicio permitido | No válida (422 «Fuera del horario de consulta») | 21:00 |
| Minuto que no es múltiplo de 15 | No válida (422 «Las citas empiezan cada 15 minutos») | 10:10 |
| Sábado o domingo | No válida (422 «La consulta no abre en fin de semana») | Sábado a las 10:00 |

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
|---|---|---|---|
| Apertura (08:00), con paso de 15 min | 07:45 → 422 | 08:00 → 201 | 08:15 → 201 |
| Último inicio (19:30), con paso de 15 min | 19:15 → 201 | 19:30 → 201 | 19:45 → 422 |

Los dos límites son válidos: la condición usa `<` para la apertura y `>` para el cierre, así que 08:00 y 19:30 entran.

Pregunta incómoda: una cita de cardiología a las 19:30 termina a las 20:15 y la API la acepta (201), porque el horario solo comprueba la hora de inicio.

**E.4 · Regla de las 24 horas.** No he escrito una prueba de caracterización para esta regla. La cita tendría que empezar mañana, pero mañana puede ser sábado o la hora puede quedar fuera del horario: la prueba pasaría o fallaría según el día y la hora a la que se ejecute. Sería una prueba no determinista, porque `cancelar` lee el reloj del sistema con `datetime.now()`. En la Parte G, con el reloj como puerto, se podrá probar a cualquier hora.

**E.5 · Inyección SQL.** La prueba `test_historial_no_es_vulnerable_a_inyeccion_sql` falló antes de corregir (E7a, salida 1) y pasó después de usar una consulta parametrizada (E7b). PR #16 con la tabla Findings addressed; Tubolimones propuso (`suggestion:`) una regla de Semgrep, que llegó en la Parte I. El aviso de seguridad privado quedó cerrado con la versión corregida 1.0.0.

### Parte F · Revisión estructural y revisión con IA

Mi revisión SOLID, la auditoría de la revisión de la IA y la comparación de las dos están en [`docs/revision-estructural.md`](revision-estructural.md). La revisión de la IA, tal cual, es la E8.

**F.4 · Revisión del trabajo de un compañero.** Como el grupo es impar, no tengo el repositorio de ningún compañero que revisar. Por indicación del profesor, quien revisa mi repositorio es mi segunda cuenta, Tubolimones. Como F.4 cuento los comentarios que dejé con esa cuenta en mis PR del plan y de la caracterización, y en los siguientes. Todos siguen Conventional Comments:

| PR | Comentario | Enlace |
|---|---|---|
| #12 (plan de ACS) | `question:` de dónde sale el umbral de 10 s de RC-3 | [comentario](https://github.com/alopez02-star/reservasalud/pull/12#discussion_r4819642807) |
| #15 (caracterización) | `question:` el límite de las 19:30, cuando una cita de cardiología termina a las 20:15 | [comentario](https://github.com/alopez02-star/reservasalud/pull/15#discussion_r4819660433) |
| #16 (inyección SQL) | `suggestion:` una regla de Semgrep para que no vuelvan los f-strings dentro de `text(...)` | [comentario](https://github.com/alopez02-star/reservasalud/pull/16#discussion_r4819710377) |
| #30 (revisión estructural) | `question:` si el punto 2.5 es discutible o directamente falso | [comentario](https://github.com/alopez02-star/reservasalud/pull/30#discussion_r4827860086) |

Cómo se publicaron estos comentarios consta en la declaración de uso de IA.

## Sesión 3 (Partes G y H)

### Parte G · Refactorización a puertos y adaptadores

Rama `refactor/puertos-adaptadores`, un commit por paso: dominio (G.2), casos de uso (G.3), adaptadores (G.4), raíz de composición y nuevo `main.py` (G.5) y retirada de `servicio_citas.py` (G.6). Las 33 pruebas de caracterización pasaron después de cada paso y también sin el servicio heredado (E9). PR #18 (Issue #17).

**G.2 · Pregunta de reflexión.** Las tres flechas rojas del mapa de la Parte B se han convertido en los tres puertos: la de PostgreSQL (`create_engine` y el SQL) es `RepositorioCitas`, la de Mailpit (`smtplib.SMTP`) es `Notificador` y la del reloj del sistema (`datetime.now()`) es `Reloj`. El reloj es un puerto porque «ahora» también es una dependencia externa: si el dominio llama a `datetime.now()`, el resultado de reglas como «no se puede reservar en el pasado» o «solo con 24 horas de antelación» depende del día y la hora a la que se ejecute la prueba. Como puerto, en producción lo cumple `RelojSistema` y en las pruebas un `RelojFijo` que devuelve siempre el mismo instante, así que esas reglas se pueden probar en cualquier momento y con valores límite exactos.

**G.7 · Pruebas unitarias con dobles.** 16 pruebas en `tests/unit/` con un fake (repositorio en memoria), un spy (notificaciones) y un stub (reloj fijo). La regla de las 24 horas, que en la Parte E no se pudo probar, ahora tiene sus valores límite: con 24 h y 1 min y con 24 h exactas se permite cancelar (la regla usa `<`), con 23 h 59 min no. `test_api.py` comprueba la traducción de errores a 404, 409 y 422. PR #20 (Issue #19).

**G.8 · Medición (E10a, E10b).** Cinco ejecuciones de cada suite: caracterización 33 pruebas, media 3,014 s, tc = 91,3 ms por prueba; unitarias 16 pruebas, media 0,03 s, tu = 1,9 ms por prueba. Con Docker parado las unitarias pasan igual (E10b).

Cálculo para N = 400 pruebas y f = 0,9:

- T_todas = N × tc = 400 × 91,3 ms = 36 520 ms ≈ 36,5 s.
- T_pirámide = f × N × tu + (1 − f) × N × tc = 0,9 × 400 × 1,9 ms + 0,1 × 400 × 91,3 ms = 684 ms + 3 652 ms = 4 336 ms ≈ 4,3 s.
- Cociente = 36,52 / 4,336 ≈ 8,4.

Comprobación de sentido: con f = 0 las dos fórmulas dan 36,5 s; con f = 1 la suite tardaría 400 × 1,9 ms ≈ 0,8 s. El cociente, 8,4, está entre 1 y tc / tu = 91,3 / 1,9 ≈ 48, como debe.

Por tanto, con la pirámide la suite sería unas 8 veces más rápida. RC-3 se cumple con mucho margen: las pruebas unitarias pasan sin PostgreSQL ni SMTP (E10b, con Docker parado) y tardan 0,03 s de media, muy por debajo de los 10 s; incluso con 360 pruebas unitarias serían unos 0,7 s. Y la prueba de las 24 horas ya es determinista: con `RelojFijo` el «ahora» es siempre el mismo, así que los tres valores límite dan el mismo resultado se ejecuten el día y a la hora que sea.

### Parte H · La arquitectura como prueba

Tres contratos de import-linter en `pyproject.toml`: capas `api > adaptadores > aplicacion > dominio`, el dominio no conoce frameworks ni infraestructura y los casos de uso no hablan con tecnología. Resultado: `Contracts: 3 kept, 0 broken` (E11b).

Prueba de fuego: con `import smtplib` y `from sqlalchemy import text` en `dominio/modelos.py`, `lint-imports` termina con código 1 y dos contratos rotos (E11a). Lo deshice con `git restore`.

**H.2 · Pregunta de reflexión.** Porque `aplicacion/citas.py` importa `dominio.modelos`, y `modelos` era quien importaba `smtplib` y `sqlalchemy`. Un contrato `forbidden` de import-linter no mira solo los imports directos, sino todo el grafo: la cadena `aplicacion.citas -> dominio.modelos -> smtplib` hace que los casos de uso dependan de `smtplib` aunque no lo importen. Las dependencias son transitivas: un módulo depende de todo lo que dependen sus imports. Por eso el dominio, que está en el centro y del que dependen todas las capas, tiene que ser puro: si se contamina, se contaminan todas las capas de encima. Y por eso conviene que los contratos se comprueben con una herramienta que vea las cadenas completas, porque en una revisión del PR solo se vería el import de `modelos.py`.

ADR-0002: la arquitectura como prueba, con las alternativas (revisión manual, prueba propia con `ast`) y el riesgo aceptado (excepciones con `ignore_imports` sin justificar). PR «build: contratos de arquitectura con import-linter».

## Sesión 4 (Partes I y J)

### Parte I · Los gates G0 a G3

**I.1 · G0.** `pre-commit install` y `pre-commit run --all-files`: todos los hooks en «Passed».

Gitleaks toma la clave del proyecto de SonarQube (`alopez02-star_reservasalud`) de `sonar-project.properties` por una clave de API, por la palabra «key» y la entropía del valor (regla `generic-api-key`). Es pública, así que es un falso positivo. No usé `--no-verify`: añadí un `.gitleaksignore` con la huella exacta de esa línea, y un token falso `ghp_…` en otro archivo se sigue bloqueando (E12a).

**I.2 y I.3 · G1 y G2.** Regla propia de Semgrep `sql-construida-con-cadenas`, workflow `calidad.yml` y `sonar-project.properties` con la organización y el proyecto. Antes de subir nada creé el `SONAR_TOKEN` como secreto del repositorio y desactivé el análisis automático de SonarQube. Subí primero solo el commit de los gates: en el primer pipeline del PR #24 (E13a), Build, Semgrep y SonarQube en verde y Trivy en rojo por cuatro CVE altas de `python-multipart 0.0.17`.

**I.4 · La CVE que bloquea G1.** `python-multipart 0.0.17` no la usa nadie (`grep` sin resultados, sin `Required-by`) y entró para una funcionalidad aplazada. La quité de `requirements.in` y `requirements.txt` y las 49 pruebas siguieron en verde. ADR-0003. Cerré el PR #5 de Dependabot, que solo subía la versión de una dependencia que ya no usamos. Con el segundo push, los cuatro checks quedaron en verde (E13b).

**I.4 · Pregunta de reflexión.** Trivy en el pipeline avisa **en el momento del cambio**: si un PR trae una dependencia vulnerable, G1 lo bloquea antes de que llegue a `main`. Pero solo mira cuando se ejecuta el pipeline: si mañana se publica una CVE nueva de una dependencia que hoy está limpia y nadie abre un PR, Trivy no se entera. Dependabot vigila el repositorio **de forma continua**: cuando se publica una CVE que afecta a algo que ya está en `main`, abre una alerta y propone un PR con la versión corregida, aunque nadie esté tocando el código. A cambio, Dependabot no bloquea nada: solo avisa. Se complementan: Trivy impide que entre algo vulnerable y Dependabot detecta lo que se vuelve vulnerable después.

**I.5 · G3.** `CODEOWNERS` con los dos usuarios y la regla «main protegida» endurecida: 1 aprobación, se descartan las aprobaciones al subir commits nuevos, revisión de code owner, el último push lo aprueba otra persona, conversaciones resueltas y los cuatro checks obligatorios con la rama al día.

**I.6 · Pruebas de fuego.** Gitleaks bloqueó el commit de un token falso generado al momento: «leaks found: 1» (E12a). Para la E12b añadí `import sqlalchemy  # noqa: F401` en `dominio/modelos.py`: el `noqa` hace falta para que `ruff --fix` no borre el import antes de que llegue import-linter, que es el hook que tiene que bloquearlo. Import-linter lo bloqueó con dos contratos rotos (E12b). Aprendizaje: hay que comprobar **qué** hook bloquea, no solo que el commit no se crea.

En G1, un PR de prueba (#25) metía el teléfono en la consulta de `historial` con un f-string: Semgrep falló con la regla `sql-construida-con-cadenas` (E14a), guardada con la ejecución ya terminada. Además, la prueba de caracterización `test_historial_no_es_vulnerable_a_inyeccion_sql` también falló: la inyección la para el SAST y también una prueba. En G3, un PR inocuo (#26) no se pudo fusionar sin aprobación: «the base branch policy prohibits the merge» (E14b) y `reviewDecision` en `REVIEW_REQUIRED` (E14c). Cerré los dos PR sin fusionar.

**Un hallazgo de G2 en `main`.** En el PR #24 SonarQube pasó, porque solo mira el código nuevo del PR. Pero el análisis de `main` después de fusionarlo suspendió el gate: una vulnerabilidad BLOCKER (regla S6698) en `api/app.py:66`, la URL de la base de datos por defecto con usuario y contraseña. Era lo mismo que ya señalaba la revisión de la E8 (§1.8). Lo corregí en el PR #28 (Issue #27): `DATABASE_URL` pasa a ser obligatoria y, si falta, el servicio falla al arrancar en vez de conectarse en silencio a otra base de datos. Después, `main` en verde en los cuatro gates y 0 vulnerabilidades.

### Parte J · Revisión final, Release y entrega

**J.1 · Cierre del plan.** En el §7 del plan, G0 a G3 pasan a «Implantado» con el nombre del check o del archivo y sus evidencias. En el §12, la columna v1.0.0 medida en `main` después del PR #30: 386 líneas, deuda 0,2 % (A), 0 vulnerabilidades, 0 hotspots, 0,0 % de duplicaciones, V(G) máxima 8 (`validar_solicitud`, antes 13 en `reservar`), 49 pruebas con un 99,3 % de cobertura y 3 contratos de arquitectura cumplidos. `servicio_citas.py` ya no existe, así que su hotspot y su bus factor dejan de aplicar. Versión de `pyproject.toml`: 1.0.0.
