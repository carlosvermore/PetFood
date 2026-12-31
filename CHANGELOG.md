# Bitácora de cambios (Changelog)

Todas las fechas están en formato ISO 8601 (UTC). El proyecto sigue una adaptación de
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y Versionado Semántico.

## [Sin publicar]

### Añadido

- Script `scripts/configurar_firewall.ps1`: detecta el puerto en `desktop.json`, muestra los
  perfiles de red activos, intenta activar `AllowLocalFirewallRules` y, si el perfil sigue
  ignorando las reglas locales, cambia la red activa a perfil Privado; crea (o reemplaza) la regla
  de entrada TCP de PetFood Hub para todos los perfiles, o asociada a `PetFoodHub.exe` con
  `-ProgramPath`, y admite salida JSON para ejecuciones elevadas.
- Configuración automática antes de iniciar el servidor: el instalador (ahora con permisos de
  administrador en `C:\Program Files\PetFoodHub`) ejecuta el script durante la instalación y el
  ejecutable portable lo ejecuta en el primer arranque con UAC si hace falta; ambos verifican el
  resultado antes de arrancar el servidor.
- Diagnóstico de acceso LAN en la página **Servidor** de PetFood Hub: avisa si la red está en
  perfil Público, si Windows ignora las reglas locales (`AllowLocalFirewallRules=False`) o si no
  existe una regla de entrada para el ejecutable/puerto, y permite copiar el comando de firewall
  o de corrección al portapapeles.

### Corregido

- Documentación de firewall en README, `release/README.md` y guías de escritorio/móvil: contempla
  redes Wi-Fi clasificadas como Públicas y aclara que las reglas de `python.exe` no cubren al
  ejecutable empaquetado `PetFoodHub.exe`.

## [1.0.0] - 2026-12-28

Primera versión entregable del sistema **PetFood** para la asignatura de Calidad de Software.
Incluye el sistema completo (tienda + administración), documentación académica, pruebas,
métricas, instaladores y automatización de calidad.

### Añadido

- **API REST (`apps/api`)**: FastAPI 0.170 + SQLAlchemy 2.1 + Alembic + SQLite en modo WAL.
  - Autenticación con contraseñas Argon2id, JWT de acceso de vida corta, refresh tokens opacos
    hasheados y revocables, limitación de intentos de login (`429 Too Many Requests`).
  - Roles `ADMIN`, `STAFF` y `CUSTOMER` con verificación de propiedad de recursos.
  - Catálogo público con búsqueda insensible a mayúsculas y tildes (`petfood_fold`), paginación,
    filtros por categoría, ofertas y destacados.
  - Carrito/checkout sin pasarela real: pedidos con `client_order_id` idempotente, entrega a
    domicilio o recogida en tienda, pago en efectivo o transferencia.
  - Máquina de estados de pedidos (`PENDING → CONFIRMED → PREPARING → READY →
    OUT_FOR_DELIVERY → DELIVERED`, con `CANCELLED`), devolución de stock al cancelar y paso a
    `REFUNDED` si el pedido ya estaba pagado.
  - Administración de categorías, productos, imágenes (redimensionadas a 1200 px), inventario con
    movimientos trazables, clientes, usuarios internos, configuración de la tienda, reporte CSV de
    ventas y bitácora de auditoría.
  - Datos semilla: 5 categorías, 10 productos, imágenes locales y configuración en COP sin decimales.
  - Datos de demostración activados por defecto en bases nuevas (`seed_demo_data=True`,
    desactivable con `PETFOOD_SEED_DEMO_DATA=false`): 3 clientes con dirección y favoritos,
    1 empleado, 11 pedidos repartidos en los últimos 6 días y en todos los estados, un reembolso,
    movimientos de inventario y bitácora de auditoría. La siembra es idempotente y solo ocurre si
    no existen clientes ni pedidos.
  - Servido de la web compilada (SPA) y de los medios desde la misma URL; OpenAPI/Swagger local.
- **Aplicación de escritorio (`apps/desktop`, PySide6)**: PetFood Hub.
  - Asistente de primera ejecución para crear la tienda y el administrador inicial, con casilla
    «Incluir datos de demostración» marcada por defecto (configurable en `desktop.json`).
  - Servidor API embebido (uvicorn en hilo) con inicio/detención/reinicio, dirección LAN, código QR,
    copia de URL, apertura de la tienda web y registro de actividad.
  - Respaldos ZIP (base SQLite + medios) con verificación de integridad, restauración transaccional
    y copia previa automática.
  - Panel administrativo nativo: tablero, pedidos, productos (con carga de imagen), categorías,
    inventario, clientes, usuarios, reportes CSV, configuración y auditoría.
  - Tema visual propio (verde azulado, crema, acentos naranja) y pruebas de interfaz con pytest-qt.
- **Web (`apps/web`, React 19 + TypeScript + Vite 6 + Tailwind CSS v4)**.
  - Tienda: inicio, catálogo con filtros/búsqueda/paginación, detalle de producto, carrito
    persistente, checkout, login/registro, cuenta (perfil, pedidos, direcciones, favoritos).
  - Administración: tablero con gráfico de ventas, bandeja de pedidos con detalle y acciones,
    productos, categorías, inventario, clientes, usuarios, reportes, configuración y auditoría.
  - Accesibilidad básica (etiquetas, roles, foco visible), diseño responsive y estados vacíos/error.
  - Pruebas con Vitest + Testing Library y lint con ESLint.
- **App Android (`apps/mobile`, Kotlin + Jetpack Compose)**.
  - Conexión configurable al servidor local (URL LAN), catálogo, búsqueda y filtros, detalle con
    favoritos, carrito, checkout, direcciones, pedidos con seguimiento y cancelación, cuenta.
  - Cliente HTTP OkHttp con renovación de tokens y manejo de errores en español.
  - Pruebas unitarias JVM para formato de moneda, normalización de URL y máquina de estados.
