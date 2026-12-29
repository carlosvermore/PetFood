# PetFood: sistema multiplataforma de gestión de pedidos para tiendas de mascotas en red local con enfoque de calidad ISO

**Autores:** _[Nombre del integrante 1]_, _[Nombre del integrante 2]_, _[Nombre del integrante 3]_
**Afiliación:** _[Programa académico, Universidad]_
**Curso:** Calidad de Software · **Repositorio:** _[pegar aquí el enlace del repositorio en GitHub]_
**Versión del documento:** 1.0 · **Fecha:** 28 de diciembre de 2026

---

## Resumen

Las pequeñas tiendas de alimentos y productos para mascotas suelen gestionar sus ventas con
cuadernos, hojas de cálculo o sistemas contables genéricos que no cubren el ciclo completo de un
pedido: catálogo, disponibilidad, despacho, pago y trazabilidad. Este artículo presenta **PetFood**,
un sistema multiplataforma compuesto por una API REST en Python (FastAPI, SQLAlchemy y SQLite),
una aplicación de escritorio en PySide6 que actúa como anfitriona del servidor en la red local
(LAN), una tienda y panel administrativo web en React/TypeScript y una aplicación Android nativa
en Kotlin y Jetpack Compose para clientes. El sistema se diseñó y evaluó con un enfoque de calidad
basado en ISO 9001 (gestión de procesos y mejora), ISO/IEC 27001 (seguridad de la información),
ISO/IEC 25010 (calidad del producto) e ISO/IEC/IEEE 29119 (pruebas). La solución implementa 39
requisitos funcionales y 16 no funcionales, autenticación con Argon2id y tokens JWT/refresh
revocables, una máquina de estados de pedidos con control de stock atómico e idempotencia, respaldo
y restauración verificable de la base, y artefactos instalables para Windows y Android. La
verificación incluyó 113 pruebas automatizadas (100 % aprobadas), 154 verificaciones funcionales
E2E, una cobertura combinada de ramas
del 88 %, análisis estático sin hallazgos de seguridad, una prueba de carga con 20 usuarios
concurrentes y 306 solicitudes sin errores (p95 = 110 ms), y pruebas de instalación, ejecución y
desinstalación del instalador. Los resultados muestran que es viable entregar una solución
completa, operable sin Internet y con evidencia objetiva de calidad en un plazo académico de seis
semanas.

**Palabras clave—** calidad de software, ISO/IEC 25010, ISO/IEC 27001, ISO/IEC/IEEE 29119, FastAPI,
PySide6, React, Jetpack Compose, red local, comercio electrónico.

---

## I. Introducción

El comercio minorista de alimentos para mascotas combina productos de alta rotación (concentrados,
patés, premios) con una atención personalizada al cliente. En negocios pequeños, la operación diaria
suele depender de procesos manuales: el cliente pregunta por disponibilidad, el tendero anota el
pedido, confirma el pago por transferencia y coordina la entrega por mensajería. Este esquema
funciona con poco volumen, pero produce errores de stock, pedidos duplicados, pérdida de historial
y dificultad para responder preguntas como «¿cuánto vendí esta semana?» o «¿qué productos se
agotan más?».

Los sistemas de comercio electrónico comerciales resuelven parte del problema, pero introducen
dependencias costosas: hosting en la nube, pasarelas de pago con comisiones, conectividad permanente
a Internet y modelos de suscripción. Para una tienda de barrio con presupuesto reducido, una
solución que opere en su propia red Wi-Fi, con un computador como servidor y sin costos recurrentes,
resulta más adecuada. Al mismo tiempo, un proyecto académico de **Calidad de Software** exige algo
más que funcionalidad: requiere requisitos verificables, arquitectura documentada, pruebas
reproducibles, métricas y evidencias de mejora continua.

**PetFood** responde a ambas necesidades. Es un sistema multiplataforma que integra:

1. **API REST y núcleo de dominio** en Python 3.12 con FastAPI, SQLAlchemy 2, Alembic y SQLite en
   modo WAL, con autenticación, autorización por roles, auditoría y reglas de negocio de pedidos e
   inventario.
2. **PetFood Hub**, aplicación de escritorio en PySide6 que aloja el servidor API en un hilo,
   sirve la tienda web compilada, expone la dirección LAN y un código QR, y ofrece el panel
   administrativo completo junto con respaldo y restauración de datos.
3. **Tienda y administración web** en React 19, TypeScript, Vite y Tailwind CSS v4, servida desde
   la misma API para clientes y personal.
4. **Aplicación Android** para clientes en Kotlin y Jetpack Compose, con catálogo, carrito,
   checkout, pedidos, favoritos y direcciones.

El aporte principal es demostrar, con evidencia cuantitativa, que un equipo pequeño puede construir
un sistema multiplataforma completo aplicando buenas prácticas de ingeniería y calidad: requisitos
trazables, arquitectura por capas, seguridad desde el diseño, pruebas automatizadas en todos los
niveles, integración continua y artefactos de distribución verificados.

