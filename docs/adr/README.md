# Registro de decisiones de arquitectura (ADR)

Formato basado en Michael Nygard (Contexto · Decisión · Consecuencias · Estado).

---

## ADR-001 · Backend Python + FastAPI + SQLAlchemy 2 + SQLite WAL

**Estado:** Aceptada (2026-12)

**Contexto.** El proyecto es académico, con presupuesto cero, plazo de 1–2 meses y despliegue en
un único PC Windows que debe atender a varios dispositivos en una LAN. Se requiere una API REST
tipada, documentada, fácil de probar y con persistencia transaccional.

**Decisión.** Usar Python 3.12, FastAPI, SQLAlchemy 2 (tipado), Alembic para migraciones y SQLite
con `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=15000` y `synchronous=NORMAL`. Los
importes se almacenan como enteros en unidades menores.

**Consecuencias.**
- (+) Cero infraestructura externa; un archivo `.db` portable y fácil de respaldar con
  `sqlite3.backup()`; gran productividad y ecosistema de pruebas (`pytest`, `httpx`).
- (+) Contratos OpenAPI automáticos y validación Pydantic reutilizable por web/escritorio.
- (−) SQLite tiene un solo escritor a la vez; suficiente para decenas de usuarios (validado con
  Locust), pero no para alta concurrencia multi-sucursal. Migrar a PostgreSQL quedaría aislado en
  SQLAlchemy/Alembic.

---

## ADR-002 · Dinero en unidades menores y moneda configurable

**Estado:** Aceptada

**Contexto.** La tienda opera en Colombia (COP, sin centavos), pero el sistema debe permitir otras
monedas con 2 decimales sin errores de coma flotante.

**Decisión.** Guardar todos los importes como `INTEGER` en unidades menores (`price_cents`,
`total_cents`, etc.). `store_config` define `currency`, `currency_symbol`, `currency_decimals`
(0 o 2) y `locale`. Frontends y escritorio formatean con `Intl.NumberFormat` / helpers propios
(`formatMoney`), y el backend calcula todos los totales.

**Consecuencias.**
- (+) Aritmética exacta, auditoría simple y soporte multi-moneda.
- (−) Cada capa debe respetar `currency_decimals` al convertir entrada/salida (resuelto con
  `toMinorUnits`/`parse_money_to_cents` y probado).

---

## ADR-003 · El escritorio (PySide6) es el anfitrión del servidor

**Estado:** Aceptada

**Contexto.** Los clientes necesitan una URL estable en la LAN sin que el usuario final ejecute
comandos ni instale servidores. El personal necesita una app nativa que funcione incluso sin
navegador.

**Decisión.** PetFood Hub (PySide6) embebe la API con `uvicorn.Server` en un hilo demonio, escucha
en `0.0.0.0:8000` (configurable) y ofrece un panel de servidor: estado, URL local/LAN, QR, copia de
URL, registro de actividad, inicio/detención/reinicio y respaldos/restauración. El mismo proceso
sirve la SPA compilada en `/` y `/admin`.

**Consecuencias.**
- (+) Un solo instalador para el comerciante; despliegue trivial; funciona sin Internet.
- (−) Si el PC se apaga o el proceso se cierra, la tienda deja de responder. El puerto puede
  estar ocupado; al arrancar se detecta y se elige otro puerto libre, informándolo en la interfaz.

---

## ADR-004 · Autenticación: JWT corto + refresh tokens opacos revocables

**Estado:** Aceptada

**Contexto.** Múltiples clientes (web, Android, escritorio) necesitan sesiones seguras en una LAN
sin TLS donde el tráfico podría ser observado. Se requiere revocación administrativa inmediata.

**Decisión.**
- Contraseñas con **Argon2id** (`argon2-cffi`).
- Access token **JWT HS256** de 30 minutos con `sub`, `role`, `exp`, `iat`, `jti`.
- Refresh token **opaco** de 256 bits, almacenado como hash SHA-256 en `refresh_tokens`, con
  rotación en cada uso y detección de reutilización (revoca toda la familia).
