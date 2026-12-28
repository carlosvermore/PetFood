# Modelado UML y arquitectura — PetFood

Diagramas en sintaxis **Mermaid** (GitLab y GitHub los renderizan directamente). Cada diagrama
enlaza con los requisitos de [`docs/requisitos.md`](../requisitos.md) y con las decisiones de
arquitectura de [`docs/adr/README.md`](../adr/README.md).

## 1. Casos de uso

```mermaid
flowchart LR
    Cliente([Cliente / CUSTOMER])
    Empleado([Empleado / STAFF])
    Admin([Administrador / ADMIN])
    Sistema([Sistema PetFood])

    subgraph Tienda["Tienda (web y Android)"]
        U1((Explorar catálogo y buscar))
        U2((Registrarse e iniciar sesión))
        U3((Gestionar carrito y finalizar compra))
        U4((Seguir pedido))
        U5((Cancelar pedido pendiente))
        U6((Gestionar direcciones y favoritos))
    end

    subgraph Operacion["Operación de tienda"]
        U7((Gestionar pedidos y avanzar estados))
        U8((Registrar pago recibido))
        U9((Gestionar productos e imágenes))
        U10((Gestionar categorías))
        U11((Ajustar inventario y ver movimientos))
        U12((Consultar clientes))
        U13((Exportar ventas a CSV))
    end

    subgraph Gobierno["Gobierno y administración"]
        U14((Configurar tienda, moneda y entrega))
        U15((Gestionar usuarios y roles))
        U16((Consultar tablero y auditoría))
        U17((Operar servidor local, respaldo y restauración))
        U18((Asistente de primera ejecución))
    end

    Cliente --> U1
    Cliente --> U2
    Cliente --> U3
    Cliente --> U4
    Cliente --> U5
    Cliente --> U6

    Empleado --> U7
    Empleado --> U8
    Empleado --> U9
    Empleado --> U10
    Empleado --> U11
    Empleado --> U12
    Empleado --> U13

    Admin --> U7
    Admin --> U9
    Admin --> U11
    Admin --> U14
    Admin --> U15
    Admin --> U16
    Admin --> U17
    Admin --> U18
    U18 -.->|siembra base y admin| Sistema
```

## 2. Arquitectura de componentes

```mermaid
flowchart TB
    subgraph Host["PC anfitrión Windows — PetFood Hub (PySide6)"]
        UI["Panel administrativo nativo<br/>Tablero · Pedidos · Productos · Inventario · Configuración · Reportes · Auditoría"]
        CTRL["Servidor local y respaldos<br/>inicio/detención · URL LAN · QR · backup/restore"]
        API["API FastAPI (uvicorn en hilo)<br/>/api/v1 · JWT + RBAC · OpenAPI local"]
        DOM["Servicios de dominio<br/>orders · catalog · media · slugs · throttle"]
        DB[("SQLite WAL<br/>petfood.db")]
        MEDIA[("Medios<br/>seed/ y uploads/products/")]
        SPA["Web compilada (React/Vite)<br/>servida en / y /admin"]
        API --> DOM --> DB
        API --> MEDIA
        API --> SPA
        UI -->|httpx REST| API
        CTRL --> API
        CTRL --> DB
        CTRL --> MEDIA
    end

    Browser["Navegador del cliente o del personal"] -->|"HTTP LAN /"| SPA
    Browser -->|"HTTP LAN /api/v1"| API
    Mobile["App Android (Kotlin + Compose)<br/>OkHttp + Coil"] -->|"HTTP LAN /api/v1"| API
    WebAdmin["Panel web /admin"] -->|"HTTP LAN /api/v1"| API
```

**Capas de la API**

```mermaid
flowchart LR
    R["routers/<br/>health · auth · catalog · customer · admin_catalog · admin_orders · admin_system"] --> D["deps.py<br/>sesión BD, usuario actual, require_staff / require_admin"]
    R --> S["services/<br/>orders · catalog · media · slugs"]
    R --> SCH["schemas.py<br/>Pydantic: validación y contratos"]
    S --> M["models.py<br/>SQLAlchemy 2"]
    D --> SEC["security.py · throttle.py<br/>Argon2id · JWT · refresh tokens · límite de intentos"]
    S --> DB[("SQLite WAL")]
    M --> DB
    R --> A["audit.py<br/>bitácora de auditoría"]
    A --> DB
```

