# Bitácora de uso de inteligencia artificial - Práctica de Dockerización

## 1. Objetivo

En esta bitácora registro cómo utilicé la inteligencia artificial durante la práctica de dockerización de CampusBite.

La utilicé como apoyo para entender algunos conceptos, configurar Docker Compose, solucionar errores, revisar código y organizar la documentación.

Las recomendaciones que recibí fueron revisadas y probadas antes de utilizarlas en el proyecto.

## 2. Consultas realizadas

### Consulta 1: Dockerización de los microservicios

**Consulta realizada:**

¿Cómo puedo dockerizar CampusBite para iniciar todos los servicios mediante un solo comando utilizando Docker Compose?

**Respuesta recibida:**

Se recomendó utilizar Dockerfiles para construir las imágenes y Docker Compose para configurar los contenedores, las redes, los volúmenes y las dependencias.

**Decisión y uso:**

Utilicé estas recomendaciones para crear los Dockerfiles y configurar `docker-compose.yml`, manteniendo cada servicio independiente.

**Resultado:**

Conseguí iniciar todos los servicios mediante un solo comando, sin tener que ejecutarlos manualmente.

### Consulta 2: Persistencia de pedidos con PostgreSQL

**Consulta realizada:**

¿Cómo puedo evitar que los pedidos se pierdan cuando los contenedores se reinician o se eliminan?

**Respuesta recibida:**

Se recomendó utilizar PostgreSQL en un contenedor independiente y un volumen Docker para conservar los datos.

**Decisión y uso:**

Agregué PostgreSQL para guardar los pedidos y configuré el volumen `postgres_data`. También utilicé variables de entorno para configurar la conexión desde la API.

**Resultado:**

Comprobé que los pedidos seguían disponibles después de ejecutar `docker compose down` y volver a iniciar el sistema sin eliminar los volúmenes.

### Consulta 3: Comunicación entre réplicas mediante Redis

**Consulta realizada:**

¿Cómo puedo compartir las notificaciones WebSocket cuando tengo dos instancias de la API y los estudiantes pueden estar conectados a instancias diferentes?

**Respuesta recibida:**

Se explicó que cada instancia de la API mantiene sus propias conexiones WebSocket en memoria. Por eso, se recomendó utilizar Redis Pub/Sub para compartir los eventos.

**Decisión y uso:**

Agregué Redis como un servicio independiente y utilicé el canal `campusbite:pedidos` para enviar y recibir notificaciones.

También agregué la dependencia de Redis en `requirements.txt` y adapté el código de la API.

**Resultado:**

Conecté un cliente WebSocket a `api-2` y publiqué un mensaje desde `api-1`. Comprobé que el cliente recibía correctamente la notificación y que Redis mostraba dos suscriptores.

### Consulta 4: Redes y aislamiento de servicios

**Consulta realizada:**

¿Cómo puedo evitar que PostgreSQL, Redis y los microservicios sean accesibles directamente desde mi equipo?

**Respuesta recibida:**

Se recomendó utilizar dos redes Docker para separar el acceso mediante Nginx de la comunicación interna. También se explicó el uso de `internal: true` y la publicación únicamente del puerto de Nginx.

**Decisión y uso:**

Configuré las redes `frontend` y `backend`, dejando a Nginx como único servicio con un puerto publicado hacia el equipo anfitrión.

**Resultado:**

Utilicé `Test-NetConnection` para comprobar que los puertos 5432, 50051, 50052, 50053 y 6379 no fueran accesibles directamente. El puerto 8000 de Nginx sí estaba disponible.

### Consulta 5: Balanceo de carga y escalabilidad

**Consulta realizada:**

¿Cómo puedo ejecutar dos instancias de la API y distribuir las solicitudes entre ellas?

**Respuesta recibida:**

Se recomendó utilizar Nginx como proxy inverso y Docker Compose para ejecutar varias instancias de la API.

**Decisión y uso:**

Configuré dos instancias de la API y utilicé Nginx para distribuir las solicitudes.

Mantuve una sola instancia de Caja, Facturación y Cocina porque estos servicios todavía guardan información en memoria.

**Resultado:**

Envié seis solicitudes al endpoint `/salud` y revisé los registros de Nginx. Comprobé que las solicitudes llegaban a las dos instancias.

### Consulta 6: Healthchecks y recuperación automática

**Consulta realizada:**

¿Cómo puedo comprobar que los servicios estén preparados antes de iniciar sus dependencias y cómo puedo recuperar un contenedor cuando falla?

**Respuesta recibida:**

Se recomendó configurar `healthcheck`, utilizar `depends_on` con `service_healthy` y establecer una política de reinicio.

También se explicó para qué sirve `init: true` en los contenedores.

**Decisión y uso:**

Agregué comprobaciones de salud a PostgreSQL, Redis, Caja, Facturación, Cocina y las dos instancias de la API.

También configuré `restart: unless-stopped` e incorporé `init: true` a los servicios Python.

**Resultado:**

Comprobé que los servicios aparecían como `healthy`. También provoqué la terminación inesperada del proceso de Caja y de una instancia de la API.

Docker aumentó los contadores de reinicio y recuperó los contenedores.

### Consulta 7: Caída de una réplica durante la creación de pedidos

**Consulta realizada:**

¿Cómo puedo comprobar que CampusBite continúe atendiendo solicitudes cuando una instancia de la API deja de funcionar?