- Logout, cambio de contraseña y desactivación de usuario revocan refresh tokens.
- Limitación de intentos de login por correo (5 fallos → bloqueo temporal, HTTP 429).

**Consecuencias.**
- (+) Robo de un access token tiene ventana corta; el administrador puede expulsar sesiones.
- (−) Sin TLS, los tokens podrían ser interceptados en la LAN; se acepta como riesgo documentado
  (ISO 27001) y se recomienda TLS en producción real.

---

## ADR-005 · Red local por HTTP sin TLS (riesgo aceptado)

**Estado:** Aceptada con salvedades

**Contexto.** Generar y distribuir certificados confiables para IPs dinámicas en LAN doméstica es
inviable para el alcance académico y para usuarios no técnicos; Android bloquea tráfico claro por
defecto.

**Decisión.** Operar sobre HTTP en una LAN privada de confianza. La app Android declara
`network_security_config` con `cleartextTrafficPermitted="true"` únicamente como excepción
documentada. No se exponen datos de tarjetas (no hay pasarela de pago). Se recomienda red Wi-Fi
propia sin invitados y firewall limitado a red privada.

**Consecuencias.**
- (+) Instalación inmediata en cualquier red; QR con URL LAN funciona sin configuración.
- (−) Confidencialidad e integridad del tráfico no están garantizadas criptográficamente;
  riesgo registrado con probabilidad baja/impacto medio en la matriz de ISO 27001.

---

## ADR-006 · Web estática servida por la API y CSP estricta

**Estado:** Aceptada

**Contexto.** Se necesita una tienda web moderna sin depender de CDNs ni de Internet. El mismo
backend debe servirla para simplificar el despliegue.

**Decisión.** React 19 + TypeScript + Vite 6 + Tailwind CSS v4, fuentes del sistema y todos los
recursos locales. `npm run build` copia `dist/` a `apps/api/petfood_api/static/web` (script
`postbuild`). FastAPI sirve `/assets/*` y hace fallback a `index.html` para rutas SPA
(`/admin`, `/tienda`, `/producto/:slug`), con `Content-Security-Policy` restrictiva
(`script-src 'self'; img-src 'self' data: blob:;` etc.).

**Consecuencias.**
- (+) Un solo origen evita CORS en producción; sin dependencias externas en tiempo de ejecución.
- (−) Cada cambio de UI exige recompilar la web y reconstruir el ejecutable.

---

## ADR-007 · Sin pasarela de pago real; pagos verificados por el personal

**Estado:** Aceptada

**Contexto.** Requisito explícito del cliente académico: no integrar pagos en línea.

**Decisión.** Métodos `CASH` (efectivo contra entrega/recogida) y `TRANSFER` (transferencia
bancaria verificada manualmente). Estados de pago `PENDING`, `PAID`, `REFUNDED`. Al entregar un
pedido se marca `PAID`; si un pedido pagado se cancela pasa a `REFUNDED`. El personal registra el
pago desde el panel.

**Consecuencias.**
- (+) Cero cumplimiento PCI, cero costos transaccionales, menos superficie de ataque.
- (−) La conciliación de transferencias es manual.

---

## ADR-008 · Empaquetado Windows con PyInstaller (onedir) + Inno Setup

**Estado:** Aceptada

**Contexto.** El comerciante necesita un instalador sencillo; el entorno de desarrollo usa `uv`
y un venv, pero el usuario final no debe instalar Python.

**Decisión.** PyInstaller 6 en modo **onedir** con `packaging/petfood_hub.spec` (incluye
`petfood_api/migrations`, `assets/seed_media` y `static/web` como datos, icono propio, sin consola).
Inno Setup 7 genera `PetFoodHub-Setup-1.0.0-windows-x64.exe` (requiere administrador, instala en
`C:\Program Files\PetFoodHub`, configura firewall/red, accesos directos y desinstalador). Se publica
además un ZIP portable que configura firewall/red con UAC en el primer arranque. Datos del usuario
en `%LOCALAPPDATA%\PetFood`.