## 3. Despliegue en red local

```mermaid
flowchart LR
    subgraph LAN["Red Wi-Fi / LAN privada de la tienda"]
        PC["PC anfitrión Windows 10/11<br/>PetFoodHub.exe (puerto 8000)<br/>API + SQLite + Web + panel"]
        T1["Teléfono Android del cliente<br/>App PetFood (APK)"]
        T2["Portátil o PC del personal<br/>Navegador → http://IP-LAN:8000/admin"]
        T3["Teléfono o PC del cliente<br/>Navegador → http://IP-LAN:8000"]
    end
    Impresora["Impresora / respaldos locales<br/>release/SHA256SUMS.txt"]
    PC -.->|copia de respaldo ZIP| Impresora
    T1 <-->|HTTP :8000 /api/v1| PC
    T2 <-->|HTTP :8000| PC
    T3 <-->|HTTP :8000| PC
```

> El tráfico viaja sin TLS por la LAN privada; el riesgo está aceptado y mitigado con controles
> organizativos (ver ISO 27001). El PC anfitrión debe permitir el puerto 8000 en el firewall para
> redes privadas.

## 4. Diagrama de clases

```mermaid
classDiagram
    direction LR

    class User {
        +int id
        +str name
        +str email
        +str phone
        +str password_hash
        +Role role
        +bool is_active
        +datetime created_at
        +datetime last_login_at
    }
    class Address {
        +int id
        +int user_id
        +str label
        +str recipient_name
        +str phone
        +str line1
        +str city
        +str notes
        +bool is_default
    }
    class Category {
        +int id
        +str name
        +str slug
        +str description
        +str icon
        +int sort_order
        +bool is_active
    }
    class Product {
        +int id
        +int category_id
        +str name
        +str slug
        +str description
        +int price_cents
        +int compare_at_price_cents
        +int stock
        +int low_stock_threshold
        +str image_url
        +bool is_active
        +bool is_featured
        +is_on_sale() bool
        +discount_percent() int
        +is_low_stock() bool
    }
    class Order {
        +int id
        +str code
        +int customer_id
        +OrderStatus status
        +FulfillmentType fulfillment_type
        +PaymentMethod payment_method
        +PaymentStatus payment_status
        +int subtotal_cents
        +int delivery_fee_cents
        +int total_cents
        +str address_recipient
        +str address_phone
        +str address_line1
        +str address_city
        +str notes
        +str client_order_id
        +datetime created_at
        +datetime confirmed_at
        +datetime ready_at
        +datetime delivered_at
        +datetime cancelled_at
        +int item_count() int
    }
    class OrderItem {
        +int id
        +int order_id
        +int product_id
        +str product_name
        +int unit_price_cents
        +int quantity
        +int line_total_cents
    }
    class OrderHistory {
        +int id
        +int order_id
        +OrderStatus from_status
        +OrderStatus to_status
        +int changed_by
        +str note
        +datetime created_at
    }
    class InventoryMovement {
        +int id
        +int product_id
        +int delta
        +InventoryReason reason
        +int order_id
        +int created_by
        +str note
        +int stock_after
        +datetime created_at
    }
    class Favorite {
        +int user_id
        +int product_id
        +datetime created_at
    }
    class RefreshToken {
        +int id
        +int user_id
        +str token_hash
        +datetime expires_at
        +datetime revoked_at
        +datetime created_at
    }
    class StoreConfig {
        +int id
        +str store_name
        +str tagline
        +str currency
        +int currency_decimals
        +int delivery_fee_cents
        +bool pickup_enabled
        +bool delivery_enabled
        +bool is_seeded
    }
    class AuditLog {
        +int id
        +int user_id
        +str action
        +str entity
        +str entity_id
        +json detail
        +datetime created_at
    }

    User "1" --> "0..*" Address : posee
    User "1" --> "0..*" Order : realiza
    User "1" --> "0..*" RefreshToken : emite
    User "1" --> "0..*" Favorite : marca
    User "0..1" --> "0..*" AuditLog : actor
    Category "1" --> "0..*" Product : agrupa
    Product "1" --> "0..*" OrderItem : referenciado
    Product "1" --> "0..*" InventoryMovement : registra
    Product "1" --> "0..*" Favorite : es
    Order "1" *-- "1..*" OrderItem : contiene
    Order "1" *-- "1..*" OrderHistory : registra
    Order "0..1" --> "0..*" InventoryMovement : origina
```