El resto del artículo se organiza así: la Sección II presenta el marco teórico y trabajos
relacionados; la Sección III define los objetivos; la Sección IV describe la metodología; la
Sección V la arquitectura y el diseño; la Sección VI la implementación; la Sección VII las pruebas
y resultados; la Sección VIII discute limitaciones y riesgos; y la Sección IX concluye y propone
trabajo futuro.

## II. Marco teórico y trabajos relacionados

### A. Calidad del proceso: ISO 9001

ISO 9001:2015 [1] establece requisitos para un sistema de gestión de la calidad basado en el
enfoque a procesos y en la mejora continua (ciclo PHVA). En un proyecto de software se traduce en
requisitos claros, responsabilidades definidas, control de cambios, medición de objetivos y
tratamiento de no conformidades. PetFood aplica estos conceptos mediante una política de calidad,
ocho objetivos medibles, un mapa de procesos, siete no conformidades documentadas con acciones
correctivas y una revisión de dirección simulada (véase [`docs/iso/iso-9001.md`](../iso/iso-9001.md)).

### B. Seguridad de la información: ISO/IEC 27001

ISO/IEC 27001:2022 [2] define un sistema de gestión de seguridad de la información (SGSI) basado
en riesgos. Para PetFood se elaboró un inventario de 10 activos, una matriz de 18 riesgos con
probabilidad e impacto, y un mapeo de controles del Anexo A. Entre las prácticas adoptadas están el
almacenamiento de contraseñas con Argon2id [3], tokens de acceso JWT de corta duración con refresh
tokens opacos rotados y revocables [4], control de acceso basado en roles, validación estricta de
entradas, carga segura de imágenes, cabeceras de seguridad (CSP), bitácora de auditoría, respaldos
verificados y análisis estático con Bandit [5]. El riesgo de operar por HTTP en una LAN privada se
documenta y acepta explícitamente, con recomendaciones de TLS para producción.

### C. Calidad del producto: ISO/IEC 25010

ISO/IEC 25010:2023 [6] define nueve características de calidad del producto: adecuación funcional,
eficiencia de desempeño, compatibilidad, capacidad de interacción, fiabilidad, seguridad,
mantenibilidad, flexibilidad y protección (safety). PetFood evalúa cada característica con medidas
concretas (porcentaje de requisitos, pruebas aprobadas, latencia p95, cobertura, complejidad,
vulnerabilidades, tamaño de artefactos), tal como se detalla en
[`docs/iso/iso-25010.md`](../iso/iso-25010.md).

### D. Pruebas de software: ISO/IEC/IEEE 29119 e IEEE 29148

ISO/IEC/IEEE 29119 [7] estructura las pruebas en procesos organizacionales, de gestión y dinámicos,
con énfasis en la trazabilidad, el diseño basado en riesgo y la documentación de resultados. IEEE
29148 [8] orienta la especificación de requisitos. PetFood sigue estas ideas con un plan de pruebas
([`docs/qa/plan-de-pruebas.md`](../qa/plan-de-pruebas.md)), 113 pruebas automatizadas, técnicas de
partición de equivalencia, valores límite, transición de estados y conjetura de errores, y
evidencias generadas por herramientas.

### E. Trabajos relacionados y tecnología

Los sistemas de punto de venta modernos (p. ej. Loyverse, Square) ofrecen catálogo, inventario y
reportes, pero dependen de la nube y de hardware certificado. Los frameworks de comercio electrónico
autoalojados (WooCommerce, MedusaJS, Saleor) requieren conocimientos de administración de servidores
y no incluyen una aplicación de escritorio anfitriona con servidor embebido. En el ámbito académico,
múltiples trabajos aplican ISO 25010 a proyectos web, pero pocos entregan simultáneamente
escritorio, web y móvil con artefactos instalables y automatización de calidad.

Tecnológicamente, PetFood se apoya en FastAPI [9] por su rendimiento, tipado y generación de
OpenAPI; SQLAlchemy 2 y Alembic para persistencia y migraciones; SQLite en modo WAL [10] por su
simplicidad de respaldo y operación local; PySide6 para interfaces nativas; React y Tailwind CSS
para interfaces declarativas; y Kotlin con Jetpack Compose [11] para Android. Las pruebas usan
pytest, pytest-qt, Vitest y JUnit; la carga se evalúa con Locust; la seguridad con Bandit y
pip-audit; el empaquetado con PyInstaller e Inno Setup.

## III. Objetivos

**Objetivo general.** Desarrollar y evaluar un sistema multiplataforma de gestión de pedidos para
una tienda de mascotas que opere en red local, aplicando prácticas de calidad verificables.

**Objetivos específicos.**

1. Especificar requisitos funcionales y no funcionales trazables y verificables.
2. Diseñar una arquitectura que permita operar sin Internet y sin pasarela de pago, con el
   escritorio como anfitrión del servidor.
3. Implementar la API, el escritorio, la web y la app Android con reglas de negocio consistentes.
4. Aplicar controles de seguridad y documentar los riesgos residuales.
5. Verificar el sistema mediante pruebas automatizadas, análisis estático, prueba de carga y
   verificación de artefactos instalables.
