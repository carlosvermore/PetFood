# Plan de pruebas — PetFood 1.0.0

**Proyecto:** PetFood · **Versión evaluada:** 1.0.0 · **Fecha de ejecución final:** 2026-12-28
**Estándares de referencia:** ISO/IEC/IEEE 29119-1/-3, ISO/IEC 25010, ISO 9001 · **Responsable:**
equipo de calidad del proyecto.

## 1. Objetivo y alcance

Verificar que el sistema PetFood cumple los requisitos funcionales (`RF-01` a `RF-39`) y no
funcionales (`RNF-01` a `RNF-16`) de [`docs/requisitos.md`](../requisitos.md), detectar defectos
antes de la entrega y producir evidencia objetiva y reproducible.

**En alcance:** API REST, base SQLite/migraciones, aplicación de escritorio PetFood Hub (incluido
servidor embebido y respaldos), web de tienda y administración, app Android, instalador Windows y
APK. **Fuera de alcance:** pruebas con usuarios reales masivas, pasarelas de pago, penetración
externa con herramientas especializadas (ZAP/Burp), publicación en Play Store y pruebas en iOS.

## 2. Estrategia

Se aplica un enfoque **por niveles y basado en riesgos**: se priorizan pedidos, stock,
autenticación, respaldo/restauración y la consistencia entre escritorio/web/móvil.

| Nivel | Herramientas | Qué valida | Evidencia |
|---|---|---|---|
| Estático | Ruff, ESLint, `tsc`, Bandit, Radon, lint Android | Estilo, tipos, seguridad, complejidad | `qa/radon-cc.txt`, `qa/radon-mi.txt`, `qa/bandit-report.txt`, `qa/mobile-lint-results.txt`, `qa/web-lint.txt` |
| Unitario | Vitest, JUnit 4 | Formato de moneda/fechas, cliente API, carrito, login, normalización de URL, estados | `qa/web-tests.txt`, `qa/mobile-unit-tests.xml` |
| Integración | pytest + TestClient (SQLite real temporal) | Contratos, reglas de negocio, RBAC, idempotencia, concurrencia funcional, CSV, auditoría | `qa/pytest-report.html`, `qa/coverage/` |
| Interfaz escritorio | pytest-qt (offscreen) + API real | Asistente, login, servidor, QR, respaldos/restauración, diálogos y 10 páginas | `qa/pytest-report.html`, `docs/evidencias/desktop/*.png` |
| Carga | Locust | Latencia y errores con 20 usuarios concurrentes | `qa/locust-report.html`, `qa/locust_stats.csv` |
| Seguridad de dependencias | pip-audit | Vulnerabilidades conocidas | `qa/pip-audit.txt` |
| Empaquetado / aceptación | Scripts + verificación manual | Instalador, ejecutable portable, APK | `release/README.md`, `qa/mobile-apk-info.txt` |

**Técnicas:** partición de equivalencia, valores límite, transición de estados, tablas de decisión,
escenarios de caso de uso, conjetura de errores y cobertura de ramas.

## 3. Entorno y datos

- Windows 11 x64; Python 3.12.16 (`uv`), Node.js 26.15.1/npm 11.21.3, JDK 17.0.21, Android SDK 35
  (build-tools 35.0.0, plataforma android-35), Gradle 8.11.1 (wrapper incluido), Inno Setup 7.1.1.
- Cada prueba de Python usa un directorio temporal propio con base migrada y datos semilla; el
  servidor de pruebas escucha en `127.0.0.1` en un puerto libre; Qt se ejecuta con
  `QT_QPA_PLATFORM=offscreen`.
- Datos semilla: 5 categorías, 10 productos con imágenes locales, tienda «PetFood» en COP sin
  decimales, envío `$ 5.000`; cliente/administrador creados por prueba.

## 4. Criterios de entrada, salida y suspensión

- **Entrada:** dependencias instaladas (`uv sync`, `npm install`), código compilable, entorno
  disponible.
- **Salida:** 100 % de pruebas críticas aprobadas, 0 fallos en la corrida final, cobertura ≥ 80 %
  (obtenido 88 %), 0 hallazgos de seguridad corregibles, p95 < 300 ms en carga, artefactos
  verificados.
