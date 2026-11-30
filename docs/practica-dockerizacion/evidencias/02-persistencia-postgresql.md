# Evidencia 02: Persistencia de PostgreSQL

## 1. Objetivo

Comprobar que los pedidos se conservan después de detener y eliminar los contenedores de CampusBite.

## 2. Procedimiento

Primero consulté un pedido que ya estaba registrado:

```powershell
curl.exe http://localhost:8000/pedidos/ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0
```

La respuesta mostró estos datos:

- Producto: Cafe prueba Docker.
- Cantidad: 2.
- Estado: PENDIENTE_PAGO.

Después detuve los contenedores:

```powershell
docker compose down
```

Este comando eliminó los contenedores y las redes, pero mantuvo los volúmenes porque no utilicé la opción `-v`.

Volví a iniciar el sistema:

```powershell
docker compose up -d --scale api=2
```

Finalmente, consulté nuevamente el mismo pedido:

```powershell
curl.exe http://localhost:8000/pedidos/ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0
```

## 3. Resultado

Después de iniciar nuevamente los contenedores, el pedido seguía disponible con la misma información:

```json
{
  "pedido_id": "ec1b9ad9-13c8-47bf-a9f0-cdf0dd3a8cc0",
  "producto": "Cafe prueba Docker",
  "cantidad": 2,
  "estado": "PENDIENTE_PAGO"
}
```

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que los pedidos se conservan en PostgreSQL aunque elimine y cree nuevamente los contenedores.

Esto es posible gracias al volumen `postgres_data`, que permite mantener la información.