6. Documentar el proceso de calidad según ISO 9001, ISO/IEC 27001, ISO/IEC 25010 e ISO/IEC/IEEE
   29119.

## IV. Metodología

Se adoptó un proceso **iterativo-incremental** de seis semanas, con entregables verificables al
final de cada iteración (Tabla I). Cada iteración siguió el ciclo: refinar requisitos → actualizar
diseño (UML/ADR) → implementar → verificar con pruebas y análisis estático → registrar lecciones y
no conformidades.

**TABLA I. CRONOGRAMA Y ENTREGABLES**

| Semana | Actividad | Entregables verificables |
|---|---|---|
| 1 | Requisitos, arquitectura, modelo de datos, ADR, API base | `requisitos.md`, `uml/`, `adr/`, migración inicial + seed |
| 2 | Autenticación, catálogo, pedidos, inventario, auditoría, datos demo, pruebas | API v1, 39 pruebas de integración |
| 3 | Tienda web y panel administrativo | Build React servido por la API, 23 pruebas Vitest |
| 4 | PetFood Hub (escritorio): servidor, asistente, respaldos, páginas y datos demo | 45 pruebas de escritorio, capturas |
| 5 | App Android Compose | APK depurado, 6 pruebas unitarias, lint |
| 6 | Empaquetado, documentación ISO/QA, métricas, video | Instalador `.exe`, ZIP portable, APK, documentos, checksums |

**Gestión de requisitos y cambios.** Los requisitos se codifican (`RF-xx`, `RNF-xx`, `RN-xx`) y se
mantienen en un único documento versionado. Los cambios de arquitectura se registran como ADR
(*Architecture Decision Records*) [12]. El control de versiones usa Git con una rama `main` y
commits atómicos; el script `scripts/quality.ps1` reproduce las verificaciones.

**Gestión de la calidad.** Se definieron ocho objetivos medibles (Tabla II) y se automatizó su
medición con `scripts/quality.ps1`, que ejecuta Ruff, pytest con cobertura, Bandit, pip-audit,
Radon, ESLint, Vitest y el build web. Los resultados se conservan en `qa/`.

**TABLA II. OBJETIVOS DE CALIDAD Y RESULTADOS**

| Objetivo | Indicador | Meta | Resultado |
|---|---|---|---|
| Completitud funcional | RF prioridad M/S implementados | 100 % | 39/39 (100 %) |
| Cobertura | Ramas API + escritorio | ≥ 80 % | 88 % |
| Análisis estático | Hallazgos Ruff + Bandit | 0 | 0 + 0 |
| Dependencias | Vulnerabilidades corregibles | 0 | 0 (1 residual mitigada) |
| Desempeño | p95 con 20 usuarios | < 300 ms | 110 ms, 0 % errores |
| Mantenibilidad | Complejidad promedio Radon | ≤ 5 (A) | 3,09 (A) |
| Distribución | Instalador + APK funcionales | 2 artefactos | Verificados |
| Documentación | Artefactos solicitados | 100 % | Completos |

## V. Arquitectura y diseño

### A. Vista de componentes y despliegue

La Fig. 1 resume la arquitectura. El PC anfitrión ejecuta **PetFood Hub**, que contiene el panel
administrativo nativo y un hilo con el servidor uvicorn. La API expone `/api/v1`, sirve la web
compilada en `/` y `/admin`, y los medios en `/media`. Los clientes (navegador y app Android) se
conectan por HTTP a la IP LAN del anfitrión. La base SQLite y los medios residen en
`%LOCALAPPDATA%\PetFood`, lo que simplifica respaldos y evita permisos de administrador.

```mermaid
flowchart LR
    subgraph PC["PC anfitrión (Windows) — PetFood Hub"]
        HUB["Panel PySide6"] --> API["API FastAPI :8000"]
        API --> DB[("SQLite WAL + medios")]
        API --> WEB["Web React compilada"]
    end
    NAV["Navegador (cliente / personal)"] -->|HTTP LAN| API
    AND["App Android (Kotlin + Compose)"] -->|HTTP LAN /api/v1| API
```

*Fig. 1. Arquitectura de despliegue en red local (detalle en [`docs/uml/README.md`](../uml/README.md)).*

### B. Modelo de datos

El modelo relacional (Fig. 2) gira alrededor de `users`, `products`, `categories`, `orders`,
`order_items`, `order_history`, `inventory_movements`, `favorites`, `refresh_tokens`,
`store_config` y `audit_logs`. Todas las relaciones usan claves foráneas activas
(`PRAGMA foreign_keys=ON`). Los importes son enteros en unidades menores (`price_cents`,
`total_cents`, etc.); los pedidos congelan nombre y precio de cada producto para preservar la
historia aunque el catálogo cambie.

