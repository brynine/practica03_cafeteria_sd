# ADR-005: Persistencia de pedidos con PostgreSQL

## Estado

Aceptado.

## 1. Contexto

En la práctica anterior, los pedidos se guardaban en la memoria de la API. El problema era que se perdían cuando el servicio se reiniciaba.

Para esta práctica necesitaba una forma de guardar los pedidos y conservarlos aunque los contenedores se detuvieran o se crearan nuevamente.

## 2. Decisión

Decidí utilizar PostgreSQL para guardar los pedidos y agregué un volumen Docker llamado `postgres_data` para conservar la información.

La API se conecta a la base de datos mediante las variables de entorno configuradas en Docker Compose.

## 3. Alternativas consideradas

- **Memoria:** era la opción anterior, pero los pedidos se perdían al reiniciar la API.
- **Archivos locales:** permitían guardar información, pero tenía que implementar la lectura y escritura de los datos.
- **PostgreSQL:** permite guardar los pedidos en una base de datos y conservarlos mediante un volumen Docker.

Elegí PostgreSQL porque cumple con lo que necesitaba para esta práctica y permite mantener los pedidos aunque se vuelvan a crear los contenedores.

## 4. Consecuencias

**Ventajas:**

- Los pedidos no se pierden al reiniciar los servicios.
- La información se conserva aunque se eliminen y creen nuevamente los contenedores.
- La base de datos funciona en su propio contenedor.
- No necesito publicar el puerto de PostgreSQL hacia el equipo anfitrión.

**Desventajas:**

- Debo configurar la conexión entre la API y PostgreSQL.
- Es necesario conservar el volumen para no perder los datos.
- Debo configurar correctamente las credenciales de acceso.

## 5. Evidencia de la decisión

Para comprobar que funciona, creé un pedido y verifiqué que estuviera guardado en PostgreSQL.

Después ejecuté los siguientes comandos:

```powershell
docker compose down
docker compose up -d --scale api=2
```

Cuando los servicios volvieron a iniciar, consulté nuevamente el pedido desde la API y comprobé que la información seguía siendo la misma.

La evidencia de esta prueba se encuentra en:

`docs/practica-dockerizacion/evidencias/02-persistencia-postgresql.md`

## 6. Relación con los escenarios de calidad

Esta decisión permite cumplir con el escenario de persistencia, ya que los pedidos deben mantenerse aunque los contenedores se reinicien o se creen nuevamente.

También permite consultar los pedidos cuando los servicios vuelven a estar disponibles.
