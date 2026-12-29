# Artefactos de la versión 1.0.0 — PetFood

Todos los artefactos fueron generados el **2026-12-29** a partir del código de la rama `main`
(ver `git log`) y verificados antes de la entrega.

| Archivo | Tamaño | Descripción |
|---|---|---|
| `PetFoodHub-Setup-1.0.0-windows-x64.exe` | ~52,0 MB | Instalador Windows x64 (Inno Setup 7). Requiere administrador, instala en `C:\Program Files\PetFoodHub`, configura el firewall/red y crea accesos directos y desinstalador. |
| `PetFoodHub-1.0.0-windows-x64-portable.zip` | ~69,9 MB | Versión portable: descomprimir y ejecutar `PetFoodHub.exe`; en el primer arranque configura el firewall/red (UAC) antes del servidor. |
| `PetFood-1.0.0-android-debug.apk` | ~10,6 MB | APK Android para clientes (`com.petfood.app` 1.0.0, Android 8.0+, firmado con clave de depuración). |
| `SHA256SUMS.txt` | — | Hashes SHA-256 de los tres artefactos anteriores. |
| `PetFoodHub/` | ~156,2 MB | Versión portable ya descomprimida: ejecutar `PetFoodHub\PetFoodHub.exe` sin extraer el ZIP. |

> La carpeta `release/PetFoodHub/` contiene la versión portable ya descomprimida, lista para
> ejecutar directamente, y se actualiza con cada compilación (`scripts/build_desktop.ps1`). Los
> archivos de compilación intermedios (`build/`) no se versionan. El instalador, el ZIP portable,
> el APK, `SHA256SUMS.txt` y la carpeta `release/PetFoodHub/` forman parte de la entrega.

## 1. Requisitos

- **Windows 10/11 x64** (anfitrión). No requiere Python, Node ni Java instalados.
- Puerto TCP **8000** libre (si está ocupado al iniciar, PetFood Hub elige automáticamente el
  siguiente puerto libre y lo guarda en `desktop.json`).
- Antivirus/SmartScreen: el instalador no está firmado digitalmente con certificado comercial; si
  Windows muestra una advertencia, elegir «Más información → Ejecutar de todas formas».
- **Android:** teléfono o tableta con Android 8.0 o superior conectado a la misma red Wi-Fi que el
  PC anfitrión.
- Firewall de Windows: el instalador lo configura automáticamente antes de abrir la app y el
  portable lo hace en el primer arranque (con UAC) antes de iniciar el servidor. Windows suele
  clasificar la Wi-Fi como **Pública**, las reglas de `python.exe` no cubren a `PetFoodHub.exe` y
  en el perfil Público Windows suele ignorar las reglas locales
  (`AllowLocalFirewallRules=False`); en ese caso la red activa se marca como Privada y se crea la
  regla de entrada para `PetFoodHub.exe`. Para repararlo manualmente, desde PowerShell **como
  administrador**:
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts\configurar_firewall.ps1
  ```
  O aplica los cambios manualmente:
  ```powershell
  Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
  New-NetFirewallRule -DisplayName "PetFood API LAN" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Any
  ```
  La sección **Servidor** de PetFood Hub avisa si detecta la red en perfil Público, reglas locales
  deshabilitadas o la falta de una regla de entrada, y permite copiar el comando correspondiente.

## 2. Instalación en Windows

1. Ejecutar `PetFoodHub-Setup-1.0.0-windows-x64.exe` y seguir el asistente; Windows pedirá
   permisos de administrador (UAC) para instalar en `C:\Program Files\PetFoodHub`. Durante la
   instalación se configura automáticamente el firewall/red local para el acceso desde el celular.
2. Abrir **PetFood Hub** desde el menú Inicio (o el acceso directo del escritorio si se marcó).
3. **Primer inicio:** aparece el asistente para crear la tienda (nombre), el administrador (nombre,
   correo y contraseña) y deja el servidor iniciado automáticamente. La casilla **«Incluir datos
   de demostración»** viene marcada por defecto: crea 3 clientes, 1 empleado, 11 pedidos en todos
   los estados, movimientos de inventario y favoritos para que el tablero, la bandeja de pedidos y
   la tienda muestren información de inmediato. Desmárcala si prefieres una tienda vacía.
4. En la sección **Servidor** verifica la dirección LAN (`http://<IP-del-PC>:8000`) y el código QR.
   Los clientes pueden abrir la tienda en el navegador o instalar el APK y pegar esa dirección.
5. En el navegador del mismo PC: `http://127.0.0.1:8000/` (tienda), `/admin` (administración web)
   y `/api/docs` (Swagger local).

**Credenciales de los datos de demostración** (si se incluyeron):

| Rol | Correo | Contraseña |
|---|---|---|
| Empleado | `empleado@petfood.com` | `Empleado1234!` |
| Cliente (Laura) | `laura.gomez@petfood.com` | `Cliente1234!` |
| Cliente (Carlos) | `carlos.ramirez@petfood.com` | `Cliente1234!` |
| Cliente (María Fernanda) | `maria.lopez@petfood.com` | `Cliente1234!` |

El administrador es la cuenta que creaste en el asistente. Los datos demo solo se siembran en
bases nuevas (sin clientes ni pedidos) y una sola vez. Para desactivarlos en próximos inicios
edita `desktop.json` en `%LOCALAPPDATA%\PetFood` y coloca `"seed_demo_data": false`.