```mermaid
erDiagram
    USERS ||--o{ ORDERS : realiza
    USERS ||--o{ ADDRESSES : tiene
    USERS ||--o{ FAVORITES : guarda
    USERS ||--o{ REFRESH_TOKENS : posee
    CATEGORIES ||--o{ PRODUCTS : agrupa
    PRODUCTS ||--o{ ORDER_ITEMS : aparece
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : mueve
    ORDERS ||--|{ ORDER_ITEMS : contiene
    ORDERS ||--|{ ORDER_HISTORY : registra
```

*Fig. 2. Modelo entidad-relación simplificado.*

### C. Máquina de estados del pedido

Los pedidos siguen la máquina de estados de la Fig. 3. Las transiciones se validan en el backend
(`services/orders.py`) y se reflejan en las interfaces. Las cancelaciones desde el cliente solo se
permiten en `PENDING`; el personal puede cancelar hasta `READY`. Al cancelar se repone el stock con
movimientos `ORDER_CANCELLED` y, si el pedido estaba pagado, el pago pasa a `REFUNDED`. Al entregar,
el pago se marca `PAID`.

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> CONFIRMED
    PENDING --> CANCELLED
    CONFIRMED --> PREPARING
    CONFIRMED --> CANCELLED
    PREPARING --> READY
    PREPARING --> CANCELLED
    READY --> OUT_FOR_DELIVERY
    READY --> DELIVERED : recogida
    READY --> CANCELLED
    OUT_FOR_DELIVERY --> DELIVERED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

*Fig. 3. Máquina de estados del pedido.*

### D. Reglas de negocio críticas

- **Stock atómico:** el descuento se realiza con una actualización condicional
  `UPDATE products SET stock = stock - :qty WHERE id = :id AND stock >= :qty`; si una línea falla,
  toda la transacción se revierte.
- **Idempotencia:** `(customer_id, client_order_id)` es único; un reintento devuelve el pedido
  existente sin volver a descontar stock.
- **Búsqueda normalizada:** una función SQLite registrada (`petfood_fold`) elimina tildes y
  mayúsculas, de modo que «aves cantoras» encuentra «Aves Cantoras».
- **Dinero exacto:** no se usa punto flotante; el formato y la conversión se prueban en Python,
  TypeScript y Kotlin.
- **Respaldos consistentes:** se usa la API de respaldo en línea de SQLite, que incluye los cambios
  pendientes en el WAL, y se verifica `PRAGMA integrity_check` antes de restaurar.

### E. Seguridad y decisiones de arquitectura

Las decisiones se documentan en 11 ADR
([`docs/adr/README.md`](../adr/README.md)). Las más relevantes son: backend Python/SQLite (ADR-001),
dinero en unidades menores (ADR-002), escritorio como anfitrión (ADR-003), autenticación JWT corta
+ refresh opaco revocable (ADR-004), HTTP en LAN como riesgo aceptado (ADR-005), web estática con
CSP servida por la API (ADR-006), ausencia de pasarela de pago (ADR-007), empaquetado PyInstaller
+ Inno Setup (ADR-008), Android nativo con OkHttp (ADR-009) y pruebas como código (ADR-010).

## VI. Implementación

### A. API REST

La API consta de siete módulos de routers (`health`, `auth`, `catalog`, `customer`,
`admin_catalog`, `admin_orders`, `admin_system`) y servicios de dominio (`orders`, `catalog`,
`media`, `slugs`). La Tabla III resume los endpoints principales.

**TABLA III. ENDPOINTS PRINCIPALES DE LA API**

| Método y ruta | Rol | Descripción |
|---|---|---|
| `GET /api/v1/health` | Público | Estado del servicio |
| `GET /api/v1/products`, `/products/{slug}` | Público | Catálogo con búsqueda, filtros y paginación |
| `POST /api/v1/auth/register`, `/login`, `/refresh`, `/logout` | Público / sesión | Ciclo de vida de la sesión |
| `GET/PATCH /api/v1/auth/me`, `/change-password` | Autenticado | Perfil y contraseña |
| `GET/POST/PATCH/DELETE /api/v1/addresses`, `/favorites` | Cliente | Datos del cliente |
| `POST/GET /api/v1/orders`, `POST /orders/{id}/cancel` | Cliente | Creación, consulta y cancelación |
| `GET /api/v1/admin/dashboard`, `/reports/sales.csv`, `/audit-logs` | STAFF / ADMIN | Indicadores, CSV y auditoría |
| `GET/POST/PATCH/DELETE /api/v1/admin/products`, `.../categories`, `.../image` | STAFF | Catálogo e imágenes |
| `GET/POST /api/v1/admin/inventory/movements`, `/adjust` | STAFF | Inventario |
| `GET /api/v1/admin/orders`, `POST /orders/{id}/status`, `/payment` | STAFF | Bandeja y transiciones |
| `GET/POST/PATCH /api/v1/admin/customers`, `/users`, `/settings` | STAFF / ADMIN | Clientes, usuarios y configuración |

La validación de entrada usa Pydantic v2 con mensajes en español; los errores se normalizan en un
sobre JSON `{"error": {"code", "message", "details"}}`. Todas las respuestas incluyen cabeceras de
seguridad. El middleware de cabeceras aplica:

