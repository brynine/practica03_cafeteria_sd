# CampusBite - Sistema Distribuido de Cafetería Universitaria

**Práctica de Dockerización - Sistemas Distribuidos**

Realizado por: Bryam Andres Mejia Morocho
Universidad Politécnica Salesiana (UPS)  
Carrera de Computación

## 1. Descripción del proyecto

CampusBite es un sistema distribuido para gestionar los pedidos de una cafetería universitaria. Permite que los estudiantes realicen pedidos desde una interfaz web, consulten su estado y reciban notificaciones cuando estén listos.

El sistema está formado por una API principal y tres microservicios: Caja, Facturación y Cocina.

En esta práctica dockericé el proyecto para facilitar su instalación y ejecución. Ahora puedo iniciar todos los servicios mediante Docker Compose, sin tener que abrir varias terminales ni iniciar cada servicio manualmente.

También agregué PostgreSQL para guardar los pedidos, Redis para compartir las notificaciones entre las instancias de la API y Nginx para distribuir las solicitudes entre dos instancias.

## 2. Arquitectura del sistema

El sistema está formado por los siguientes servicios:

| Servicio    | Tecnología             | Función                                                                            |
| ----------- | ---------------------- | ---------------------------------------------------------------------------------- |
| Nginx       | Nginx 1.28-alpine      | Recibe las solicitudes y las distribuye entre las API.                             |
| API Pedidos | FastAPI / Uvicorn      | Crea y consulta pedidos, se comunica con los microservicios y gestiona WebSockets. |
| Caja        | Python / gRPC          | Gestiona los pagos.                                                                |
| Facturación | Python / gRPC          | Genera comprobantes.                                                               |
| Cocina      | Python / gRPC          | Gestiona la preparación de pedidos.                                                |
| PostgreSQL  | PostgreSQL 17.6-alpine | Almacena los pedidos.                                                              |
| Redis       | Redis 7.4-alpine       | Comparte notificaciones entre las instancias de la API.                            |

La API se ejecuta en dos instancias y Nginx recibe las solicitudes externas y las distribuye entre ellas.

Mantuve los tres mecanismos de comunicación de la práctica anterior:

- **REST:** permite crear y consultar pedidos.
- **gRPC:** permite la comunicación entre la API y los microservicios.
- **WebSockets:** permite enviar notificaciones al estudiante en tiempo real.

También agregué Redis Pub/Sub para compartir los eventos de notificación entre las instancias de la API.

## 3. Tecnologías utilizadas

| Tecnología       | Utilización                                  |
| ---------------- | -------------------------------------------- |
| Python 3.12      | Desarrollo de los servicios.                 |
| FastAPI          | API REST y WebSockets.                       |
| Uvicorn          | Servidor de la API.                          |
| gRPC             | Comunicación entre microservicios.           |
| Protocol Buffers | Contratos de comunicación.                   |
| PostgreSQL 17.6  | Almacenamiento de pedidos.                   |
| Redis 7.4        | Publicación y suscripción de notificaciones. |
| Nginx 1.28       | Proxy inverso y balanceo de carga.           |
| Docker           | Construcción y ejecución de contenedores.    |
| Docker Compose   | Inicio y organización de los servicios.      |
| Git y GitHub     | Control de versiones.                        |

## 4. Estructura del proyecto

```text
cafeteria-distribuida/
│
├── database/
│   └── init.sql
│
├── docs/
│   ├── practica-dockerizacion/
│   │   ├── adr/
│   │   ├── arquitectura/
│   │   ├── evidencias/
│   │   ├── README-despliegue.md
│   │   └── bitacora-ia-despliegue.md
│   │
│   └── practica-mecanismos-de-comunicacion-sd/
│       ├── adr/
│       ├── arquitectura/
│       ├── tests/
│       ├── README-practica03.md
│       └── bitacora-ia.md
│
├── nginx/
│   └── nginx.conf
│
├── src/
│   ├── caja/
│   ├── cocina/
│   ├── facturacion/
│   ├── pedidos/
│   └── web/
│
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.grpc
└── requirements.txt
```

## 5. Requisitos para ejecutar el proyecto

Para ejecutar CampusBite necesito:

- Git.
- Docker Desktop instalado y ejecutándose.
- Docker Compose disponible mediante el comando `docker compose`.
- PowerShell en Windows o una terminal compatible.

No necesito instalar Python ni crear un entorno virtual, ya que los servicios se ejecutan dentro de los contenedores.

## 6. Instalación y despliegue

### 6.1. Clonar el repositorio

```powershell
git clone https://github.com/brynine/practica03_cafeteria_sd.git

cd practica03_cafeteria_sd
```

### 6.2. Configurar las variables de entorno

Primero creo el archivo `.env` utilizando la plantilla del proyecto:

```powershell
Copy-Item .env.example .env
```

Después lo abro para configurar las variables:

```powershell
code .env
```

Configuro los valores de PostgreSQL:

```env
POSTGRES_DB=campusbite
POSTGRES_USER=campusbite_user
POSTGRES_PASSWORD=CAMBIAR_ESTA_CLAVE
```

Reemplazo la contraseña de ejemplo por una propia.

El archivo `.env` contiene mis credenciales locales, por lo que no debo subirlo al repositorio. Para compartir la configuración utilizo `.env.example`.

### 6.3. Validar la configuración

Antes de iniciar los contenedores ejecuto:

```powershell
docker compose config --quiet
```

Si no aparecen errores, la configuración de Docker Compose es válida.

### 6.4. Construir e iniciar los servicios

Ejecuto el siguiente comando:

```powershell
docker compose up -d --build --scale api=2
```

Con esto se construyen las imágenes y se inician los servicios, incluyendo las dos instancias de la API.

### 6.5. Verificar el despliegue

