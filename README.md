# PetFood 🐾

Sistema multiplataforma de gestión de pedidos para una tienda de alimentos y productos para
mascotas. Funciona en una red Wi-Fi local: la **aplicación de escritorio** aloja la API y la base
de datos, la **web** se sirve desde esa misma API y la **app Android** se conecta por LAN. No
requiere Internet ni pasarelas de pago.

> Proyecto académico de **Calidad de Software**. Documento IEEE, UML, normas ISO, métricas,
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
| Artefactos | Instalador Windows (51,5 MB), ZIP portable (68,9 MB), APK Android (10,6 MB) verificados |

Evidencias completas en [`qa/`](qa/), métricas en [`docs/metrics/README.md`](docs/metrics/README.md)
y capturas de la app de escritorio en [`docs/evidencias/desktop/`](docs/evidencias/desktop/).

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

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador (API en desarrollo) | `admin@petfood.com` | `Admin1234!` |
| Administrador (escritorio) | El correo y la contraseña que definas en el asistente | — |
| Empleado demo | `empleado@petfood.com` | `Empleado1234!` |
| Cliente demo: Laura | `laura.gomez@petfood.com` | `Cliente1234!` |
| Cliente demo: Carlos | `carlos.ramirez@petfood.com` | `Cliente1234!` |
| Cliente demo: María Fernanda | `maria.lopez@petfood.com` | `Cliente1234!` |

Los datos demo **solo se insertan una vez y únicamente si la base no tiene clientes ni pedidos**:
si la tienda ya tiene datos reales no se modifican. Para iniciar una tienda real sin datos de
ejemplo:

- **API:** `PETFOOD_SEED_DEMO_DATA=false` (variable de entorno) o `seed_demo_data = false` en `.env`.
- **Escritorio:** desmarca «Incluir datos de demostración…» en el asistente de primera ejecución,
  o edita `desktop.json` en `%LOCALAPPDATA%\PetFood` con `"seed_demo_data": false`.
- Las pruebas automatizadas usan `seed_demo_data=False` para partir de bases limpias.

## Componentes

| Componente | Ruta | Tecnología | Artefacto |
|---|---|---|---|
| API REST + base de datos | `apps/api` | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite WAL | Servicio embebido / OpenAPI local |
| Escritorio anfitrión + panel | `apps/desktop` | Python 3.12, PySide6 | `PetFoodHub-Setup-1.0.0-windows-x64.exe`, ZIP portable |
| Web (tienda + administración) | `apps/web` | React 19, TypeScript, Vite 6, Tailwind CSS v4 | Build servido por la API |
| App móvil de cliente | `apps/mobile` | Kotlin 2.0, Jetpack Compose (Material 3) | `PetFood-1.0.0-android-debug.apk` |
| Documentación y QA | `docs/`, `qa/` | Markdown, Mermaid, reportes generados | IEEE, UML, ISO, métricas |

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

## Inicio rápido

### Requisitos

