# PetFood Hub — aplicación de escritorio (`apps/desktop`)

Aplicación de escritorio **PySide6** para Windows que actúa como anfitrión del sistema:

- Muestra el **panel administrativo nativo** (tablero, pedidos, productos, inventario, clientes,
  usuarios, reportes, configuración y auditoría).
- Embebe y controla el **servidor API FastAPI** (la misma API de `apps/api`) y la base SQLite.
- Muestra la **dirección LAN** y un **código QR** con la URL para conectar teléfonos.
- Gestiona **respaldos ZIP** verificados, restauración y la bitácora de actividad.

La guía de instalación para usuario final (instalador, credenciales demo, APK y firewall) está en
el [README raíz](../../README.md) y en [`release/README.md`](../../release/README.md).

## Ejecutar desde el código fuente

Desde la raíz del repositorio (requiere [uv](https://docs.astral.sh/uv/)):

```powershell
uv sync
uv run python -m petfood_desktop
```

Opciones útiles:

```powershell
# Usar una carpeta de datos aislada (no toca %LOCALAPPDATA%\PetFood)
uv run python -m petfood_desktop --data-dir .data\desktop
```

En el primer inicio, si la base no tiene administradores, se muestra el **asistente de primera
ejecución**: nombre de la tienda, nombre/correo/contraseña del administrador y la casilla
**«Incluir datos de demostración»** (marcada por defecto). Al terminar, el servidor se inicia
automáticamente en el puerto 8000 o, si está ocupado, en el siguiente libre (se guarda en
`desktop.json`).

La web que sirve el escritorio es la web compilada dentro de la API
(`apps/api/petfood_api/static/web`). Si modificas `apps/web`, ejecuta `npm run build` en `apps/web`
antes de arrancar el escritorio.

## Instalar la versión empaquetada

Los artefactos ya construidos están en `release/`:

| Archivo | Uso |
|---|---|
| `PetFoodHub-Setup-1.0.0-windows-x64.exe` | Instalador Windows x64 (requiere administrador, instala en `C:\Program Files\PetFoodHub` y configura firewall/red) |
| `PetFoodHub-1.0.0-windows-x64-portable.zip` | Versión portable: descomprimir y ejecutar `PetFoodHub\PetFoodHub.exe` (configura firewall/red con UAC en el primer arranque) |
| `SHA256SUMS.txt` | Hashes SHA-256 de los artefactos |

Pasos para el usuario final en el [README raíz](../../README.md#puesta-en-marcha) y en
[`release/README.md`](../../release/README.md).

## Datos y configuración

- **Carpeta de datos por defecto:** `%LOCALAPPDATA%\PetFood`
  - `petfood.db`: base SQLite.
  - `media/`: imágenes de productos.
  - `backups/`: respaldos ZIP.
  - `logs/`: registros de la aplicación y del servidor.
  - `desktop.json`: preferencias (host, puerto, inicio automático, datos demo).
  - `.jwt_secret`: secreto de firma de tokens generado automáticamente.
- **Preferencias (`desktop.json`):**

  ```json
  {
    "host": "0.0.0.0",
    "port": 8000,
    "auto_start_server": true,
    "environment": "production",
    "seed_demo_data": true
  }
  ```

- **Cambiar carpeta de datos:** `--data-dir <ruta>` o variable `PETFOOD_DATA_DIR`.
- **Respaldos:** sección **Servidor → «Crear respaldo ahora»**. La restauración detiene el
  servidor, verifica el ZIP, reemplaza la base y lo reinicia; exige iniciar sesión de nuevo.
- **Desinstalar:** no elimina `%LOCALAPPDATA%\PetFood`; bórrala manualmente si quieres una
  instalación limpia (haz respaldo antes).

## Estructura

- `petfood_desktop/app.py`: punto de entrada (`python -m petfood_desktop`), asistente inicial y
  arranque del servidor.
- `petfood_desktop/config.py`: carpeta de datos, preferencias, puertos y URL/QR de red local.
- `petfood_desktop/network_status.py`: diagnóstico del perfil de red y de las reglas de entrada
  del Firewall de Windows para la sección **Servidor**.
- `petfood_desktop/firewall_setup.py`: configuración automática de firewall/red antes de iniciar
  el servidor en el ejecutable empaquetado (lanza `scripts/configurar_firewall.ps1` elevado con
  UAC solo cuando hace falta).
- `petfood_desktop/server.py`: servidor uvicorn embebido.
- `petfood_desktop/bootstrap.py`: creación del administrador y estado inicial.
- `petfood_desktop/setup_wizard.py`: asistente de primera ejecución.
- `petfood_desktop/main_window.py` y páginas de la interfaz: panel administrativo nativo.
- `launcher.py`: lanzador usado por PyInstaller.
- `tests/`: pruebas de interfaz y lógica (pytest + pytest-qt).
- `../packaging/`: spec de PyInstaller e instalador Inno Setup.

## Pruebas

```powershell
# Pruebas de escritorio (desde la raíz)
uv run pytest apps/desktop/tests

# Lint y formato
uv run ruff check apps/desktop
uv run ruff format --check apps/desktop

# Capturas de evidencia (genera docs/evidencias/desktop/*.png)
uv run python scripts/capture_desktop_screens.py
```

Las pruebas de interfaz usan `pytest-qt` y bases temporales con `seed_demo_data=False`.

## Reconstruir el ejecutable y el instalador

Requisitos: dependencias sincronizadas (`uv sync`), la web compilada y, para el instalador,
Inno Setup 6 o 7 (el script busca `build\innosetup\ISCC.exe` y las carpetas de Inno Setup 6).

```powershell
cd apps\web
npm ci
npm run build
cd ..\..
powershell -ExecutionPolicy Bypass -File scripts\build_desktop.ps1
```

- Sin Inno Setup: `powershell -ExecutionPolicy Bypass -File scripts\build_desktop.ps1 -SkipInstaller`
  genera solo el ejecutable y el ZIP portable.
- Salidas en `release\`: `PetFoodHub\PetFoodHub.exe`, `PetFoodHub-1.0.0-windows-x64-portable.zip`,
  `PetFoodHub-Setup-1.0.0-windows-x64.exe` y `SHA256SUMS.txt`.
- El script usa PyInstaller (`packaging/petfood_hub.spec`) y comprime la carpeta `PetFoodHub`.

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| El servidor inicia en otro puerto | El 8000 estaba ocupado | Revisa la URL mostrada en la sección **Servidor**; usa ese puerto en firewall y Android. |
| La web no abre desde otro dispositivo | Firewall (Wi-Fi en perfil Público sin regla para `PetFoodHub.exe`, o `AllowLocalFirewallRules=False` que ignora reglas locales) o red de invitados | Ejecuta `scripts\configurar_firewall.ps1` como administrador (crea la regla y cambia la red activa a Privada si hace falta) o aplica `Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private`; revisa el aviso de la sección **Servidor** y usa la misma Wi-Fi. |
| No aparecen los datos demo | La base ya tenía datos o se desmarcó la casilla | Los datos demo solo se siembran en bases vacías; usa otra carpeta con `--data-dir`. |
| No puedes entrar como administrador | El escritorio no crea `admin@petfood.com` | Usa la cuenta creada en el asistente; `admin@petfood.com` es solo de la API en desarrollo. |
