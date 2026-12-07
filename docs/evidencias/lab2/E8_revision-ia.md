Herramienta: Claude Code (Claude Opus 5.5) · Fecha: 2026-12-07 · En un chat, no en el PR (sobre `src/citas_api/servicio_citas.py` de `main` en `04c1bff`, con la instrucción de la guía tal cual)

# Revisión de PR: `servicio_citas_main.py`

**Veredicto: cambios solicitados.** El módulo funciona en el caso normal, pero tiene tres tipos de fallo que bloquean la aprobación:

- **Reservas duplicadas:** el solapamiento se comprueba mal y hay condiciones de carrera.
- **Datos de salud expuestos:** `cancelar` e `historial` no comprueban quién hace la petición.
- **Una sola clase hace todo:** está tan acoplada que no se puede probar. Esto explica el "nadie se atreve a tocarlo" del docstring.

Abajo van los problemas ordenados por gravedad y agrupados por área.

---

## 1. Gravedad alta

### 1.1 L99-106: el solapamiento solo detecta citas con la misma hora de inicio
- **Regla:** corrección funcional (regla de negocio de la agenda).
- **Problema:** la consulta busca `inicio = :i`, así que no detecta intervalos que se solapan. Si hay una cita de cardiología de 10:00 a 10:45, otra a las 10:15 con el mismo profesional se da por libre.
- **Propuesta:** comprobar solapamiento de intervalos.
  ```sql
  SELECT 1 FROM citas
  WHERE profesional_id = :p AND estado = 'activa'
    AND inicio < :fin AND fin > :inicio
  ```

### 1.2 L93-119: condición de carrera entre la comprobación y el INSERT
- **Regla:** integridad transaccional y concurrencia.
- **Problema:** dos peticiones simultáneas pueden ver libre al mismo profesional y guardar las dos citas. Con el aislamiento READ COMMITTED de PostgreSQL, la transacción no lo impide.
- **Propuesta:** garantizarlo en la base de datos con una restricción de exclusión, que necesita la extensión `btree_gist`:
  ```sql
  ALTER TABLE citas ADD CONSTRAINT citas_sin_solape
    EXCLUDE USING gist (profesional_id WITH =, tsrange(inicio, fin) WITH &&)
    WHERE (estado = 'activa');
  ```
  Después, capturar `IntegrityError` y probar con el siguiente profesional, o devolver 409. Otra opción es bloquear la fila del profesional con `SELECT ... FOR UPDATE`.

### 1.3 L143-161: cualquiera puede cancelar cualquier cita (IDOR)
- **Regla:** seguridad, control de acceso (OWASP A01, Broken Access Control).
- **Problema:** basta con conocer el `id`, que es un `SERIAL` secuencial (L52) y por tanto fácil de adivinar. Un atacante puede recorrer los ids y cancelar todas las citas futuras.
- **Propuesta:** exigir algo que pruebe que la cita es suya. Por ejemplo, el teléfono más un código OTP, o un token de cancelación firmado que se envía en el SMS de confirmación. Además, usar un identificador público no secuencial, como un UUID.

### 1.4 L176-202: el historial médico se entrega a quien dé un teléfono
- **Regla:** seguridad y protección de datos. Los datos de salud son categoría especial en el RGPD (art. 9).
- **Problema:** saber el teléfono de alguien basta para ver su historial de especialidades y profesionales.
- **Propuesta:** autenticar al paciente antes de responder, por ejemplo con un OTP por SMS o una sesión. Registrar los accesos en un log de auditoría.

### 1.5 L121-133: si el SMTP falla después del commit, el cliente recibe un error aunque la cita está guardada
- **Regla:** consistencia y robustez (efectos secundarios fuera de la transacción).
- **Problema:** la transacción ya se ha confirmado en L93-119. Si `smtplib.SMTP` lanza una excepción, el cliente recibe un 500, lo normal es que reintente y se crea una cita duplicada. Tampoco se cierra el socket si `send_message` falla.
- **Propuesta:**
  - Sacar el envío a un `Notificador`. Lo mínimo es envolverlo en `try/except`, registrar el error con `logging` y no propagarlo.
  - Lo ideal es un patrón outbox o una tarea en segundo plano (`BackgroundTasks` o una cola).
  - Usar `with smtplib.SMTP(...) as s:`.