- **Suspensión:** fallo bloqueante de infraestructura (p. ej. SDK no disponible) que impida
  ejecutar un nivel; se documenta y se repite al restaurar el entorno.

## 5. Cronograma de ejecución

| Momento | Actividad |
|---|---|
| Durante el desarrollo | Análisis estático y pruebas unitarias tras cada cambio; integración continua local con `scripts/quality.ps1`. |
| Antes de congelar | Suite completa Python/Web/Android; corrección de defectos; prueba de carga. |
| Congelación | Reconstrucción de web, ejecutable, instalador y APK desde el código final; checksums. |
| Aceptación | Instalación silenciosa del `.exe`, arranque del servidor empaquetado, health-check, login, descarga CSV y desinstalación; verificación del APK. |
| Cierre | Generación de reportes HTML/CSV/JSON, capturas de escritorio y actualización de documentos. |

## 6. Casos de prueba

### 6.1 API REST — integración (pytest)

Archivos: `apps/api/tests/test_health_catalog.py` (8), `test_auth.py` (7), `test_orders.py` (10),
`test_customer.py` (3), `test_admin_catalog.py` (6), `test_demo_data.py` (5). Total: **39**.

| ID | Objetivo | Datos / pasos | Resultado esperado | RF | Estado |
|---|---|---|---|---|---|
| TC-API-01 | Salud y metadatos | `GET /api/v1/health` | 200 `{status: ok, app, version, time}` | — | Aprobado |
| TC-API-02 | Catálogo público paginado y ordenado | `GET /products?page=1&page_size=4&sort=price_asc` | 4 ítems, `total=10`, `pages=3`, orden ascendente | RF-01, RF-03 | Aprobado |
| TC-API-03 | Búsqueda sin mayúsculas/tildes | `q=aves cantoras`, `q=AVES CANTORAS`, `q=premio` | Mismo resultado; encuentra «Mezcla para Aves Cantoras» | RF-02 | Aprobado |
| TC-API-04 | Filtros combinados y booleanos falsos | `category=perros`, `on_sale=true`, `on_sale=false`, `featured=true`, `low_stock=true` | Cada filtro devuelve el subconjunto correcto; `false` no se ignora | RF-03 | Aprobado |
| TC-API-05 | Detalle por slug o id numérico | `GET /products/mezcla-aves-cantoras-500g`, `GET /products/1` | 200 con categoría, precio y stock; inexistente → 404 | RF-01, RF-04 | Aprobado |
| TC-API-06 | Configuración pública | `GET /settings/public` | 200; moneda COP, 0 decimales, envío 5000 | RF-05 | Aprobado |
| TC-API-07 | Registro válido y correo duplicado | `POST /auth/register` dos veces con el mismo correo | 201 con tokens; segundo intento 409 | RF-06 | Aprobado |
| TC-API-08 | Contraseña débil y validación por campo | `password=corta`, correo inválido | 422 con `details[{field,message}]` | RF-06, RN-12 | Aprobado |
| TC-API-09 | Login correcto e incorrecto | Credenciales válidas / contraseña errada | 200 con JWT+refresh / 401 genérico | RF-07 | Aprobado |
| TC-API-10 | Bloqueo por intentos fallidos | 5 logins fallidos consecutivos y sexto intento | 429 con `Retry-After`; el bloqueo expira | RF-08 | Aprobado |
| TC-API-11 | Renovación y rotación de refresh | `/auth/refresh` con token válido; reutilizar el anterior | Nuevos tokens; reutilización detectada → 401 y revocación | RF-07, RN-13 | Aprobado |
| TC-API-12 | Logout revoca refresh | `/auth/logout` y luego `/auth/refresh` | 204 y luego 401 | RF-07 | Aprobado |
| TC-API-13 | Perfil y cambio de contraseña | `PATCH /auth/me`, `POST /auth/change-password` | Datos actualizados; login con clave nueva; clave anterior rechazada | RF-09 | Aprobado |
| TC-API-14 | Direcciones propias y principal única | Crear 2 direcciones, marcar principal, acceder a dirección ajena | Solo una principal; ajena → 404; CRUD correcto | RF-10, RN-08 | Aprobado |
| TC-API-15 | Favoritos idempotentes | POST/DELETE `/favorites/{id}` repetidos | 204; lista coherente; producto inexistente 404 | RF-11 | Aprobado |
| TC-API-16 | Crear pedido a domicilio | Carrito + dirección + notas | 201, código `PF-AAAA-NNNNNN`, stock descontado, historial inicial, total = subtotal + envío | RF-13, RF-14 | Aprobado |
| TC-API-17 | Crear pedido de recogida | `fulfillment_type=PICKUP` | Sin envío; estado PENDING | RF-13, RF-14 | Aprobado |
| TC-API-18 | Idempotencia | Reenviar mismo `client_order_id` | Devuelve el mismo pedido; stock descontado una sola vez | RF-15, RN-11 | Aprobado |
| TC-API-19 | Stock insuficiente | Cantidad mayor al stock | 409 con detalle; sin pedido ni descuento parcial | RF-16, RN-03 | Aprobado |
| TC-API-20 | Transiciones válidas de domicilio | PENDING→CONFIRMED→PREPARING→READY→OUT_FOR_DELIVERY→DELIVERED | 200 en cada paso; pago PAID al entregar; historial actualizado | RF-18, RF-19, RN-04, RN-06 | Aprobado |
| TC-API-21 | Transiciones válidas de recogida | READY→DELIVERED | 200; no permite OUT_FOR_DELIVERY | RF-18, RN-04 | Aprobado |
| TC-API-22 | Transición inválida | PENDING→DELIVERED; estado terminal | 409 con mensaje | RF-18 | Aprobado |
| TC-API-23 | Cancelación por cliente | Cliente cancela PENDING; intenta cancelar CONFIRMED | 200 repone stock; segundo intento 409; pedido ajeno 404 | RF-17, RN-05 | Aprobado |
| TC-API-24 | Cancelación por personal y reembolso | Cancelar pedido pagado desde CONFIRMED/READY | Stock repuesto, movimientos `ORDER_CANCELLED`, pago `REFUNDED` | RF-18, RF-20, RN-05 | Aprobado |
| TC-API-25 | Pedido pagado pendiente de entrega | Registrar pago en CONFIRMED | `payment_status=PAID`; auditoría `order.payment_marked_paid` | RF-19 | Aprobado |
| TC-API-26 | Historial de mis pedidos | `GET /orders`, `GET /orders/{id}` | Solo pedidos propios, ordenados del más reciente | RF-17 | Aprobado |
| TC-API-27 | Aislamiento por rol | STAFF en `/admin/settings`, `/admin/users`, `/admin/audit-logs`; cliente en `/admin/*` | 403 / 401 | RF-27, RNF-07 | Aprobado |
| TC-API-28 | CRUD de categorías | Crear, editar slug único, eliminar con y sin productos | 201/200/409/204; slug duplicado se sufija | RF-23 | Aprobado |
| TC-API-29 | CRUD de productos y validaciones | Precio 0, precio anterior ≤ actual, categoría inexistente, eliminar con pedidos | 422/400/404; si tiene pedidos queda inactivo | RF-21 | Aprobado |
| TC-API-30 | Imagen de producto | Subir PNG/JPG/WebP, archivo de texto, archivo > 2 MB | Imagen → URL `/media/uploads/...` 200; inválidos → 400 | RF-22 | Aprobado |
| TC-API-31 | Ajuste de inventario | +10, −5, salida mayor al stock | Movimientos con `stock_after`; negativo → 409 | RF-24, RF-25 | Aprobado |
| TC-API-32 | Usuarios internos | Crear STAFF, cambiar rol/contraseña, desactivar, intentar degradar al último admin | Revocación de sesiones; 400 al protegerse a sí mismo o al último admin | RF-27, RN-10 | Aprobado |
| TC-API-33 | Configuración de tienda | PUT válido; sin canales de entrega; moneda inválida | 200 y reflejo en `/settings/public`; 422 en inválidos | RF-28 | Aprobado |
| TC-API-34 | Tablero, CSV y auditoría | Crear/pagar pedidos, `GET /admin/dashboard`, `GET /admin/reports/sales.csv`, `GET /admin/audit-logs` | KPIs coherentes; CSV UTF-8 con BOM y pedidos; auditoría con acciones | RF-29 a RF-31 | Aprobado |
| TC-API-35 | Datos demo por defecto en base nueva | `seed_demo_data=True` (valor por defecto); iniciar app y consultar catálogo, login demo, tablero, pedidos, clientes, auditoría y movimientos | 3 clientes, 1 empleado y 11 pedidos; stock final coherente (p1=32, p4=5); tablero: 5 abiertos, ventas hoy 102 700, 30 días 468 700; un reembolso; historial de 6 eventos; Laura con 4 pedidos y 143 600 pagados | Demo / RF-31 | Aprobado |
| TC-API-36 | Idempotencia de datos demo | Reiniciar la app con la misma base | No duplica pedidos (11), clientes (3) ni descuenta stock otra vez (p1=32) | Demo | Aprobado |
| TC-API-37 | No contaminar tienda con actividad real | Crear un cliente real con `seed_demo_data=False`; reiniciar con `seed_demo_data=True` | No se insertan datos demo; el cliente demo no puede iniciar sesión; se conserva 1 cliente y 0 pedidos | Demo | Aprobado |
| TC-API-38 | Desactivar datos demo | `seed_demo_data=False` | 0 clientes, 0 pedidos, stock original (p1=24) | Demo | Aprobado |

