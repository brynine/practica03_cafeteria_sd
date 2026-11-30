# ADR-006: Separación de redes y exposición de servicios

## Estado

Aceptado.

## 1. Contexto

Al dockerizar CampusBite necesitaba organizar la comunicación entre los contenedores y evitar que todos los servicios fueran accesibles desde el equipo anfitrión.

También necesitaba que los usuarios ingresaran por un solo punto y que las solicitudes se distribuyeran entre las instancias de la API.

## 2. Decisión

Decidí utilizar dos redes Docker: `frontend` y `backend`.

La red `frontend` conecta Nginx con las dos instancias de la API. La red `backend` está configurada con `internal: true` y permite la comunicación de la API con PostgreSQL, Redis y los microservicios.

También configuré únicamente el puerto de Nginx para que sea accesible desde el equipo anfitrión:

`8000:80`

Los demás servicios utilizan sus puertos internos para comunicarse entre ellos.

## 3. Alternativas consideradas

- **Una sola red:** era más sencilla de configurar, pero no permitía separar el acceso externo de la comunicación interna.
- **Publicar todos los puertos:** permitía acceder directamente a cada servicio, pero no era necesario para esta práctica.
- **Separar frontend y backend:** permite organizar la comunicación y evitar que los servicios internos estén publicados.

Elegí la tercera opción porque quería que Nginx fuera el único punto de entrada al sistema.

## 4. Consecuencias

**Ventajas:**

- Los usuarios ingresan al sistema mediante Nginx.
- La API puede comunicarse con los servicios internos.
- PostgreSQL, Redis y los microservicios no tienen sus puertos publicados hacia el equipo anfitrión.
- La comunicación entre los contenedores se mantiene organizada mediante las redes Docker.

**Desventajas:**

- Tuve que configurar correctamente las redes y las conexiones entre los servicios.
- Un error en la configuración puede impedir que los contenedores se comuniquen.

## 5. Evidencia de la decisión

Para comprobar la configuración, utilicé `Test-NetConnection` desde PowerShell y revisé qué puertos estaban disponibles desde mi equipo.

Los resultados fueron:

| Puerto | Servicio    | Resultado |
| ------ | ----------- | --------- |
| 5432   | PostgreSQL  | False     |
| 50051  | Caja        | False     |
| 50052  | Facturación | False     |
| 50053  | Cocina      | False     |
| 6379   | Redis       | False     |
| 8000   | Nginx       | True      |

También comprobé que podía acceder a la API mediante Nginx ejecutando:

```powershell
curl.exe http://localhost:8000/salud
```

La evidencia de esta prueba se encuentra en:

`docs/practica-dockerizacion/evidencias/03-aislamiento-red.md`

## 6. Relación con los escenarios de calidad

Esta decisión ayuda a cumplir con el escenario de seguridad, ya que los servicios internos no están publicados directamente hacia el equipo anfitrión.

Además, permite que las solicitudes externas ingresen por un único punto mediante Nginx.
