from uuid import uuid4
from pathlib import Path

import grpc
from fastapi import (
    BackgroundTasks,
    FastAPI,
    Header,
    HTTPException,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.pedidos import database
from src.caja import caja_pb2, caja_pb2_grpc
from src.facturacion import facturacion_pb2, facturacion_pb2_grpc
from src.cocina import cocina_pb2, cocina_pb2_grpc

import os

import asyncio
import json

from contextlib import asynccontextmanager
from redis import asyncio as redis_async
from redis.exceptions import RedisError

CANAL_REDIS = "campusbite:pedidos"


async def escuchar_notificaciones_redis():
    while True:
        pubsub = None

        try:
            pubsub = app.state.redis.pubsub()
            await pubsub.subscribe(CANAL_REDIS)

            print("Listener Redis conectado al canal:", CANAL_REDIS)

            async for evento in pubsub.listen():

                if evento["type"] == "message":
                    mensaje = json.loads(evento["data"])

                    await enviar_notificacion_local(mensaje)

        except asyncio.CancelledError:
            raise

        except (RedisError, OSError, json.JSONDecodeError) as error:
            print(f"Error en el listener Redis: {error}")

        finally:
            if pubsub is not None:
                try:
                    await pubsub.aclose()
                except RedisError:
                    pass

        await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(app: FastAPI):

    redis_url = os.getenv(
        "REDIS_URL",
        "redis://127.0.0.1:6379/0",
    )

    app.state.redis = redis_async.from_url(
        redis_url,
        decode_responses=True,
    )

    app.state.redis_listener = asyncio.create_task(escuchar_notificaciones_redis())

    print("CampusBite: conexión Redis inicializada")

    try:
        yield

    finally:
        app.state.redis_listener.cancel()

        try:
            await app.state.redis_listener
        except asyncio.CancelledError:
            pass

        await app.state.redis.aclose()

        print("CampusBite: conexión Redis cerrada")


app = FastAPI(
    title="Cafetería Universitaria - Pedidos",
    lifespan=lifespan,
)

# Direcciones de los microservicios gRPC
CAJA_GRPC_HOST = os.getenv("CAJA_GRPC_HOST", "127.0.0.1")
FACTURACION_GRPC_HOST = os.getenv("FACTURACION_GRPC_HOST", "127.0.0.1")
COCINA_GRPC_HOST = os.getenv("COCINA_GRPC_HOST", "127.0.0.1")


@app.get("/app", include_in_schema=False)
def mostrar_interfaz():
    ruta_html = Path(__file__).resolve().parents[1] / "web" / "index.html"

    return FileResponse(ruta_html)


@app.get("/admin", include_in_schema=False)
def mostrar_administracion():
    ruta_html = Path(__file__).resolve().parents[1] / "web" / "admin.html"

    return FileResponse(ruta_html)


# Conexiones WebSocket locales a esta instancia de la API
conexiones_ws = {}


async def enviar_notificacion_local(mensaje: dict):
    pedido_id = mensaje["pedido_id"]

    clientes = list(conexiones_ws.get(pedido_id, set()))

    for cliente in clientes:
        try:
            await cliente.send_json(mensaje)

        except (WebSocketDisconnect, RuntimeError, OSError):
            conexiones_ws.get(pedido_id, set()).discard(cliente)

    if not conexiones_ws.get(pedido_id):
        conexiones_ws.pop(pedido_id, None)


class PedidoCrear(BaseModel):
    producto: str = Field(min_length=1)
    cantidad: int = Field(gt=0)


@app.get("/salud")
def verificar_salud():
    return {"estado": "activo"}


@app.post("/pedidos", status_code=201)
def crear_pedido(
    datos: PedidoCrear,
    response: Response,
    idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=1),
):
    pedido_id = str(uuid4())

    try:
        pedido, creado = database.crear_pedido(
            pedido_id=pedido_id,
            producto=datos.producto,
            cantidad=datos.cantidad,
            idempotency_key=idempotency_key,
        )

    except Exception as error:
        print(f"Error al registrar pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo registrar el pedido",
        ) from error

    # Si la clave ya existía, comprobar que los datos sean iguales.
    if not creado:
        if pedido["producto"] != datos.producto or pedido["cantidad"] != datos.cantidad:
            raise HTTPException(
                status_code=409,
                detail="Clave de idempotencia utilizada con otros datos",
            )

        response.status_code = 200

    return pedido


@app.get("/pedidos/{pedido_id}")
def consultar_pedido(pedido_id: str):
    try:
        pedido = database.obtener_pedido(pedido_id)

    except Exception as error:
        print(f"Error al consultar pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo consultar el pedido",
        ) from error

    if pedido is None:
        raise HTTPException(
            status_code=404,
            detail="Pedido no encontrado",
        )

    return pedido