```text
Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:;
  style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self';
  object-src 'none'; base-uri 'self'; frame-ancestors 'none'
X-Content-Type-Options: nosniff · X-Frame-Options: DENY · Referrer-Policy: no-referrer
```

**Autenticación.** Las contraseñas se derivan con Argon2id (`argon2-cffi`). El login emite un JWT
HS256 de 30 minutos y un refresh token opaco de 256 bits; en la base solo se guarda el SHA-256 del
refresh. Cada renovación rota el token; si se detecta reutilización, se revocan los tokens activos
del usuario. El login tiene un limitador en memoria (5 intentos/5 minutos por correo) que responde
`429` con `Retry-After`. Extracto conceptual:

```python
def create_order(db: Session, user: User, payload: OrderCreate, settings: Settings) -> Order:
    if payload.client_order_id:
        existing = find_by_client_order_id(db, user.id, payload.client_order_id)
        if existing:
            return existing
    # ... validar direccion, canales y productos activos
    for line in payload.items:
        result = db.execute(
            update(Product)
            .where(Product.id == line.product_id, Product.stock >= line.quantity)
            .values(stock=Product.stock - line.quantity)
        )
        if result.rowcount != 1:
            db.rollback()
            raise ConflictError("Stock insuficiente para completar el pedido")
    # ... crear Order, OrderItem, OrderHistory, InventoryMovement
    #     y auditoria en la misma transaccion
```

**Imágenes.** `services/media.py` acepta JPG, PNG y WebP de hasta 2 MB, verifica que el archivo sea
una imagen válida, rechaza más de 25 megapíxeles, aplica orientación EXIF, convierte a RGB y
redimensiona a 1200 px como máximo, guardando un JPEG optimizado con nombre UUID.

**Datos de demostración.** Para que la tienda muestre su funcionamiento desde el primer inicio, la
API (`seed_demo_data=True` por defecto) y el asistente del instalador siembran datos de ejemplo
sobre bases nuevas: 3 clientes con dirección y favoritos, 1 empleado, 11 pedidos distribuidos en
los últimos seis días y en todos los estados de la máquina de estados, un reembolso, movimientos
de inventario y registros de auditoría. La siembra se apoya en los servicios reales de pedidos
(`create_order`, `transition_order`, `mark_order_paid`, `cancel_order_by_customer`) y luego ajusta
las fechas para alimentar el gráfico semanal; es idempotente y se omite si ya existen clientes o
pedidos, de modo que no interfiere con una tienda real. Puede desactivarse con
`PETFOOD_SEED_DEMO_DATA=false` (API) o desmarcando la casilla correspondiente en el asistente
(escritorio).

### B. PetFood Hub (escritorio)

La aplicación PySide6 se organiza en capas: `config.py` (rutas, preferencias, IP LAN, QR),
`bootstrap.py` (migraciones, primer administrador), `server.py` (`ApiServer` con uvicorn en hilo y
buffer de logs), `api_client.py` (httpx con renovación de tokens), `backups.py`, `setup_wizard.py`,
`login_page.py`, `main_window.py`, `widgets.py`, `theme.py` y páginas en `pages/`. El primer inicio
ejecuta migraciones y datos semilla sin administrador, muestra el asistente, crea la cuenta y
arranca el servidor. El panel de servidor muestra estado, URL local y LAN, QR, actividad reciente y
respaldos; permite iniciar, detener y reiniciar el servidor, y restaurar un respaldo deteniendo el
API, verificando el ZIP, reemplazando la base de forma atómica y reiniciando el servicio. Las
Figs. 4 y 5 muestran el tablero y la bandeja de pedidos; las demás capturas están en
[`docs/evidencias/desktop/`](../evidencias/desktop/).

![Tablero de PetFood Hub](../evidencias/desktop/01-tablero.png)

*Fig. 4. Tablero con indicadores, gráfico semanal y pedidos recientes.*

![Bandeja de pedidos](../evidencias/desktop/03-pedidos.png)

*Fig. 5. Bandeja de pedidos con detalle, historial y acciones de transición.*

### C. Web de tienda y administración

La web usa React 19 con React Router 7, contexto para sesión, carrito, configuración y avisos, y
Tailwind CSS v4 con tokens de diseño propios (paleta verde azulado, crema, acento naranja, tarjetas
redondeadas). El cliente HTTP (`src/lib/api.ts`) gestiona el access token en memoria y el refresh
token en `localStorage`, reintenta una vez ante `401` y normaliza errores por campo. El carrito se
persiste en `localStorage` y limita cantidades al stock. El panel administrativo replica las
funciones del escritorio y respeta los roles. El build se copia a la API mediante el script
`postbuild`, de modo que un único origen sirve la aplicación y la API sin CORS.

### D. Aplicación Android

