# Evidencia 07: Caída de una réplica durante la creación de pedidos

## 1. Objetivo

Comprobar cómo responde CampusBite cuando una instancia de la API deja de funcionar mientras se crean pedidos mediante Nginx.

## 2. Procedimiento

Primero comprobé que las dos instancias de la API estuvieran funcionando.

Después ejecuté un programa en Python que enviaba solicitudes continuamente al endpoint `POST /pedidos`. Cada solicitud utilizaba una clave de idempotencia diferente para evitar pedidos duplicados.

Mientras se enviaban las solicitudes, provoqué la terminación inesperada del proceso Uvicorn de `api-1`, sin detener manualmente el contenedor.

Para realizar la prueba utilicé:

```powershell
docker exec -u 0 -i cafeteria-distribuida-api-1 python -
```

Identifiqué el proceso Uvicorn y lo terminé utilizando la señal `SIGKILL`.

Finalmente, revisé los registros de Nginx y el estado de las dos instancias.

## 3. Resultados

Durante la prueba se registraron 64 solicitudes con respuesta `HTTP 201 Created`.

En los registros de Nginx apareció un error de conexión al intentar comunicarse con una de las instancias:

```text
connect() failed (111: Connection refused)
```

También comprobé que Nginx volvió a intentar la solicitud utilizando la otra instancia disponible.

Por otra parte, Docker recuperó automáticamente `api-1`. El contador de reinicios pasó de 2 a 3:

```text
Reinicios=3 Estado=running
```

Finalmente, las dos instancias volvieron a presentar el estado `healthy`.

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que Nginx puede utilizar la otra instancia disponible cuando una de las API deja de funcionar.

También verifiqué que Docker reinició automáticamente el contenedor afectado mediante la política `unless-stopped`.

Después de recuperarse, `api-1` volvió a participar en el balanceo de solicitudes.