### 6.2 Aplicación de escritorio — interfaz (pytest-qt)

Archivos: `test_ui_shell.py` (8), `test_ui_pages.py` (10). Total: **18 pruebas de UI** (más 27
pruebas de lógica/cliente/servidor/respaldos descritas en la sección 6.3).

| ID | Objetivo | Acción | Resultado esperado | RF | Estado |
|---|---|---|---|---|---|
| TC-UI-01 | Validación del asistente inicial | Enviar vacío/errores; contraseñas distintas; datos válidos; casilla de datos demo | Errores por campo; no avanza; casilla «Incluir datos de demostración» marcada por defecto; al corregir crea admin y tienda | RF-32 | Aprobado |
| TC-UI-02 | Login del personal | Vacío, credenciales malas, credenciales buenas | Mensajes de error; emite `logged_in`; sesión autenticada | RF-35 | Aprobado |
| TC-UI-03 | Control del servidor | Iniciar, respaldar, alterar BD, restaurar, detener | Estado y botones coherentes; respaldo restaura datos; log visible | RF-33, RF-34, RF-36 | Aprobado |
| TC-UI-04 | Puerto ocupado | Ocupar el puerto y pulsar Iniciar | Mensaje de error claro; servidor sigue detenido | RF-33 | Aprobado |
| TC-UI-05 | Navegación y sesión en ventana principal | Intentar Pedidos sin sesión, iniciar sesión, tablero, pedidos, config, productos, logout | Redirección al login; páginas cargan datos reales; logout limpia sesión | RF-35, RNF-07 | Aprobado |
| TC-UI-06 | Restricciones de rol | Iniciar como STAFF | Usuarios/Configuración/Auditoría ocultas; navegación forzada bloqueada | RF-35, RN | Aprobado |
| TC-UI-07 | Pérdida de sesión y restauración | Token inválido; restaurar respaldo | Vuelve al login con aviso; sesión limpiada | RF-34, RNF-07 | Aprobado |
| TC-UI-08 | Pedidos: filtros, detalle y acciones | Buscar, filtrar, confirmar con nota, preparar, entregar, pagar, cancelar | Estados y botones correctos; historial y pago actualizados; error 409 visible | RF-18 a RF-20 | Aprobado |
| TC-UI-09 | Productos: filtros y diálogo | Buscar, filtrar, validar, crear, editar con imagen, eliminar | Filtros correctos; imagen subida 200; producto creado/eliminado | RF-21, RF-22 | Aprobado |
| TC-UI-10 | Inventario | Entrada +3, salida excesiva, selección de fila | Éxito con movimiento; error 409; stock actualizado | RF-24, RF-25 | Aprobado |
| TC-UI-11 | Configuración | Validaciones, vista previa de moneda, guardado, STAFF 403 | Errores visibles; señal de guardado; `/settings/public` actualizado | RF-28 | Aprobado |
| TC-UI-12 | Categorías y usuarios | Crear/ocultar/eliminar; crear empleado; login; desactivar | Validaciones; 409 con productos; login STAFF; cuenta desactivada 403 | RF-23, RF-27 | Aprobado |
| TC-UI-13 | Reportes y auditoría | Presets de fechas, rango inválido, descarga CSV, filtros de auditoría | Archivo CSV con BOM y pedido; error de rango; filtros funcionan | RF-29, RF-30 | Aprobado |
| TC-UI-14 | Tablero y clientes | Ver KPIs tras pedido y pago; buscar clientes | KPIs y gráfico se actualizan; búsqueda filtra | RF-26, RF-31 | Aprobado |
| TC-UI-15 | Primer inicio del instalador con datos demo | Crear administrador en base nueva; iniciar API con `seed_demo_data=True`; iniciar sesión; reiniciar | Tablero con 11 pedidos, 5 abiertos, 3 clientes, stock bajo 1 y ventas de hoy 102 700; Laura inicia sesión y ve 4 pedidos; tras reiniciar siguen siendo 11 | Demo, RF-32 | Aprobado |

