# Evidencia 04: Recuperación automática de servicios

## 1. Objetivo

Comprobar que Docker puede reiniciar un microservicio cuando su proceso principal termina inesperadamente.

## 2. Procedimiento

Realicé la prueba con el servicio Caja.

Primero revisé su política de reinicio:

```powershell
docker inspect --format='Politica={{.HostConfig.RestartPolicy.Name}}' cafeteria-distribuida-caja-1
```

El resultado fue:

```text
Politica=unless-stopped
```

Después agregué `init: true` a los servicios Python de Docker Compose para gestionar sus procesos.

Recreé los servicios:

```powershell
docker compose up -d --force-recreate --scale api=2 api caja facturacion cocina
```

Verifiqué que Caja utilizaba `docker-init` como proceso principal:

```powershell
docker exec cafeteria-distribuida-caja-1 sh -c "tr '\0' ' ' < /proc/1/cmdline; echo"
```

Para identificar el proceso Python que se estaba ejecutando dentro del contenedor utilicé este código:

```python
from pathlib import Path

children = Path("/proc/1/task/1/children").read_text().split()

for pid in children:
    archivo = Path(f"/proc/{pid}/cmdline")

    if archivo.exists():
        comando = archivo.read_bytes().replace(b"\0", b" ").decode().strip()
        print(f"PID={pid} | CMD={comando}")
```

Identifiqué el proceso `python -m src.caja.servidor`, que tenía el PID 7.

Después de esperar más de 10 segundos, provoqué su terminación:

```powershell
docker exec -u 0 cafeteria-distribuida-caja-1 python -c "import os, signal; os.kill(7, signal.SIGKILL)"
```

## 3. Resultado

Después de esperar cinco segundos, revisé el estado del contenedor:

```powershell
docker inspect --format='Reinicios={{.RestartCount}} Estado={{.State.Status}} Inicio={{.State.StartedAt}}' cafeteria-distribuida-caja-1

docker compose ps caja
```

El resultado obtenido fue:

```text
Reinicios=1 Estado=running
```

Caja volvió a estar funcionando y el contador de reinicios aumentó a 1.

## 4. Conclusión

Según el resultado obtenido, el contenedor de Caja volvió a estar en funcionamiento y Docker registró un reinicio automático.

Con esta prueba revisé el comportamiento de la política `unless-stopped` ante la terminación del proceso del servicio.
