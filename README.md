# PetFood 🐾

Sistema multiplataforma de gestión de pedidos para una tienda de alimentos y productos para
mascotas. Funciona en una red Wi-Fi local: la **aplicación de escritorio** aloja la API y la base
de datos, la **web** se sirve desde esa misma API y la **app Android** se conecta por LAN. No
requiere Internet ni pasarelas de pago.

> Proyecto académico de **Calidad de Software**. Documento Proyecto, UML, normas ISO, métricas,
> pruebas, ADR y guion de sustentación en [`docs/`](docs/). Versión entregada: **1.0.0**.

## Resultados de calidad (v1.0.0)

| Indicador | Resultado |
|---|---|
| Requisitos funcionales / no funcionales | 39 / 16 implementados y verificados |
| Pruebas automatizadas | **113 aprobadas, 0 fallidas** (39 API + 45 escritorio + 23 web + 6 Android) |
| Prueba funcional E2E en vivo | **154 verificaciones, 0 fallidas** (API, web, pedidos, admin, respaldo) |
| Cobertura de ramas Python (API + escritorio) | **88 %** |
| Análisis estático | Ruff 0 avisos · ESLint 0 errores · Bandit 0 hallazgos · Radon A (3,09) |
| Dependencias | pip-audit: 0 vulnerabilidades corregibles; 1 residual de Pillow no explotable (documentada) |
| Prueba de carga (Locust, 20 usuarios, 30 s) | 306 solicitudes, **0 fallos**, 11,8 req/s, p95 = 110 ms |
| Artefactos | Instalador Windows (52,0 MB), ZIP portable (69,9 MB), APK Android (10,6 MB) verificados |

Evidencias completas en [`qa/`](qa/), métricas en [`docs/metrics/README.md`](docs/metrics/README.md)
y capturas de la app de escritorio en [`docs/evidencias/desktop/`](docs/evidencias/desktop/).

## Puesta en marcha

Hay dos formas de poner a funcionar PetFood:

- **Opción 1 — Usar la aplicación instalada (recomendado):** no requiere instalar Python, Node ni
  Java. Solo se ejecuta el instalador de Windows y, si se desea, se instala el APK en un teléfono.
- **Opción 2 — Ejecutar desde el código fuente:** para desarrollar, probar o modificar la API, el
  escritorio, la web o la app Android.

Cada componente tiene su propia guía breve:
[API](apps/api/README.md) · [Escritorio](apps/desktop/README.md) · [Web](apps/web/README.md) ·
[Android](apps/mobile/README.md).

### Opción 1 — Usar la aplicación instalada (recomendado)

Requisitos: **Windows 10/11 x64** para el PC anfitrión y, para el teléfono, **Android 8.0 o
superior** conectado a la misma red Wi-Fi.

#### 1. Instalar PetFood Hub en Windows

1. Descarga el instalador `release\PetFoodHub-Setup-1.0.0-windows-x64.exe` y ejecútalo. Requiere
   permisos de administrador (UAC), instala en `C:\Program Files\PetFoodHub`, configura
   automáticamente el firewall/red local y crea accesos directos en el menú Inicio.
2. Si Windows SmartScreen advierte que el editor es desconocido (el instalador no está firmado con
   un certificado comercial), elige **«Más información → Ejecutar de todas formas»**.
3. Al terminar, abre **PetFood Hub** desde el menú Inicio o el acceso directo del escritorio.