### 1.6 L29-202: la clase hace demasiadas cosas
- **Regla:** SOLID, en concreto responsabilidad única (SRP) e inversión de dependencias (DIP).
- **Problema:** `ServicioCitas` valida la entrada, aplica reglas de horario, crea el esquema, siembra datos, accede a SQL, elige profesional, construye mensajes y habla con SMTP.
- **Propuesta:** separarla en estas piezas:
  - `ReglasAgenda`: horario, duración y antelación, como funciones puras.
  - `RepositorioCitas` y `RepositorioProfesionales`: acceso a datos.
  - `AsignadorProfesional`: estrategia de asignación.
  - `Notificador`: una interfaz `Protocol`, con una implementación SMTP y otra falsa para tests.
  - `ServicioCitas`: solo orquesta, y recibe todo lo anterior por constructor.

### 1.7 L30-38: el constructor tiene efectos secundarios y dependencias fijas
- **Regla:** DIP y testabilidad.
- **Problema:** crear la clase abre el motor de base de datos, ejecuta DDL y siembra datos. Así no se puede instanciar en un test sin una base de datos real.
- **Propuesta:** `def __init__(self, repo: RepositorioCitas, notificador: Notificador, reloj: Callable[[], datetime])`. La configuración se monta en el arranque de la aplicación.

### 1.8 L31-34: credenciales escritas en el código como valor por defecto
- **Regla:** seguridad, secretos en el código (OWASP A05 y A07, CWE-798).
- **Problema:** si falta `DATABASE_URL` en producción, la aplicación se conecta en silencio con el usuario y la contraseña `reservasalud`, y además esas credenciales quedan en el repositorio.
- **Propuesta:** quitar el valor por defecto y fallar al arrancar si falta la variable: `os.environ["DATABASE_URL"]`, o mejor `pydantic-settings` con un campo obligatorio.

---

## 2. Gravedad media

### 2.1 L80, L153, L155: `datetime.now()` sin zona horaria y sin reloj inyectable
- **Regla:** corrección (zonas horarias y cambios de hora) y testabilidad.
- **Problema:**
  - Si `inicio` llega con desplazamiento (`2026-12-10T10:00+01:00`), comparar un datetime con zona con otro sin zona lanza `TypeError`, que no se captura y acaba en 500.
  - El cálculo de las 24 horas falla en los cambios de hora.
  - Los tests no pueden fijar "ahora".
- **Propuesta:** inyectar un reloj, trabajar con `zoneinfo.ZoneInfo("Europe/Madrid")` y normalizar `inicio` a esa zona (o rechazar los valores sin zona). En `cancelar`, calcular `ahora` una sola vez.

### 2.2 L86: el horario solo se comprueba con la hora de inicio
- **Regla:** corrección de la regla de negocio.
- **Problema:** se puede reservar cardiología a las 19:30, y la cita acabaría a las 20:15.
- **Propuesta:** comprobar `fin.time() <= HORA_CIERRE` y llevar 8:00, 19:30 y 15 a constantes con nombre (`HORA_APERTURA`, `HORA_CIERRE`, `INTERVALO_MINUTOS`). Confirmar con negocio cuál es la hora real de cierre.

### 2.3 L15 y L88-91: las duraciones están duplicadas
- **Regla:** DRY y abierto/cerrado (OCP).
- **Problema:** `DURACIONES` se usa para validar, pero la duración real está escrita aparte en un `if/else`. Una especialidad nueva de 60 minutos obliga a tocar dos sitios, y si se olvida el segundo se le asignarían 30 minutos sin aviso.
- **Propuesta:** `fin = inicio + timedelta(minutes=DURACIONES[esp])`. A medio plazo, guardar la duración en la base de datos o en la configuración.

