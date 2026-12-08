# Historial de cambios

Todos los cambios importantes de este proyecto se registran en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa
[versionado semántico](https://semver.org/lang/es/): `MAYOR.MENOR.PARCHE`. Cada versión tiene una
etiqueta en GitHub (`v0.1.0`, `v0.2.0`, `v0.3.0` y `v1.0.0`).

## [Sin publicar]

### Agregado

- Operación `modulo` (residuo de la división) en la calculadora y en la API, con su prueba.

### Corregido

- `app/main.py` no importaba `modulo`: la API no arrancaba y la prueba de integración falló en
  Jenkins, GitHub Actions y CircleCI (commit `3c7f9b0`). Se corrigió en el commit `279e83d`.

### Documentado

- Problema 9 en `SOLUCION_DE_PROBLEMAS.md`: GitHub no dispara los workflows cuando se suben más de
  tres etiquetas en un solo push, por lo que la etiqueta `v1.0.0` se volvió a subir sola.

## [1.0.0] - 2026-12-07

Entrega final: plataforma integrada con contenedores, Jenkins y dos servicios de CI en la nube.

### Agregado

- Configuración de CircleCI (`.circleci/config.yml`): pruebas unitarias y, si pasan, construcción de
  los dos contenedores con la prueba de comunicación, en cada push.
- Publicación de las imágenes `calculadora-app` y `calculadora-db` en GitHub Container Registry
  (`ghcr.io/andersonojeda11`) desde GitHub Actions, con las etiquetas `latest`, `sha-<commit>` y la
  versión cuando se publica una etiqueta `v*`. Se publica con las acciones oficiales de Docker
  (`build-push-action`) y sin atestaciones, después de que el primer intento con `docker push` fuera
  rechazado por el registro (ver el problema 8 en `SOLUCION_DE_PROBLEMAS.md`).
- Etiquetas OCI en los Dockerfile de `app` y `db` (`org.opencontainers.image.source`, `title` y
  `description`) para enlazar las imágenes publicadas con el repositorio.
- Medición de cobertura en la etapa Test de Jenkins (`pytest-cov`) y archivo de los reportes de
  pruebas y cobertura en cada build.
- Pruebas de `multiplicar`, `dividir` y la división entre cero: 10 pruebas unitarias y cobertura del
  100 % en `calculadora.py` y `config.py`.
- Descripción de cada build de Jenkins con el commit que construyó, y la etiqueta OCI `revision` en
  las imágenes que construye.
- Este `CHANGELOG.md`, la guía de solución de problemas (`SOLUCION_DE_PROBLEMAS.md`) y las etiquetas
  de versión en GitHub.

### Cambiado

- Los workflows de GitHub Actions `ci.yml` y `docker.yml` se unieron en un solo `ci.yml` con tres
  trabajos encadenados: pruebas unitarias, contenedores y publicación. Ahora las imágenes solo se
  construyen si pasan las pruebas, y solo se publican si pasa la prueba de comunicación.
- Las versiones de los plugins de Jenkins quedaron fijas en `jenkins/plugins.txt`.
- Jenkins usa la política de reinicio `always`, para que vuelva a arrancar con Docker Desktop.
- La etapa de integración de Jenkins valida el `docker-compose.yml` antes de levantar los contenedores.

### Eliminado

- `.github/workflows/docker.yml`, que quedó incluido en `ci.yml`.

## [0.3.0] - 2026-11-24

Entrega del proyecto 2: integración continua con Jenkins.

### Agregado

- Jenkins en contenedor (`jenkins/`): imagen `jenkins/jenkins:2.580.2-lts-jdk21` con cliente de Docker,
  Python y plugins, levantada con su propio `docker-compose.yml` y el volumen `jenkins_home`.
- Configuración de Jenkins como código (Configuration as Code y Job DSL): usuario administrador,
  credencial `postgres-ci` y job `calculadora-ci`.
- `Jenkinsfile` con las etapas Checkout, Build, Test y Test de integración, y un bloque `post`;
  disparo automático con Poll SCM.
- Dockerfile propio para la base de datos (`db/Dockerfile`), para que el pipeline construya las
  imágenes de los dos servicios.

### Cambiado

- El `docker-compose.yml` ya no fija nombres de contenedores, red ni volumen, para que Jenkins pueda
  levantar una copia aislada.
- La prueba de comunicación hace sus peticiones desde dentro del contenedor de la app y ya no depende
  de puertos publicados.

### Verificado

- Prueba controlada del pipeline: el commit `8c2feab` rompe `sumar` a propósito (build #2 en rojo) y
  el commit `6165684` lo revierte (build #3 en verde).

## [0.2.0] - 2026-11-10

Entrega del proyecto 1: Docker con dos contenedores comunicados.

### Agregado

- API en Flask (`app/main.py`) que hace las operaciones de la calculadora y las guarda en PostgreSQL.
- Dockerfile de la aplicación sobre `python:3.13.18-slim` y `.dockerignore` en modo lista blanca.
- Script `db/init.sql` que crea la tabla `operaciones`.
- `docker-compose.yml` con los servicios `app` y `db`, red propia, volumen, variables de entorno desde
  `.env` y `depends_on` con `healthcheck`.
- Prueba de ida y vuelta entre los contenedores (`scripts/prueba_comunicacion.sh`).
- Workflow de GitHub Actions que construye las imágenes y ejecuta la prueba de comunicación.

## [0.1.0] - 2026-11-04

Guía de ejercicios de manejo de repositorios.

### Agregado

- Calculadora (`calculadora.py`) con `sumar`, `restar`, `multiplicar`, `dividir` y `potencia`, y sus
  pruebas en pytest.
- Configuración por ambiente (`config.py`) para desarrollo, pruebas y producción, con sus pruebas.
- Pipeline de CI en GitHub Actions con matriz de Python 3.12 y 3.13.
- Respuestas de la guía en el `README.md`.

### Corregido

- Conflicto de fusión entre `multiplicar` y `dividir`, resuelto conservando las dos funciones.
- Error introducido en `sumar` (commit `32c7c8c`), deshecho con `git revert` sin reescribir el historial.

[1.0.0]: https://github.com/AndersonOjeda11/IntegracionContinua/compare/v0.3.0...v1.0.0
[0.3.0]: https://github.com/AndersonOjeda11/IntegracionContinua/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/AndersonOjeda11/IntegracionContinua/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/AndersonOjeda11/IntegracionContinua/releases/tag/v0.1.0
