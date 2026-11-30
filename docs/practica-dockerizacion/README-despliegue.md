# Práctica de Dockerización de CampusBite

## 1. Descripción

En esta práctica realicé la dockerización de CampusBite, un sistema distribuido para gestionar los pedidos de una cafetería universitaria.

El objetivo fue facilitar su instalación y ejecución mediante Docker Compose, sin tener que iniciar cada servicio manualmente y evitando que los pedidos se pierdan cuando se reinician los contenedores.

Para esto mantuve los mecanismos de comunicación REST, gRPC y WebSockets de la práctica anterior. También agregué PostgreSQL, Redis y Nginx para completar el despliegue.

## 2. Objetivos de la práctica

Durante esta práctica trabajé en los siguientes puntos:

- Crear imágenes Docker para los servicios.
- Iniciar todos los componentes mediante Docker Compose.
- Guardar los pedidos en PostgreSQL utilizando un volumen.
- Ejecutar dos instancias de la API y distribuir las solicitudes con Nginx.
- Utilizar Redis Pub/Sub para compartir notificaciones entre las instancias.
- Separar las redes frontend y backend.
- Evitar publicar directamente los puertos de los servicios internos.
- Configurar reinicios automáticos y comprobaciones de salud.
- Comprobar que el sistema pueda desplegarse desde una nueva clonación del repositorio.

## 3. Arquitectura implementada

El sistema está formado por los siguientes componentes:

| Componente    | Función                                                     |
| ------------- | ----------------------------------------------------------- |
| Nginx         | Recibe las solicitudes y las distribuye entre las API.      |
| API-1 y API-2 | Gestionan los pedidos y las conexiones WebSocket.           |
| Caja          | Gestiona los pagos mediante gRPC.                           |
| Facturación   | Genera comprobantes mediante gRPC.                          |
| Cocina        | Gestiona la preparación de los pedidos mediante gRPC.       |
| PostgreSQL    | Guarda los pedidos.                                         |
| Redis         | Comparte las notificaciones entre las instancias de la API. |

Las solicitudes externas ingresan mediante Nginx. Desde la API se realizan las conexiones con PostgreSQL, Redis y los microservicios utilizando la red backend.

El diagrama completo se encuentra en:

`arquitectura/diagrama-despliegue.md`

## 4. Configuración y despliegue

### 4.1. Requisitos

Para ejecutar el proyecto necesito:

- Git.
- Docker Desktop.
- Docker Compose.
- Un archivo `.env` configurado a partir de `.env.example`.

### 4.2. Preparación

Después de clonar el repositorio, ingreso a la carpeta del proyecto y creo el archivo de variables de entorno:

```powershell
Copy-Item .env.example .env
```

Dentro de `.env` configuro una contraseña propia para PostgreSQL.

Este archivo no debe subirse al repositorio.

### 4.3. Construcción e inicio

Para construir las imágenes e iniciar los servicios con dos instancias de la API ejecuto:

```powershell
docker compose up -d --build --scale api=2
```

### 4.4. Verificación

Para revisar los contenedores utilizo:

```powershell
docker compose ps
```

También compruebo que la API responda mediante Nginx:

```powershell
curl.exe http://localhost:8000/salud
```

La respuesta esperada es:

```json
{
  "estado": "activo"
}
```

Cuando el puerto 8000 está ocupado, puedo cambiarlo mediante la variable `NGINX_PORT` en `.env`.

## 5. Decisiones arquitectónicas

Durante el desarrollo documenté tres decisiones principales:

| ADR     | Decisión                                                                             |
| ------- | ------------------------------------------------------------------------------------ |
| ADR-005 | Utilizar PostgreSQL y un volumen Docker para conservar los pedidos.                  |
| ADR-006 | Separar las redes y publicar únicamente el puerto de Nginx.                          |
| ADR-007 | Ejecutar varias instancias de la API y utilizar Redis para compartir notificaciones. |

Los documentos completos se encuentran en la carpeta `adr/`.

## 6. Escenarios de calidad

Definí seis escenarios para comprobar el funcionamiento del sistema:

- Persistencia de los pedidos.
- Seguridad y aislamiento de los servicios internos.
- Distribución de solicitudes entre las instancias.
- Recuperación cuando una instancia deja de funcionar.
- Notificaciones entre las instancias de la API.
- Despliegue desde una nueva clonación del repositorio.

Los detalles se encuentran en:

`arquitectura/escenarios-calidad-despliegue.md`

## 7. Evidencias

Guardé las pruebas realizadas durante la práctica en la carpeta `evidencias/`.

| Documento                            | Prueba realizada                                              |
| ------------------------------------ | ------------------------------------------------------------- |
| 01-balanceo-api.md                   | Distribución de solicitudes entre las API.                    |
| 02-persistencia-postgresql.md        | Conservación de pedidos después de recrear los contenedores.  |
| 03-aislamiento-red.md                | Comprobación de los puertos internos y acceso mediante Nginx. |
| 04-recuperacion-automatica.md        | Reinicio automático de un microservicio.                      |
| 05-redis-websocket-replicas.md       | Comunicación de notificaciones entre instancias.              |
| 06-healthchecks-dependencias.md      | Comprobaciones de salud y orden de inicio.                    |
| 07-caida-durante-creacion-pedidos.md | Caída de una instancia mientras se crean pedidos.             |
| 08-despliegue-clon-limpio.md         | Despliegue desde una nueva clonación del repositorio.         |

## 8. Bitácora de inteligencia artificial

Durante la práctica utilicé inteligencia artificial para resolver dudas, revisar configuraciones, analizar errores y organizar la documentación.

Registré las consultas, las respuestas recibidas, las decisiones tomadas y las correcciones realizadas en:

`bitacora-ia-despliegue.md`

## 9. Consideraciones y limitaciones

La persistencia mediante PostgreSQL se aplica a los pedidos. Los microservicios de Caja, Facturación y Cocina todavía mantienen parte de su información en memoria.

Redis Pub/Sub permite compartir notificaciones entre las instancias suscritas, pero no guarda los mensajes pendientes para enviarlos posteriormente.

Para detener el sistema sin eliminar los datos de PostgreSQL utilizo:

```powershell
docker compose down
```

No debo utilizar `docker compose down -v` cuando quiera conservar los volúmenes.

## 10. Repositorio

El código fuente y la configuración del proyecto se encuentran en GitHub:

https://github.com/brynine/practica03_cafeteria_sd

En la carpeta `docs/practica-dockerizacion/` guardé la documentación correspondiente a esta práctica.