**Respuesta recibida:**

Se recomendó enviar pedidos continuamente y provocar la caída de una instancia mientras se realizaban las solicitudes.

También se explicó cómo identificar el proceso Uvicorn dentro del contenedor para terminarlo sin detener manualmente el contenedor.

**Decisión y uso:**

Utilicé dos terminales de PowerShell. Desde una envié solicitudes para crear pedidos y desde la otra provoqué la terminación del proceso Uvicorn de `api-1`.

**Resultado:**

Durante la prueba se registraron respuestas HTTP 201. En los registros de Nginx apareció un error de conexión rechazada y comprobé que se intentaban utilizar las solicitudes con la otra instancia.

Docker recuperó `api-1` y las dos instancias volvieron a estar saludables.

### Consulta 8: Despliegue desde un clon limpio

**Consulta realizada:**

¿Cómo puedo comprobar que otra persona pueda clonar el repositorio y levantar CampusBite desde cero?

**Respuesta recibida:**

Se recomendó realizar una nueva clonación, crear el archivo `.env` a partir de `.env.example`, validar la configuración y construir las imágenes.

**Decisión y uso:**

Cloné el repositorio en otra carpeta, configuré las variables de entorno y realicé el despliegue.

**Resultado:**

El despliegue funcionó correctamente. Como el puerto 8000 estaba ocupado por el proyecto original, utilicé el puerto 8001 para Nginx en el clon.

Los servicios aparecieron saludables y pude acceder a la API mediante `/salud`.

### Consulta 9: Organización de la documentación

**Consulta realizada:**

¿Cómo puedo organizar la documentación de la práctica de dockerización sin modificar los documentos de la práctica anterior?

**Respuesta recibida:**

Se recomendó separar la documentación de ambas prácticas y conservar los documentos anteriores como referencia.

**Decisión y uso:**

Organicé los documentos en las carpetas `practica-mecanismos-de-comunicacion-sd` y `practica-dockerizacion`.

Conservé la documentación anterior y agregué los nuevos documentos de arquitectura, decisiones y evidencias.

**Resultado:**

La documentación quedó separada por práctica y actualicé el README principal para explicar cómo desplegar CampusBite.

## 3. Errores y correcciones durante el desarrollo

Durante la práctica también necesité revisar algunas recomendaciones y corregir los comandos utilizados.

### Error 1: Ejecutar comandos sobre las réplicas

Al principio intenté ejecutar `docker compose exec api-2`, pero Docker indicó que el servicio `api-2` no existía.

**Corrección:**

Utilicé `docker exec` con el nombre completo del contenedor:

```powershell
docker exec -i cafeteria-distribuida-api-2 python -
```

Así pude ejecutar comandos directamente en cada instancia.

### Error 2: Terminar el proceso del contenedor

En los primeros intentos de terminar PID 1 mediante `docker exec` no conseguí la recuperación esperada.

También probé `docker kill`, pero el contenedor quedó detenido y no se reinició porque había sido detenido manualmente.

**Corrección:**

Agregué `init: true`, identifiqué el proceso Python y provoqué su terminación. Así Docker pudo detectar que el servicio había terminado y aplicar la política de reinicio.

### Error 3: Identificación incorrecta del proceso Uvicorn

Un primer script de Python encontró tanto `docker-init` como Uvicorn y no pude identificar directamente el proceso que necesitaba terminar.

**Corrección:**

Modifiqué el script para excluir PID 1 y buscar los argumentos correspondientes al proceso Python que ejecutaba Uvicorn.

### Error 4: Comandos incompatibles con PowerShell

Algunos comandos con comillas y código de Linux generaron errores al ejecutarlos desde PowerShell.

**Corrección:**

Utilicé bloques de código Python mediante here-strings de PowerShell y los envié al contenedor con `docker exec -i`.

### Error 5: Puerto 8000 ocupado

Al iniciar el clon limpio, Docker indicó que no podía utilizar el puerto 8000 porque ya estaba ocupado por el proyecto original.

**Corrección:**

Cambié el valor de `NGINX_PORT` a `8001` en el archivo `.env` del clon.

### Error 6: Pruebas que no demostraban simultaneidad

En los primeros intentos de caída de una réplica, los pedidos terminaban de enviarse antes de provocar la interrupción.

**Corrección:**

Preparé una prueba con solicitudes continuas desde una terminal y la terminación del proceso de la API desde otra.

## 4. Mi participación en la práctica

Utilicé la inteligencia artificial como apoyo para resolver dudas, revisar código y encontrar posibles soluciones a los errores.

Sin embargo, revisé las recomendaciones, ejecuté los comandos y comprobé los resultados antes de incorporar los cambios al proyecto.

Las decisiones finales las tomé considerando los requisitos de la práctica y las pruebas que realicé.

También utilicé la herramienta para mejorar la organización y redacción de la documentación.

## 5. Conclusión

La inteligencia artificial me ayudó a comprender mejor Docker, Docker Compose, PostgreSQL, Redis, Nginx y la administración de contenedores.

También me permitió encontrar posibles soluciones a los errores que aparecieron durante el desarrollo.

No todas las recomendaciones funcionaron directamente, por lo que tuve que revisarlas, hacer cambios y probarlas en mi entorno.

Finalmente, comprobé el funcionamiento de las configuraciones mediante las pruebas realizadas y las evidencias registradas en esta práctica.
