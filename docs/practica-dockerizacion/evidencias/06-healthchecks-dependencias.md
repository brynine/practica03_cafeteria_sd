# Evidencia 06: Healthchecks y dependencias entre servicios

## 1. Objetivo

Comprobar que Docker revisa el estado de los servicios y que la API espera a que sus dependencias estén listas antes de iniciar.

## 2. Procedimiento

Configuré comprobaciones de salud (`healthcheck`) para PostgreSQL, Redis, Caja, Facturación, Cocina y las dos instancias de la API.

También configuré `depends_on` con la condición `service_healthy`, para que los servicios esperen a que sus dependencias estén saludables.

Después inicié el sistema con:

```powershell
docker compose up -d --scale api=2
```

Finalmente, revisé el estado de los contenedores:

```powershell
docker compose ps
```

## 3. Resultado

Obtuve los siguientes resultados:

| Servicio      | Estado obtenido |
| ------------- | --------------- |
| PostgreSQL    | Healthy         |
| Redis         | Healthy         |
| Caja          | Healthy         |
| Facturación   | Healthy         |
| Cocina        | Healthy         |
| API réplica 1 | Healthy         |
| API réplica 2 | Healthy         |
| Nginx         | Running         |

Nginx aparece como `Running` porque no tiene configurada una comprobación de salud propia.

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que los servicios con `healthcheck` aparecen como saludables y que Docker Compose espera a que las dependencias estén listas antes de iniciar la API.

También verifiqué que Nginx inicia después de que las dos instancias de la API cumplen su condición de salud.