# fragmento dado por la ia para integración con Caja mediante gRPC y manejo de timeouts.
# Nuevo endpoint: solicitar el pago mediante gRPC


@app.post("/pedidos/{pedido_id}/pagar")
def pagar_pedido(pedido_id: str):

    try:
        pedido = database.obtener_pedido(pedido_id)
    except Exception as error:
        print(f"Error al consultar pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo consultar el pedido en la base de datos",
        ) from error

    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    # Si ya fue pagado, no necesitamos repetir la operación
    if pedido.get("pago_id"):
        return pedido

    try:
        # Abrir conexión con el microservicio de Caja
        with grpc.insecure_channel(f"{CAJA_GRPC_HOST}:50051") as canal:
            cliente = caja_pb2_grpc.CajaServiceStub(canal)

            solicitud = caja_pb2.PagoSolicitud(pedido_id=pedido_id)

            # Esperar como máximo 3 segundos
            respuesta = cliente.RegistrarPago(solicitud, timeout=3)

    except grpc.RpcError as error:
        try:
            pedido = database.obtener_pedido(pedido_id)

            if pedido and not pedido.get("pago_id"):
                database.actualizar_pedido(
                    pedido_id,
                    estado="PAGO_PENDIENTE_VERIFICACION",
                )
        except Exception as db_error:
            print(f"Error al actualizar el pedido: {db_error}")

        raise HTTPException(
            status_code=503,
            detail={
                "mensaje": "No se pudo confirmar el pago con Caja",
                "pedido_id": pedido_id,
                "codigo_grpc": error.code().name,
            },
        ) from error

    if respuesta.estado != "APROBADO":
        try:
            database.actualizar_pedido(
                pedido_id,
                estado="PAGO_PENDIENTE_VERIFICACION",
            )
        except Exception as error:
            print(f"Error al actualizar el pedido: {error}")

        raise HTTPException(
            status_code=502,
            detail="Caja no confirmó la aprobación del pago",
        )

    # Guardar el pago confirmado en PostgreSQL
    try:
        pedido = database.actualizar_pedido(
            pedido_id,
            estado="PAGADO",
            pago_id=respuesta.pago_id,
        )
    except Exception as error:
        print(f"Error al guardar el pago: {error}")
        raise HTTPException(
            status_code=503,
            detail="El pago fue confirmado, pero no se pudo actualizar el pedido",
        ) from error

    return pedido


@app.post("/pedidos/{pedido_id}/facturar")
def facturar_pedido(pedido_id: str):

    try:
        pedido = database.obtener_pedido(pedido_id)
    except Exception as error:
        print(f"Error al consultar pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo consultar el pedido en la base de datos",
        ) from error

    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    # No emitir nuevamente un comprobante existente
    if pedido.get("comprobante_id"):
        return pedido

    if pedido["estado"] == "FACTURACION_EN_PROCESO":
        raise HTTPException(
            status_code=409,
            detail="La facturación ya está en proceso",
        )

    # Solo se pueden facturar pedidos pagados
    if pedido["estado"] not in (
        "PAGADO",
        "FACTURACION_PENDIENTE_VERIFICACION",
    ):
        raise HTTPException(
            status_code=409,
            detail="El pedido todavía no tiene un pago confirmado",
        )

    pago_id = pedido.get("pago_id")

    if not pago_id:
        raise HTTPException(
            status_code=409,
            detail="El pedido no tiene un identificador de pago",
        )

    try:
        database.actualizar_pedido(
            pedido_id,
            estado="FACTURACION_EN_PROCESO",
        )
    except Exception as error:
        print(f"Error al actualizar el pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo actualizar el estado del pedido",
        ) from error

    try:
        with grpc.insecure_channel(f"{FACTURACION_GRPC_HOST}:50052") as canal:
            cliente = facturacion_pb2_grpc.FacturacionServiceStub(canal)

            solicitud = facturacion_pb2.ComprobanteSolicitud(
                pedido_id=pedido_id,
                pago_id=pago_id,
            )

            respuesta = cliente.EmitirComprobante(solicitud, timeout=3)

    except grpc.RpcError as error:

        try:
            database.actualizar_pedido(
                pedido_id,
                estado="FACTURACION_PENDIENTE_VERIFICACION",
            )
        except Exception as db_error:
            print(f"Error al actualizar el pedido: {db_error}")

        raise HTTPException(
            status_code=503,
            detail={
                "mensaje": "No se pudo confirmar la facturación",
                "pedido_id": pedido_id,
                "codigo_grpc": error.code().name,
            },
        ) from error

    # Comprobar los datos que devolvió Facturación
    if (
        respuesta.estado != "EMITIDO"
        or respuesta.pedido_id != pedido_id
        or respuesta.pago_id != pago_id
        or not respuesta.comprobante_id
    ):
        try:
            database.actualizar_pedido(
                pedido_id,
                estado="FACTURACION_PENDIENTE_VERIFICACION",
            )
        except Exception as error:
            print(f"Error al actualizar el pedido: {error}")

        raise HTTPException(
            status_code=502,
            detail="Facturación devolvió una respuesta no válida",
        )

    # Registrar el comprobante confirmado en PostgreSQL
    try:
        pedido = database.actualizar_pedido(
            pedido_id,
            estado="FACTURADO",
            comprobante_id=respuesta.comprobante_id,
        )
    except Exception as error:
        print(f"Error al guardar el comprobante: {error}")
        raise HTTPException(
            status_code=503,
            detail="El comprobante fue emitido, pero no se pudo actualizar el pedido",
        ) from error

    return pedido


