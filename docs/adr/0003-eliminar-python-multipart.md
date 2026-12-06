# ADR-0003: Eliminar python-multipart, sin uso y con 4 CVE altas

- **Estado:** aceptada
- **Fecha:** 2026-12-06
- **Decisores:** Tech Lead / responsable de calidad, con el revisor asignado

## Contexto

El gate G1 (job «G1 · SCA (Trivy)») bloquea el PR de los gates: `python-multipart 0.0.17`, en `requirements.txt`, tiene cuatro vulnerabilidades altas con corrección disponible, la más antigua de 2024 (CVE-2024-53981). Dependabot avisa de lo mismo y ha abierto un PR que la sube a 0.0.31.

Antes de decidir comprobamos si se usa:

- `grep -rn "multipart\|Form(\|UploadFile" src/` no encuentra nada: ninguna ruta recibe formularios ni archivos.
- `git log -- requirements.in` muestra que entró en el commit «wip justificantes»; el propio `requirements.in` dice que era para subir justificantes médicos, una funcionalidad aplazada que nunca se terminó.
- `pip show python-multipart` no tiene `Required-by`: ningún otro paquete instalado depende de ella.

## Opciones consideradas

1. **Eliminarla** de `requirements.in` y regenerar el lockfile con `pip-compile`.
2. **Actualizarla** a la versión corregida, como propone Dependabot.
3. **Aceptar el riesgo** y documentarlo (VEX), dejándola como está.

## Decisión

Elegimos la opción 1. Una dependencia que no se usa no aporta nada y sí superficie de ataque: actualizarla resolvería las CVE de hoy, pero cada CVE futura volvería a bloquear G1 por un código que no ejecutamos. Aceptar el riesgo no tiene sentido cuando quitarla no cuesta nada. Si un día se retoma la subida de justificantes, la dependencia volverá en ese PR, en su última versión y revisada.

## Consecuencias

- **Positivas:** desaparecen las cuatro CVE altas y las alertas de Dependabot se cierran solas al fusionar; G1 vuelve a verde; una dependencia menos que vigilar.
- **Negativas (lo que aceptamos pagar):** quien retome la funcionalidad de justificantes tendrá que volver a añadirla; el PR de Dependabot se cierra sin fusionar.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** si alguna prueba o ruta necesitara `Form` o `UploadFile` sin la dependencia instalada (FastAPI lo avisa al arrancar), o si aparece de nuevo en `requirements.txt` como dependencia transitiva de otro paquete.