> **Alternativa portable:** ejecuta directamente `release\PetFoodHub\PetFoodHub.exe` (ya está
> descomprimido en `release\`) o descomprime `release\PetFoodHub-1.0.0-windows-x64-portable.zip` y
> ejecuta `PetFoodHub\PetFoodHub.exe`. No instala nada; los datos se guardan igualmente en
> `%LOCALAPPDATA%\PetFood`. Antes de arrancar el servidor, la app comprueba el firewall/red local y,
> si hace falta, pide permisos de administrador (UAC) una sola vez para configurarlo.

#### 2. Primer inicio: asistente de la tienda

La primera vez que se abre **PetFood Hub** aparece un asistente para crear la tienda y la cuenta de
administrador:

1. Escribe el **nombre de la tienda**, tu **nombre**, **correo** y **contraseña** de administrador.
2. Deja marcada **«Incluir datos de demostración»** (opción recomendada para ver el sistema con
   información de inmediato) o desmárcala para iniciar una tienda vacía.
3. Pulsa **«Crear tienda y continuar»**. Antes de arrancar, PetFood Hub verifica el firewall y la
   red local (en el portable puede pedir UAC una vez). El servidor se inicia automáticamente en el
   puerto **8000**; si ese puerto está ocupado, elige el siguiente libre y lo guarda en
   `desktop.json`.
4. Con el servidor en ejecución, abre en el mismo PC:

   | Destino | Dirección |
   |---|---|
   | Tienda (clientes) | `http://127.0.0.1:8000/` |
   | Administración web | `http://127.0.0.1:8000/admin` |
   | Documentación de la API (Swagger) | `http://127.0.0.1:8000/api/docs` |
   | Diagnóstico del servidor | `http://127.0.0.1:8000/api/v1/health` |

En la sección **Servidor** de PetFood Hub se muestran el estado, la dirección LAN
(`http://<IP-del-PC>:8000`), el código QR para copiarla y la actividad reciente.

#### 3. Iniciar sesión

| Rol | Correo | Contraseña | Dónde se usa |
|---|---|---|---|
| Administrador | El correo y la contraseña que creaste en el asistente | — | Escritorio y `/admin` |
| Empleado demo | `empleado@petfood.com` | `Empleado1234!` | Escritorio y `/admin` |
| Cliente demo: Laura | `laura.gomez@petfood.com` | `Cliente1234!` | Tienda web y app Android |
| Cliente demo: Carlos | `carlos.ramirez@petfood.com` | `Cliente1234!` | Tienda web y app Android |
| Cliente demo: María Fernanda | `maria.lopez@petfood.com` | `Cliente1234!` | Tienda web y app Android |

> Las cuentas demo solo existen si se incluyeron los datos de demostración. El administrador
> `admin@petfood.com` / `Admin1234!` pertenece únicamente a la API en desarrollo (Opción 2); el
> escritorio no lo crea.

#### 4. Instalar la app Android (opcional)

1. Copia `release\PetFood-1.0.0-android-debug.apk` al teléfono (cable USB, almacenamiento, etc.) y
   ábrelo desde el teléfono.
2. Cuando Android lo solicite, permite **instalar aplicaciones de origen desconocido** para la app
   de archivos o el navegador usado.
3. Con PetFood Hub en ejecución en el PC, abre **PetFood** en el teléfono, escribe la dirección LAN
   que muestra el escritorio (por ejemplo `http://192.168.1.20:8000` o directamente
   `192.168.1.20:8000`) y pulsa **«Conectar con mi tienda»**.
4. La app **no escanea el código QR**: la URL se escribe o se pega manualmente. Si no conecta,
   revisa la sección [Conectar dispositivos en la misma Wi-Fi](#conectar-dispositivos-en-la-misma-wi-fi).

#### 5. Respaldos, datos y desinstalación

- **Datos del usuario:** `%LOCALAPPDATA%\PetFood\` contiene `petfood.db`, `media/`, `logs/`,
  `backups/`, `desktop.json` y `.jwt_secret`. Desinstalar PetFood Hub **no** borra esta carpeta.
- **Respaldo:** en la sección **Servidor → «Crear respaldo ahora»**. Los ZIP se guardan en
  `%LOCALAPPDATA%\PetFood\backups`.
- **Restauración:** desde la sección **Servidor**. Detiene el servidor, verifica el ZIP, reemplaza
  la base y vuelve a iniciar el servidor; por seguridad exige iniciar sesión de nuevo.
- **Desinstalar:** Configuración de Windows → Aplicaciones → **PetFood Hub** → Desinstalar (también
  sirve `unins000.exe` en la carpeta de instalación).
- **Verificar la integridad de los artefactos:**

  ```powershell
  Get-Content release\SHA256SUMS.txt
  Get-FileHash -Algorithm SHA256 release\PetFoodHub-Setup-1.0.0-windows-x64.exe
  ```

  El hash debe coincidir con la línea correspondiente de `SHA256SUMS.txt`. La guía completa de
  artefactos está en [`release/README.md`](release/README.md).

#### Verificación rápida (1 minuto)

1. `http://127.0.0.1:8000/api/v1/health` responde `{"status":"ok","app":"PetFood API",...}`.
2. `http://127.0.0.1:8000/` muestra la tienda con 5 categorías y 10 productos con imagen.
3. Inicia sesión como administrador en el escritorio: **Tablero**, **Pedidos** e **Inventario** ya
   muestran los pedidos, clientes y movimientos de demostración (si los incluiste).
4. En **Pedidos**, avanza un pedido pendiente hasta **Entregado** y verifica que el stock disminuye
   y el pago pasa a **Pagado**.
5. En **Reportes**, descarga el CSV y verifica que incluye el pedido actualizado.

### Opción 2 — Ejecutar desde el código fuente

#### Requisitos

| Herramienta | Versión | Para qué |
|---|---|---|
| Windows 10/11 x64 | — | Anfitrión del escritorio (la API y la web también pueden ejecutarse en Linux/macOS) |
| [uv](https://docs.astral.sh/uv/) | 0.13 o superior | Gestiona Python 3.12 y las dependencias; no hace falta instalar Python aparte |
| Node.js + npm | Node.js 20 LTS o superior | Desarrollar y compilar la web |
| JDK 17 | 17 | Compilar la app Android |
| Android SDK | Plataforma 35 y build-tools 35.0.0 | Compilar la app Android (solo si se modifica) |
| Inno Setup | 6 o 7 | Opcional: reconstruir el instalador `.exe` |

Comprueba las herramientas instaladas:

```powershell
uv --version
node --version
java -version
```

> En Windows, `npm` puede estar bloqueado por la política de ejecución de PowerShell. En ese caso
> usa `npm.cmd` en lugar de `npm` o ejecuta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

#### 1. Preparar el entorno Python

```powershell
git clone https://github.com/TU_USUARIO/TU_REPOSITORIO.git
cd TU_REPOSITORIO
uv sync
```

`uv sync` crea `.venv` e instala la API, el escritorio y las dependencias de desarrollo (pruebas,
Ruff, PyInstaller, python-docx, etc.). Se ejecuta una sola vez; repítelo si cambian las
dependencias.

#### 2. Arrancar la API (incluye tienda y administración web)

```powershell
uv run uvicorn petfood_api.main:app --host 0.0.0.0 --port 8000
```

En el primer arranque la API crea la base de datos SQLite en `%LOCALAPPDATA%\PetFood\petfood.db`,
aplica las migraciones y siembra el administrador de desarrollo y los datos de demostración.
La web compilada ya está incluida en `apps/api/petfood_api/static/web`, por lo que la API sirve:

- Tienda: `http://localhost:8000/`
- Administración web: `http://localhost:8000/admin`
- Swagger: `http://localhost:8000/api/docs`
- Salud: `http://localhost:8000/api/v1/health`

Credenciales de desarrollo: `admin@petfood.com` / `Admin1234!`, además de las cuentas demo de la
sección anterior. **Cambia o desactiva estas credenciales en una tienda real.**

> **Aislamiento de datos:** la API de desarrollo y el escritorio comparten por defecto
> `%LOCALAPPDATA%\PetFood`. Para usar una carpeta distinta, define `PETFOOD_DATA_DIR` antes de
> arrancar (`$env:PETFOOD_DATA_DIR = ".data\api"`). No ejecutes la API de desarrollo y el
> escritorio a la vez sobre el mismo puerto: usa puertos distintos (por ejemplo `--port 8001`) o
> cierra uno de los dos.

Variables de entorno principales (prefijo `PETFOOD_`, también se pueden poner en un archivo `.env`
en la carpeta desde donde se ejecuta):

| Variable | Valor por defecto | Uso |
|---|---|---|
| `PETFOOD_DATA_DIR` | `%LOCALAPPDATA%\PetFood` | Carpeta de base de datos, medios, respaldos y logs |
| `PETFOOD_HOST` / `PETFOOD_PORT` | `0.0.0.0` / `8000` | Interfaz y puerto del servidor |
| `PETFOOD_ENVIRONMENT` | `development` | Entorno (`development` o `production`) |
| `PETFOOD_SEED_DEMO_DATA` | `true` | Sembrar datos de demostración en bases vacías |
| `PETFOOD_SEED_DEFAULT_ADMIN` | `true` | Crear el administrador de desarrollo |
| `PETFOOD_DEFAULT_ADMIN_EMAIL` / `PETFOOD_DEFAULT_ADMIN_PASSWORD` | `admin@petfood.com` / `Admin1234!` | Credenciales del administrador de desarrollo |
| `PETFOOD_ACCESS_TOKEN_MINUTES` / `PETFOOD_REFRESH_TOKEN_DAYS` | `30` / `14` | Vigencia de tokens |
| `PETFOOD_MAX_UPLOAD_BYTES` | `2097152` | Tamaño máximo de imagen (2 MB) |

Todas las variables están definidas en
[`apps/api/petfood_api/config.py`](apps/api/petfood_api/config.py).

#### 3. Aplicación de escritorio desde el código

```powershell
uv run python -m petfood_desktop
```

- La primera vez muestra el asistente de tienda y administrador (igual que la versión instalada) y
  arranca el servidor embebido.
- Para una prueba aislada sin tocar los datos reales de `%LOCALAPPDATA%\PetFood`:

  ```powershell
  uv run python -m petfood_desktop --data-dir .data\desktop
  ```

- La web que sirve el escritorio es la compilada dentro de la API. Si modificas la web, ejecuta
  `npm run build` en `apps\web` antes de abrir el escritorio.

#### 4. Web en modo desarrollo

Con la API en ejecución en el puerto 8000:

```powershell
cd apps\web
npm ci
npm run dev
```

- Vite sirve la web en `http://localhost:5173` y redirige `/api` y `/media` a
  `http://localhost:8000`.
- Para publicar la web dentro de la API (el script `postbuild` copia `dist/` a
  `apps\api\petfood_api\static\web`):

  ```powershell
  cd apps\web
  npm run build
  ```

  Después de compilar, la web se sirve en `http://localhost:8000/` sin necesidad de Vite.
- `npm run preview` sirve el build en `http://localhost:4173` con el mismo proxy hacia la API.

#### 5. App Android desde el código

Requisitos: JDK 17 y Android SDK con la plataforma 35 y build-tools 35.0.0. Indica la ruta del SDK
con la variable `ANDROID_HOME` o crea `apps\mobile\local.properties`:

```properties
sdk.dir=C:/Users/TU_USUARIO/AppData/Local/Android/Sdk
```

Compila y ejecuta las pruebas:

```powershell
cd apps\mobile
.\gradlew.bat testDebugUnitTest lintDebug assembleDebug
```

- El APK queda en `apps\mobile\app\build\outputs\apk\debug\app-debug.apk`.
- La primera compilación descarga Gradle 8.11.1 y las dependencias (requiere Internet solo para
  compilar).
- Instálalo con `adb install -r apps\mobile\app\build\outputs\apk\debug\app-debug.apk` (ADB está en
  `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`) o copiando el APK al teléfono.
- En el emulador usa `http://10.0.2.2:8000`; en un teléfono físico, `http://<IP-LAN-del-PC>:8000`.

#### 6. Reconstruir el instalador de escritorio (opcional)

```powershell
uv sync
cd apps\web
npm ci
npm run build
cd ..\..
powershell -ExecutionPolicy Bypass -File scripts\build_desktop.ps1
```

- Genera en `release\` la carpeta `PetFoodHub\`, el ejecutable, el ZIP portable, el instalador
  `.exe` (si encuentra Inno Setup) y `SHA256SUMS.txt`.
- El script busca Inno Setup en `build\innosetup\ISCC.exe` y en las carpetas de Inno Setup 6. Si no
  está instalado, añade `-SkipInstaller` para generar solo el ejecutable y el ZIP portable.
- El APK no se regenera con este script: se compila con Gradle (paso 5).

## Conectar dispositivos en la misma Wi-Fi

1. Abre **PetFood Hub** en el PC anfitrión; el servidor inicia en el puerto 8000 (o el siguiente
   libre si está ocupado).
2. En la sección **Servidor** verifica la dirección LAN, el código QR y la actividad reciente.
   Si la red está en perfil **Público** o falta una regla de entrada para PetFood Hub, la página
   muestra un aviso y el botón **«Copiar comando de firewall»**.
3. El firewall de Windows debe permitir el tráfico entrante TCP en el perfil de red activo. Ten en
   cuenta que Windows suele clasificar la Wi-Fi como **Pública**, que las reglas de `python.exe`
   no cubren al ejecutable empaquetado `PetFoodHub.exe` y que en el perfil Público Windows suele
   ignorar las reglas locales (`AllowLocalFirewallRules=False`). El instalador configura esto
   automáticamente antes de abrir la app; en el portable se configura en el primer arranque (con
   UAC) antes de iniciar el servidor. Si necesitas repararlo manualmente, desde PowerShell **como
   administrador** ejecuta (lee el puerto de `desktop.json`, crea la regla para todos los perfiles
   y, si el perfil sigue ignorando reglas locales, cambia la red activa a Privada):

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\configurar_firewall.ps1
   ```

   También puedes aplicar los cambios manualmente (ajusta el puerto si el escritorio muestra otro):

   ```powershell
   Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
   New-NetFirewallRule -DisplayName "PetFood API LAN" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Any
   ```

   Tras cualquier cambio, pulsa **«Actualizar red»** en la sección **Servidor**.

4. Desde el teléfono abre `http://<IP-LAN>:8000/api/v1/health` en el navegador; debe responder
   `{"status":"ok",...}`.
5. En la app Android escribe esa URL y pulsa **«Conectar con mi tienda»**.

**Solución de problemas de conexión**

- **No conecta desde otro dispositivo:** revisa la regla de firewall (el aviso de la sección
  Servidor indica si falta), que ambos equipos estén en la misma red (no de invitados) y que el
  servidor esté «En ejecución».
- **La red aísla clientes (AP isolation):** algunas redes universitarias o de invitados impiden la
  comunicación entre dispositivos. Usa un router propio o una zona Wi-Fi compartida (hotspot) sin
  aislamiento.
- **Teléfono Android:** la app usa HTTP local en la LAN (configuración de seguridad de red que
  permite tráfico sin cifrar solo para este escenario académico). No se exponen datos de tarjetas
  ni la API a Internet.

## Datos de demostración (incluidos por defecto)

Para que el sistema muestre su funcionamiento desde el primer arranque, **la API y el instalador
siembran datos de ejemplo** cuando la base de datos está nueva (sin clientes ni pedidos):

- **5 categorías y 10 productos** con imágenes locales.
- **3 clientes** con dirección y favoritos: Laura Gómez, Carlos Ramírez y María Fernanda López.
- **1 empleado** de mostrador.
- **11 pedidos** repartidos en los últimos 6 días y en todos los estados (`Pendiente`,
  `Confirmado`, `En preparación`, `Listo`, `En camino`, `Entregado` y `Cancelado`), con pagos en
  efectivo y transferencia, un pago pendiente y un reembolso.
- **Movimientos de inventario** (carga inicial, compra a proveedor y movimientos por pedidos) y
  **bitácora de auditoría** con las acciones generadas.

Las cuentas de empleado y clientes demo están en la tabla de
[inicio de sesión](#3-iniciar-sesión). El administrador `admin@petfood.com` / `Admin1234!` solo
existe en la API en desarrollo; el escritorio usa la cuenta creada en el asistente.

Los datos demo **solo se insertan una vez y únicamente si la base no tiene clientes ni pedidos**:
si la tienda ya tiene datos reales no se modifican. Para iniciar una tienda real sin datos de
ejemplo:

- **API:** `PETFOOD_SEED_DEMO_DATA=false` (variable de entorno) o `seed_demo_data = false` en `.env`.
- **Escritorio:** desmarca «Incluir datos de demostración…» en el asistente de primera ejecución,
  o edita `desktop.json` en `%LOCALAPPDATA%\PetFood` con `"seed_demo_data": false`.
- Las pruebas automatizadas usan `seed_demo_data=False` para partir de bases limpias.

## Solución de problemas frecuentes

| Síntoma | Causa probable | Acción |
|---|---|---|
| `uv` no se reconoce en PowerShell | La terminal se abrió antes de instalar `uv` | Cierra y abre una terminal nueva; si persiste, agrega `uv` al `PATH`. |
| `npm` no se puede cargar por la política de ejecución | PowerShell bloquea `npm.ps1` | Usa `npm.cmd` (por ejemplo `npm.cmd run dev`) o ejecuta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| `El puerto 8000 ya está en uso` al arrancar la API | Otro proceso (o PetFood Hub) usa el puerto | Cierra la otra instancia, usa `--port 8001` en `uvicorn` o deja que el escritorio elija el siguiente puerto libre. |
| El escritorio abre en un puerto distinto a 8000 | El puerto estaba ocupado | Es normal: revisa la URL real en la sección **Servidor** y usa ese puerto en el firewall y en Android. |
| No abre desde el celular aunque el servidor esté «En ejecución» | La Wi-Fi está en perfil **Público** sin regla para `PetFoodHub.exe` y/o con `AllowLocalFirewallRules=False` (Windows ignora las reglas locales) | Ejecuta `scripts\configurar_firewall.ps1` como administrador (crea la regla y cambia la red activa a Privada si hace falta), o aplica `Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private`; revisa el aviso y pulsa «Actualizar red» en **Servidor**. |
| La web en `:5173` muestra errores de API | La API no está en el puerto 8000 | Arranca la API (paso 2 de la Opción 2) antes de `npm run dev`. |
| SmartScreen bloquea el instalador | Instalador sin firma comercial | «Más información → Ejecutar de todas formas». |
| No aparecen los datos de demostración | La base ya tenía datos o se desmarcó la casilla | Los datos demo solo se siembran en bases vacías. Para probar desde cero, cierra la app y usa otra carpeta (`--data-dir` / `PETFOOD_DATA_DIR`) o respalda y elimina `%LOCALAPPDATA%\PetFood`. |
| La app Android no conecta | Firewall, otra red o servidor detenido | Verifica `http://<IP-LAN>:8000/api/v1/health` desde el navegador del teléfono y revisa la sección de conexión Wi-Fi. |
| El teléfono muestra «Sin conexión» | Wi-Fi con aislamiento de clientes (AP isolation) | Usa otro router o comparte datos móviles del PC. |
| Gradle indica que falta el SDK de Android | `ANDROID_HOME` no definido y sin `local.properties` | Crea `apps\mobile\local.properties` con `sdk.dir=...` o define `ANDROID_HOME`. |
| `npm run build` falla o la web embebida está desactualizada | Dependencias viejas, Node desactualizado o build sin ejecutar | Usa Node.js 20+, ejecuta `npm ci` y luego `npm run build`. |
| No puedo iniciar sesión como administrador en el escritorio | El escritorio no crea el administrador de desarrollo | Usa la cuenta creada en el asistente. `admin@petfood.com` / `Admin1234!` solo existe en la API en desarrollo. |

> Si perdiste la contraseña de administrador del escritorio, restaura un respaldo anterior desde
> la sección **Servidor** o inicia con otra carpeta de datos (`--data-dir`). No hay recuperación de
> contraseña por correo.

## Componentes

| Componente | Ruta | Tecnología | Artefacto |
|---|---|---|---|
| API REST + base de datos | [`apps/api`](apps/api/README.md) | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite WAL | Servicio embebido / OpenAPI local |
| Escritorio anfitrión + panel | [`apps/desktop`](apps/desktop/README.md) | Python 3.12, PySide6 | `PetFoodHub-Setup-1.0.0-windows-x64.exe`, ZIP portable |
| Web (tienda + administración) | [`apps/web`](apps/web/README.md) | React 19, TypeScript, Vite 6, Tailwind CSS v4 | Build servido por la API |
| App móvil de cliente | [`apps/mobile`](apps/mobile/README.md) | Kotlin 2.0, Jetpack Compose (Material 3) | `PetFood-1.0.0-android-debug.apk` |
| Documentación y QA | `docs/`, `qa/` | Markdown, Mermaid, reportes generados | Informe, UML, ISO, métricas |

## Arquitectura en una imagen

```text
PC anfitrión (Windows)
┌──────────────────────── PetFood Hub (.exe) ────────────────────────────┐
│  Panel administrativo nativo + control del servidor (estado, QR)       │
│  API FastAPI embebida  →  0.0.0.0:8000                                 │
│  ├── /             Web React compilada (tienda)                        │
│  ├── /admin        Panel administrativo web                            │
│  ├── /api/v1       API REST (JWT, RBAC, OpenAPI en /api/docs)          │
│  └── /media        Imágenes locales (semilla + subidas)                │
│  SQLite (WAL) + respaldos ZIP verificados + bitácora de auditoría      │
└────────────────────────────────────────────────────────────────────────┘
        ▲ Wi-Fi / LAN                              ▲ Wi-Fi / LAN
  Navegador (web)                            App Android (APK)
```

Más detalle en [`docs/uml/README.md`](docs/uml/README.md) y en las decisiones de arquitectura
[`docs/adr/README.md`](docs/adr/README.md).

## Pruebas y calidad

```powershell
# Batería completa: Ruff, pytest + cobertura + reporte HTML, Bandit, pip-audit, Radon y web
powershell -ExecutionPolicy Bypass -File scripts\quality.ps1

# Solo Python
uv run pytest --cov=petfood_api --cov=petfood_desktop --cov-report=term-missing
uv run ruff check apps/api apps/desktop

# Web
cd apps\web; npm run lint; npm run test; npm run build

# Android
cd apps\mobile; .\gradlew.bat testDebugUnitTest lintDebug assembleDebug

# Prueba funcional E2E en vivo (154 verificaciones sobre servidor real temporal)
uv run python scripts\qa_e2e.py

# Carga (20 usuarios, 30 s) y capturas de escritorio
uv run python scripts\run_loadtest.py --users 20 --duration 30s
uv run python scripts\capture_desktop_screens.py
```

Salidas principales: `qa/pytest-report.html`, `qa/coverage/html/index.html`,
`qa/coverage/coverage.xml`, `qa/bandit-report.txt`, `qa/pip-audit.txt`, `qa/radon-cc.txt`,
`qa/radon-mi.txt`, `qa/locust-report.html`, `qa/web-tests.txt`, `qa/mobile-unit-tests.xml`,
`docs/evidencias/desktop/*.png`. El script `scripts/quality.ps1` automatiza las verificaciones de
Python y web.

> Si solo tienes Windows PowerShell 5.1 (sin `pwsh`), ejecuta los scripts con
> `powershell -ExecutionPolicy Bypass -File ...` en lugar de `pwsh -File ...`.

## Seguridad (resumen)

- Contraseñas con **Argon2id**; nunca se almacenan en claro ni se registran en logs.
- Acceso con **JWT** de vida corta (30 min) + **refresh tokens** opacos, hasheados, rotados y
  revocables (logout, cambio de contraseña, desactivación o reutilización detectada).
- Bloqueo temporal de login tras 5 intentos fallidos (`429` + `Retry-After`).
- Control de acceso por roles (`ADMIN`, `STAFF`, `CUSTOMER`) y verificación de propiedad de
  recursos (direcciones, pedidos, favoritos).
- Validación de entradas con Pydantic, ORM parametrizado, búsqueda normalizada con `petfood_fold`.
- Carga de imágenes restringida (JPG/PNG/WebP, ≤ 2 MB, ≤ 25 MP), verificada y recodificada a JPEG;
  sin path traversal en medios ni en respaldos.
- Cabeceras de seguridad (CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy`) y CORS restringido.
- Bitácora de auditoría append-only, historial de estados de pedidos, movimientos de inventario y
  respaldos ZIP con verificación de integridad y restauración segura.
- Análisis estático y de dependencias integrados a la batería de calidad (Bandit 0 hallazgos;
  pip-audit 1 aviso residual no explotable).
- **Limitación conocida y aceptada:** HTTP dentro de una LAN privada de confianza (sin TLS); ver
  [`docs/iso/iso-27001.md`](docs/iso/iso-27001.md) para la matriz de riesgos y recomendaciones.

## Documentación

- [Proyecto (fuente Markdown)](docs/informe/informe.md) y
  [versión Word (.docx)](docs/informe/PetFood_Informe.docx)
- [Especificación de requisitos](docs/requisitos.md)
- [Arquitectura y UML (Mermaid)](docs/uml/README.md)
- [Sistema de calidad y normas ISO](docs/iso/README.md):
  [ISO 9001](docs/iso/iso-9001.md) · [ISO/IEC 27001](docs/iso/iso-27001.md) ·
  [ISO/IEC 25010](docs/iso/iso-25010.md) · [ISO/IEC/IEEE 29119](docs/iso/iso-29119.md)
- [Plan de pruebas y evidencias](docs/qa/plan-de-pruebas.md)
- [Métricas de calidad](docs/metrics/README.md)
- [Decisiones de arquitectura (ADR)](docs/adr/README.md)
- [Guion del video de sustentación](docs/video-guion.md)
- [Artefactos de la versión y verificación](release/README.md)
- [Bitácora de cambios](CHANGELOG.md)

### Proyecto en Word

`docs/informe/PetFood_Informe.docx` se genera a partir de `docs/informe/informe.md` con
`uv run python scripts/build_informe_docx.py`. El documento se titula **Proyecto**, se estructura
en tres capítulos —**Anteproyecto**, **Aplicación** y **Conclusiones**— y aplica el formato
solicitado: **Arial 12** en el cuerpo, **interlineado 1,5**, **márgenes de 2,54 cm**, **portada**
independiente sin numeración, **títulos jerárquicos** (Heading 1/2/3), **figuras centradas con pie**
(`Fig. N.`), **tabla de contenido** con enlaces internos y números de página, **tablas y código en
Arial 10** con interlineado sencillo, y **20 referencias con hipervínculos** clicables.

- Los datos pendientes del equipo (el nombre definitivo del integrante 4 y el enlace del video de
  sustentación) aparecen **resaltados en amarillo** en el `.docx`; se pueden editar directamente en
  Word o en `docs/informe/informe.md` y regenerar el documento.
- En Windows con Microsoft Word instalado, el generador consulta Word en solo lectura para calcular
  la página de cada título y deja la tabla de contenido paginada; `--skip-word` omite ese paso y
  `--validate` verifica el archivo generado. El script no guarda cambios desde Word ni genera PDF.
- Las figuras 1–6 (Mermaid) están en `docs/informe/figuras/` y las capturas de escritorio en
  `docs/evidencias/desktop/`.

## Repositorio y enlaces

- **Repositorio GitHub:** https://github.com/carlosvermore/PetFood
- **Video de sustentación:** _pendiente de grabación por el equipo_ (guion en
  [`docs/video-guion.md`](docs/video-guion.md)).
- **Autores:** Carlos Andres Vergara Morelo, Jaiber Raul Espitia Espitia, Harold e Integrante 4.

## Estructura

```text
apps/
  api/       API FastAPI, migraciones, seed, pruebas, web estática y README
  desktop/   Aplicación PySide6, servidor embebido, respaldos, pruebas, launcher y README
  web/       Aplicación React + TypeScript (tienda y administración) y README
  mobile/    Proyecto Android Kotlin + Jetpack Compose (Gradle Wrapper incluido) y README
docs/        Proyecto, requisitos, UML, ISO, QA, métricas, ADR, guion de video y evidencias
qa/          Evidencias de pruebas (pytest, cobertura, Bandit, pip-audit, Radon, Locust, web/Android)
scripts/     Automatización: calidad, build de escritorio, Proyecto, capturas, carga y medios
packaging/   Spec de PyInstaller, icono e instalador Inno Setup
release/     Instaladores, APK, checksums y guía de artefactos
```