La app usa una sola `MainActivity` con Jetpack Compose y un `AppViewModel` (MVVM) que expone el
estado mediante `mutableStateOf`. `ApiClient` (OkHttp + `org.json`) implementa los mismos
endpoints, renueva tokens y traduce errores a mensajes en español. La navegación se resuelve con
Navigation Compose: conexión al servidor, inicio, tienda, producto, carrito, checkout, pedidos,
detalle, cuenta, direcciones, favoritos, login y registro. La conexión se configura con la URL LAN
que muestra el escritorio (el usuario puede copiarla y escribirla en la app; el escritorio muestra
además un código QR con esa dirección).

## VII. Pruebas y resultados

### A. Pruebas automatizadas y cobertura

La Tabla IV resume las suites ejecutadas. Las pruebas de API usan SQLite real migrado en
directorios temporales; las de escritorio levantan el servidor uvicorn real en un puerto libre y
operan la interfaz con pytest-qt en modo `offscreen`.

**TABLA IV. RESULTADOS DE PRUEBAS AUTOMATIZADAS**

| Suite | Herramienta | Ejecutadas | Aprobadas | Fallidas |
|---|---|---|---|---|
| API (integración) | pytest + TestClient | 39 | 39 | 0 |
| Escritorio (lógica + UI) | pytest + pytest-qt | 45 | 45 | 0 |
| Web | Vitest + Testing Library | 23 | 23 | 0 |
| Android | JUnit 4 | 6 | 6 | 0 |
| **Total** | | **113** | **113** | **0** |

Como complemento de aceptación se ejecutó una **prueba funcional E2E en vivo**
(`scripts/qa_e2e.py`) contra una instancia real temporal: 154 verificaciones sobre la SPA servida,
el catálogo, la autenticación y el bloqueo por intentos, direcciones y favoritos, la creación
idempotente de pedidos, los flujos completos de domicilio y recogida, cancelaciones con reembolso
y reposición de stock, el CRUD de catálogo e imágenes, el inventario, los roles, el CSV, la
auditoría y la restauración de un respaldo con reinicio del servidor; todas aprobadas
(`qa/qa-funcional-e2e.txt`).

La cobertura de ramas combinada de Python fue **88 %** (API 91 %, escritorio 85 % aproximado). Los
módulos críticos superan el 94 % (`services/orders.py` 95 %, `services/catalog.py` 98 %,
`routers/admin_orders.py` 96 %, `pages/orders_page.py` 95 %, `bootstrap.py` de escritorio 98 %). La
Tabla V presenta la cobertura por módulo de la API.

**TABLA V. COBERTURA DE RAMAS DE LA API (EXTRACTO)**

| Módulo | Cobertura |
|---|---|
| `services/catalog.py` | 98 % |
| `services/orders.py` | 95 % |
| `models.py` | 98 % |
| `routers/admin_orders.py` | 96 % |
| `routers/admin_system.py` | 96 % |
| `routers/customer.py` | 97 % |
| `routers/auth.py` | 91 % |
| `schemas.py` | 91 % |
| **Total API + escritorio** | **88 %** |

### B. Análisis estático, seguridad y mantenibilidad

- **Ruff:** 0 errores y 0 avisos; formato verificado.
- **ESLint y TypeScript:** 0 errores; compilación estricta (`tsc --noEmit`).
- **Bandit:** 0 hallazgos sobre 9 628 líneas de código Python (se eliminó un `assert` en lógica de
  producción y se justificó el enlace a `0.0.0.0` con `# nosec B104`).
- **pip-audit:** 0 vulnerabilidades corregibles tras actualizar Pillow de 12.3.0 a 13.0.0 (que
  resolvió 43 avisos). Queda `CVE-2026-137940` (ImageMath, sin parche): PetFood no usa
  `ImageMath` y recodifica toda imagen a JPEG, por lo que se documenta como riesgo residual no
  explotable.
- **Radon:** 554 bloques analizados; complejidad ciclomática promedio **A (3,09)**. Solo dos
  módulos alcanzan calificación B (12,8): el esquema Pydantic y la página de productos del
  escritorio, por su tamaño intrínseco.
- **Lint Android:** 0 errores, 23 avisos (iconos duplicados, versiones de dependencias, etc.).

### C. Prueba de carga

Con Locust se simularon 20 usuarios concurrentes durante 30 segundos (80 % navegación de catálogo,
20 % compradores que se registran, crean un pedido de recogida y consultan sus pedidos). La Tabla
VI resume los resultados.

**TABLA VI. RESULTADOS DE LA PRUEBA DE CARGA**

| Métrica | Valor |
|---|---|
| Usuarios concurrentes | 20 (spawn 5/s) |
| Solicitudes totales | 306 |
| Errores | 0 (0,00 %) |
| Rendimiento | 11,8 req/s |
| Latencia mediana | 22 ms |
| Latencia p95 / p99 | 110 ms / 190 ms |
| Latencia máxima | 430 ms (`POST /auth/register`, Argon2id) |
| Latencia más baja (p50) | 11–15 ms (`/health`, `/categories`) |

El costo de Argon2id en registro es intencional y sigue siendo inferior a 0,5 s. La creación de
pedidos (incluye transacción con descuento de stock e historial) mostró p95 de 165 ms.

