# Solución de problemas

Problemas que ocurrieron de verdad mientras se construía la plataforma, con su causa, cómo se
resolvieron, cómo evitarlos y la evidencia. Las salidas completas están en el documento final.

## 1. Docker no responde: `failed to connect to the docker API`

| | |
| --- | --- |
| **Síntoma** | Cualquier comando de Docker falla con `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine ... The system cannot find the file specified.` Pasó al empezar la Entrega 1 (10/11), la Entrega 2 (24/11) y la entrega final (07/12). |
| **Causa** | Docker Desktop no arranca solo al iniciar Windows. Sin Docker Desktop no existe el motor de Docker ni el *named pipe* al que se conecta el cliente. |
| **Solución** | Abrir Docker Desktop y esperar a que `docker info` responda antes de seguir. |
| **Prevención** | Activar en Docker Desktop la opción *Start Docker Desktop when you sign in to your computer* y empezar cada sesión de trabajo con `docker info`. |

## 2. Jenkins quedó apagado y Poll SCM dejó de revisar GitHub

| | |
| --- | --- |
| **Síntoma** | Los push a `main` no lanzaban builds. `docker ps -a` mostraba `jenkins Exited (143) 12 days ago` y `http://localhost:8080` no respondía. |
| **Causa** | El contenedor se detuvo el 24/11 (código 143: terminado con SIGTERM) y la política `restart: unless-stopped` no lo volvió a levantar al abrir Docker Desktop. Con Jenkins apagado no hay Poll SCM. |
| **Solución** | `docker compose -f jenkins/docker-compose.yml up -d`. El volumen `jenkins_home` conservó la configuración y el historial de builds. |
| **Prevención** | Cambiar la política a `restart: always` en `jenkins/docker-compose.yml` (hecho en la versión 1.0.0) y comprobar `http://localhost:8080` antes de una demostración. |

## 3. Un espejo de plugins de Jenkins rechazó conexiones

| | |
| --- | --- |
| **Síntoma** | Al construir la imagen de Jenkins aparecieron 7 avisos `Unable to resolve plugin URL ... Connect to mirror.xmission.com:443 ... failed: Connection refused`. |
| **Causa** | `jenkins-plugin-cli` descarga los plugins desde espejos del centro de actualizaciones; uno de ellos rechazaba las conexiones en ese momento. |
| **Solución** | La herramienta reintentó con otros espejos y terminó con `Done`. Se verificó por la API de Jenkins que los 12 plugins pedidos y sus dependencias (82 en total) quedaron instalados y activos. |
| **Prevención** | Fijar las versiones de los plugins en `jenkins/plugins.txt` (hecho en la versión 1.0.0), para que cada construcción descargue exactamente lo mismo, y revisar siempre el final del log: un fallo real termina con error y no con `Done`. |

## 4. La consulta a la API de Jenkins devolvía una respuesta vacía

| | |
| --- | --- |
| **Síntoma** | `curl ".../pluginManager/api/json?depth=1&tree=plugins[shortName,version,active]"` no devolvía JSON y Python fallaba con `JSONDecodeError: Expecting value`. |
| **Causa** | curl interpreta los corchetes `[...]` de la URL como un patrón de *globbing* y no envía la petición que se espera. |
| **Solución** | Agregar la opción `-g` (`--globoff`) a curl. Con `curl -sg` la API respondió con la lista de plugins. |
| **Prevención** | Usar siempre `-g` cuando la URL tenga corchetes o llaves, por ejemplo en el parámetro `tree` de la API de Jenkins. |

## 5. La API pública de GitHub dejó de responder datos de Actions

| | |
| --- | --- |
| **Síntoma** | El script que esperaba los resultados de GitHub Actions falló seis veces seguidas con `KeyError: 'workflow_runs'`. |
| **Causa** | La API de GitHub sin autenticación permite pocas peticiones por hora. El script consultaba cada 10 segundos y agotó el límite; la API respondió con un mensaje de error en lugar de la lista de ejecuciones. |
| **Solución** | Esperar a que se renovara el límite. La última consulta devolvió los tres workflows en verde. |
| **Prevención** | Consultar con menos frecuencia (por ejemplo, cada 30 a 60 segundos), revisar el campo `message` de la respuesta antes de leer los datos y autenticar las peticiones con un token cuando se necesiten muchas. |

## 6. Quedó un volumen huérfano después de validar Jenkins

