# Proyecto

**Autores:** Carlos Andres Vergara Morelo, Jaiber Raul Espitia Espitia, Harold, Integrante 4
**Afiliación:** Ingeniería de Sistemas, Corporación Unificada Nacional de Educación Superior – CUN
**Curso:** Calidad de Software · **Repositorio:** [https://github.com/carlosvermore/PetFood](https://github.com/carlosvermore/PetFood)
**Versión del documento:** 1.0 · **Fecha:** 31 de diciembre de 2026

---

## Resumen

Las pequeñas tiendas de alimentos y productos para mascotas suelen gestionar sus ventas con
cuadernos, hojas de cálculo o sistemas contables genéricos que no cubren el ciclo completo de un
pedido: catálogo, disponibilidad, despacho, pago y trazabilidad. Este proyecto presenta **PetFood**,
un sistema multiplataforma compuesto por una API REST en Python (FastAPI, SQLAlchemy y SQLite), una
aplicación de escritorio en PySide6 que actúa como anfitriona del servidor en la red local (LAN),
una tienda y panel administrativo web en React/TypeScript y una aplicación Android nativa en Kotlin
y Jetpack Compose para clientes. El sistema se diseñó y evaluó con un enfoque de calidad basado en
ISO 9001 (gestión de procesos y mejora), ISO/IEC 27001 (seguridad de la información), ISO/IEC 25010
(calidad del producto) e ISO/IEC/IEEE 29119 (pruebas). La solución implementa 39 requisitos
funcionales y 16 no funcionales, autenticación con Argon2id y tokens JWT/refresh revocables, una
máquina de estados de pedidos con control de stock atómico e idempotencia, respaldo y restauración
verificable de la base, y artefactos instalables para Windows y Android. La verificación incluyó 113
pruebas automatizadas (100 % aprobadas), 154 verificaciones funcionales E2E, una cobertura combinada
de ramas del 88 %, análisis estático sin hallazgos de seguridad, una prueba de carga con 20 usuarios
concurrentes y 306 solicitudes sin errores (p95 = 110 ms), y pruebas de instalación, ejecución y
desinstalación del instalador. El documento se organiza en tres capítulos: anteproyecto, aplicación
y conclusiones.

**Palabras clave—** calidad de software, ISO/IEC 25010, ISO/IEC 27001, ISO/IEC/IEEE 29119, FastAPI,
PySide6, React, Jetpack Compose, red local, comercio electrónico.

---

## Capítulo 1: Anteproyecto

### 1.1 Introducción

El presente documento describe el anteproyecto, la aplicación y las conclusiones del proyecto
**PetFood**, un sistema multiplataforma de gestión de pedidos para tiendas de mascotas que opera en
una red local sin depender de Internet ni de pasarelas de pago. La calidad se aborda como una
disciplina de construcción presente durante todo el ciclo de vida y no como una verificación
aislada al final [13]: por ello se articulan requisitos verificables, arquitectura documentada,
pruebas reproducibles, métricas y acciones de mejora.

El comercio minorista de alimentos para mascotas combina productos de alta rotación con una
atención personalizada. En negocios pequeños, la operación diaria suele depender de procesos
manuales que producen errores de stock, pedidos duplicados, pérdida de historial y dificultad para
responder preguntas como «¿cuánto vendí esta semana?» o «¿qué productos se agotan más?». Los
sistemas comerciales resuelven parte del problema, pero introducen hosting en la nube, comisiones,
conectividad permanente y suscripciones. PetFood responde con una solución operable en la propia red
Wi-Fi de la tienda, con un computador como servidor y sin costos recurrentes.

El documento se estructura en tres capítulos. El **Capítulo 1** presenta la introducción, el
objetivo investigativo, la justificación y la contextualización del entorno, los actores y las
condiciones técnicas. El **Capítulo 2** desarrolla el caso base y la calidad del proceso, el análisis
de Código Limpio por componente, la aplicación de las normas ISO, el reporte métrico en tres niveles
y las evidencias del producto multiplataforma junto con los enlaces de sustentación. El **Capítulo
3** expone el estado final, las ventajas y retos, y la importancia del proyecto en la vida
profesional.

### 1.2 Objetivo

**Objetivo general.** Desarrollar y evaluar, durante un periodo académico de seis semanas
(noviembre–diciembre de 2026), un sistema multiplataforma de gestión de pedidos para tiendas de
mascotas que opere en red local, mediante un proceso iterativo-incremental con prácticas de calidad
verificables basadas en ISO 9001, ISO/IEC 27001, ISO/IEC 25010 e ISO/IEC/IEEE 29119, en el contexto
del curso de Calidad de Software de la Corporación Unificada Nacional de Educación Superior – CUN y
de una tienda piloto operada en una red Wi-Fi privada. La Tabla I sintetiza las cuatro preguntas
que estructuran el objetivo.

**TABLA I. ESTRUCTURA INVESTIGATIVA DEL OBJETIVO**

| Pregunta | Respuesta del objetivo |
|---|---|
| ¿Qué? | Desarrollar y evaluar un sistema multiplataforma de gestión de pedidos para tiendas de mascotas. |
| ¿Cómo? | Aplicando un proceso iterativo-incremental, requisitos trazables, arquitectura por capas, pruebas automatizadas, análisis estático, métricas y mejora continua. |
| ¿Cuándo? | Durante un periodo académico de seis semanas (noviembre–diciembre de 2026). |
| ¿Dónde? | En el curso de Calidad de Software de la CUN, con operación piloto en una red Wi-Fi local de una tienda de mascotas. |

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

### 1.3 Justificación

La realización de este proyecto es pertinente porque la calidad del software es un objetivo
multidimensional que debe evaluarse a lo largo de todo el ciclo de vida y no únicamente al final.
Kitchenham y Pfleeger [18] muestran que la calidad involucra propiedades del producto, del proceso
y de la percepción de los usuarios, y que su medición requiere criterios explícitos y evidencia
objetiva. En consecuencia, PetFood no se limita a entregar funcionalidad: define requisitos
verificables, arquitectura documentada, pruebas, métricas y acciones correctivas.

El enfoque iterativo-incremental adoptado también tiene respaldo empírico. La revisión sistemática
de Dybå y Dingsøyr [19] sobre estudios empíricos de desarrollo ágil reporta beneficios de las
iteraciones cortas, la retroalimentación frecuente y la verificación continua, aunque también
señala la necesidad de medir con rigor. PetFood aplica esas ideas en un plazo académico de seis
semanas mediante entregables verificables por semana, automatización de la calidad y revisión de
resultados. De forma complementaria, Pino, García y Piattini [20] evidencian que las pequeñas y
medianas empresas de software pueden mejorar sus procesos con prácticas incrementales y de bajo
costo, lo cual respalda el diseño de un proceso de calidad proporcional al tamaño del equipo y del
producto.

Las fuentes [18]–[20] son artículos académicos revisados por pares, disponibles en bases de datos
bibliográficas de uso universitario: IEEE Xplore, ScienceDirect y SpringerLink, respectivamente. A
partir de ellas se sustenta la relevancia académica y práctica del proyecto.

En el contexto local, una tienda de mascotas de barrio necesita operar sin Internet, sin comisiones
de pasarelas de pago y con bajo costo de infraestructura. PetFood responde a esa necesidad con un
servidor embebido en una aplicación de escritorio, una tienda web servida desde la misma API y una
app Android que se conecta por LAN. Además de resolver un problema real, el proyecto fortalece la
formación en Ingeniería de Sistemas al integrar requisitos, arquitectura, seguridad, pruebas,
métricas, normas ISO y despliegue en un producto verificable.

### 1.4 Contextualización

#### 1.4.1 Problema y entorno operativo

El proyecto se desarrolla en el contexto del curso de **Calidad de Software** de Ingeniería de
Sistemas de la CUN. El caso de estudio es una tienda pequeña de alimentos y productos para mascotas
que atiende pedidos por mostrador, teléfono y mensajería, y que no cuenta con infraestructura de
servidores ni presupuesto para plataformas en la nube. Sus procesos actuales dependen de cuadernos,
hojas de cálculo y mensajes, lo que dificulta controlar stock, evitar pedidos duplicados y conservar
trazabilidad.

El entorno operativo previsto es una red Wi-Fi o LAN privada de la tienda. Un PC Windows ejecuta
**PetFood Hub**, que hospeda la API, la base SQLite y la web compilada; los clientes acceden desde
navegadores o desde la app Android a la dirección IP del anfitrión. No se requiere Internet para
operar, aunque el PC anfitrión debe permitir el puerto `8000` en el firewall para redes privadas.

#### 1.4.2 Usuarios y actores

La Tabla II sintetiza los actores y partes interesadas que intervienen en el sistema y en su
evaluación académica.

**TABLA II. ACTORES Y PARTES INTERESADAS**

| Actor | Descripción | Necesidades principales |
|---|---|---|
| Cliente (`CUSTOMER`) | Persona que compra en la tienda web o Android. | Encontrar productos, comprar rápido, seguir su pedido y cancelar mientras esté pendiente. |
| Empleado (`STAFF`) | Personal de mostrador que opera el día a día. | Gestionar pedidos, productos, categorías e inventario; atender clientes. |
| Administrador (`ADMIN`) | Dueño o responsable de la tienda. | Todo lo del empleado más configuración, usuarios, reportes, auditoría y respaldos. |
| Anfitrión / Sistema | PC con PetFood Hub que aloja el servidor. | Operación estable, respaldos, visibilidad del estado del servidor y dirección LAN/QR. |
| Docente / evaluador | Revisor académico del proyecto. | Evidencia de calidad, trazabilidad, métricas, documentación y sustentación. |

#### 1.4.3 Condiciones técnicas y operativas

El anfitrión requiere **Windows 10/11 x64**; los clientes móviles requieren **Android 8.0 o
superior** y conexión a la misma red Wi-Fi. La solución se implementa con Python 3.12, FastAPI [9],
SQLAlchemy 2, Alembic y SQLite en modo WAL [10] en el servidor; PySide6 [16] en el escritorio; React
19, TypeScript, Vite y Tailwind CSS en la web; y Kotlin con Jetpack Compose [11] en Android. Los
datos se almacenan en `%LOCALAPPDATA%\PetFood`, lo que simplifica respaldos y evita permisos de
administrador. Los entregables son un instalador y un ejecutable portable para Windows, un APK de
Android y el código web servido por la API.

El alcance excluye pasarelas de pago reales, facturación electrónica, notificaciones push, múltiples
sucursales, publicación en Play Store y cifrado TLS en la LAN. Esta última condición se documenta
como riesgo residual aceptado para el alcance académico en una red privada de confianza, sin datos
de tarjetas. La verificación se realiza con pruebas automatizadas, análisis estático, prueba de
carga y revisión de artefactos instalables.

---

## Capítulo 2: Aplicación

### 2.1 Descripción y análisis del caso base (calidad en el proceso)

#### 2.1.1 Origen y tipo de software

**PetFood fue creado desde cero.** No se partió de un programa existente ni de un producto
comercial adaptado: el equipo definió el alcance, los requisitos, la arquitectura, el modelo de
datos, el código, las pruebas y los artefactos de distribución específicamente para este proyecto.
El repositorio inicia con la primera entrega del sistema y evoluciona mediante iteraciones
semanales registradas en Git; las decisiones de arquitectura se conservan como ADR [12].

El producto es un **sistema de información transaccional multiplataforma** de tipo cliente-servidor
en red local. Integra tres entornos de usuario —aplicación de escritorio, sitio web y aplicación
Android— sobre una única API REST y una base SQLite. El escritorio cumple un doble rol: es el panel
administrativo nativo y el anfitrión que inicia el servidor uvicorn, sirve la web compilada y
gestiona respaldos. La web atiende la tienda y el panel administrativo; Android atiende al cliente
final. Esta separación permite compartir reglas de negocio en el backend y reducir la duplicación
de lógica entre clientes.

#### 2.1.2 Arquitectura y diseño

La arquitectura sigue una organización por capas y responsabilidades separadas [14]. En el backend,
los routers exponen los contratos REST, los servicios concentran las reglas de dominio, los modelos
SQLAlchemy representan la persistencia y los esquemas Pydantic validan entradas y salidas. La API
usa FastAPI [9] por su tipado, rendimiento y generación de OpenAPI; SQLite en modo WAL [10]
simplifica la operación local y el respaldo; PySide6 [16] proporciona la interfaz nativa de
escritorio; y Jetpack Compose [11] implementa la interfaz Android. La Fig. 1 resume el despliegue.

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

El diagrama de casos de uso (Fig. 2) delimita las interacciones principales de cliente, empleado y
administrador con el sistema. Los casos se agrupan en compra, operación de tienda y gobierno del
sistema; el detalle completo de los 18 casos y su relación con los requisitos está en la
documentación UML del repositorio.

```mermaid
flowchart LR
    Cliente([Cliente])
    Empleado([Empleado])
    Admin([Administrador])
    subgraph PetFood["Sistema PetFood"]
        UC1((Explorar catálogo y buscar))
        UC2((Gestionar carrito y crear pedido))
        UC3((Consultar y cancelar pedido pendiente))
        UC4((Gestionar pedidos e inventario))
        UC5((Administrar catálogo y usuarios))
        UC6((Configurar tienda, reportes y respaldos))
    end
    Cliente --> UC1
    Cliente --> UC2
    Cliente --> UC3
    Empleado --> UC1
    Empleado --> UC4
    Admin --> UC4
    Admin --> UC5
    Admin --> UC6
    UC2 -.->|incluye| UC1
    UC3 -.->|consulta| UC2
```

*Fig. 2. Diagrama de casos de uso principales del sistema.*

El diagrama de clases (Fig. 3) presenta las entidades centrales del dominio y sus relaciones. El
modelo completo, con atributos, claves y métodos, se encuentra en [`docs/uml/README.md`](../uml/README.md).

```mermaid
classDiagram
    direction LR
    class User {
        +int id
        +str name
        +str email
        +Role role
        +bool is_active
    }
    class Address {
        +int id
        +str label
        +str line1
        +str city
        +bool is_default
    }
    class Category {
        +int id
        +str name
        +str slug
        +bool is_active
    }
    class Product {
        +int id
        +str name
        +int price_cents
        +int stock
        +bool is_active
    }
    class Order {
        +int id
        +str code
        +OrderStatus status
        +PaymentStatus payment_status
        +int total_cents
    }
    class OrderItem {
        +int id
        +str product_name
        +int unit_price_cents
        +int quantity
    }
    class OrderHistory {
        +int id
        +OrderStatus status
        +str note
        +datetime created_at
    }
    class InventoryMovement {
        +int id
        +str kind
        +int quantity
        +int stock_after
    }
    User "1" --> "*" Address
    User "1" --> "*" Order
    Category "1" --> "*" Product
    Product "1" --> "*" OrderItem
    Order "1" --> "*" OrderItem
    Order "1" --> "*" OrderHistory
    Product "1" --> "*" InventoryMovement
```

*Fig. 3. Diagrama de clases del dominio (versión resumida).*

El modelo relacional (Fig. 4) gira alrededor de `users`, `products`, `categories`, `orders`,
`order_items`, `order_history`, `inventory_movements`, `favorites`, `refresh_tokens`, `store_config`
y `audit_logs`. Todas las relaciones usan claves foráneas activas (`PRAGMA foreign_keys=ON`). Los
importes son enteros en unidades menores (`price_cents`, `total_cents`, etc.); los pedidos congelan
nombre y precio de cada producto para preservar la historia aunque el catálogo cambie.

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

*Fig. 4. Modelo entidad-relación simplificado.*

Los pedidos siguen la máquina de estados de la Fig. 5. Las transiciones se validan en el backend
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

*Fig. 5. Máquina de estados del pedido.*

La Fig. 6 muestra la secuencia de creación de un pedido. El cliente confirma el carrito desde la web
o Android; la API valida la sesión y delega en el servicio de pedidos, que comprueba idempotencia,
descuenta stock de forma condicional y registra pedido, ítems, historial, movimiento de inventario y
auditoría en una misma transacción. Si una línea no tiene stock suficiente, se revierte la
transacción completa y se devuelve un error normalizado.

```mermaid
sequenceDiagram
    actor Cliente
    participant UI as Web / Android
    participant API as FastAPI /api/v1/orders
    participant SVC as OrderService
    participant DB as SQLite WAL
    Cliente->>UI: Confirma carrito y entrega
    UI->>API: POST /orders (client_order_id)
    API->>SVC: create_order(...)
    SVC->>DB: Buscar client_order_id
    alt Pedido ya existe
        DB-->>SVC: Pedido existente
        SVC-->>API: Pedido (idempotente)
    else Pedido nuevo
        SVC->>DB: UPDATE stock condicional
        alt Stock suficiente
            SVC->>DB: INSERT order, items, history, movement
            DB-->>SVC: Commit
            SVC-->>API: Pedido creado
        else Stock insuficiente
            SVC->>DB: Rollback
            SVC-->>API: ConflictError 409
        end
    end
    API-->>UI: 201/200 o error normalizado
    UI-->>Cliente: Confirmación o mensaje
```

*Fig. 6. Secuencia de creación de un pedido con control de stock e idempotencia.*

Las reglas de negocio críticas son:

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

Las decisiones de arquitectura se documentan en 11 ADR. Las más relevantes son: backend
Python/SQLite (ADR-001), dinero en unidades menores (ADR-002), escritorio como anfitrión (ADR-003),
autenticación JWT corta más refresh opaco revocable (ADR-004), HTTP en LAN como riesgo aceptado
(ADR-005), web estática con CSP servida por la API (ADR-006), ausencia de pasarela de pago
(ADR-007), empaquetado PyInstaller más Inno Setup (ADR-008), Android nativo con OkHttp (ADR-009) y
pruebas como código (ADR-010) [12].

En seguridad se aplican contraseñas con Argon2id [3], tokens JWT de acceso de corta duración y
refresh tokens opacos rotados y revocables [4], control de acceso por roles, validación de entradas,
carga segura de imágenes, cabeceras CSP, auditoría, respaldos verificados y análisis estático con
Bandit [5]. Las prácticas se alinean con controles reconocidos de OWASP [15] y con el SGSI
documentado según ISO/IEC 27001 [2]. El riesgo de operar por HTTP en una LAN privada se documenta y
acepta explícitamente, con recomendaciones de TLS para producción.

#### 2.1.3 Gestión de la calidad durante la construcción

El proceso de construcción fue **iterativo-incremental** durante seis semanas. Cada iteración
siguió el ciclo: refinar requisitos, actualizar diseño (UML/ADR), implementar, verificar con pruebas
y análisis estático, y registrar lecciones y no conformidades. La Tabla III presenta el cronograma
con los entregables verificables de cada semana.

**TABLA III. CRONOGRAMA Y ENTREGABLES**

| Semana | Actividad | Entregables verificables |
|---|---|---|
| 1 | Requisitos, arquitectura, modelo de datos, ADR, API base | `requisitos.md`, `uml/`, `adr/`, migración inicial + seed |
| 2 | Autenticación, catálogo, pedidos, inventario, auditoría, datos demo, pruebas | API v1, 39 pruebas de integración |
| 3 | Tienda web y panel administrativo | Build React servido por la API, 23 pruebas Vitest |
| 4 | PetFood Hub (escritorio): servidor, asistente, respaldos, páginas y datos demo | 45 pruebas de escritorio, capturas |
| 5 | App Android Compose | APK depurado, 6 pruebas unitarias, lint |
| 6 | Empaquetado, documentación ISO/QA, métricas, video | Instalador `.exe`, ZIP portable, APK, documentos, checksums |

La gestión de requisitos y cambios se apoyó en identificadores únicos (`RF-xx`, `RNF-xx` y
`RN-xx`) mantenidos en un documento versionado, cambios de arquitectura registrados como ADR [12] y
control de versiones con Git. La gestión de la calidad definió ocho objetivos medibles (Tabla IV) y
automatizó su medición con `scripts/quality.ps1`, que ejecuta Ruff, pytest con cobertura, Bandit,
pip-audit, Radon, ESLint, Vitest y el build web; los resultados se conservan en `qa/`.

**TABLA IV. OBJETIVOS DE CALIDAD Y RESULTADOS**

| Objetivo | Indicador | Meta | Resultado |
|---|---|---|---|
| Completitud funcional | RF prioridad M/S implementados | 100 % | 39/39 (100 %) |
| Cobertura | Ramas API + escritorio | ≥ 80 % | 88 % |
| Análisis estático | Hallazgos Ruff + Bandit | 0 | 0 + 0 |
| Dependencias | Vulnerabilidades corregibles | 0 | 0 (1 residual mitigada) |
| Desempeño | p95 con 20 usuarios | < 300 ms | 110 ms, 0 % errores |
| Mantenibilidad | Complejidad promedio Radon | ≤ 5 (A) | 3,09 (A) |
| Distribución | Instalador + APK funcionales | 2 artefactos | Verificados |
| Documentación | Artefactos solicitados | 100 % | Completos; video pendiente de publicación |

El control de no conformidades permitió cerrar siete hallazgos con acciones correctivas y pruebas
de regresión (detalle en la sección 2.3 y en [`docs/iso/iso-9001.md`](../iso/iso-9001.md)). La
auditoría interna y la revisión de dirección simulada dejaron trazabilidad sobre decisiones,
riesgos residuales y trabajo futuro.

### 2.2 Informe de calidad del producto (código limpio)

El análisis técnico del código fuente se realizó sobre la versión final de los cuatro componentes
—API, escritorio, web y Android— con cinco criterios de Código Limpio: legibilidad, nomenclatura
significativa, modularidad, manejo de errores y ausencia de duplicación. La evaluación combinó
revisión estructural del código, herramientas automáticas y pruebas. La Tabla V resume el
resultado por componente.

**TABLA V. EVALUACIÓN DE CÓDIGO LIMPIO POR COMPONENTE**

| Componente | Legibilidad y nomenclatura | Modularidad | Manejo de errores | Ausencia de duplicación | Evidencias |
|---|---|---|---|---|---|
| API FastAPI | Nombres de dominio explícitos (`create_order`, `transition_order`, `find_by_client_order_id`); respuesta de error normalizada. | Routers → services → models; servicios de pedidos, catálogo, medios y slugs. | Excepciones de dominio y manejadores globales; validación Pydantic; rollback ante stock insuficiente. | Lógica de pedidos, stock y auditoría centralizada en servicios; una sola fuente de reglas. | Ruff 0; Bandit 0; Radon A; cobertura API 91 %. |
| Escritorio PySide6 | Módulos por responsabilidad (`config`, `bootstrap`, `server`, `backups`, `pages`); widgets y tema reutilizables. | Separación entre lógica de servidor, cliente HTTP, respaldos y páginas de interfaz. | `ApiClientError`, `BackupError`, `SetupError`; mensajes al usuario y validaciones previas. | Cliente HTTP, widgets, formato y tema compartidos entre páginas. | Ruff 0; Radon promedio A; cobertura escritorio ≈ 85 %; 45 pruebas. |
| Web React/TypeScript | Componentes y páginas con nombres de dominio; tipos estrictos; funciones de formato explícitas. | Contextos para sesión, carrito, configuración y avisos; `lib/` para API y formato; componentes reutilizables. | `ApiError` con errores por campo y `errorMessage`; reintento único ante 401. | Cliente HTTP centralizado en `src/lib/api.ts`; helpers de formato y UI compartidos. | ESLint 0; `tsc --noEmit` 0; 23 pruebas Vitest. |
| Android Kotlin/Compose | Entidades, pantallas y `AppViewModel` con nombres descriptivos; recursos de tema centralizados. | MVVM: `MainActivity`, `AppViewModel`, `ApiClient`, modelos, almacenamiento de sesión y pantallas Compose. | `ApiException` traducida a mensajes en español; validación de URL y estados de carga/error. | `Formatting.kt`, `Components.kt`, `ApiClient` y modelos compartidos por pantallas; misma lógica de formato probada. | 6 pruebas JUnit; lint 0 errores (23 avisos); Radon no aplica a Kotlin. |

**API REST.** La API consta de siete módulos de routers (`health`, `auth`, `catalog`, `customer`,
`admin_catalog`, `admin_orders`, `admin_system`) y servicios de dominio (`orders`, `catalog`,
`media`, `slugs`). La validación de entrada usa Pydantic v2 con mensajes en español; los errores se
normalizan en un sobre JSON `{"error": {"code", "message", "details"}}`. Todas las respuestas
incluyen cabeceras de seguridad; el middleware aplica la siguiente política:

```text
Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:;
  style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self';
  object-src 'none'; base-uri 'self'; frame-ancestors 'none'
X-Content-Type-Options: nosniff · X-Frame-Options: DENY · Referrer-Policy: no-referrer
```

El siguiente extracto conceptual evidencia la separación de responsabilidades, el manejo de errores
y la ausencia de duplicación de la regla de stock en el servicio de pedidos:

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

La gestión de imágenes se concentra en `services/media.py`: acepta JPG, PNG y WebP de hasta 2 MB,
verifica que el archivo sea una imagen válida, rechaza más de 25 megapíxeles, aplica orientación
EXIF, convierte a RGB y redimensiona a 1200 px como máximo, guardando un JPEG optimizado con nombre
UUID. La autenticación se concentra en un módulo de seguridad con Argon2id, JWT de 30 minutos,
refresh tokens opacos de 256 bits, rotación y revocación, limitador de intentos (5 intentos por 5
minutos por correo) y auditoría.

**Escritorio PetFood Hub.** La aplicación PySide6 se organiza en capas: `config.py` (rutas,
preferencias, IP LAN, QR), `bootstrap.py` (migraciones, primer administrador), `server.py`
(`ApiServer` con uvicorn en hilo y buffer de logs), `api_client.py` (httpx con renovación de tokens),
`backups.py`, `setup_wizard.py`, `login_page.py`, `main_window.py`, `widgets.py`, `theme.py` y
páginas en `pages/`. El panel de servidor muestra estado, URL local y LAN, QR, actividad reciente y
respaldos; permite iniciar, detener y reiniciar el servidor, y restaurar un respaldo deteniendo la
API, verificando el ZIP, reemplazando la base de forma atómica y reiniciando el servicio.

**Web de tienda y administración.** La web usa React 19 con React Router 7, contexto para sesión,
carrito, configuración y avisos, y Tailwind CSS v4 con tokens de diseño propios. El cliente HTTP
(`src/lib/api.ts`) gestiona el access token en memoria y el refresh token en `localStorage`,
reintenta una vez ante `401` y normaliza errores por campo. El carrito se persiste en
`localStorage` y limita cantidades al stock. El panel administrativo replica las funciones del
escritorio y respeta los roles. El build se copia a la API mediante el script `postbuild`, de modo
que un único origen sirve la aplicación y la API sin CORS.

**Aplicación Android.** La app usa una sola `MainActivity` con Jetpack Compose y un `AppViewModel`
(MVVM) que expone el estado mediante `mutableStateOf`. `ApiClient` (OkHttp y `org.json`) implementa
los mismos endpoints, renueva tokens y traduce errores a mensajes en español. La navegación se
resuelve con Navigation Compose: conexión al servidor, inicio, tienda, producto, carrito, checkout,
pedidos, detalle, cuenta, direcciones, favoritos, login y registro. La conexión se configura con la
URL LAN que muestra el escritorio, que además expone un código QR con esa dirección.

**Análisis estático, seguridad y mantenibilidad.** Los resultados completos son:

- **Ruff:** 0 errores y 0 avisos; formato verificado.
- **ESLint y TypeScript:** 0 errores; compilación estricta (`tsc --noEmit`).
- **Bandit:** 0 hallazgos sobre 9 628 líneas de código Python (se eliminó un `assert` en lógica de
  producción y se justificó el enlace a `0.0.0.0` con `# nosec B104`).
- **pip-audit:** 0 vulnerabilidades corregibles tras actualizar Pillow de 12.3.0 a 13.0.0, que
  resolvió 43 avisos. Queda `CVE-2026-137940` (ImageMath, sin parche): PetFood no usa ImageMath y
  recodifica toda imagen a JPEG, por lo que se documenta como riesgo residual no explotable.
- **Radon:** 554 bloques analizados; complejidad ciclomática promedio **A (3,09)**. Solo dos
  módulos alcanzan calificación B (12,8): `schemas.py` y `pages/products_page.py`, por su tamaño
  intrínseco; el resto se mantiene en A. El índice de mantenibilidad se ubica en A/B.
- **Lint Android:** 0 errores y 23 avisos (iconos duplicados, versiones de dependencias, etc.).

Como oportunidad de mejora se identifican los dos módulos con complejidad B, que concentran
responsabilidades intrínsecas (validación de contratos y diálogo de producto) y podrían dividirse
en el futuro sin alterar los contratos públicos. La duplicación de funciones de formato entre
lenguajes es deliberada para mantener la paridad de los clientes y está cubierta por pruebas en
Python, TypeScript y Kotlin. En conjunto, el código cumple los criterios de Código Limpio con
evidencia verificable y sin hallazgos estáticos pendientes.

### 2.3 Abordaje de normas ISO

PetFood aplica cuatro normas internacionales de calidad de forma complementaria. La Tabla VI
resume cómo se abordó cada una y las evidencias asociadas; el detalle ampliado se encuentra en
[`docs/iso/`](../iso/README.md).

**TABLA VI. APLICACIÓN Y EVIDENCIAS DE LAS NORMAS ISO**

| Norma | Enfoque en el proyecto | Evidencias principales |
|---|---|---|
| ISO 9001:2015 [1] | Gestión de la calidad del proceso: política, objetivos medibles, mapa de procesos, control de cambios, no conformidades y mejora continua (PHVA). | `docs/iso/iso-9001.md`; 8 objetivos; 7 NC cerradas; auditoría interna y revisión de dirección. |
| ISO/IEC 27001:2022 [2] | Seguridad de la información basada en riesgos: activos, matriz de riesgos y controles del Anexo A. | `docs/iso/iso-27001.md`; 10 activos; 18 riesgos; Argon2id, JWT, RBAC, CSP, auditoría, respaldos, Bandit y pip-audit. |
| ISO/IEC 25010:2023 [6] | Calidad del producto: nueve características evaluadas con medidas y evidencia. | `docs/iso/iso-25010.md`; requisitos, pruebas, cobertura, latencia, complejidad, seguridad y portabilidad. |
| ISO/IEC/IEEE 29119 e IEEE 29148 [7], [8] | Pruebas y especificación de requisitos: trazabilidad, riesgo, técnicas de diseño y documentación de resultados. | `docs/qa/plan-de-pruebas.md`, `docs/requisitos.md`, `docs/iso/iso-29119.md`; 113 pruebas, 154 verificaciones E2E y matriz de trazabilidad. |

**ISO 9001:2015.** Establece requisitos para un sistema de gestión de la calidad basado en procesos
y mejora continua [1]. En PetFood se materializó en una política de calidad, ocho objetivos
medibles, un mapa de procesos, siete no conformidades documentadas con acciones correctivas y una
revisión de dirección simulada. El ciclo PHVA se refleja en la planificación de cada iteración
(Tabla III), la ejecución de la construcción, la verificación con `scripts/quality.ps1` y la mejora
a partir de las NC y lecciones aprendidas. El detalle está en
[`docs/iso/iso-9001.md`](../iso/iso-9001.md).

**ISO/IEC 27001:2022.** Define un sistema de gestión de seguridad de la información basado en
riesgos [2]. Se elaboró un inventario de 10 activos, una matriz de 18 riesgos con probabilidad e
impacto y un mapeo de controles del Anexo A. Entre las prácticas adoptadas están Argon2id [3],
tokens JWT de corta duración con refresh tokens opacos rotados y revocables [4], control de acceso
basado en roles, validación estricta de entradas, carga segura de imágenes, cabeceras de seguridad
(CSP), bitácora de auditoría, respaldos verificados y análisis estático con Bandit [5]. El riesgo de
operar por HTTP en una LAN privada se documenta y acepta explícitamente, con recomendaciones de TLS
para producción; las prácticas se alinean con OWASP [15]. El detalle está en
[`docs/iso/iso-27001.md`](../iso/iso-27001.md).

**ISO/IEC 25010:2023.** Define nueve características de calidad del producto: adecuación funcional,
eficiencia de desempeño, compatibilidad, capacidad de interacción, fiabilidad, seguridad,
mantenibilidad, flexibilidad y protección (safety) [6]. PetFood evalúa cada característica con
medidas concretas —porcentaje de requisitos, pruebas aprobadas, latencia p95, cobertura,
complejidad, vulnerabilidades y tamaño de artefactos— y concluye un desempeño satisfactorio en el
alcance académico, con brechas documentadas como trabajo futuro. El detalle está en
[`docs/iso/iso-25010.md`](../iso/iso-25010.md).

**ISO/IEC/IEEE 29119 e IEEE 29148.** ISO/IEC/IEEE 29119 [7] estructura las pruebas en procesos
organizacionales, de gestión y dinámicos, con énfasis en trazabilidad, diseño basado en riesgo y
documentación de resultados; IEEE 29148 [8] orienta la especificación de requisitos. PetFood aplica
estas ideas con un plan de pruebas, 113 pruebas automatizadas, técnicas de partición de
equivalencia, valores límite, transición de estados y conjetura de errores, y evidencias generadas
por herramientas. La matriz de trazabilidad relaciona los 39 requisitos funcionales con las pruebas
y los resultados se conservan en `qa/`.

### 2.4 Reporte métrico

El reporte cuantitativo se organiza en tres niveles —proyecto, proceso y producto— con resultados
obtenidos sobre la versión 1.0.0 al 31 de diciembre de 2026. Todas las cifras provienen de
herramientas ejecutadas sobre el código final y son reproducibles con `scripts/quality.ps1`; el
detalle ampliado está en [`docs/metrics/README.md`](../metrics/README.md).

#### 2.4.1 Métricas de proyecto

La Tabla VII presenta tiempos, cumplimiento de planificación y avance. El cronograma planificó seis
semanas; los entregables técnicos de las seis iteraciones están construidos y verificados, mientras
que el video de sustentación continúa pendiente de grabación y publicación, por lo que el cierre de
la semana 6 es parcial.

**TABLA VII. MÉTRICAS DE PROYECTO**

| Indicador | Planificado / meta | Resultado observado | Evidencia |
|---|---|---|---|
| Duración | 6 semanas | Cronograma técnico de 6 semanas; consolidación en Git del 28 al 31 de diciembre de 2026 | Tabla III; historial Git |
| Cumplimiento de hitos | 6 semanas con entregables | 5 hitos técnicos cerrados; video de sustentación pendiente (cierre parcial de semana 6) | `release/`, `qa/`, este documento |
| Alcance funcional | 39 RF y 16 RNF | 39/39 RF y 16/16 RNF implementados y verificados | `docs/requisitos.md`; pruebas |
| Artefactos de distribución | Instalador, ZIP, APK | 3/3 verificados con checksums | `release/`; `qa/` |
| Avance técnico | 100 % de requisitos y artefactos | 100 % del alcance técnico; video 0/1 | Tablas IV y XII |
| Tamaño del producto | No estimado inicialmente | 131 archivos y 26 418 líneas aproximadas | `docs/metrics/README.md` |
| Contribución en Git | 4 integrantes | 13 commits, 2 contribuyentes, 0 pull requests al corte | GitHub del proyecto |
| Tiempos de verificación | Suite automatizada | ≈ 3 min pruebas; ≈ 1 min E2E; 30 s carga | `qa/` |

#### 2.4.2 Métricas de proceso

Las siete no conformidades registradas se clasificaron según la fase o técnica que las reveló
(Tabla VIII). Todas fueron corregidas y verificadas con pruebas de regresión; la densidad de
defectos se reporta en la sección 2.4.3.

**TABLA VIII. DEFECTOS Y NO CONFORMIDADES POR FASE**

| Fase o técnica de detección | No conformidades | Total | Participación |
|---|---|---|---:|
| Análisis estático y seguridad | NC-05 (`assert`/Bandit), NC-06 (Pillow) | 2 | 28,6 % |
| Construcción y pruebas unitarias | NC-07 (sintaxis/prueba Android) | 1 | 14,3 % |
| Pruebas de integración | NC-01 (historial en caché), NC-02 (filtros booleanos) | 2 | 28,6 % |
| Pruebas de interfaz y aceptación | NC-03 (imagen semilla), NC-04 (etiquetas superpuestas) | 2 | 28,6 % |
| **Total** | **7 NC cerradas** | **7** | **100 %** |

La Tabla IX resume las suites ejecutadas. Las pruebas de API usan SQLite real migrado en directorios
temporales; las de escritorio levantan el servidor uvicorn real en un puerto libre y operan la
interfaz con pytest-qt en modo `offscreen`.

**TABLA IX. RESULTADOS DE PRUEBAS AUTOMATIZADAS**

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
Tabla X presenta la cobertura por módulo de la API.

**TABLA X. COBERTURA DE RAMAS DE LA API (EXTRACTO)**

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

#### 2.4.3 Métricas de producto

La prueba de carga se ejecutó con Locust [17]: 20 usuarios concurrentes durante 30 segundos (80 %
navegación de catálogo, 20 % compradores que se registran, crean un pedido de recogida y consultan
sus pedidos). La Tabla XI resume los resultados y la Tabla XII consolida las métricas de producto.

**TABLA XI. RESULTADOS DE LA PRUEBA DE CARGA**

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

**TABLA XII. MÉTRICAS DE PRODUCTO**

| Dimensión | Indicador | Resultado |
|---|---|---|
| Completitud funcional | Requisitos funcionales y no funcionales | 39/39 RF (100 %); 16/16 RNF (100 %) |
| Corrección | Pruebas automatizadas y E2E | 113/113 (100 %); 154/154 E2E (100 %) |
| Mantenibilidad | Cobertura de ramas Python; Radon CC; lint | 88 %; promedio A (3,09); Ruff/ESLint 0 |
| Mantenibilidad | Índice de mantenibilidad (MI) | Mayoría A; 2 módulos B (`schemas.py`, `products_page.py`) |
| Fiabilidad | Densidad de fallos | 0,26 defectos/KLOC (7 NC / 26,4 KLOC) |
| Eficiencia de desempeño | Carga LAN; p95; errores | 20 usuarios; 110 ms; 0/306 errores |
| Seguridad | Hallazgos estáticos y dependencias | Bandit 0; 0 vulnerabilidades corregibles; 1 residual mitigada |
| Portabilidad | Artefactos instalables | Instalador 51,5 MB; ZIP 68,9 MB; APK 10,6 MB; web 507,5 kB JS |
| Tamaño del producto | Archivos y líneas | 131 archivos; 26 418 líneas aproximadas |

El costo de Argon2id en registro es intencional y sigue siendo inferior a 0,5 s. La creación de
pedidos (incluida la transacción con descuento de stock e historial) mostró p95 de 165 ms. La
densidad de fallos es baja porque las pruebas y el análisis estático se ejecutaron de forma
incremental; los siete defectos corresponden a las no conformidades documentadas.

#### 2.4.4 Análisis de resultados

Los resultados confirman las hipótesis de diseño: (1) FastAPI más SQLite WAL ofrece latencias de
decenas de milisegundos para decenas de usuarios en LAN, suficientes para una tienda pequeña; (2)
el escritorio como anfitrión simplifica el despliegue y hace viable el respaldo y la restauración
guiados; (3) la disciplina de pruebas y análisis estático detectó defectos que las pruebas manuales
no habrían encontrado (etiquetas superpuestas en tablas, historial en caché de SQLAlchemy, imagen
semilla con URL inconsistente); y (4) el costo de mantener paridad funcional entre tres clientes se
reduce cuando las reglas viven en el backend y los formatos están cubiertos por pruebas unitarias
en cada lenguaje.

### 2.5 Evidencia del producto multiplataforma y sustentación (enlaces)

#### 2.5.1 Producto multiplataforma

PetFood se entrega como un sistema completo y funcional con tres entornos integrados sobre la misma
API: sitio web, aplicación de escritorio y aplicación móvil. El repositorio GitHub se utiliza como
repositorio DevOps equivalente, es público y permite lectura al evaluador; contiene el código fuente
de los tres entornos, los artefactos compilados, los diagramas UML, las evidencias de QA, los
reportes de métricas y el README con instrucciones de instalación y ejecución. La Tabla XIII
relaciona cada entorno con su implementación y su enlace directo.

**TABLA XIII. PRODUCTO MULTIPLATAFORMA Y ENLACES DE EVIDENCIA**

| Entorno | Implementación | Artefacto o acceso directo |
|---|---|---|
| Sitio web | React 19, TypeScript, Vite y Tailwind CSS; servido por la API en `/` y `/admin`. | Código: [apps/web](https://github.com/carlosvermore/PetFood/tree/main/apps/web). Ejecución local: `http://127.0.0.1:8000/` con PetFood Hub en marcha. |
| Aplicación de escritorio | Python 3.12 + PySide6 + uvicorn embebido; panel administrativo y anfitrión LAN. | Instalador: [PetFoodHub-Setup-1.0.0-windows-x64.exe](https://github.com/carlosvermore/PetFood/raw/main/release/PetFoodHub-Setup-1.0.0-windows-x64.exe). Portable: [ZIP](https://github.com/carlosvermore/PetFood/raw/main/release/PetFoodHub-1.0.0-windows-x64-portable.zip). |
| Aplicación móvil | Kotlin + Jetpack Compose + OkHttp; catálogo, carrito, checkout, pedidos, favoritos y direcciones. | APK: [PetFood-1.0.0-android-debug.apk](https://github.com/carlosvermore/PetFood/raw/main/release/PetFood-1.0.0-android-debug.apk). |
| Repositorio DevOps | GitHub público con código, UML, QA, métricas y documentación. | [Repositorio PetFood](https://github.com/carlosvermore/PetFood) · [README](https://github.com/carlosvermore/PetFood/blob/main/README.md) · [UML](https://github.com/carlosvermore/PetFood/blob/main/docs/uml/README.md) · [QA](https://github.com/carlosvermore/PetFood/tree/main/qa) |

El stack tecnológico cumple la recomendación de la actividad: Python con FastAPI en el backend,
Kotlin con Jetpack Compose en Android, PySide6 en escritorio y React/TypeScript en web. La
validación de artefactos verificó la instalación silenciosa del instalador, el arranque del
ejecutable instalado y del portable (health-check, 10 productos, imágenes, login, tablero y CSV), la
desinstalación y la generación del APK (`com.petfood.app`, versión 1.0.0, `minSdk 26`,
`targetSdk 35`). Los hashes SHA-256 están en
[`release/SHA256SUMS.txt`](https://github.com/carlosvermore/PetFood/blob/main/release/SHA256SUMS.txt).
Las Figs. 7 y 8 muestran el tablero y la bandeja de pedidos del escritorio; las demás capturas están
en [`docs/evidencias/desktop/`](../evidencias/desktop/).

![Tablero de PetFood Hub](../evidencias/desktop/01-tablero.png)

*Fig. 7. Tablero con indicadores, gráfico semanal y pedidos recientes.*

![Bandeja de pedidos](../evidencias/desktop/03-pedidos.png)

*Fig. 8. Bandeja de pedidos con detalle, historial y acciones de transición.*

#### 2.5.2 Enlace del video de sustentación

El video de sustentación debe estar publicado con verificación visual habilitada y mostrar a los
cuatro integrantes del equipo con cámara activa explicando el funcionamiento del sistema, los
hallazgos de calidad y la aplicación de las normas ISO. El guion de grabación se encuentra en
[`docs/video-guion.md`](../video-guion.md).

**Enlace del video de sustentación:** [pegar aquí el enlace al video grabado por el equipo]

#### 2.5.3 Distribución del trabajo del equipo

La Tabla XIV presenta la distribución de responsabilidades y porcentajes de participación del
equipo.

**TABLA XIV. DISTRIBUCIÓN DEL TRABAJO DEL EQUIPO**

| Integrante | Responsabilidades principales | Porcentaje |
|---|---|---|
| Carlos Andres Vergara Morelo | Backend / API / base de datos / seguridad | 50 % |
| Jaiber Raul Espitia Espitia | Escritorio / empaquetado / documentación ISO | 20 % |
| Harold | Web / móvil | 20 % |
| Integrante 4 | Requisitos / pruebas / métricas / apoyo QA | 10 % |

---

## Capítulo 3: Conclusiones

### 3.1 Estado final del proyecto

PetFood demuestra que es posible construir, en un plazo académico de seis semanas, un sistema
multiplataforma completo para una tienda de mascotas que opera en red local, con calidad medida y
evidencia reproducible. Se implementaron 39 requisitos funcionales y 16 no funcionales; se
obtuvieron 113 pruebas automatizadas aprobadas, 154 verificaciones funcionales E2E sin fallos, 88 %
de cobertura de ramas, cero hallazgos de seguridad estática, un desempeño de 110 ms en el percentil
95 con 20 usuarios concurrentes y artefactos instalables verificados para Windows y Android.

Frente al objetivo inicial, el estado final es **satisfactorio en el alcance técnico**: el sistema
es operable sin Internet, integra tres entornos de usuario, aplica controles de seguridad y
documenta su proceso de calidad con siete no conformidades resueltas. El enfoque ISO
9001/27001/25010/29119 aportó estructura: requisitos trazables, riesgos explícitos, métricas
objetivas y un proceso de mejora documentado. Como pendiente de cierre del entregable académico
permanece la grabación y publicación del video de sustentación y la identificación definitiva del
integrante 4.

### 3.2 Ventajas y retos

**Ventajas obtenidas.**

- **Operación local sin costos recurrentes:** el servidor embebido en el escritorio elimina la
  necesidad de hosting, Internet y pasarelas de pago con comisiones.
- **Una sola fuente de reglas:** la API centraliza autenticación, stock, idempotencia y estados, lo
  que reduce la divergencia entre escritorio, web y Android.
- **Calidad verificable:** pruebas automatizadas, cobertura, análisis estático, métricas, ADR y UML
  permiten reproducir y auditar los resultados.
- **Despliegue guiado:** instalador, ZIP portable, APK y README con instrucciones facilitan la
  puesta en marcha por parte de un usuario final.
- **Trazabilidad de seguridad y proceso:** el SGSI, el plan de pruebas y la gestión de no
  conformidades dejan evidencia objetiva de las decisiones y correcciones.

**Retos y limitaciones.**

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
   limitaciones del entorno.
5. **Accesibilidad y usabilidad.** No se aplicó una auditoría WCAG formal ni encuestas SUS; la
   evaluación es heurística y basada en criterios de diseño.
6. **Dependencia residual de Pillow.** El aviso `CVE-2026-137940` no tiene parche; su explotación
   requiere `ImageMath` con operandos específicos, funcionalidad que PetFood no utiliza.
7. **APK de depuración.** El APK entregado está firmado con la clave de depuración; para
   distribución real se requiere firma de producción y publicación en Play Store.

### 3.3 Importancia en la vida profesional

El proyecto evidencia que la calidad de software no se reduce a corregir errores al final, sino que
se construye desde los requisitos, el diseño, la codificación y la verificación. Aplicar ISO 9001,
ISO/IEC 27001, ISO/IEC 25010 e ISO/IEC/IEEE 29119 permitió comprender cómo se traduce una norma en
prácticas concretas: requisitos verificables, matriz de riesgos, controles de seguridad, métricas y
acciones correctivas. Esta experiencia es directamente transferible al ejercicio profesional del
ingeniero de sistemas, donde la evidencia objetiva, la trazabilidad y la mejora continua sustentan
la confianza en los productos de software.

Asimismo, el proyecto fortalece competencias técnicas y transversales: diseño de arquitecturas
multiplataforma, integración de API y clientes, automatización de pruebas, análisis estático,
empaquetado y documentación. La gestión de no conformidades y la elaboración de este informe
muestran que medir, reconocer limitaciones y documentar decisiones es parte esencial del trabajo
responsable en ingeniería.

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

[18] B. Kitchenham y S. L. Pfleeger, «Software quality: the elusive target», *IEEE Software*, vol. 13, n.º 1, pp. 12–21, 1996, doi: 10.1109/52.476281. [En línea]. Disponible en: <https://doi.org/10.1109/52.476281>

[19] T. Dybå y T. Dingsøyr, «Empirical studies of agile software development: A systematic review», *Information and Software Technology*, vol. 50, n.º 9–10, pp. 833–859, 2008, doi: 10.1016/j.infsof.2008.01.006. [En línea]. Disponible en: <https://doi.org/10.1016/j.infsof.2008.01.006>

[20] F. J. Pino, F. García y M. Piattini, «Software process improvement in small and medium software enterprises: a systematic review», *Software Quality Journal*, vol. 16, n.º 2, pp. 237–261, 2008, doi: 10.1007/s11219-007-9038-z. [En línea]. Disponible en: <https://doi.org/10.1007/s11219-007-9038-z>
