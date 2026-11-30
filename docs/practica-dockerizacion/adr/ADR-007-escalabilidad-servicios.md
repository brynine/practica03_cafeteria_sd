# ADR-007: Escalabilidad de los servicios

## Estado

Aceptado.

## 1. Contexto

Al dockerizar CampusBite necesitaba ejecutar varias instancias de la API para distribuir las solicitudes y no depender de un solo proceso.

También debía resolver cómo compartir las notificaciones WebSocket cuando un estudiante estaba conectado a una instancia diferente de la que generaba el evento.

## 2. Decisión

Decidí ejecutar dos instancias de la API mediante Docker Compose y utilizar Nginx para distribuir las solicitudes entre ellas.

Además, agregué Redis Pub/Sub para compartir las notificaciones entre las instancias. Así, un estudiante puede recibir una notificación aunque esté conectado a una instancia diferente de la que genera el evento.

Por ahora mantuve una sola instancia de Caja, Facturación y Cocina, porque estos servicios todavía guardan información en memoria. Para ejecutar varias instancias tendría que modificar la forma en que comparten esos datos.

## 3. Alternativas consideradas

- **Una sola instancia de API:** era más sencilla, pero todas las solicitudes dependían de una sola instancia.
- **Varias instancias de todos los servicios:** permitiría ejecutar más contenedores, pero la información guardada en memoria podría ser diferente en cada instancia.
- **Escalar solamente la API:** permite distribuir las solicitudes con Nginx y compartir las notificaciones mediante Redis.

Elegí la tercera opción porque se adapta mejor a lo que necesita actualmente el proyecto.

## 4. Consecuencias

**Ventajas:**

- Puedo ejecutar varias instancias de la API.
- Nginx distribuye las solicitudes entre ellas.
- Redis permite compartir las notificaciones WebSocket.
- Los pedidos se guardan en PostgreSQL y no dependen de la memoria de una instancia.

**Desventajas:**

- Es necesario mantener Redis para compartir las notificaciones.
- Redis Pub/Sub no guarda las notificaciones para entregarlas después.
- Los microservicios gRPC todavía no están preparados para ejecutarse en varias instancias porque mantienen información en memoria.

## 5. Evidencia de la decisión

Para comprobar que las dos instancias funcionaban, ejecuté:

```powershell
docker compose up -d --scale api=2
```

Después envié seis solicitudes a la API y revisé los registros de Nginx. Comprobé que las solicitudes se distribuían entre las dos instancias.

También probé Redis Pub/Sub conectando un cliente WebSocket a `api-2` y publicando un evento desde `api-1`. El cliente recibió correctamente la notificación y Redis mostró dos suscriptores.

Las evidencias se encuentran en:

- `docs/practica-dockerizacion/evidencias/01-balanceo-api.md`
- `docs/practica-dockerizacion/evidencias/05-redis-websocket-replicas.md`

## 6. Relación con los escenarios de calidad

Esta decisión se relaciona con los escenarios de escalabilidad y disponibilidad, porque permite distribuir las solicitudes entre varias instancias de la API.

También permite que las notificaciones WebSocket sigan funcionando aunque el sistema tenga varias instancias.