- **Calidad y documentación**.
  - 113 pruebas automatizadas (39 API + 45 escritorio + 23 web + 6 Android) con cobertura
    combinada del 88 %.
  - 23 pruebas web y pruebas unitarias Android; análisis estático con Ruff, ESLint, Bandit y Radon.
  - Prueba de carga con Locust (20 usuarios, 306 solicitudes, 0 fallos) y auditoría de dependencias
    con pip-audit.
  - Prueba funcional E2E en vivo (`scripts/qa_e2e.py`): 154 verificaciones sobre servidor real
    temporal (web compilada, catálogo, autenticación, pedidos, administración y respaldo/restauración)
    con evidencia en `qa/qa-funcional-e2e.txt`.
  - Informe del proyecto, requisitos, UML, ADR, mapeo ISO 9001/27001/25010/29119, plan de pruebas,
    métricas, guion de video y bitácora.
  - Versión Word del informe (`docs/informe/PetFood_Informe.docx`) con Arial 12, interlineado 1,5,
    márgenes de 2,54 cm, portada, títulos jerárquicos, figuras centradas con pie, tabla de contenido
    paginada y referencias con hipervínculos; se genera con `scripts/build_informe_docx.py` y se valida
    automáticamente (PDF no incluido).
  - Script `scripts/quality.ps1` para ejecutar la batería completa de calidad.
  - Guía de puesta en funcionamiento en el `README.md` raíz (instalación para usuario final con
    instalador, asistente, credenciales, APK, firewall, respaldos y verificación rápida; ejecución
    desde el código fuente paso a paso; solución de problemas) y `README.md` propio en cada app
    (`apps/api`, `apps/desktop`, `apps/web` y `apps/mobile`).
- **Empaquetado**: ejecutable portable `PetFoodHub.exe` (PyInstaller), ZIP portable e instalador
  Windows `PetFoodHub-Setup-1.0.0-windows-x64.exe` (Inno Setup) con verificación de instalación,
  ejecución y desinstalación.

### Corregido

- El historial de un pedido no se recargaba tras una transición de estado o cancelación en la misma
  sesión SQLAlchemy (se expira la relación antes de responder).
- Los filtros booleanos `low_stock`, `on_sale` y `featured` ignoraban el valor `false`.
- El slug y la ruta de imagen del producto de aves tenían una inconsistencia ortográfica que
  producía una imagen 404; se corrigió a `mezcla-aves-cantoras-500g`.
- La búsqueda de caracteres especiales y tildes en productos, clientes, usuarios y pedidos se
  unificó mediante la función SQLite `petfood_fold`.
- El ajuste de inventario usaba `assert` para una condición de tiempo de ejecución; ahora devuelve
  un error de dominio controlado.
- Las etiquetas de estado de la tabla de escritorio se superponían al texto del ítem; se corrigió
  el renderizado y el ancho de columna.
- Dependencia Pillow actualizada a 13.0.0 tras la auditoría de vulnerabilidades (ver riesgo residual
  en `docs/iso/iso-27001.md`).
- `python -m petfood_desktop --help` fallaba al formatear la ayuda porque `%LOCALAPPDATA%` no estaba
  escapado para `argparse`; ahora la opción `--data-dir` se muestra correctamente.
- El servidor embebido no iniciaba al abrir PetFood Hub con doble clic (ejecutable sin consola):
  `uvicorn.Config` fallaba al crear su formatter porque `sys.stdout`/`sys.stderr` son `None`, y la
  excepción quedaba silenciada en el slot de Qt. Ahora el servidor usa la configuración de logs
  propia de PetFood, se normalizan los flujos ausentes, los errores de arranque se registran en
  `petfood.log` y en la interfaz, y se añadió una prueba de regresión sin consola.
- Las tablas del escritorio se veían vacías hasta seleccionar una fila cuando Windows estaba en modo
  oscuro: las celdas heredaban texto blanco de la paleta del sistema sobre fondos blancos del tema.
  Ahora la aplicación fija una paleta clara explícita y los colores de texto de tablas, desplegables,
  menús y barras de progreso; se añadió una prueba de renderizado con paleta oscura simulada.
- La barra lateral distingue mejor los títulos de sección (`CATÁLOGO`, `ADMINISTRACIÓN`) de los
  botones de navegación: etiquetas más pequeñas y atenuadas, separadores entre grupos, sin foco ni
  eventos de ratón, para que no parezcan controles clicables.

### Seguridad

- Cabeceras de seguridad (CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy`) en todas las respuestas.
- Validación estricta de archivos subidos (tipo, tamaño máximo 2 MB, 25 megapíxeles, recodificación
  a JPEG) y prevención de path traversal en medios.
- Pruebas de autenticación, autorización, expiración/revocación de tokens y limitación de intentos.

### Limitaciones conocidas

- La API se sirve por HTTP en la red local (sin TLS); el riesgo se documenta y acepta para el
  alcance académico en una LAN de confianza.
- No se integra pasarela de pagos real ni envío de correos/SMS; los pagos se confirman manualmente.
- SQLite WAL está dimensionado para una tienda pequeña (decenas de usuarios concurrentes).
- La app Android se distribuye como APK de depuración firmado con la clave de depuración de Android
  (no se publica en Play Store).
- Pillow 13.0.0 reporta `CVE-2026-137940` (ImageMath) sin parche disponible; PetFood no utiliza
  `ImageMath` y recodifica todas las imágenes a JPEG, por lo que el riesgo residual es bajo.
