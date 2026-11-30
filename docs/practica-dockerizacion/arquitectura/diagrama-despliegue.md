# Diagrama de despliegue de CampusBite

## 1. Objetivo

En este diagrama muestro cómo está organizado CampusBite utilizando Docker Compose. Se pueden observar los contenedores, las redes, los volúmenes y la forma en que se comunican los servicios.

Con esta configuración puedo iniciar todo el sistema con un solo comando, utilizar dos instancias de la API y guardar los pedidos en PostgreSQL para evitar que se pierdan cuando se reinician los contenedores.

## 2. Diagrama de despliegue

```mermaid
flowchart TB
    CLIENTE["Navegador web<br/>Estudiante / Administrador"]
    HOST["Equipo anfitrión<br/>Puerto 8000"]

    NGINX["Nginx 1.28-alpine<br/>Puerto interno 80"]

    API1["API Pedidos - Réplica 1<br/>FastAPI / WebSocket<br/>Puerto 8000"]
    API2["API Pedidos - Réplica 2<br/>FastAPI / WebSocket<br/>Puerto 8000"]

    subgraph BACKEND["Red backend - internal: true"]
        DB[("PostgreSQL 17.6-alpine<br/>Puerto 5432")]
        REDIS[("Redis 7.4-alpine<br/>Puerto 6379")]

        CAJA["Microservicio Caja<br/>gRPC :50051"]
        FACT["Microservicio Facturación<br/>gRPC :50052"]
        COCINA["Microservicio Cocina<br/>gRPC :50053"]
    end

    subgraph VOLUMENES["Volúmenes Docker"]
        PGDATA[("postgres_data")]
        REDISDATA[("redis_data")]
    end

    CLIENTE -->|"HTTP / WebSocket"| HOST
    HOST -->|"Puerto publicado 8000:80"| NGINX

    NGINX -->|"Proxy inverso / Balanceo"| API1
    NGINX -->|"Proxy inverso / Balanceo"| API2

    API1 -->|"SQL"| DB
    API2 -->|"SQL"| DB

    API1 <-->|"Redis Pub/Sub"| REDIS
    API2 <-->|"Redis Pub/Sub"| REDIS

    API1 -->|"gRPC"| CAJA
    API1 -->|"gRPC"| FACT
    API1 -->|"gRPC"| COCINA

    API2 -->|"gRPC"| CAJA
    API2 -->|"gRPC"| FACT
    API2 -->|"gRPC"| COCINA

    DB ---|"Almacenamiento persistente"| PGDATA
    REDIS ---|"AOF"| REDISDATA
```

## 3. Contenedores del sistema

| Contenedor | Tecnología | Puerto | Función |
|---|---|---:|---|
| nginx | Nginx 1.28-alpine | 80 | Recibe las solicitudes y las distribuye entre las API. |
| api-1 | FastAPI / Uvicorn | 8000 | Gestiona los pedidos y las conexiones WebSocket. |
| api-2 | FastAPI / Uvicorn | 8000 | Es la segunda instancia de la API. |
| caja | Python / gRPC | 50051 | Se encarga de los pagos. |
| facturacion | Python / gRPC | 50052 | Genera los comprobantes. |
| cocina | Python / gRPC | 50053 | Gestiona la preparación de los pedidos. |
| db | PostgreSQL 17.6-alpine | 5432 | Guarda los pedidos. |
| redis | Redis 7.4-alpine | 6379 | Permite compartir notificaciones entre las instancias de la API. |

## 4. Redes Docker

Utilicé dos redes para separar el acceso desde el exterior de la comunicación entre los servicios.

**Red frontend:**
- Conecta Nginx con las dos instancias de la API.
- Es la red por donde pasan las solicitudes que llegan desde el navegador.

**Red backend:**
- Está configurada con `internal: true`.
- Conecta PostgreSQL, Redis y los tres microservicios.
- También conecta las dos instancias de la API.
- No permite acceder directamente a estos servicios desde el equipo anfitrión.

De esta manera, Nginx recibe las solicitudes y las envía a la API, mientras que los demás servicios se comunican mediante la red interna.

## 5. Volúmenes persistentes

| Volumen | Servicio | Función |
|---|---|---|
| postgres_data | PostgreSQL | Guarda los pedidos para que no se pierdan al recrear el contenedor. |
| redis_data | Redis | Conserva los datos de Redis mediante AOF. |

Para evitar perder los pedidos cuando se reinicia el sistema, utilicé un volumen para PostgreSQL. Redis también tiene su propio volumen para conservar sus datos.

Hay que tener en cuenta que Redis Pub/Sub no guarda las notificaciones como una cola de mensajes.

## 6. Mecanismos de comunicación

Mantuve los tres mecanismos de comunicación de la práctica anterior y agregué Redis para compartir las notificaciones entre las instancias de la API.

- **REST:** permite crear y consultar pedidos desde la interfaz web.
- **gRPC:** permite que la API se comunique con Caja, Facturación y Cocina.
- **WebSocket:** permite enviar notificaciones al estudiante en tiempo real.
- **Redis Pub/Sub:** permite que las diferentes instancias de la API reciban los mismos eventos de notificación.

## 7. Seguridad y puertos

Configuré los puertos para que únicamente Nginx sea accesible directamente desde el equipo anfitrión.

| Servicio | Puerto | Acceso desde el equipo |
|---|---:|---|
| Nginx | 8000 | Sí |
| API | 8000 | No directamente |
| PostgreSQL | 5432 | No |
| Caja | 50051 | No |
| Facturación | 50052 | No |
| Cocina | 50053 | No |
| Redis | 6379 | No |

Los demás servicios se comunican mediante las redes de Docker. También utilicé el archivo `.env` para guardar las credenciales de PostgreSQL y evitar subirlas al repositorio.

## 8. Disponibilidad y recuperación

Configuré los servicios con la política de reinicio `unless-stopped`, para que Docker pueda iniciarlos nuevamente cuando se detengan inesperadamente.

También agregué comprobaciones de salud (`healthcheck`) para verificar que PostgreSQL, Redis, los microservicios y las instancias de la API estén funcionando.

Mediante `depends_on` y la condición `service_healthy`, configuré el orden de inicio para que los servicios esperen a que sus dependencias estén listas. Nginx también espera a que las instancias de la API estén saludables.

## 9. Escalabilidad

Una de las ventajas de esta configuración es que puedo ejecutar más de una instancia de la API utilizando Docker Compose.

Para iniciar dos instancias utilizo el siguiente comando:

```powershell
docker compose up -d --scale api=2
```

Nginx distribuye las solicitudes entre las instancias disponibles.

Además, Redis Pub/Sub permite compartir las notificaciones. Por ejemplo, si un estudiante está conectado a una instancia de la API y el evento se genera desde otra, Redis permite que ambas reciban la notificación.

## 10. Comando de despliegue

Para iniciar CampusBite utilizo:

```powershell
docker compose up -d --scale api=2
```

Con este comando se inician los servicios definidos en Docker Compose y se mantienen dos instancias de la API.

También dejé el archivo `.env.example` como referencia para configurar las variables necesarias cuando se quiera ejecutar el proyecto en otra máquina. El archivo `.env` contiene los valores utilizados en mi entorno y no debe subirse al repositorio.