**Servicios y reglas**

```mermaid
classDiagram
    class OrderService {
        +create_order(db, user, payload, settings) Order
        +transition_order(db, order, status, actor, note) Order
        +cancel_order_by_customer(db, order_id, user, reason) Order
        +mark_order_paid(db, order_id, actor, note) Order
        -_restore_stock(db, order) void
        -_next_statuses(order) set~OrderStatus~
    }
    class CatalogService {
        +list_categories(db, active_only) list~CategoryOut~
        +list_products(db, filtros...) ProductPage
        +serialize_product(product, units_sold) ProductOut
        +list_favorites(db, user_id) list~ProductOut~
    }
    class MediaService {
        +save_product_image(bytes, content_type, settings) str
        +delete_uploaded_image(url, settings) void
    }
    class AuditService {
        +add_audit(db, actor, action, entity, entity_id, detail) void
    }
    class Security {
        +hash_password(pw) str
        +verify_password(hash, pw) bool
        +create_access_token(user, settings) str
        +new_refresh_token() str
        +hash_token(token) str
    }
    class LoginThrottle {
        +check(email) int
        +register_failure(email) void
        +reset(email) void
    }
```

## 5. Modelo entidad-relación

```mermaid
erDiagram
    USERS {
        int id PK
        string name
        string email UK
        string phone
        string password_hash
        string role
        boolean is_active
        datetime created_at
        datetime updated_at
        datetime last_login_at
    }
    ADDRESSES {
        int id PK
        int user_id FK
        string label
        string recipient_name
        string phone
        string line1
        string city
        string notes
        boolean is_default
    }
    CATEGORIES {
        int id PK
        string name
        string slug UK
        string description
        string icon
        int sort_order
        boolean is_active
    }
    PRODUCTS {
        int id PK
        int category_id FK
        string name
        string slug UK
        string description
        int price_cents
        int compare_at_price_cents
        int stock
        int low_stock_threshold
        string image_url
        boolean is_active
        boolean is_featured
    }
    ORDERS {
        int id PK
        string code UK
        int customer_id FK
        string status
        string fulfillment_type
        string payment_method
        string payment_status
        int subtotal_cents
        int delivery_fee_cents
        int total_cents
        string client_order_id
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK
        int product_id FK
        string product_name
        int unit_price_cents
        int quantity
        int line_total_cents
    }
    ORDER_HISTORY {
        int id PK
        int order_id FK
        string from_status
        string to_status
        int changed_by FK
        string note
        datetime created_at
    }
    INVENTORY_MOVEMENTS {
        int id PK
        int product_id FK
        int delta
        string reason
        int order_id FK
        int created_by FK
        string note
        int stock_after
    }
    FAVORITES {
        int user_id PK,FK
        int product_id PK,FK
    }
    REFRESH_TOKENS {
        int id PK
        int user_id FK
        string token_hash UK
        datetime expires_at
        datetime revoked_at
    }
    STORE_CONFIG {
        int id PK
        string store_name
        string currency
        int currency_decimals
        int delivery_fee_cents
    }
    AUDIT_LOGS {
        int id PK
        int user_id FK
        string action
        string entity
        string entity_id
        json detail
    }

    USERS ||--o{ ADDRESSES : tiene
    USERS ||--o{ ORDERS : realiza
    USERS ||--o{ REFRESH_TOKENS : posee
    USERS ||--o{ FAVORITES : guarda
    USERS ||--o{ AUDIT_LOGS : ejecuta
    CATEGORIES ||--o{ PRODUCTS : contiene
    PRODUCTS ||--o{ ORDER_ITEMS : aparece
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : mueve
    PRODUCTS ||--o{ FAVORITES : es
    ORDERS ||--|{ ORDER_ITEMS : incluye
    ORDERS ||--|{ ORDER_HISTORY : registra
    ORDERS ||--o{ INVENTORY_MOVEMENTS : origina
```

