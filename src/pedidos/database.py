import os

import psycopg
from psycopg.rows import dict_row


def conectar_bd():
    """Abre una conexión con PostgreSQL utilizando variables de entorno."""
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "campusbite")),
        user=os.getenv("DB_USER", os.getenv("POSTGRES_USER", "campusbite_user")),
        password=os.getenv("DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "")),
        row_factory=dict_row,
        connect_timeout=5,
    )


def convertir_pedido(fila):
    """Convierte un registro de PostgreSQL al formato utilizado por la API."""
    if fila is None:
        return None

    pedido = {
        "pedido_id": str(fila["pedido_id"]),
        "producto": fila["producto"],
        "cantidad": fila["cantidad"],
        "estado": fila["estado"],
    }

    if fila["pago_id"] is not None:
        pedido["pago_id"] = fila["pago_id"]

    if fila["comprobante_id"] is not None:
        pedido["comprobante_id"] = fila["comprobante_id"]

    return pedido


def obtener_pedido(pedido_id):
    """Consulta un pedido por su identificador."""
    with conectar_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                """
                SELECT pedido_id, producto, cantidad, estado,
                       pago_id, comprobante_id
                FROM pedidos
                WHERE pedido_id = %s
                """,
                (pedido_id,),
            )
            fila = cursor.fetchone()

    return convertir_pedido(fila)


def crear_pedido(pedido_id, producto, cantidad, idempotency_key):
    """
    Registra un pedido.
    Devuelve el pedido y un booleano que indica si fue creado.
    """
    with conectar_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO pedidos (
                    pedido_id,
                    producto,
                    cantidad,
                    estado,
                    idempotency_key
                )
                VALUES (%s, %s, %s, 'PENDIENTE_PAGO', %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                RETURNING pedido_id, producto, cantidad, estado,
                          pago_id, comprobante_id
                """,
                (pedido_id, producto, cantidad, idempotency_key),
            )

            fila = cursor.fetchone()

            if fila is not None:
                return convertir_pedido(fila), True

            # La clave ya existe: recuperar el pedido original.
            cursor.execute(
                """
                SELECT pedido_id, producto, cantidad, estado,
                       pago_id, comprobante_id
                FROM pedidos
                WHERE idempotency_key = %s
                """,
                (idempotency_key,),
            )
            fila = cursor.fetchone()

    return convertir_pedido(fila), False


def actualizar_pedido(pedido_id, **campos):
    """Actualiza campos permitidos de un pedido."""
    campos_permitidos = {"estado", "pago_id", "comprobante_id"}

    if not campos or not set(campos).issubset(campos_permitidos):
        raise ValueError("Los campos de actualización no son válidos")

    asignaciones = ", ".join(f"{campo} = %s" for campo in campos)
    valores = list(campos.values())
    valores.append(pedido_id)

    with conectar_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE pedidos
                SET {asignaciones}
                WHERE pedido_id = %s
                RETURNING pedido_id, producto, cantidad, estado,
                          pago_id, comprobante_id
                """,
                valores,
            )
            fila = cursor.fetchone()

    return convertir_pedido(fila)


def listar_pedidos():
    """Obtiene todos los pedidos registrados."""
    with conectar_bd() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("""
                SELECT pedido_id, producto, cantidad, estado,
                       pago_id, comprobante_id
                FROM pedidos
                ORDER BY creado_en
                """)
            filas = cursor.fetchall()

    return [convertir_pedido(fila) for fila in filas]