**Consecuencias.**
- (+) Arranque más rápido que `onefile`; instalación/desinstalación verificadas; ~154 MB
  descomprimido (~51 MB instalador).
- (−) El binario debe regenerarse tras cambios en Python, web o datos semilla; no está firmado
  digitalmente (SmartScreen podría mostrar advertencia).

---

## ADR-009 · App Android nativa con Kotlin + Jetpack Compose y cliente OkHttp

**Estado:** Aceptada

**Contexto.** Se requiere app móvil para clientes con buena experiencia, bajo consumo y
compatibilidad amplia (Android 8+), sin framework híbrido.

**Decisión.** Kotlin 2.0.21, Jetpack Compose (Material 3, BOM 2024.12.01), Navigation Compose,
ViewModel + estado observable, OkHttp 4 + `org.json` (sin Retrofit/serialización por plugin),
Coil para imágenes. `compileSdk/targetSdk 35`, `minSdk 26`. La URL del servidor se configura en
la app y se persiste en `SharedPreferences`; renovación automática de tokens ante 401.

**Consecuencias.**
- (+) APK pequeño (~10,6 MB), sin dependencias de Google Play Services, funciona en LAN.
- (−) Sin escáner QR integrado (se ingresa la URL manualmente) y sin notificaciones push; el APK
  entregado es de depuración.

---

## ADR-010 · Pruebas y evidencias como código

**Estado:** Aceptada

**Contexto.** El proyecto evalúa calidad de software; las métricas deben ser reproducibles y
trazables, no capturas aisladas.

**Decisión.** Todo el aseguramiento de calidad se automatiza: `pytest` (API + escritorio con
`pytest-qt`), `vitest`, pruebas JVM, `ruff`, `eslint`, `bandit`, `pip-audit`, `radon`, `locust`,
`scripts/quality.ps1` y `scripts/capture_desktop_screens.py`. Las salidas se versionan en `qa/` y
`docs/evidencias/`.

**Consecuencias.**
- (+) Resultados repetibles por cualquier evaluador con un comando; la batería de calidad puede
  fallar ante regresiones.
- (−) Los reportes HTML/CSV incrementan el tamaño del repositorio (se excluyen artefactos pesados
  de compilación y `node_modules`).

---

## ADR-011 · Datos de demostración por defecto en bases nuevas

**Estado:** Aceptada

**Contexto.** Un evaluador que instala PetFood Hub o levanta la API por primera vez necesita ver el
sistema «en funcionamiento» (tablero con ventas, pedidos en distintos estados, clientes,
inventario y auditoría) sin tener que crear manualmente decenas de registros. Una tienda real,
en cambio, no debe recibir datos ficticios.

**Decisión.** La configuración `seed_demo_data` es `True` por defecto. Al inicializar una base sin
clientes ni pedidos, `petfood_api/demo.py` crea 3 clientes con dirección y favoritos, 1 empleado,
11 pedidos repartidos en los últimos 6 días y en todos los estados (incluido un reembolso),
movimientos de inventario y registros de auditoría. La siembra reutiliza los servicios reales de
pedidos y luego ajusta fechas para el gráfico semanal; es idempotente y se omite si ya existe
actividad. Puede desactivarse con `PETFOOD_SEED_DEMO_DATA=false` (API) o desmarcando la casilla
«Incluir datos de demostración» del asistente (escritorio, persistida en `desktop.json`). Las
pruebas automatizadas usan `seed_demo_data=False` para partir de bases limpias.

**Consecuencias.**
- (+) El instalador y la API muestran un sistema poblado y coherente desde el primer arranque;
  el evaluador puede iniciar sesión como cliente o empleado demo sin crear datos.
- (+) No contamina tiendas reales: solo aplica a bases sin clientes ni pedidos y es fácil de
  desactivar; el administrador siempre se crea en el asistente (sin credenciales por defecto).
- (−) Si un comerciante usa los datos demo en producción, las cuentas demo tienen contraseñas
  conocidas; se documenta desactivarlas o iniciar sin datos demo (riesgo R-18 de ISO 27001).
