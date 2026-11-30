# Evidencia 03: Aislamiento de servicios internos

## 1. Objetivo

Comprobar que los servicios internos de CampusBite no sean accesibles directamente desde mi equipo y que Nginx sea el único punto de entrada.

## 2. Procedimiento

Utilicé `Test-NetConnection` desde PowerShell para revisar los puertos:

```powershell
foreach ($puerto in 5432, 50051, 50052, 50053, 6379) {
    $resultado = Test-NetConnection localhost -Port $puerto -InformationLevel Quiet -WarningAction SilentlyContinue
    Write-Host "Puerto $puerto : $resultado"
}

$resultado = Test-NetConnection localhost -Port 8000 -InformationLevel Quiet -WarningAction SilentlyContinue
Write-Host "Puerto 8000 (Nginx): $resultado"
```

## 3. Resultado

Obtuve los siguientes resultados:

| Puerto | Servicio    | Resultado |
| ------ | ----------- | --------- |
| 5432   | PostgreSQL  | False     |
| 50051  | Caja        | False     |
| 50052  | Facturación | False     |
| 50053  | Cocina      | False     |
| 6379   | Redis       | False     |
| 8000   | Nginx       | True      |

También comprobé que podía acceder a la API mediante Nginx:

```powershell
curl.exe http://localhost:8000/salud
```

La respuesta fue:

```json
{ "estado": "activo" }
```

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que los puertos de PostgreSQL, Redis y los microservicios no están publicados hacia mi equipo.

En cambio, pude acceder a la API mediante Nginx utilizando el puerto 8000. Esto permite mantener un único punto de entrada al sistema.
