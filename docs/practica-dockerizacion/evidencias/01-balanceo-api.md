# Evidencia 01: Balanceo de carga de la API

## 1. Objetivo

Comprobar que Nginx distribuye las solicitudes entre las dos instancias de la API de CampusBite.

## 2. Procedimiento

Primero revisé que las dos instancias estuvieran funcionando:

```powershell
docker compose ps
```

Después envié seis solicitudes al endpoint `/salud`:

```powershell
1..6 | ForEach-Object {
    curl.exe -s http://localhost:8000/salud | Out-Null
}
```

Por último, revisé los registros de Nginx:

```powershell
docker compose logs --since=2m nginx
```

## 3. Resultados

Al revisar los registros comprobé que las seis solicitudes se distribuyeron entre las dos instancias de la API.

| Solicitud | Dirección de la API |
|---|---|
| 1 | 172.19.0.3:8000 |
| 2 | 172.19.0.2:8000 |
| 3 | 172.19.0.3:8000 |
| 4 | 172.19.0.2:8000 |
| 5 | 172.19.0.3:8000 |
| 6 | 172.19.0.2:8000 |

Las solicitudes se alternaron entre las dos direcciones IP internas.

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que Nginx distribuye las solicitudes entre las dos instancias de la API y que ambas reciben peticiones.

Con esto puedo ejecutar más de una instancia de la API y utilizar Nginx como punto de entrada al sistema.