> Restricciones implementadas en la migración `0001_initial_schema.py`: claves únicas en
> `users.email`, `categories.slug`, `products.slug`, `orders.code`, `refresh_tokens.token_hash` y
> `(user_id, client_order_id)`; índices para búsquedas y listados; `CHECK` de stock no negativo y
> de importes no negativos.

## 6. Máquina de estados del pedido

```mermaid
stateDiagram-v2
    [*] --> PENDING : crear pedido (descuenta stock, historial)
    PENDING --> CONFIRMED : personal confirma
    PENDING --> CANCELLED : cliente o personal cancela (repone stock)
    CONFIRMED --> PREPARING : inicia preparación
    CONFIRMED --> CANCELLED : personal cancela (repone stock / REFUNDED si pagado)
    PREPARING --> READY : pedido empacado
    PREPARING --> CANCELLED : personal cancela (repone stock / REFUNDED si pagado)
    READY --> OUT_FOR_DELIVERY : entrega a domicilio
    READY --> DELIVERED : recogida en tienda
    READY --> CANCELLED : personal cancela (repone stock / REFUNDED si pagado)
    OUT_FOR_DELIVERY --> DELIVERED : entregado (pago = PAID)
    DELIVERED --> [*]
    CANCELLED --> [*]

    note right of PENDING
        payment_status = PENDING
        El cliente puede cancelar aquí.
    end note
    note right of DELIVERED
        Se registra delivered_at.
        Pago se marca PAID.
    end note
    note right of CANCELLED
        Se repone stock con movimientos
        ORDER_CANCELLED. Si estaba PAID
        pasa a REFUNDED.
    end note
```

## 7. Secuencia: crear un pedido (checkout web o Android)

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant UI as Web / App Android
    participant API as FastAPI /api/v1/orders
    participant AUTH as deps.get_current_user
    participant OS as services.orders.create_order
    participant DB as SQLite (SQLAlchemy)

    C->>UI: Confirma compra (carrito, entrega, pago, notas)
    UI->>API: POST /orders {items, fulfillment_type, payment_method, address_id?, notes?, client_order_id}
    API->>AUTH: Valida JWT Bearer
    AUTH-->>API: Usuario autenticado
    API->>OS: create_order(db, user, payload, settings)
    OS->>DB: ¿Existe pedido con client_order_id del usuario?
    alt Reintento idempotente
        DB-->>OS: Pedido existente
        OS-->>API: Pedido original (sin nuevos efectos)
    else Pedido nuevo
        OS->>DB: Valida dirección propia (si es domicilio) y configuración de canales
        loop Cada línea del pedido
            OS->>DB: UPDATE products SET stock = stock - qty WHERE stock >= qty
            alt Stock insuficiente
                OS-->>API: ConflictError 409 (rollback)
                API-->>UI: {"error": {"code": "insufficient_stock"...}}
            end
            OS->>DB: INSERT order_items (nombre y precio congelados)
        end
        OS->>DB: INSERT orders (estado PENDING, totales, dirección congelada)
        OS->>DB: INSERT order_history (alta) + inventory_movements (ORDER_CREATED) + audit_log
        OS->>DB: COMMIT
        OS-->>API: OrderOut (código PF-año-secuencia)
    end
    API-->>UI: 201 Created
    UI-->>C: Confirmación y seguimiento del pedido
