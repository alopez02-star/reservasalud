# ADR-0002: Convertir la arquitectura hexagonal en una prueba con import-linter

- **Estado:** aceptada
- **Fecha:** 2026-12-07
- **Decisores:** Tech Lead / responsable de calidad, con el revisor asignado

## Contexto

La ADR-0001 decidió que el dominio y los casos de uso no dependen de la tecnología: las dependencias apuntan hacia dentro y la base de datos, el SMTP y el reloj son puertos. Tras la Parte G el código cumple esa regla, pero nada impide que se rompa: basta un `import sqlalchemy` en `dominio/` para que las reglas de negocio vuelvan a necesitar Docker, y en una revisión se puede pasar por alto, sobre todo si llega de forma indirecta a través de otro módulo.

El plan de ACS lo recoge como requisito RC-2 (mantenibilidad, modularidad): 0 contratos de arquitectura rotos en `main`, comprobado con import-linter en G0 y G1.

## Opciones consideradas

1. **Contratos ejecutables con import-linter.** Tres contratos en `pyproject.toml`: capas `api > adaptadores > aplicacion > dominio`, el dominio no importa frameworks ni infraestructura y los casos de uso no importan tecnología. Analiza el grafo completo, así que detecta también los imports transitivos.
2. **Solo revisión manual en los PR.** No cuesta nada configurar, pero depende de que el revisor se fije en cada import y no ve las cadenas indirectas.
3. **Una prueba propia con el módulo `ast`.** Recorrer los archivos de `dominio/` y fallar si aparece un import prohibido. Sin dependencias nuevas, pero solo vería los imports directos de cada archivo, y habría que mantener el código de la prueba.
4. **No hacer nada.** La arquitectura se degrada poco a poco y nadie se entera hasta que las pruebas unitarias vuelven a necesitar Docker.

## Decisión

Elegimos la opción 1. import-linter construye el grafo de imports de `citas_api`, incluidos los paquetes externos (`include_external_packages = true`), y falla en segundos si un contrato se rompe, directa o indirectamente. La prueba de fuego lo demuestra: con `smtplib` y `sqlalchemy` en `dominio/modelos.py` se rompen dos contratos, también el de los casos de uso, que no se había tocado (E11a); sin ellos se cumplen los tres (E11b). Los contratos se ejecutarán en el pre-commit (G0) y en el pipeline (G1).

## Consecuencias

- **Positivas:** la regla de la ADR-0001 deja de depender de la memoria del revisor; un import prohibido no llega ni a la revisión; la salida muestra la cadena completa de imports, así que el error se localiza enseguida; es la misma idea que ArchUnit en Java.
- **Negativas (lo que aceptamos pagar):** una dependencia de desarrollo más (import-linter 2.17, ya en `requirements-dev.txt`); la lista de módulos prohibidos hay que mantenerla a mano cuando entre una tecnología nueva; y el riesgo de que alguien añada excepciones con `ignore_imports` sin justificarlas, lo que vaciaría el contrato sin que se note.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** cualquier `ignore_imports` sin una ADR que lo justifique, o un contrato roto que llegue a `main` (RC-2 exige 0). Si las excepciones se acumulan, revisaremos los contratos o la propia arquitectura.
