# calculadora-ci

[![CI (GitHub Actions)](https://github.com/AndersonOjeda11/IntegracionContinua/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AndersonOjeda11/IntegracionContinua/actions/workflows/ci.yml)
[![CircleCI](https://dl.circleci.com/status-badge/img/gh/AndersonOjeda11/IntegracionContinua/tree/main.svg?style=shield)](https://dl.circleci.com/status-badge/redirect/gh/AndersonOjeda11/IntegracionContinua/tree/main)

Calculadora en Python con pruebas en pytest, configuración por ambiente, dos contenedores Docker
que se comunican entre sí (Entrega del proyecto 1), un pipeline de integración continua en
Jenkins que los construye y los prueba en cada push (Entrega del proyecto 2) y dos servicios de CI
en la nube, GitHub Actions y CircleCI, que repiten el mismo flujo (entrega final).

- Historial de cambios y versiones: [CHANGELOG.md](CHANGELOG.md)
- Problemas reales encontrados y cómo se resolvieron: [SOLUCION_DE_PROBLEMAS.md](SOLUCION_DE_PROBLEMAS.md)

## Entrega final: plataforma integrada

```
                           ┌──▶ Jenkins (local, Poll SCM) ──▶ Build ──▶ Test ──▶ Test de integración
commit ──▶ push a GitHub ──┼──▶ GitHub Actions ─────────────▶ pruebas ──▶ contenedores ──▶ publica en ghcr.io
                           └──▶ CircleCI ───────────────────▶ pruebas ──▶ contenedores
```

| Servicio | Dónde corre | Qué hace en cada push | Enlace |
| --- | --- | --- | --- |
| Jenkins | Contenedor local (`jenkins/`) | Checkout, Build de las dos imágenes, Test con cobertura y Test de integración | http://localhost:8080 |
| GitHub Actions | Nube de GitHub | Pruebas unitarias (Python 3.12 y 3.13), contenedores con prueba de comunicación y publicación de las imágenes | [Actions](https://github.com/AndersonOjeda11/IntegracionContinua/actions) |
| CircleCI | Nube de CircleCI | Pruebas unitarias y contenedores con prueba de comunicación | [Pipelines](https://app.circleci.com/pipelines/github/AndersonOjeda11/IntegracionContinua) |

Las imágenes publicadas se pueden descargar con:

```bash
docker pull ghcr.io/andersonojeda11/calculadora-app:latest
docker pull ghcr.io/andersonojeda11/calculadora-db:latest
```

Cada versión tiene su etiqueta en GitHub (`v0.1.0`, `v0.2.0`, `v0.3.0` y `v1.0.0`), descrita en el
[CHANGELOG](CHANGELOG.md). Al publicar una etiqueta `v*`, GitHub Actions publica también las imágenes
con el número de versión.

## Proyecto 1: Docker con dos contenedores comunicados

```
 Navegador / curl
       │  http://localhost:5000
       ▼
┌──────────────────────── red_calculadora (bridge) ────────────────────────┐
│                                                                          │
│  ┌──────────────────────┐   host "db", puerto 5432   ┌─────────────────┐ │
│  │ app (calculadora-app)│ ─────────────────────────▶ │ db (PostgreSQL) │ │
│  │ Flask + Gunicorn     │ ◀───────────────────────── │ postgres:17.11  │ │
│  │ python:3.13.18-slim  │   guarda y lee operaciones │ volumen datos_db│ │
│  └──────────────────────┘                            └─────────────────┘ │
└──────────────────────────────────────────────────────────────────────────┘
```

| Servicio | Papel | Imagen | Puerto |
| --- | --- | --- | --- |
| `app` | API de la calculadora: hace la operación y la guarda en la base de datos | `calculadora-app:1.0` (Dockerfile propio sobre `python:3.13.18-slim`) | `5000` publicado en el equipo |
| `db` | Base de datos que guarda el historial de operaciones | `calculadora-db:1.0` (Dockerfile propio sobre `postgres:17.11-alpine`) | `5432`, solo dentro de la red |

La app se conecta a la base de datos con el **nombre del servicio** (`DB_HOST: db`), que Docker
resuelve dentro de la red `red_calculadora`. No usa `localhost` ni una IP fija. Compose antepone
el nombre del proyecto a la red, los contenedores y el volumen (por ejemplo
`calculadora_red_calculadora`), así Jenkins puede levantar su propia copia sin chocar con esta.

### Estructura

```
.
├── app/
│   ├── Dockerfile          # contenedor 1: la aplicación
│   ├── main.py             # API Flask (rutas /salud y /operaciones)
│   └── requirements.txt    # dependencias con versión fija
├── db/
│   ├── Dockerfile          # contenedor 2: PostgreSQL con el script de inicio
│   └── init.sql            # crea la tabla "operaciones"
├── jenkins/
│   ├── Dockerfile          # Jenkins LTS + cliente de Docker + Python
│   ├── docker-compose.yml  # levanta Jenkins con su volumen
│   ├── plugins.txt         # plugins de Jenkins
│   ├── casc/               # configuración como código (usuario, credencial y job)
│   └── .env.example        # plantilla de variables de Jenkins
├── scripts/
│   └── prueba_comunicacion.sh   # prueba de ida y vuelta app <-> db
├── .github/workflows/
│   └── ci.yml              # GitHub Actions: pruebas, contenedores y publicación en ghcr.io
├── .circleci/
│   └── config.yml          # CircleCI: pruebas y contenedores
├── Jenkinsfile             # pipeline de Jenkins: Checkout, Build, Test y post
├── CHANGELOG.md            # historial de cambios por versión
├── SOLUCION_DE_PROBLEMAS.md
├── docker-compose.yml      # orquesta los dos servicios
├── .dockerignore
├── .env.example            # plantilla de variables (el .env real no se sube)
├── calculadora.py          # lógica que reutiliza la API
└── config.py
```

### Comandos para levantar los contenedores

1. Cree el archivo `.env` a partir de la plantilla y cambie la contraseña:

   ```bash
   cp .env.example .env
   ```

2. Construya las imágenes de los dos servicios (opcional, `compose up --build` también las construye):

   ```bash
   docker build -f app/Dockerfile -t calculadora-app:1.0 .
   docker build -t calculadora-db:1.0 db
   ```

3. Levante los dos contenedores:

   ```bash
   docker compose up -d --build
   ```

4. Revise que estén corriendo y en qué red están:

   ```bash
   docker ps
   docker network inspect calculadora_red_calculadora
   ```

5. Pruebe la comunicación (guarda una operación y la vuelve a leer desde la base de datos):

   ```bash
   bash scripts/prueba_comunicacion.sh
   ```

   O a mano:

   ```bash
   curl http://localhost:5000/salud
   curl -X POST http://localhost:5000/operaciones -H "Content-Type: application/json" -d '{"operacion": "sumar", "a": 2, "b": 3}'
   curl http://localhost:5000/operaciones/1
   ```

6. Apague todo (agregue `-v` para borrar también el volumen con los datos):

   ```bash
   docker compose down
   ```

### Rutas de la API

| Método | Ruta | Qué hace |
| --- | --- | --- |
| `GET` | `/salud` | Consulta la base de datos y responde con el host usado (`db`), su IP en la red y la versión de PostgreSQL |
| `POST` | `/operaciones` | Recibe `{"operacion", "a", "b"}`, calcula el resultado y lo guarda en la base de datos |
| `GET` | `/operaciones` | Lista las últimas 20 operaciones guardadas |
| `GET` | `/operaciones/<id>` | Lee una operación guardada |

Operaciones disponibles: `sumar`, `restar`, `multiplicar`, `dividir` y `potencia`.

### Buenas prácticas aplicadas

- Imágenes base oficiales con versión fija: `python:3.13.18-slim`, `postgres:17.11-alpine` y
  `jenkins/jenkins:2.580.2-lts-jdk21`.
- Contraseñas solo en `.env`, que está en `.gitignore`. El repositorio solo tiene `.env.example`.
- Ningún secreto en el código: la app lee las credenciales de variables de entorno.
- `.dockerignore` en modo lista blanca: a la imagen solo entran `calculadora.py`, `app/main.py` y
  `app/requirements.txt`.
- La app corre con un usuario sin privilegios (`appuser`) y tiene `HEALTHCHECK`.
- La base de datos no publica su puerto en el equipo anfitrión; solo es accesible dentro de la red.
- Los datos persisten en el volumen `calculadora_datos_db` aunque se borren los contenedores.

### GitHub Actions

El workflow `.github/workflows/ci.yml` corre en cada push a `main`, pull request y etiqueta de
versión. Tiene tres trabajos encadenados: pruebas unitarias; contenedores, que valida el
`docker-compose.yml`, construye las imágenes, las levanta y ejecuta `scripts/prueba_comunicacion.sh`;
y publicación de las imágenes en GitHub Container Registry, que solo corre si los anteriores pasan y
nunca desde un pull request.

## Proyecto 2: integración continua con Jenkins

```
commit ──▶ GitHub ──▶ Jenkins (Poll SCM cada minuto) ──▶ Checkout ──▶ Build ──▶ Test ──▶ Test de integración ──▶ post
                                                         Jenkinsfile   2 imágenes  pytest    compose + prueba app <-> db   limpieza
```

Jenkins corre en un contenedor (`jenkins/jenkins:2.580.2-lts-jdk21`) con el volumen
`jenkins_home` y usa el Docker del equipo a través de `/var/run/docker.sock`. Su configuración
está en `jenkins/` como código (plugin Configuration as Code): el usuario administrador, la
credencial `postgres-ci` y el job `calculadora-ci`, que toma el `Jenkinsfile` de este repositorio.

### Levantar Jenkins

1. Cree `jenkins/.env` a partir de la plantilla y cambie las contraseñas:

   ```bash
   cp jenkins/.env.example jenkins/.env
   ```

2. Construya y levante Jenkins:

   ```bash
   docker compose -f jenkins/docker-compose.yml up -d --build
   ```

3. Entre a http://localhost:8080 con el usuario de `jenkins/.env`. El job `calculadora-ci` ya
   está creado y revisa GitHub cada minuto (Poll SCM): cada push a `main` lanza un build.

### Etapas del Jenkinsfile

| Etapa | Qué hace |
| --- | --- |
| `Checkout` | Descarga el commit desde GitHub |
| `Build` | Construye `calculadora-app` y `calculadora-db` con el plugin Docker Pipeline |
| `Test` | Corre las pruebas unitarias con pytest, mide la cobertura y publica el reporte JUnit |
| `Test de integracion` | Levanta el compose con la credencial `postgres-ci` y ejecuta `scripts/prueba_comunicacion.sh` |
| `post` | Publica y archiva los reportes, apaga los contenedores y borra las imágenes del build |

Si una prueba falla, el build queda en rojo. Las contraseñas no están en el código: el
`Jenkinsfile` solo conoce el ID de la credencial, y su valor lo guarda Jenkins.

| Plugin | Para qué se usa |
| --- | --- |
| Git y GitHub | Descargar el repositorio y hacer Poll SCM |
| Pipeline (`workflow-aggregator`) | Ejecutar el `Jenkinsfile` |
| Docker Pipeline (`docker-workflow`) | `docker.build(...)` en la etapa Build |
| Credentials y Credentials Binding | Guardar la credencial `postgres-ci` y usarla con `withCredentials` |
| Pipeline: Stage View y Pipeline Graph View | Ver las etapas de cada build |
| JUnit y Timestamper | Reporte de pruebas y hora en la salida de consola |
| Configuration as Code y Job DSL | Configurar Jenkins y crear el job desde archivos |

## Guía de ejercicios: cómo ejecutar las pruebas

```bash
python -m pip install pytest
python -m pytest
```

Para elegir el ambiente se usa la variable `APP_ENV` (`desarrollo`, `pruebas` o `produccion`):

```bash
APP_ENV=pruebas python -c "from config import cargar_config; print(cargar_config())"
```

## Respuestas de la guía

### Ejercicio 1: Primer repositorio

**¿Qué diferencia hay entre el directorio de trabajo, el área de preparación y el repositorio?**

El directorio de trabajo son los archivos tal como los estoy editando. El área de preparación
(*staging*) guarda los cambios que elegí con `git add` para el próximo commit. El repositorio
(la carpeta `.git`) guarda los commits ya confirmados, es decir, el historial.

### Ejercicio 2: Ramas y conflicto

**¿Por qué Git no eligió una de las dos versiones por su cuenta?**

Porque las dos ramas cambiaron la misma zona de `calculadora.py` y Git no puede saber cuál era
la intención correcta: quedarse con una, con la otra o con las dos. Por eso se detiene y deja que
una persona decida. En este caso se conservaron las dos funciones (`dividir` y `multiplicar`).

### Ejercicio 3: Recuperar una versión

**¿Por qué se prefiere `git revert` a borrar commits cuando otras personas ya tienen el historial?**

`git revert` crea un commit nuevo que deshace el cambio, sin reescribir los commits anteriores.
Así, quien ya descargó el historial puede hacer `git pull` sin conflictos. Borrar commits con
`reset` y `push --force` cambia el historial que otros ya tienen y les rompe sus copias.

### Ejercicio 4: Remoto y pull request

**Si GitHub se cae hoy, ¿qué copias del proyecto siguen existiendo y qué tendría que hacer el equipo?**

Cada copia clonada tiene el proyecto completo con todo su historial, así que el proyecto sigue
existiendo en el computador de cada integrante. El equipo puede publicar una de esas copias en
otro servidor (otro GitHub, GitLab, un servidor propio), cambiar el `origin` con
`git remote set-url` y seguir trabajando. Lo que no está en el clon, como los issues, los pull
requests y sus comentarios, sí se perdería.

### Ejercicio 5: Ambientes

| Situación | Ambiente |
| --- | --- |
| Una desarrolladora prueba una función nueva con datos ficticios | Desarrollo |
| El equipo QA ejecuta sus pruebas en un servidor compartido | Pruebas |
| El cliente y usuarios invitados evalúan una versión antes del lanzamiento | Entorno intermedio (*staging*) |
| Un desarrollador copia datos reales de clientes a su portátil | Mala práctica: expone datos de los usuarios |
| Alguien edita un archivo directamente en el servidor que atiende a los usuarios | Mala práctica: se salta el control de versiones y las pruebas |

### Ejercicio 6: Pipeline de integración continua

**¿Qué parte de lo que hizo a mano en el ejercicio 1 ahora hace el pipeline?**

Ejecutar las pruebas (`python -m pytest`). Ahora GitHub Actions las corre solo en cada push a
`main` y en cada pull request, y muestra el resultado (check verde o rojo) en el pull request
antes de fusionar. Con la matriz del reto, además se prueba en Python 3.12 y 3.13.