@app.post("/pedidos/{pedido_id}/enviar-cocina")
def enviar_cocina(pedido_id: str):

    try:
        pedido = database.obtener_pedido(pedido_id)
    except Exception as error:
        print(f"Error al consultar pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo consultar el pedido en la base de datos",
        ) from error

    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    # Evitar enviar nuevamente pedidos ya procesados
    if pedido["estado"] in ("EN_PREPARACION", "LISTO"):
        return pedido

    if pedido["estado"] == "ENVIO_COCINA_EN_PROCESO":
        raise HTTPException(
            status_code=409,
            detail="El envío a Cocina ya está en proceso",
        )

    # Cocina solamente recibe pedidos facturados
    if pedido["estado"] not in (
        "FACTURADO",
        "COCINA_PENDIENTE_VERIFICACION",
    ):
        raise HTTPException(
            status_code=409,
            detail="El pedido debe estar facturado antes de enviarse a Cocina",
        )

    producto = pedido["producto"]
    cantidad = pedido["cantidad"]

    try:
        database.actualizar_pedido(
            pedido_id,
            estado="ENVIO_COCINA_EN_PROCESO",
        )
    except Exception as error:
        print(f"Error al actualizar el pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo actualizar el estado del pedido",
        ) from error

    try:
        with grpc.insecure_channel(f"{COCINA_GRPC_HOST}:50053") as canal:
            cliente = cocina_pb2_grpc.CocinaServiceStub(canal)

            solicitud = cocina_pb2.PedidoCocinaSolicitud(
                pedido_id=pedido_id,
                producto=producto,
                cantidad=cantidad,
            )

            respuesta = cliente.RecibirPedido(solicitud, timeout=3)

    except grpc.RpcError as error:
        try:
            database.actualizar_pedido(
                pedido_id,
                estado="COCINA_PENDIENTE_VERIFICACION",
            )
        except Exception as db_error:
            print(f"Error al actualizar el pedido: {db_error}")

        raise HTTPException(
            status_code=503,
            detail={
                "mensaje": "No se pudo confirmar la recepción en Cocina",
                "pedido_id": pedido_id,
                "codigo_grpc": error.code().name,
            },
        ) from error

    if respuesta.pedido_id != pedido_id or respuesta.estado not in (
        "EN_PREPARACION",
        "LISTO",
    ):
        try:
            database.actualizar_pedido(
                pedido_id,
                estado="COCINA_PENDIENTE_VERIFICACION",
            )
        except Exception as error:
            print(f"Error al actualizar el pedido: {error}")

        raise HTTPException(
            status_code=502,
            detail="Cocina devolvió una respuesta no válida",
        )

    try:
        pedido = database.actualizar_pedido(
            pedido_id,
            estado=respuesta.estado,
        )
    except Exception as error:
        print(f"Error al guardar el estado de Cocina: {error}")
        raise HTTPException(
            status_code=503,
            detail="Cocina recibió el pedido, pero no se pudo actualizar su estado",
        ) from error

    return pedido