**Datos del usuario:** `%LOCALAPPDATA%\PetFood\` contiene `petfood.db`, `media/`, `logs/`,
`backups/`, `desktop.json` y `.jwt_secret`. Desinstalar PetFood Hub **no** borra esta carpeta.

**Respaldo y restauración:** en la sección Servidor → «Crear respaldo ahora». Los ZIP se guardan
en `%LOCALAPPDATA%\PetFood\backups`. Restaurar detiene el servidor, verifica el ZIP, reemplaza la
base y vuelve a iniciar el servidor; por seguridad exige iniciar sesión nuevamente.

## 3. Instalación del APK Android

1. Copiar `PetFood-1.0.0-android-debug.apk` al teléfono (cable USB, WhatsApp/Telegram, etc.).
2. Permitir la instalación de aplicaciones de origen desconocido cuando el sistema lo solicite.
3. Abrir **PetFood**, escribir la URL LAN que muestra el escritorio (por ejemplo
   `http://192.168.1.20:8000`) y pulsar «Conectar con mi tienda».
4. Si no conecta: confirmar que el celular y el PC están en la misma red (no en red de invitados),
   que el servidor está en ejecución y que el firewall permite el puerto en el perfil de red activo
   (Público o Privado).

> La app usa HTTP local (sin TLS) en la LAN. No se solicitan datos de tarjetas ni se realizan
> cobros en línea: los pagos son en efectivo o transferencia verificada por la tienda.

## 4. Verificación de integridad

```powershell
Get-FileHash -Algorithm SHA256 release\PetFoodHub-Setup-1.0.0-windows-x64.exe
Get-FileHash -Algorithm SHA256 release\PetFoodHub-1.0.0-windows-x64-portable.zip
Get-FileHash -Algorithm SHA256 release\PetFood-1.0.0-android-debug.apk
Get-Content release\SHA256SUMS.txt
```

## 5. Verificación funcional rápida

1. `http://127.0.0.1:8000/api/v1/health` responde `{"status":"ok","app":"PetFood API",...}`.
2. `http://127.0.0.1:8000/` muestra la tienda PetFood con 5 categorías y 10 productos con imagen.
3. Iniciar sesión como administrador en el escritorio: el **Tablero**, **Pedidos** e **Inventario**
   ya muestran los pedidos, clientes y movimientos de demostración (si se incluyeron en el
   asistente). También puedes iniciar sesión en la web como `laura.gomez@petfood.com` /
   `Cliente1234!` para ver la experiencia de cliente.
4. En el escritorio, **Pedidos** muestra pedidos en todos los estados; avanzar un pedido pendiente
   hasta `Entregado` y verificar que el stock disminuye y el pago pasa a `Pagado`.
5. Descargar el CSV en **Reportes** y verificar que incluye el pedido.

## 6. Limitaciones conocidas

- Red local por HTTP (sin TLS), riesgo aceptado y documentado en `docs/iso/iso-27001.md`.
- Sin pasarela de pago real ni facturación electrónica.
- SQLite dimensionado para una tienda pequeña (decenas de usuarios concurrentes).
- El instalador no está firmado digitalmente; el APK es de depuración.
- No se incluye escaneo de QR en la app Android: la URL se escribe manualmente (el escritorio
  muestra el QR para copiarla).

## 7. Reconstrucción desde el código fuente

```powershell
uv sync
cd apps\web; npm ci; npm run build; cd ..\..
powershell -ExecutionPolicy Bypass -File scripts\build_desktop.ps1
cd apps\mobile; .\gradlew.bat assembleDebug; cd ..\..
```

- El **instalador** `.exe` solo se regenera si Inno Setup 6/7 está disponible (el script busca
  `build\innosetup\ISCC.exe` y las carpetas de Inno Setup 6). Sin él, añade `-SkipInstaller` para
  generar el ejecutable y el ZIP portable.
- El **APK** se compila con Gradle: el resultado queda en
  `apps\mobile\app\build\outputs\apk\debug\app-debug.apk` y se copia a `release\` si se desea
  publicar una nueva versión.
- `scripts\build_desktop.ps1` recalcula `release\SHA256SUMS.txt` con los artefactos presentes.

Herramientas necesarias: `uv`, Node.js 20 LTS o superior, JDK 17, Android SDK 35
(plataforma 35 y build-tools 35.0.0), PyInstaller (incluido en las dependencias de desarrollo) e
Inno Setup 6 o 7 para el instalador.

Guías por componente: [API](../apps/api/README.md) · [Escritorio](../apps/desktop/README.md) ·
[Web](../apps/web/README.md) · [Android](../apps/mobile/README.md) · [README raíz](../README.md).

## 8. Solución de problemas

| Síntoma | Causa probable | Acción |
|---|---|---|
| La web no abre desde otro dispositivo | Firewall de Windows (Wi-Fi en perfil Público sin regla para `PetFoodHub.exe`, o `AllowLocalFirewallRules=False`) o red de invitados | Ejecutar `scripts\configurar_firewall.ps1` como administrador (crea la regla y cambia la red activa a Privada si hace falta), o aplicar `Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private`; usar la misma red sin aislamiento. |
| La app Android no conecta | URL incorrecta o servidor detenido | Verificar la URL en la sección Servidor; probar `http://IP:PUERTO/api/v1/health` en el navegador del teléfono. |
| «El puerto 8000 ya está en uso» | Otro programa usa el puerto | PetFood Hub elige otro puerto libre al arrancar; revisar la URL mostrada en Servidor. |
| SmartScreen bloquea el instalador | Instalador sin firma comercial | «Más información → Ejecutar de todas formas». |
| El teléfono muestra «Sin conexión» | Wi-Fi con aislamiento de clientes (AP isolation) | Usar otro router o compartir datos móviles del PC. |