### 6.3 Lógica, infraestructura y respaldos (Python)

| ID | Archivo / prueba | Qué valida | Estado |
|---|---|---|---|
| TC-LOG-01 | `test_config_and_formatting.py` (9) | Preferencias, puertos, URLs LAN, QR PNG, formato/parseo de moneda, fechas, transiciones | Aprobado |
| TC-LOG-02 | `test_bootstrap_and_backups.py` (7) | Estado inicial, validación y creación del primer admin, respaldo ZIP, verificación, restauración, path traversal, idempotencia del seed | Aprobado |
| TC-LOG-03 | `test_api_client_and_server.py::test_login/401/errors/download/upload/logout` (6) | Cliente httpx: tokens, reintento 401, errores por campo, descarga CSV, multipart, bloqueo del servidor | Aprobado |
| TC-LOG-04 | `test_api_client_and_server.py` (servidor y primer inicio, 5) | Arranque real de uvicorn, health, SPA, puerto ocupado, reinicio, flujo de pedido y CSV, y primer inicio con datos de demostración | Aprobado |
| TC-LOG-05 | `test_ui_pages.py::test_prepare_runtime_*` (2) | Selección de puerto libre y creación de `desktop.json` | Aprobado |

### 6.4 Web (Vitest + ESLint + build)