@app.post("/pedidos/{pedido_id}/marcar-listo")
def marcar_pedido_listo(pedido_id: str, background_tasks: BackgroundTasks):

    # Consultar el pedido en PostgreSQL
    try:
        pedido = database.obtener_pedido(pedido_id)
    except Exception as error:
        print(f"Error al consultar pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudo consultar el pedido en la base de datos",
        ) from error

    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    # Si ya está listo, devolver el estado actual
    if pedido["estado"] == "LISTO":
        return pedido

    if pedido["estado"] != "EN_PREPARACION":
        raise HTTPException(
            status_code=409,
            detail="El pedido no está en preparación",
        )

    # Solicitar a Cocina que marque el pedido como listo
    try:
        with grpc.insecure_channel(f"{COCINA_GRPC_HOST}:50053") as canal:
            cliente = cocina_pb2_grpc.CocinaServiceStub(canal)

            solicitud = cocina_pb2.PedidoIdSolicitud(pedido_id=pedido_id)

            respuesta = cliente.MarcarListo(solicitud, timeout=3)

    except grpc.RpcError as error:
        raise HTTPException(
            status_code=503,
            detail={
                "mensaje": "No se pudo confirmar el estado de Cocina",
                "codigo_grpc": error.code().name,
            },
        ) from error

    # Validar la respuesta de Cocina
    if respuesta.pedido_id != pedido_id or respuesta.estado != "LISTO":
        raise HTTPException(
            status_code=502,
            detail="Cocina devolvió una respuesta no válida",
        )

    # Guardar el nuevo estado en PostgreSQL
    try:
        pedido = database.actualizar_pedido(
            pedido_id,
            estado="LISTO",
        )
    except Exception as error:
        print(f"Error al actualizar el pedido: {error}")
        raise HTTPException(
            status_code=503,
            detail="Cocina confirmó el pedido, pero no se pudo actualizar la base de datos",
        ) from error

    # Notificar al estudiante después de actualizar el estado
    background_tasks.add_task(notificar_pedido_listo, pedido_id)

    return pedido


# Enviar notificaciones cuando un pedido esté listo
async def notificar_pedido_listo(pedido_id: str):

    mensaje = {
        "tipo": "PEDIDO_LISTO",
        "pedido_id": pedido_id,
        "estado": "LISTO",
        "mensaje": "Tu pedido está listo para retirar",
    }

    try:
        await app.state.redis.publish(
            CANAL_REDIS,
            json.dumps(mensaje),
        )

        print(f"Notificación publicada en Redis para el pedido: {pedido_id}")

    except RedisError as error:
        print(f"Error al publicar notificación en Redis: {error}")


# fragmento dado por la ia para la gestión de conexiones y desconexiones WebSocket.
@app.websocket("/ws/pedidos/{pedido_id}")
async def recibir_notificaciones(websocket: WebSocket, pedido_id: str):

    # Consultar el pedido en PostgreSQL
    try:
        pedido = database.obtener_pedido(pedido_id)
    except Exception as error:
        print(f"Error al consultar pedido para WebSocket: {error}")
        await websocket.accept()
        await websocket.close(code=1011)
        return

    if pedido is None:
        await websocket.close(code=1008)
        return

    await websocket.accept()

    # Registrar la conexión asociada al pedido
    conexiones_ws.setdefault(pedido_id, set()).add(websocket)

    try:
        # Informar el estado actual al conectarse
        await websocket.send_json(
            {
                "tipo": "ESTADO_ACTUAL",
                "pedido_id": pedido_id,
                "estado": pedido["estado"],
            }
        )

        # Mantener abierta la conexión
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        print(f"Cliente desconectado del pedido: {pedido_id}")

    finally:
        # Liberar la conexión al desconectarse
        clientes = conexiones_ws.get(pedido_id)

        if clientes is not None:
            clientes.discard(websocket)

            if not clientes:
                conexiones_ws.pop(pedido_id, None)


@app.get("/admin/estadisticas")
def obtener_estadisticas():

    # Obtener los pedidos registrados en PostgreSQL
    try:
        lista_pedidos = database.listar_pedidos()
    except Exception as error:
        print(f"Error al consultar estadísticas: {error}")
        raise HTTPException(
            status_code=503,
            detail="No se pudieron obtener las estadísticas",
        ) from error

    # Solo considerar ventas con pago confirmado
    ventas = [pedido for pedido in lista_pedidos if pedido.get("pago_id")]

    # Contar los pedidos según su estado actual
    pedidos_por_estado = {}

    for pedido in lista_pedidos:
        estado = pedido["estado"]
        pedidos_por_estado[estado] = pedidos_por_estado.get(estado, 0) + 1

    # Calcular unidades vendidas por producto
    unidades_por_producto = {}

    for pedido in ventas:
        producto = pedido["producto"]
        cantidad = pedido["cantidad"]

        unidades_por_producto[producto] = (
            unidades_por_producto.get(producto, 0) + cantidad
        )

    # Identificar el producto con más unidades vendidas
    producto_mas_vendido = None

    if unidades_por_producto:
        producto_mas_vendido = max(
            unidades_por_producto,
            key=unidades_por_producto.get,
        )

    return {
        "total_pedidos": len(lista_pedidos),
        "ventas_confirmadas": len(ventas),
        "unidades_vendidas": sum(pedido["cantidad"] for pedido in ventas),
        "pedidos_facturados": sum(
            1 for pedido in lista_pedidos if pedido.get("comprobante_id")
        ),
        "pedidos_listos": sum(
            1 for pedido in lista_pedidos if pedido["estado"] == "LISTO"
        ),
        "pedidos_por_estado": pedidos_por_estado,
        "unidades_por_producto": unidades_por_producto,
        "producto_mas_vendido": producto_mas_vendido,
    }