### 2.4 L12, L70-87, L111, L150-157: el servicio depende de FastAPI
- **Regla:** DIP y arquitectura por capas.
- **Problema:** la lógica de dominio lanza `HTTPException` y conoce los códigos HTTP. No se puede reutilizar desde una tarea programada o una CLI.
- **Propuesta:** crear excepciones de dominio (`EspecialidadDesconocida`, `HorarioNoValido`, `SinDisponibilidad`, `CitaNoEncontrada`, `CancelacionFueraDePlazo`) y traducirlas a HTTP con `app.exception_handler` en la capa de API.

### 2.5 L67-79: `datos` es un `dict` sin tipo y la validación se hace a mano
- **Regla:** validación de entrada, tipado y robustez.
- **Problema:**
  - Si `telefono` llega como número, `.replace` lanza `AttributeError`, que acaba en 500.
  - Si `inicio` es `None`, `fromisoformat` lanza `TypeError`, que no se captura.
  - Además se mezclan `datos.get(...)` y `datos[...]`.
- **Propuesta:** un modelo Pydantic `SolicitudCita` con `especialidad: Literal[...]`, `paciente: constr(min_length=1, max_length=200)`, `telefono` con validador propio e `inicio: datetime`. FastAPI devolverá 422 de forma automática.

### 2.6 L73-74, L124, L177: el teléfono no se normaliza de forma uniforme
- **Regla:** integridad de datos.
- **Problema:**
  - `+34600111222` y `600111222` se guardan como pacientes distintos, así que el historial sale incompleto.
  - `lstrip("+")` acepta `"+++600..."`.
  - No hay longitud máxima.
  - Los guiones se rechazan.
- **Propuesta:** normalizar a E.164 en un único sitio, por ejemplo con la librería `phonenumbers`. Usar esa misma función en `reservar` e `historial`.

### 2.7 L159-161: la cancelación concurrente no está protegida
- **Regla:** concurrencia.
- **Problema:** dos cancelaciones simultáneas pasan las dos la comprobación de `estado` y envían dos SMS.
- **Propuesta:** `UPDATE citas SET estado='cancelada' WHERE id=:id AND estado='activa'` y comprobar `rowcount == 1`, o bien `SELECT ... FOR UPDATE` en L146.

### 2.8 L40-65: el esquema y los datos iniciales viven en el código de la aplicación
- **Regla:** separación de responsabilidades y gestión de migraciones.
- **Problema:**
  - `CREATE TABLE IF NOT EXISTS` no permite versionar el esquema.
  - Con varios workers arrancando a la vez, `count(*) == 0` puede ser cierto en todos y duplicar a los profesionales.
  - No hay índices sobre `citas(telefono)` ni sobre `citas(profesional_id, inicio)`.
  - `estado` no tiene `CHECK`.
- **Propuesta:**
  - Usar Alembic para las migraciones.
  - Sacar la siembra a un script o fixture aparte, idempotente (`ON CONFLICT DO NOTHING` con una clave única).
  - Añadir los índices.
  - Añadir `CHECK (estado IN ('activa','cancelada'))`.

### 2.9 L188-191: consultas N+1 en el historial
- **Regla:** rendimiento.
- **Problema:** se hace una consulta por cada cita para obtener el nombre del profesional.
- **Propuesta:** un `JOIN` en una sola consulta, más paginación si el historial puede crecer.

### 2.10 L36-37, L131 y L172: el SMTP va sin TLS ni autenticación, y el envío bloquea la petición
- **Regla:** seguridad en el transporte y rendimiento.
- **Problema:** la conexión va en claro. El SMS incluye la especialidad, que es un dato de salud. Además, un `timeout=10` síncrono bloquea la petición HTTP hasta 10 segundos.
- **Propuesta:** `starttls()` y credenciales tomadas del entorno, envío fuera del ciclo de la petición, y valorar quitar la especialidad del texto del SMS (minimización de datos).

---

## 3. Gravedad baja