```

## 8. Secuencia: transición de estado y cancelación

```mermaid
sequenceDiagram
    autonumber
    actor E as Empleado / Administrador
    participant UI as Escritorio / Web admin
    participant API as FastAPI /admin/orders
    participant OS as services.orders
    participant DB as SQLite

    E->>UI: Abre pedido y pulsa «Confirmar» / «Iniciar preparación» / «Cancelar»
    UI->>API: POST /admin/orders/{id}/status {status, note}
    API->>OS: transition_order(db, order, status, actor, note)
    OS->>OS: Valida transición según estado y tipo de entrega
    alt Transición inválida
        OS-->>API: ConflictError 409
        API-->>UI: Error en español (banner)
    else Transición válida
        OS->>DB: UPDATE orders.status, timestamps (confirmed_at, ready_at, delivered_at, cancelled_at)
        opt Destino DELIVERED
            OS->>DB: payment_status = PAID
        end
        opt Destino CANCELLED
            OS->>DB: Repone stock (UPDATE products SET stock = stock + qty)
            OS->>DB: INSERT inventory_movements (ORDER_CANCELLED)
            opt Pedido estaba PAID
                OS->>DB: payment_status = REFUNDED
            end
        end
        OS->>DB: INSERT order_history + audit_log
        OS->>DB: COMMIT
        OS-->>API: OrderOut actualizado
    end
    API-->>UI: 200 OK
    UI-->>E: Estado, historial y acciones disponibles actualizadas
```

## 9. Secuencia: primer inicio, respaldo y restauración en el escritorio

```mermaid
sequenceDiagram
    autonumber
    actor A as Administrador
    participant APP as PetFood Hub (PySide6)
    participant BS as bootstrap / backups
    participant SRV as ApiServer (uvicorn en hilo)
    participant DB as SQLite + medios

    A->>APP: Abre PetFoodHub.exe por primera vez
    APP->>BS: prepare_database(settings) — migraciones Alembic + seed sin admin
    BS->>DB: Crea tablas, categorías, productos, store_config y copia medios semilla
    APP->>APP: get_setup_state() → ¿hay administrador?
    APP-->>A: Asistente SetupWizard (tienda, nombre, correo, contraseña)
    A->>APP: Completa y envía
    APP->>BS: create_first_admin(...) + nombre de tienda
    BS->>DB: INSERT usuario ADMIN (Argon2id)
    APP->>SRV: start() — crea app FastAPI, enlaza 0.0.0.0:8000
    SRV-->>APP: Servidor en ejecución + URL LAN + QR
    APP-->>A: Login automático y Tablero

    Note over A,DB: Más tarde: respaldo y restauración
    A->>APP: «Crear respaldo ahora»
    APP->>BS: create_backup(settings)
    BS->>DB: sqlite3.backup() consistente (incluye WAL)
    BS->>DB: ZIP con petfood.db + media/ + backup.json
    A->>APP: Selecciona respaldo y confirma «Restaurar»
    APP->>SRV: stop()
    APP->>BS: restore_backup(settings, zip)
    BS->>DB: verify_backup (integridad + tablas) → copia previa → reemplazo atómico
    APP->>SRV: start()
    APP-->>A: Sesión cerrada; debe iniciar sesión con las cuentas del respaldo
```

## 10. Navegación de la interfaz web y móvil

```mermaid
flowchart TB
    subgraph Web["Web (React Router)"]
        W0["/ Inicio"] --> W1["/tienda Catálogo"]
        W1 --> W2["/producto/:slug Detalle"]
        W2 --> W3["/carrito Carrito"]
        W3 --> W4["/checkout Checkout (requiere sesión)"]
        W4 --> W5["/cuenta/pedidos/:id Seguimiento"]
        W6["/ingresar · /registro"] --> W5
        W7["/cuenta Perfil · Pedidos · Direcciones · Favoritos"]
        WA["/admin Tablero"] --> WB["/admin/pedidos · productos · categorías · inventario · clientes · reportes"]
        WA --> WC["/admin/usuarios · configuración · auditoría (solo ADMIN)"]
    end

    subgraph Mobile["App Android (Navigation Compose)"]
        M0["Conexión (URL LAN)"] --> M1["Inicio"]
        M1 --> M2["Tienda"]
        M2 --> M3["Producto"]
        M3 --> M4["Carrito"]
        M4 --> M5["Checkout"]
        M5 --> M6["Detalle de pedido"]
        M6 --> M7["Pedidos"]
        M7 --> M8["Cuenta · Direcciones · Favoritos · Login · Registro"]
    end
```