| ID | Archivo / prueba | Qué valida | RF | Estado |
|---|---|---|---|---|
| TC-WEB-01 | `format.test.ts` (12) | Formato COP/USD, unidades menores, transiciones, búsqueda normalizada | RF-01, RF-18 | Aprobado |
| TC-WEB-02 | `api.test.ts` (5) | Errores por campo, error de red, renovación 401, sesión expirada, descarga CSV | RF-07, RF-29 | Aprobado |
| TC-WEB-03 | `CartContext.test.tsx` (4) | Agregar, límite por stock, persistencia en `localStorage`, restauración | RF-12 | Aprobado |
| TC-WEB-04 | `Login.test.tsx` (2) | Error de credenciales y redirección de administrador al panel | RF-07, RF-35 | Aprobado |
| TC-WEB-05 | `eslint .`, `tsc --noEmit`, `vite build` | 0 errores de lint/tipos; bundle generado y copiado a la API | RNF-03, RNF-09 | Aprobado |

### 6.5 App Android

| ID | Prueba | Qué valida | RF | Estado |
|---|---|---|---|---|
| TC-MOV-01 | `FormattingTest.formatMoneyCopWithoutDecimals` | Formato COP sin decimales y negativos | RF-13, RN-01 | Aprobado |
| TC-MOV-02 | `FormattingTest.formatMoneyWithTwoDecimals` | Moneda con 2 decimales | RN-01 | Aprobado |
| TC-MOV-03 | `normalizeBaseUrlAccepts…` / `Rejects…` | Normalización y rechazo de URLs LAN | RF-37 | Aprobado |
| TC-MOV-04 | `orderLabelsAndTimeline…` | Etiquetas y línea de tiempo de estados | RF-38, RN-04 | Aprobado |
| TC-MOV-05 | `formatDateIsTolerant` | Fechas nulas/ISO | RF-38 | Aprobado |
| TC-MOV-06 | `gradlew assembleDebug` + `lintDebug` + `aapt dump badging` | APK compila, 0 errores de lint, metadatos correctos (minSdk 26, targetSdk 35) | RF-38, RNF-12 | Aprobado |

