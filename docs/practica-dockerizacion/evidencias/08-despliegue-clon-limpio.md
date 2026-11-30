# Evidencia 08: Despliegue desde un clon limpio

## 1. Objetivo

Comprobar que puedo desplegar CampusBite desde un repositorio clonado en otra ubicación, sin depender de los contenedores ni de las configuraciones del proyecto original.

## 2. Procedimiento

Primero cloné el repositorio en una carpeta diferente:

```powershell
git clone https://github.com/brynine/practica03_cafeteria_sd.git "C:\Proyectos SD\campusbite-clon-limpio"
```

Después ingresé a la carpeta:

```powershell
cd "C:\Proyectos SD\campusbite-clon-limpio"
```

Creé el archivo `.env` utilizando la plantilla del proyecto:

```powershell
Copy-Item .env.example .env
```

Luego configuré una contraseña para PostgreSQL y cambié el puerto de Nginx a `8001`, porque el puerto `8000` ya estaba ocupado por el proyecto original.

Antes de iniciar los servicios, validé la configuración:

```powershell
docker compose config --quiet
```

Finalmente, construí las imágenes e inicié el sistema:

```powershell
docker compose up -d --build --scale api=2
```

## 3. Resultados

Docker construyó las imágenes y creó las redes y los volúmenes necesarios para ejecutar el sistema.

Después revisé el estado de los contenedores:

```powershell
docker compose ps
```

Comprobé que PostgreSQL, Redis, Caja, Facturación, Cocina y las dos instancias de la API estaban en estado `healthy`. Nginx aparecía en estado `running`.

Para comprobar que la API respondía correctamente, ejecuté:

```powershell
curl.exe http://localhost:8001/salud
```

La respuesta fue:

```json
{
  "estado": "activo"
}
```

## 4. Conclusión

La prueba funcionó correctamente. Comprobé que puedo clonar CampusBite en otra carpeta, construir sus imágenes e iniciar todos los servicios mediante Docker Compose.

No necesité utilizar los contenedores ni los volúmenes del proyecto original.

El único cambio adicional fue utilizar el puerto `8001` para Nginx, porque el puerto `8000` ya estaba ocupado en mi equipo.

Con esta prueba comprobé que puedo desplegar el proyecto desde una nueva clonación, configurando previamente el archivo `.env`.
