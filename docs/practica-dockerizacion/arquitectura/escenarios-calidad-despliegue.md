# Escenarios de calidad del despliegue de CampusBite

## 1. Objetivo

En este documento describo los escenarios que utilicé para comprobar el funcionamiento de CampusBite después de dockerizarlo.

Con estas pruebas revisé la persistencia de los pedidos, la disponibilidad de los servicios, la seguridad, la escalabilidad y la facilidad para desplegar el sistema.

## 2. Escenario 1: Persistencia de pedidos

**Atributo de calidad:** Persistencia y confiabilidad de datos.

- **Estímulo:** Se crea un pedido desde la interfaz web.
- **Origen:** Estudiante que utiliza CampusBite.
- **Entorno:** Sistema funcionando mediante Docker Compose.
- **Elemento afectado:** API de Pedidos y PostgreSQL.
- **Respuesta esperada:** La API debe guardar el pedido en PostgreSQL y responder correctamente.
- **Medida de respuesta:** El pedido debe seguir disponible después de detener y crear nuevamente los contenedores, siempre que se conserve el volumen `postgres_data`.

**Comprobación realizada:**

Creé un pedido, ejecuté `docker compose down` y volví a iniciar el sistema. Después consulté el mismo pedido y comprobé que conservaba sus datos.

**ADR relacionado:** ADR-005.

## 3. Escenario 2: Aislamiento de los servicios internos

**Atributo de calidad:** Seguridad de red.

- **Estímulo:** Se intenta acceder directamente a PostgreSQL, Redis o alguno de los microservicios desde el equipo anfitrión.
- **Origen:** Cliente externo a los contenedores.
- **Entorno:** Todos los servicios están funcionando.
- **Elemento afectado:** Redes frontend y backend.
- **Respuesta esperada:** Los servicios internos no deben ser accesibles directamente desde el equipo anfitrión. El acceso al sistema debe realizarse mediante Nginx.
- **Medida de respuesta:** Los puertos 5432, 50051, 50052, 50053 y 6379 no deben aceptar conexiones directas, mientras que el puerto 8000 de Nginx debe estar disponible.

**Comprobación realizada:**

Utilicé `Test-NetConnection` desde PowerShell y comprobé que los puertos internos devolvían `False`, mientras que el puerto 8000 de Nginx devolvía `True`.

**ADR relacionado:** ADR-006.

## 4. Escenario 3: Distribución de solicitudes entre réplicas

**Atributo de calidad:** Escalabilidad.

- **Estímulo:** Varios usuarios realizan solicitudes a la API REST.
- **Origen:** Estudiantes y administradores.
- **Entorno:** Las dos instancias de la API están funcionando.
- **Elemento afectado:** Nginx y las instancias de la API.
- **Respuesta esperada:** Nginx debe distribuir las solicitudes entre las dos instancias disponibles.
- **Medida de respuesta:** Las dos instancias deben recibir solicitudes, lo cual puedo comprobar mediante los registros de Nginx.

**Comprobación realizada:**

Envié seis solicitudes al endpoint `/salud` y revisé los registros de Nginx. Comprobé que las solicitudes llegaban a las dos direcciones IP internas de la API.

**ADR relacionado:** ADR-007.

## 5. Escenario 4: Recuperación ante la caída de una instancia

**Atributo de calidad:** Disponibilidad y recuperación.

- **Estímulo:** El proceso Uvicorn de una instancia de la API termina inesperadamente.
- **Origen:** Fallo del proceso Uvicorn.
- **Entorno:** CampusBite está funcionando con dos instancias de la API.
- **Elemento afectado:** Contenedor de la API afectada y Nginx.
- **Respuesta esperada:** Docker debe reiniciar el contenedor y Nginx debe poder utilizar la otra instancia disponible.
- **Medida de respuesta:** El contador de reinicios debe aumentar, la instancia afectada debe volver a estar saludable y la otra debe continuar funcionando.

**Comprobación realizada:**

Terminé el proceso Uvicorn de `api-1` mediante `SIGKILL`. Revisé los registros de Nginx y comprobé que apareció un error de conexión rechazada y que se intentó utilizar la otra instancia.

También verifiqué que Docker aumentó el contador de reinicios y que las dos instancias volvieron a estar saludables.

**ADR relacionado:** ADR-007.

## 6. Escenario 5: Notificaciones entre instancias de la API

**Atributo de calidad:** Comunicación y disponibilidad de notificaciones.

- **Estímulo:** Se genera una notificación desde una instancia de la API.
- **Origen:** Instancia de la API que publica el evento.
- **Entorno:** Las dos instancias están conectadas a Redis.
- **Elemento afectado:** Redis Pub/Sub y conexiones WebSocket.
- **Respuesta esperada:** La notificación debe llegar a las instancias suscritas, permitiendo que un estudiante conectado a otra instancia también la reciba.
- **Medida de respuesta:** Un cliente WebSocket conectado a `api-2` debe recibir un evento publicado desde `api-1`.

**Comprobación realizada:**

Conecté un cliente WebSocket a `api-2` y publiqué un mensaje desde `api-1`. Comprobé que el cliente recibió la notificación y que Redis reportó dos suscriptores.

**ADR relacionado:** ADR-007.

## 7. Escenario 6: Despliegue desde un nuevo clon

**Atributo de calidad:** Facilidad de despliegue y mantenimiento.

- **Estímulo:** Se clona el repositorio en otro equipo o directorio.
- **Origen:** Desarrollador o administrador del sistema.
- **Entorno:** Docker está instalado y se cuenta con el archivo `.env.example`.
- **Elemento afectado:** Dockerfiles, Docker Compose, imágenes y contenedores.
- **Respuesta esperada:** El sistema debe poder construirse e iniciarse mediante Docker Compose, sin instalar manualmente las dependencias de Python ni iniciar cada servicio por separado.
- **Medida de respuesta:** Los servicios deben iniciar correctamente, completar sus comprobaciones de salud y permitir el acceso a la API mediante el puerto configurado en Nginx.

**Comprobación realizada:**

Cloné el repositorio en otra carpeta, configuré el archivo `.env`, construí las imágenes y ejecuté `docker compose up -d --build --scale api=2`.

Comprobé que todos los servicios con healthcheck aparecieron como `healthy` y que la API respondió correctamente. Utilicé el puerto 8001 porque el puerto 8000 ya estaba ocupado por el proyecto original.

## 8. Relación entre escenarios y decisiones

| Escenario                       | Atributo de calidad     | Decisión relacionada                         |
| ------------------------------- | ----------------------- | -------------------------------------------- |
| Persistencia de pedidos         | Persistencia            | ADR-005                                      |
| Aislamiento de servicios        | Seguridad               | ADR-006                                      |
| Distribución de solicitudes     | Escalabilidad           | ADR-007                                      |
| Recuperación de una instancia   | Disponibilidad          | ADR-007                                      |
| Notificaciones entre instancias | Comunicación            | ADR-007                                      |
| Despliegue desde un nuevo clon  | Facilidad de despliegue | Docker Compose y configuración de despliegue |

## 9. Conclusión

Con estos escenarios pude comprobar diferentes aspectos del funcionamiento de CampusBite después de dockerizarlo.

Las pruebas me permitieron verificar que los pedidos se conservan en PostgreSQL, que los servicios internos no están publicados directamente y que Nginx distribuye las solicitudes entre las dos instancias de la API.

También comprobé que Docker puede recuperar una instancia después de una caída, que Redis permite compartir notificaciones y que puedo desplegar el proyecto desde una nueva clonación del repositorio.