> La interfaz Jetpack Compose no cuenta con pruebas instrumentadas en emulador (no había emulador
> ni aceleración disponibles en el entorno de compilación); se verificó compilación, lint, APK y
> revisión de código. Queda como trabajo futuro (Compose UI Test / Espresso).

### 6.6 Carga, seguridad y aceptación

| ID | Prueba | Configuración | Resultado | Estado |
|---|---|---|---|---|
| TC-CARGA-01 | Locust `qa/locustfile.py` | 20 usuarios (16 catálogo, 4 compradores), spawn 5/s, 30 s | 306 solicitudes, 0 fallos, 11,8 req/s, p50 22 ms, p95 110 ms, p99 190 ms, máx. 430 ms (registro Argon2id) | Aprobado |
| TC-SEG-01 | Bandit | `-r apps/api/petfood_api apps/desktop/petfood_desktop` | 0 hallazgos (9 628 líneas) | Aprobado |
| TC-SEG-02 | pip-audit | Entorno completo `uv` | 0 vulnerabilidades corregibles; 1 residual Pillow `CVE-2026-137940` no explotable (sin `ImageMath`, recodificación JPEG) | Aprobado con salvedad |
| TC-SEG-03 | Revisión de cabeceras | `GET /` y respuestas API | CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` presentes | Aprobado |
| TC-ACE-01 | Instalador Windows | Instalación silenciosa → ejecutar `PetFoodHub.exe` → health/login/CSV → desinstalar | Instala en carpeta indicada, servidor responde, 10 productos, login ADMIN, CSV, desinstalación elimina archivos | Aprobado |
| TC-ACE-02 | ZIP portable | Descomprimir y abrir `PetFoodHub.exe` | Igual comportamiento que el instalador | Aprobado |
| TC-ACE-03 | APK | `aapt dump badging` | `com.petfood.app` v1.0.0, minSdk 26, targetSdk 35, permisos INTERNET y ACCESS_NETWORK_STATE | Aprobado |
| TC-E2E-01 | Prueba funcional E2E en vivo (`scripts/qa_e2e.py`) | Servidor real temporal + HTTP: bloques A–H | **154 verificaciones, 0 fallidas** (servicio, web, catálogo, auth, direcciones/favoritos, pedidos, admin/inventario, usuarios/config/CSV/auditoría, respaldo/restauración) | Aprobado |

### 6.7 Prueba funcional E2E en vivo (complemento de aceptación)

`scripts/qa_e2e.py` levanta una instancia real temporal (base migrada, datos semilla, API embebida
en un puerto libre) y recorre por HTTP los flujos completos del sistema, incluyendo la web
compilada, los medios, las reglas de negocio y la restauración de un respaldo con reinicio del
servidor. Resultado de la última ejecución: **154 verificaciones OK, 0 fallidas**
(`qa/qa-funcional-e2e.txt`). Bloques cubiertos:

| Bloque | Qué verifica |
|---|---|
| A. Servicio y web | `/health`, SPA en `/` y rutas profundas, bundle JS/CSS, CSP y cabeceras, 404 JSON de API, medios semilla, configuración pública |
| B. Catálogo | Paginación/orden, imágenes 200, búsqueda sin mayúsculas/tildes (incluida errata «cantoras»), filtros `category`, `on_sale`, `featured`, detalle por slug/id y 404 |
| C. Autenticación | Registro válido/duplicado/débil, login correcto/incorrecto, `/auth/me`, refresh con rotación y revocación por reutilización, logout, bloqueo 429 con `Retry-After`, roles 401/403 |
| D. Clientes | Validación de direcciones, dirección principal única, aislamiento entre usuarios, favoritos idempotentes |
| E. Pedidos | Total con envío, instantánea de dirección, stock descontado, idempotencia, cantidad máxima 99 (422), stock insuficiente (409), producto inexistente (400), flujo completo a domicilio, flujo de recogida sin `OUT_FOR_DELIVERY`, cancelación con reembolso y reposición de stock, cancelación por cliente solo en `PENDING`, privacidad entre clientes |
| F. Administración | Categorías (409 con productos, slug único), validaciones y CRUD de productos, carga de imagen PNG real y rechazo de archivos falsos, borrado lógico con pedidos, ajustes de inventario (+5, 409 negativo, 422 cero) y movimientos |
| G. Usuarios y reportes | Roles STAFF (403 en configuración/usuarios/auditoría), protección del administrador, desactivación con revocación de sesión, configuración y reflejo público, CSV con BOM/filtros/rango inválido, tablero (5 pedidos, 1 abierto, ventas 283 500), clientes con totales pagados, auditoría y filtros |
| H. Respaldo y restauración | Crear ZIP, verificar integridad, mutar la tienda, detener servidor, restaurar con copia previa, reiniciar, comprobar datos restaurados y login |

## 7. Resumen de resultados

| Suite | Ejecutadas | Aprobadas | Fallidas | Aprobación |
|---|---|---|---|---|
| pytest API | 39 | 39 | 0 | 100 % |
| pytest escritorio (lógica + UI) | 45 | 45 | 0 | 100 % |
| Vitest web | 23 | 23 | 0 | 100 % |
| JUnit Android | 6 | 6 | 0 | 100 % |
| **Total automatizado** | **113** | **113** | **0** | **100 %** |
| Prueba funcional E2E en vivo | 154 verificaciones | 154 | 0 | 100 % |
| Locust | 306 solicitudes | 306 | 0 | 100 % |

**Cobertura Python (ramas):** 88 % combinada; API 91 % y escritorio ~85 % (promedio). Módulos
críticos: `services/orders.py` 95 %, `services/catalog.py` 98 %, `models.py` 98 %,
`routers/admin_orders.py` 96 %, `routers/auth.py` 91 %, `pages/orders_page.py` 95 %,
`pages/settings_page.py` 90 %, `bootstrap.py` (escritorio) 98 %.

**Defectos detectados y corregidos durante el proyecto:** 7 (ver tabla de no conformidades en
[`docs/iso/iso-9001.md`](../iso/iso-9001.md#71-no-conformidades-y-acciones-correctivas)). Ninguno
queda abierto; el riesgo residual de Pillow y el HTTP en LAN están aceptados y documentados.

## 8. Evidencias

| Evidencia | Ubicación |
|---|---|
| Reporte HTML de pruebas Python | `qa/pytest-report.html` |
| Prueba funcional E2E en vivo | `qa/qa-funcional-e2e.txt` (`scripts/qa_e2e.py`) |
| Cobertura HTML y XML | `qa/coverage/html/index.html`, `qa/coverage/coverage.xml` |
| Salida de consola de pytest | `qa/pytest-consola.txt` |
| Pruebas y lint web | `qa/web-tests.txt`, `qa/web-lint.txt` |
| Pruebas, lint y metadatos Android | `qa/mobile-unit-tests.xml`, `qa/mobile-lint-results.txt`, `qa/mobile-apk-info.txt` |
| Seguridad y complejidad | `qa/bandit-report.txt`, `qa/pip-audit.txt`, `qa/radon-cc.txt`, `qa/radon-mi.txt` |
| Carga | `qa/locust-report.html`, `qa/locust_stats.csv`, `qa/locust_failures.csv`, `qa/locust-consola.txt` |
| Capturas de escritorio (11 pantallas) | `docs/evidencias/desktop/*.png` |
| Artefactos y checksums | `release/`, `release/SHA256SUMS.txt` |

## 9. Cómo reproducir

```powershell
# Batería completa (lint, pruebas, cobertura, seguridad, complejidad y web)
powershell -ExecutionPolicy Bypass -File scripts\quality.ps1

# Solo Python
uv run ruff check apps/api apps/desktop scripts
uv run pytest --cov=petfood_api --cov=petfood_desktop --cov-report=term-missing

# Prueba funcional E2E en vivo (154 verificaciones: API, web, pedidos, admin y respaldo)
uv run python scripts\qa_e2e.py

# Carga (30 s, 20 usuarios)
uv run python scripts/run_loadtest.py --users 20 --duration 30s

# Capturas de escritorio con datos de demostración
uv run python scripts/capture_desktop_screens.py

# Web
cd apps/web; npm test; npm run lint; npm run build

# Android (requiere JDK 17 y Android SDK 35)
cd apps/mobile; ./gradlew.bat testDebugUnitTest lintDebug assembleDebug
```