| | |
| --- | --- |
| **Síntoma** | Después de borrar el contenedor temporal `jenkins-validacion`, `docker volume ls -f dangling=true` seguía mostrando un volumen anónimo creado el 24/11 a las 22:41 UTC. |
| **Causa** | La imagen de Jenkins declara `/var/jenkins_home` como volumen. Al crear el contenedor sin un volumen con nombre, Docker creó uno anónimo, y `docker rm -f` borra el contenedor pero no sus volúmenes anónimos. |
| **Solución** | Borrar el volumen con `docker volume rm <id>` desde la terminal o desde Docker Desktop. |
| **Prevención** | Borrar contenedores temporales con `docker rm -fv` (la `v` borra también sus volúmenes anónimos), usar `--rm` al crearlos o darles un volumen con nombre. |

## 7. La medición de cobertura falló dentro del contenedor de Jenkins

| | |
| --- | --- |
| **Síntoma** | Al probar a mano la nueva etapa Test, `pytest --cov` pasó las pruebas pero terminó con `coverage.exceptions.DataError: Couldn't use data file '/tmp/prueba/.coverage...': unable to open database file`, y luego `rm` respondió `Permission denied`. |
| **Causa** | Los archivos se copiaron al contenedor con `docker cp`, que los dejó con dueño `root`. Jenkins corre como el usuario `jenkins` (uid 1000), que no podía escribir el archivo de datos de cobertura en esa carpeta. Además, la copia incluyó los archivos `.env`. |
| **Solución** | Borrar la copia como `root` y volver a copiar con `tar` ejecutado como `jenkins`, excluyendo `.git` y los `.env`. Así la cobertura se midió bien (88 %, y 100 % después de agregar las pruebas de `multiplicar` y `dividir`). En el workspace real de Jenkins no pasa, porque sus archivos ya pertenecen al usuario `jenkins`. |
| **Prevención** | No usar `docker cp` para pruebas que escriben archivos; ejecutar las copias con el mismo usuario del contenedor (`docker exec -u jenkins`) y excluir siempre los archivos de secretos. |

## 8. GitHub Container Registry rechazó la publicación de las imágenes

| | |
| --- | --- |
| **Síntoma** | En el primer push de la entrega final, el trabajo "Publicar imagenes en GHCR" subió todas las capas (`Pushed`) y terminó con `error from registry: denied`. El paquete `calculadora-app` quedó creado en ghcr.io pero sin etiquetas (`"tags": null`) y `calculadora-db` no llegó. |
| **Causa** | El paso usaba `docker build` y `docker push` del motor del runner, que publica la imagen como un índice con una atestación de procedencia. GHCR enlaza el paquete con el repositorio a partir de la etiqueta `org.opencontainers.image.source`, pero en un índice no la encuentra; sin ese enlace, el `GITHUB_TOKEN` del workflow no tiene permiso de escritura y el registro rechaza el manifiesto final. |
| **Solución** | Publicar con las acciones oficiales de Docker (`login-action`, `setup-buildx-action`, `metadata-action` y `build-push-action`) y `provenance: false`, de modo que se sube una imagen simple con sus etiquetas OCI, una por cada servicio. |
| **Prevención** | Usar las acciones oficiales para publicar en registros, declarar `permissions: packages: write` solo en el trabajo que publica y revisar en el registro que las etiquetas existan después de cada publicación. |

## 9. La etiqueta `v1.0.0` no disparó GitHub Actions

| | |
| --- | --- |
| **Síntoma** | Después de subir las cuatro etiquetas de versión con un solo `git push origin v0.1.0 v0.2.0 v0.3.0 v1.0.0`, no apareció ninguna ejecución de GitHub Actions para `v1.0.0` y las imágenes no recibieron la etiqueta `1.0.0` en ghcr.io. |
| **Causa** | GitHub no genera eventos de push para etiquetas cuando se suben más de tres etiquetas a la vez. Sin evento, el disparador `tags: ["v*"]` del workflow nunca se activó. |
| **Solución** | Borrar la etiqueta en GitHub y volver a subirla sola, apuntando al mismo commit: `git push origin :refs/tags/v1.0.0` y luego `git push origin v1.0.0`. Esa vez el workflow corrió y publicó las imágenes con la etiqueta `1.0.0`. |
| **Prevención** | Subir las etiquetas que deben disparar un pipeline de una en una (o como máximo tres por push), y comprobar en la pestaña Actions que la ejecución de la etiqueta exista. |