### D. Verificación de artefactos

- **Escritorio:** PyInstaller 6.22 generó `release/PetFoodHub/PetFoodHub.exe` (153,9 MB
  descomprimido). Inno Setup 7.1.1 generó `PetFoodHub-Setup-1.0.0-windows-x64.exe` (51,5 MB) y se
  publicó un ZIP portable (68,9 MB). Se verificó la instalación silenciosa, el arranque del
  ejecutable instalado (health-check, 10 productos, imágenes, login, tablero, CSV), el
  funcionamiento del ejecutable portable y la desinstalación (elimina los archivos instalados).
- **Android:** `gradlew assembleDebug` produjo `app-debug.apk` (10,6 MB); `aapt dump badging`
  confirma `com.petfood.app`, versión 1.0.0, `minSdk 26`, `targetSdk 35`, permisos `INTERNET` y
  `ACCESS_NETWORK_STATE`.
- **Web:** el build de Vite produce `index.html` (0,75 kB), CSS (60,5 kB; 10,3 kB gzip) y JS
  (507,5 kB; 137,7 kB gzip), copiados automáticamente a la API.
- **Checksums:** `release/SHA256SUMS.txt` contiene los hashes SHA-256 de los artefactos.

### E. Análisis de resultados

Los resultados confirman las hipótesis de diseño: (1) FastAPI + SQLite WAL ofrece latencias de
decenas de milisegundos para decenas de usuarios en LAN, suficientes para una tienda pequeña;
(2) el escritorio como anfitrión simplifica el despliegue y hace viable el respaldo/restauración
guiados; (3) la disciplina de pruebas y análisis estático detectó defectos que las pruebas
manuales no habrían encontrado (p. ej. etiquetas superpuestas en tablas, historial en caché de
SQLAlchemy, imagen semilla con URL inconsistente); (4) el costo de mantener paridad funcional entre
tres clientes se reduce cuando las reglas viven en el backend y los formatos están cubiertos por
pruebas unitarias en cada lenguaje.

## VIII. Discusión y limitaciones

1. **HTTP sin TLS en la LAN.** Es el riesgo residual más relevante (ISO 27001, R-01). Se acepta
   para el alcance académico en una red privada de confianza, sin datos de tarjetas. En producción
   se recomienda TLS con certificados locales o VPN y restringir el tráfico claro en Android.
2. **SQLite como motor único.** Suficiente para una tienda (validado con 20 usuarios), pero un solo
   escritor limita escenarios de múltiples sucursales o catálogos masivos; la abstracción de
   SQLAlchemy/Alembic facilita migrar a PostgreSQL.
3. **Sin pasarela de pago.** Los pagos son verificados manualmente; no hay conciliación automática
   de transferencias ni facturación electrónica.
4. **Cobertura de pruebas de la app Android.** Se limita a pruebas unitarias JVM de lógica y a la
   verificación de compilación, lint y APK; no se ejecutaron pruebas instrumentadas en emulador por
   limitaciones del entorno. La interfaz Compose se revisó por compilación y código.
5. **Accesibilidad y usabilidad.** No se aplicó una auditoría WCAG formal ni encuestas SUS; la
   evaluación es heurística y basada en criterios de diseño.
6. **Dependencia residual de Pillow.** El aviso `CVE-2026-137940` no tiene parche; su explotación
   requiere `ImageMath` con operandos específicos, funcionalidad que PetFood no utiliza.
7. **APK de depuración.** El APK entregado está firmado con la clave de depuración; para
   distribución real se requiere firma de producción y publicación en Play Store.
8. **Video de sustentación.** Queda pendiente de grabación por el equipo; el guion está en
   [`docs/video-guion.md`](../video-guion.md).

## IX. Conclusiones y trabajo futuro

PetFood demuestra que es posible construir, en un plazo académico de seis semanas, un sistema
multiplataforma completo para una tienda de mascotas que opera en red local, con calidad medida y
evidencia reproducible. Se implementaron 39 requisitos funcionales y 16 no funcionales, se
obtuvieron 113 pruebas automatizadas aprobadas, 154 verificaciones funcionales E2E sin fallos, 88 %
de cobertura de ramas, cero hallazgos de
seguridad estática, un desempeño de 110 ms en el percentil 95 con 20 usuarios concurrentes y
artefactos instalables verificados para Windows y Android. El enfoque ISO 9001/27001/25010/29119
aportó estructura: requisitos trazables, riesgos explícitos, métricas objetivas y un proceso de
mejora documentado con siete no conformidades resueltas.

**Trabajo futuro.** (1) Publicar la API detrás de TLS con certificados locales y restringir el
tráfico claro en Android; (2) migrar a PostgreSQL si el negocio crece o requiere multi-sucursal;
(3) integrar escaneo de QR con CameraX/ML Kit y notificaciones push; (4) agregar pruebas
instrumentadas de Compose y pruebas E2E web con Playwright en el pipeline; (5) incorporar
facturación electrónica y conciliación bancaria; (6) firmar digitalmente el instalador y el APK de
producción; (7) realizar una evaluación de usabilidad y accesibilidad con usuarios reales.