- Windows 10/11 x64 (para el anfitrión de escritorio)
- [uv](https://docs.astral.sh/uv/) (gestiona Python 3.12 automáticamente)
- Node.js LTS + npm (solo para desarrollar/compilar la web)
- JDK 17 + Android SDK 35 (solo para compilar la app móvil)

### 1. API en desarrollo

```powershell
uv sync
uv run uvicorn petfood_api.main:app --host 0.0.0.0 --port 8000
```

- Tienda web: `http://localhost:8000/`
- Administración web: `http://localhost:8000/admin`
- Documentación interactiva: `http://localhost:8000/api/docs`
- Credenciales de desarrollo: `admin@petfood.com` / `Admin1234!` (cámbialas en producción; el
  asistente del escritorio crea un administrador propio sin credenciales por defecto). También se
  crean usuarios y pedidos de demostración (ver sección anterior).

### 2. Aplicación de escritorio en desarrollo

```powershell
uv run python -m petfood_desktop
```

La primera vez que se abre, si no existen administradores, muestra un asistente para crear la
tienda y la cuenta de administrador (con la casilla «Incluir datos de demostración» marcada por
defecto); luego inicia el servidor automáticamente (puerto 8000, o el siguiente libre si está
ocupado). Datos en `%LOCALAPPDATA%\PetFood`.

**Ejecutable e instalador ya construidos** (ver [`release/README.md`](release/README.md)):

- `release/PetFoodHub-Setup-1.0.0-windows-x64.exe` — instalador Windows x64.
- `release/PetFoodHub-1.0.0-windows-x64-portable.zip` — versión portable.
- `release/PetFood-1.0.0-android-debug.apk` — app Android para clientes.
- `release/SHA256SUMS.txt` — hashes SHA-256.

### 3. Web en modo desarrollo

```powershell
cd apps/web
npm install
npm run dev
```

Vite sirve en `http://localhost:5173` y redirige `/api` y `/media` a `http://localhost:8000`.
Para publicar la web dentro de la API (script `postbuild` copia `dist/` a
`apps/api/petfood_api/static/web`):

```powershell
cd apps/web
npm run build
```

### 4. App Android

Requisitos: JDK 17 y Android SDK con plataforma 35 y build-tools 35.0.0. Defina `ANDROID_HOME` o
cree `apps/mobile/local.properties` con `sdk.dir=C:/ruta/al/Android/Sdk`.

```powershell
cd apps/mobile
.\gradlew.bat testDebugUnitTest lintDebug assembleDebug
```

APK en `apps/mobile/app/build/outputs/apk/debug/app-debug.apk` (copia en `release/`). En el
emulador use `http://10.0.2.2:8000`; en un teléfono físico use `http://<IP-LAN-del-PC>:8000` (el
escritorio la muestra). La app incluye pantalla de conexión: escriba la URL y pulse «Conectar con
mi tienda».

### 5. Reconstruir el instalador de escritorio

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_desktop.ps1
```

Requiere PyInstaller (incluido en las dependencias de desarrollo) e Inno Setup 7/6 (el script lo
busca en `build\innosetup\ISCC.exe` o en Archivos de programa). Genera el ejecutable, el ZIP, el
instalador y `release/SHA256SUMS.txt`.

## Conectar dispositivos en la misma Wi-Fi

1. Abra **PetFood Hub** en el PC anfitrión; el servidor inicia en el puerto 8000 (o el siguiente
   libre si está ocupado).
2. En la sección **Servidor** verifique la dirección LAN, el código QR y la actividad reciente.
3. Si Windows lo solicita, permita el acceso a **redes privadas** en el firewall:

   ```powershell
   New-NetFirewallRule -DisplayName "PetFood API LAN" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
   ```

4. Desde el teléfono abra `http://<IP-LAN>:8000/api/v1/health`; debe responder
   `{"status":"ok",...}`.
5. En la app Android escriba esa URL (puede copiarla del escritorio; el QR del escritorio facilita
   copiarla desde el PC).

**Solución de problemas frecuentes**

- **No conecta desde otro dispositivo:** revise la regla de firewall, que ambos equipos estén en la
  misma red privada (no de invitados) y que el servidor esté «En ejecución».
- **La red aísla clientes (AP isolation):** algunas redes universitarias o de invitados impiden la
  comunicación entre dispositivos. Use un router propio o zona Wi-Fi compartida (hotspot) sin
  aislamiento.
- **Teléfono Android:** la app usa HTTP local en la LAN (configuración de seguridad de red que
  permite tráfico sin cifrar solo para este escenario académico). No se exponen datos de tarjetas
  ni la API a Internet.

## Pruebas y calidad

```powershell
# Batería completa: Ruff, pytest + cobertura + reporte HTML, Bandit, pip-audit, Radon y web
powershell -ExecutionPolicy Bypass -File scripts\quality.ps1

# Solo Python
uv run pytest --cov=petfood_api --cov=petfood_desktop --cov-report=term-missing
uv run ruff check apps/api apps/desktop

# Web
cd apps/web; npm run lint; npm run test; npm run build

# Android
cd apps/mobile; .\gradlew.bat testDebugUnitTest lintDebug assembleDebug

# Prueba funcional E2E en vivo (154 verificaciones sobre servidor real temporal)
uv run python scripts\qa_e2e.py

# Carga (20 usuarios, 30 s) y capturas de escritorio
uv run python scripts\run_loadtest.py --users 20 --duration 30s
uv run python scripts\capture_desktop_screens.py
```

Salidas principales: `qa/pytest-report.html`, `qa/coverage/html/index.html`,
`qa/coverage/coverage.xml`, `qa/bandit-report.txt`, `qa/pip-audit.txt`, `qa/radon-cc.txt`,
`qa/radon-mi.txt`, `qa/locust-report.html`, `qa/web-tests.txt`, `qa/mobile-unit-tests.xml`,
`docs/evidencias/desktop/*.png`. El pipeline equivalente está en [`.gitlab-ci.yml`](.gitlab-ci.yml)
(los jobs `build:android` y `build:desktop-windows` son manuales y requieren runners específicos).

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
- Análisis estático y de dependencias integrados al pipeline (Bandit 0 hallazgos; pip-audit 1 aviso
  residual no explotable).
- **Limitación conocida y aceptada:** HTTP dentro de una LAN privada de confianza (sin TLS); ver
  [`docs/iso/iso-27001.md`](docs/iso/iso-27001.md) para la matriz de riesgos y recomendaciones.

## Documentación

- [Documento IEEE del proyecto (fuente Markdown)](docs/ieee/proyecto.md) y
  [versión Word (.docx)](docs/ieee/PetFood_IEEE.docx)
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

### Documento IEEE en Word

`docs/ieee/PetFood_IEEE.docx` se genera a partir de `docs/ieee/proyecto.md` con
`uv run python scripts/build_ieee_docx.py` y aplica el formato solicitado: **Arial 12** en el
cuerpo, **interlineado 1,5**, **márgenes de 2,54 cm**, **portada** independiente sin numeración,
**títulos jerárquicos** (Heading 1/2/3), **figuras centradas con pie** (`Fig. N.`), **tabla de
contenido** con enlaces internos y números de página, **tablas y código en Arial 10** con
interlineado sencillo, y **referencias con hipervínculos** clicables (las 17 referencias).

- Los datos pendientes del equipo (institución, programa, autores, docente, ciudad, porcentajes y
  enlace del video) aparecen **resaltados en amarillo** en el `.docx`; se pueden editar directamente
  en Word o en `docs/ieee/proyecto.md` y regenerar el documento.
- En Windows con Microsoft Word instalado, el generador consulta Word en solo lectura para calcular
  la página de cada título y deja la tabla de contenido paginada; `--skip-word` omite ese paso y
  `--validate` verifica el archivo generado. El script no guarda cambios desde Word ni genera PDF.
- Las figuras 1–3 (Mermaid) están en `docs/ieee/figuras/` y las capturas en
  `docs/evidencias/desktop/`.

## Repositorio y enlaces

- **Repositorio GitLab:** <https://gitlab.com/na-group1433853/NA-project>
- **Video de sustentación:** _pendiente de grabación por el equipo_ (guion en
  [`docs/video-guion.md`](docs/video-guion.md)).
- **Autores:** _[completar nombres de los integrantes en `docs/ieee/proyecto.md` o directamente en
  `docs/ieee/PetFood_IEEE.docx`]_

## Estructura

```text
apps/
  api/       API FastAPI, migraciones, seed, pruebas y web estática embebida
  desktop/   Aplicación PySide6, servidor embebido, respaldos, pruebas y launcher PyInstaller
  web/       Aplicación React + TypeScript (tienda y administración)
  mobile/    Proyecto Android Kotlin + Jetpack Compose (Gradle Wrapper incluido)
docs/        IEEE, requisitos, UML, ISO, QA, métricas, ADR, guion de video y evidencias
qa/          Evidencias de pruebas (pytest, cobertura, Bandit, pip-audit, Radon, Locust, web/Android)
scripts/     Automatización: calidad, build de escritorio, documento IEEE, capturas, carga y medios
packaging/   Spec de PyInstaller, icono e instalador Inno Setup
release/     Instaladores, APK, checksums y guía de artefactos
```
