# Evidencia 05: Comunicación entre réplicas mediante Redis

## 1. Objetivo

Comprobar que una notificación enviada desde una instancia de la API pueda llegar a un cliente WebSocket conectado a otra instancia.

## 2. Procedimiento

Primero utilicé un pedido existente para establecer la conexión WebSocket.

Conecté un cliente directamente a `api-2`:

```powershell
docker exec -i cafeteria-distribuida-api-2 python -
```

Para realizar la conexión utilicé este código:

```python
import asyncio
import websockets

async def main():
    uri = "ws://127.0.0.1:8000/ws/pedidos/ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0"

    async with websockets.connect(uri) as websocket:
        print("WebSocket conectado a api-2")
        print("Estado inicial:", await websocket.recv())
        print("Esperando notificacion de Redis...")

        mensaje = await websocket.recv()
        print("Mensaje recibido:", mensaje)

asyncio.run(main())
```

Después publiqué un evento desde `api-1` utilizando Redis Pub/Sub:

```python
import asyncio
import json
from redis import asyncio as redis_async

async def main():
    cliente = redis_async.from_url(
        "redis://redis:6379/0",
        decode_responses=True
    )

    mensaje = {
        "tipo": "PRUEBA_REDIS",
        "pedido_id": "ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0",
        "mensaje": "Prueba de comunicacion entre replicas"
    }

    receptores = await cliente.publish(
        "campusbite:pedidos",
        json.dumps(mensaje)
    )

    print("Evento publicado desde api-1")
    print("Suscriptores:", receptores)

    await cliente.aclose()

asyncio.run(main())
```

## 3. Resultado

El cliente WebSocket recibió primero el estado actual del pedido:

```json
{
  "tipo": "ESTADO_ACTUAL",
  "pedido_id": "ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0",
  "estado": "PENDIENTE_PAGO"
}
```

Después recibió el evento que publiqué desde la otra instancia:

```json
{
  "tipo": "PRUEBA_REDIS",
  "pedido_id": "ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0",
  "mensaje": "Prueba de comunicacion entre replicas"
}
```

Redis mostró el siguiente resultado:

```text
Evento publicado desde api-1
Suscriptores: 2
```

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que un evento publicado desde `api-1` puede llegar a un cliente WebSocket conectado a `api-2`.

Con Redis puedo compartir las notificaciones entre las instancias de la API. Esta prueba utilizó un mensaje de demostración y no modificó el estado del pedido.