Para revisar el estado de los contenedores utilizo:

```powershell
docker compose ps
```

Los servicios que tienen comprobaciones de salud deben aparecer como `healthy`.

Nginx debe aparecer como `running` y tener publicado el puerto configurado.

## 7. Acceso a las interfaces

Una vez iniciado el sistema, puedo acceder a las siguientes direcciones desde el navegador:

| Interfaz                | Dirección                                                                            |
| ----------------------- | ------------------------------------------------------------------------------------ |
| Cafetería Universitaria | [http://localhost:8000/app](http://localhost:8000/app)                               |
| Panel de Administración | [http://localhost:8000/admin](http://localhost:8000/admin)                           |
| Documentación Swagger   | [http://localhost:8000/docs](http://localhost:8000/docs)                             |
| Verificación de salud   | [http://localhost:8000/salud](http://localhost:8000/salud)                           |
| Estadísticas            | [http://localhost:8000/admin/estadisticas](http://localhost:8000/admin/estadisticas) |

Nginx es el único servicio que tiene un puerto publicado hacia el equipo anfitrión.

Si el puerto 8000 está ocupado, puedo cambiar el valor de `NGINX_PORT` en el archivo `.env`. Por ejemplo:

```env
NGINX_PORT=8001
```

En ese caso, debo utilizar el puerto 8001 para acceder a las interfaces.

## 8. Persistencia de los pedidos

Utilicé PostgreSQL para almacenar los pedidos y configuré un volumen Docker llamado `postgres_data`.

De esta manera, la información se conserva aunque detenga, elimine y vuelva a crear los contenedores.

Para comprobarlo, primero detengo el sistema:

```powershell
docker compose down
```

Después lo inicio nuevamente:

```powershell
docker compose up -d --scale api=2
```

Los pedidos registrados deben seguir disponibles.

**Importante:** no debo utilizar `docker compose down -v` cuando quiera conservar los datos, porque ese comando también elimina los volúmenes.

Redis utiliza el volumen `redis_data` y almacenamiento AOF para conservar sus datos. Sin embargo, los mensajes de Redis Pub/Sub no se guardan como una cola de notificaciones pendientes.

La persistencia que implementé en esta práctica corresponde a los pedidos almacenados en PostgreSQL. Los microservicios todavía mantienen parte de su información en memoria.

## 9. Redes y seguridad

Configuré dos redes Docker para separar la comunicación externa de la interna.

**Frontend:**

- Conecta Nginx con las instancias de la API.
- Permite que las solicitudes del navegador lleguen a la API.

**Backend:**

- Está configurada con `internal: true`.
- Conecta PostgreSQL, Redis y los tres microservicios.
- También conecta las instancias de la API.
- Mantiene los servicios internos sin publicar sus puertos hacia el equipo anfitrión.

Para la comunicación entre contenedores utilizo los nombres de los servicios definidos en Docker Compose.

## 10. Balanceo y escalabilidad

Configuré la API para ejecutarse en varias instancias mediante:

```powershell
docker compose up -d --scale api=2
```

Nginx distribuye las solicitudes entre las dos instancias disponibles.

También utilicé Redis Pub/Sub para compartir las notificaciones. Esto permite que un estudiante reciba un mensaje aunque esté conectado a una instancia diferente de la que generó el evento.

Por ahora mantuve una sola instancia de Caja, Facturación y Cocina porque estos servicios todavía manejan parte de su información en memoria.

## 11. Disponibilidad y recuperación

Configuré los servicios con la siguiente política de reinicio:

```yaml
restart: unless-stopped
```

También agregué comprobaciones de salud (`healthcheck`) para PostgreSQL, Redis, los microservicios gRPC y las instancias de la API.

Mediante `depends_on` y la condición `service_healthy`, configuré que los servicios esperen a que sus dependencias estén listas antes de iniciar.

Además, utilicé `init: true` en los servicios Python para gestionar sus procesos. Comprobé su funcionamiento mediante una prueba de terminación inesperada del proceso de Caja.

## 12. Comandos útiles

| Comando                                      | Función                                                                 |
| -------------------------------------------- | ----------------------------------------------------------------------- |
| `docker compose up -d --build --scale api=2` | Construir e iniciar el sistema con dos instancias de la API.            |
| `docker compose ps`                          | Consultar el estado de los contenedores.                                |
| `docker compose logs -f`                     | Ver los registros de los servicios.                                     |
| `docker compose logs -f api`                 | Consultar los registros de las API.                                     |
| `docker compose restart`                     | Reiniciar los servicios.                                                |
| `docker compose down`                        | Detener y eliminar los contenedores y las redes.                        |
| `docker compose down -v`                     | Eliminar también los volúmenes, lo que puede provocar pérdida de datos. |

## 13. Documentación de la práctica

Guardé la documentación de esta práctica en:

`docs/practica-dockerizacion/`

Dentro de esta carpeta se encuentran:

- **Arquitectura:** diagrama de despliegue y escenarios de calidad.
- **ADR:** decisiones que tomé sobre persistencia, redes y escalabilidad.
- **Evidencias:** resultados de las pruebas de balanceo, persistencia, aislamiento, recuperación, comunicación mediante Redis y despliegue desde un clon limpio.
- **Bitácora de IA:** registro de las consultas realizadas y del uso de inteligencia artificial durante el desarrollo.

También conservé la documentación de la práctica anterior sobre mecanismos de comunicación en:

`docs/practica-mecanismos-de-comunicacion-sd/`

## 14. Repositorio

El código fuente del proyecto se encuentra en GitHub:

[https://github.com/brynine/practica03_cafeteria_sd](https://github.com/brynine/practica03_cafeteria_sd)

Proyecto académico de la materia de Sistemas Distribuidos - Universidad Politécnica Salesiana.