## Referencias

[1] ISO, *ISO 9001:2015 Quality management systems — Requirements*, Ginebra: International Organization for Standardization, 2015. [En línea]. Disponible en: <https://www.iso.org/standard/62085.html>

[2] ISO/IEC, *ISO/IEC 27001:2022 Information security, cybersecurity and privacy protection — Information security management systems — Requirements*, 2022. [En línea]. Disponible en: <https://www.iso.org/standard/27001>

[3] IETF, *RFC 9106: Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications*, 2021. [En línea]. Disponible en: <https://www.rfc-editor.org/rfc/rfc9106.html>

[4] M. Jones, J. Bradley y N. Sakimura, *RFC 7519: JSON Web Token (JWT)*, IETF, 2015. [En línea]. Disponible en: <https://www.rfc-editor.org/rfc/rfc7519.html>

[5] PyCQA, *Bandit: a tool designed to find common security issues in Python code*. [En línea]. Disponible en: <https://bandit.readthedocs.io/>

[6] ISO/IEC, *ISO/IEC 25010:2023 Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model*, 2023. [En línea]. Disponible en: <https://www.iso.org/standard/25010>

[7] ISO/IEC/IEEE, *ISO/IEC/IEEE 29119-1:2022 Software and systems engineering — Software testing — Part 1: General concepts* y *29119-3:2021 Test documentation*, 2021–2022. [En línea]. Disponible en: <https://www.iso.org/standard/81291.html>

[8] IEEE, *ISO/IEC/IEEE 29148:2018 Systems and software engineering — Life cycle processes — Requirements engineering*, 2018. [En línea]. Disponible en: <https://www.iso.org/standard/72089.html>

[9] S. Ramírez, *FastAPI Documentation*. [En línea]. Disponible en: <https://fastapi.tiangolo.com/>

[10] SQLite Consortium, *Write-Ahead Logging*. [En línea]. Disponible en: <https://www.sqlite.org/wal.html>

[11] Google, *Jetpack Compose Documentation*. [En línea]. Disponible en: <https://developer.android.com/jetpack/compose>

[12] M. Nygard, «Documenting Architecture Decisions», *Cognitect Blog*, 2011. [En línea]. Disponible en: <https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions>

[13] I. Sommerville, *Ingeniería de Software*, 10.ª ed. México: Pearson, 2016. [En línea]. Disponible en: <https://software-engineering-book.com/>

[14] M. Fowler, *Patterns of Enterprise Application Architecture*. Boston: Addison-Wesley, 2002. [En línea]. Disponible en: <https://martinfowler.com/books/eaa.html>

[15] OWASP Foundation, *OWASP Application Security Verification Standard (ASVS)* y *OWASP Top 10*. [En línea]. Disponible en: <https://owasp.org/>

[16] PySide6 Project, *Qt for Python Documentation*. [En línea]. Disponible en: <https://doc.qt.io/qtforpython-6/>

[17] LocustIO, *Locust Documentation*. [En línea]. Disponible en: <https://docs.locust.io/>

## Anexos

### Anexo A. Enlaces y artefactos

- **Repositorio GitHub:** _[pegar aquí el enlace del repositorio en GitHub]_
- **Video de sustentación:** _[pegar aquí el enlace al video grabado por el equipo]_
- **Instalador Windows:** `release/PetFoodHub-Setup-1.0.0-windows-x64.exe`
- **ZIP portable:** `release/PetFoodHub-1.0.0-windows-x64-portable.zip`
- **APK Android:** `release/PetFood-1.0.0-android-debug.apk`
- **Checksums:** `release/SHA256SUMS.txt`
- **Reportes de QA:** `qa/` (pytest, cobertura, Bandit, pip-audit, Radon, Locust)
- **Capturas de escritorio:** `docs/evidencias/desktop/`

### Anexo B. Distribución del trabajo del equipo

**TABLA VII. DISTRIBUCIÓN DEL TRABAJO DEL EQUIPO**

| Integrante | Responsabilidades principales | Porcentaje |
|---|---|---|
| _[Integrante 1]_ | _[Backend / API / base de datos / seguridad]_ | _[%]_ |
| _[Integrante 2]_ | _[Escritorio / empaquetado / documentación ISO]_ | _[%]_ |
| _[Integrante 3]_ | _[Web / móvil / pruebas / métricas]_ | _[%]_ |

> **Nota para el equipo:** completar nombres, afiliación, porcentajes y enlace del video en la
> versión Word (`docs/ieee/PetFood_IEEE.docx`) antes de la entrega final; los campos pendientes
> aparecen resaltados en amarillo. El documento Word se regenera con
> `uv run python scripts/build_ieee_docx.py` y aplica el formato solicitado: Arial 12, interlineado
> 1,5, márgenes de 2,54 cm, portada, títulos jerárquicos, figuras centradas con pie, tabla de
> contenido paginada y referencias con hipervínculos.