| Línea | Regla | Problema | Propuesta |
|---|---|---|---|
| L99-109 | OCP y regla de negocio | Siempre se elige el profesional con el `id` más bajo, así que la carga queda desequilibrada | Extraer una estrategia `AsignadorProfesional` (por ejemplo, el que tenga menos citas ese día) |
| L84 | Corrección | No se comprueba `microsecond` | `inicio.second != 0 or inicio.microsecond != 0`, o `inicio.replace(second=0, microsecond=0) != inicio` |
| L82 | Regla de negocio | No se tienen en cuenta los festivos | Añadir un calendario de festivos inyectable |
| L74 | Estilo (números mágicos) | `9` aparece sin nombre | Constante `LONGITUD_MINIMA_TELEFONO` o validación con `phonenumbers` |
| L122-133 y L163-174 | DRY | El envío de SMS está duplicado | Un método `Notificador.enviar_sms(telefono, texto)` |
| L127-130 y L168-171 | PEP 8 y legibilidad | Textos construidos concatenando con `+` | f-strings o plantillas con nombre |
| L56 y L151 | Tipado | Estados como cadenas sueltas | `class EstadoCita(StrEnum)` |
| L67, L143, L176 | PEP 484 y PEP 257 | No hay anotaciones de tipo ni docstrings en los métodos | Añadirlos y pasar `mypy --strict` en CI |
| L135-141 y L192-200 | Tipado | Se devuelven `dict` sueltos | DTOs Pydantic o `dataclass` (`CitaConfirmada`, `EntradaHistorial`) |
| Todo el archivo | Observabilidad | No hay `logging` | Logger del módulo con trazas en reservas, cancelaciones y errores SMTP, sin escribir datos personales en los logs |
| L17-26 | Separación de configuración | Nombres de personal escritos en el código | Moverlos a un fixture o seed de entorno |
| L117 | Validación | `paciente` no se recorta y no tiene longitud máxima | Lo resuelve el modelo Pydantic propuesto en 2.5 |

---

## 4. Pruebas

El módulo no tiene tests, y el docstring (L3-4) lo reconoce. Con el diseño actual no se puede probar sin PostgreSQL y SMTP reales.

Antes de refactorizar:
1. **Tests de caracterización:** fijar el comportamiento actual con PostgreSQL en contenedor (`testcontainers`) y un SMTP falso (`aiosmtpd`, o el `localhost:11025` que ya existe).

Después de aplicar el punto 1.6:
2. **Tests unitarios** de `ReglasAgenda`, con un reloj fijo y parametrizados con `pytest.mark.parametrize`:
   - fecha pasada, sábado y domingo;
   - 07:45, 08:00, 19:30 y 19:45;
   - minutos que no son múltiplo de 15;
   - cardiología a las 19:30 (ver 2.2);
   - especialidad desconocida;
   - teléfonos válidos e inválidos (`"+++"`, letras, 8 dígitos);
   - `inicio` con y sin zona horaria.
3. **Tests del servicio** con repositorio y notificador falsos:
   - profesional libre;
   - todos ocupados (409);
   - cita que se solapa sin coincidir en la hora de inicio (ver 1.1);
   - fallo del notificador que no debe anular la reserva (ver 1.5).
4. **Tests de cancelación:**
   - no existe (404);
   - ya cancelada;
   - ya pasada;
   - justo en el límite de 24 h, tanto 24 h exactas como 23 h 59 min;
   - cancelación sin credenciales, que debe rechazarse (ver 1.3).
5. **Test de concurrencia:** N reservas en paralelo al mismo hueco deben dar exactamente tantas citas como profesionales haya (ver 1.2).
6. **Integración en CI:** `pytest --cov` con un umbral mínimo de cobertura, más `ruff` y `mypy`.

---

## 5. Estilo y herramientas
- Añadir `ruff` (reglas `E`, `F`, `I`, `B`, `UP`, `SIM`) y `ruff format` como pre-commit.
- Añadir `mypy --strict`.
- Las líneas largas (L63, L95, L146) quedarán resueltas con el formateador.
- Cambiar el docstring del módulo (L1-5) por una descripción de la responsabilidad del módulo. La historia de cómo se escribió aporta poco al mantenimiento.

---

## Orden de trabajo sugerido
1. Tests de caracterización.
2. Corregir 1.1, 1.2, 1.5 y 2.2, que son bugs que ya afectan a producción.
3. Control de acceso en `cancelar` e `historial` (1.3 y 1.4) y retirar las credenciales del código (1.8).
4. Refactorizar el diseño (1.6, 1.7 y 2.4), con los tests como red de seguridad.
5. Mejoras de severidad media y baja.
