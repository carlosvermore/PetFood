# Especificación de requisitos — PetFood

**Versión:** 1.0 · **Fecha:** 2026-12-28 · **Proyecto:** PetFood · **Código:** NA-project

Este documento sigue la estructura de ISO/IEC/IEEE 29148 para la especificación de requisitos
y es la referencia para el diseño, las pruebas y el mapeo de calidad (ISO/IEC 25010). Los
identificadores `RF-xx`, `RNF-xx` y `RN-xx` se usan en la matriz de trazabilidad de
[`docs/qa/plan-de-pruebas.md`](qa/plan-de-pruebas.md).

## 1. Introducción

### 1.1 Propósito

Definir el alcance, los actores, los requisitos funcionales y no funcionales y las reglas de
negocio del sistema **PetFood**, una solución multiplataforma (escritorio Windows, web y Android)
para gestionar pedidos, catálogo, inventario y clientes de una tienda de alimentos y productos para
mascotas que opera en una red local (Wi-Fi/LAN), sin pasarela de pago en línea.

### 1.2 Alcance

**En alcance**

- Tienda en línea para clientes (web responsive y app Android): catálogo, carrito, checkout con
  entrega a domicilio o recogida en tienda, pago en efectivo o transferencia, seguimiento de pedidos,
  direcciones y favoritos.
- Panel administrativo (aplicación de escritorio y web): tablero, pedidos, productos, categorías,
  inventario, clientes, usuarios internos, configuración, reportes CSV y auditoría.
- Servidor local embebido en la aplicación de escritorio que aloja la API REST, la base SQLite, las
  imágenes y la web compilada, accesible desde otros dispositivos de la misma red.
- Operación sin conexión a Internet (solo se requiere conectividad LAN).
- Artefactos académicos: informe del proyecto, UML, mapeo ISO, plan de pruebas, métricas, video.

**Fuera de alcance**

- Pasarelas de pago reales (tarjetas, PSE, Nequi, PayPal) y cobros automáticos.
- Envío de correos transaccionales, SMS o notificaciones push.
- Facturación electrónica / integración contable.
- Múltiples sucursales, multi-inquilino o sincronización en la nube.
- Publicación en Google Play Store y firma de producción de la app Android.
- Cifrado TLS en la red local (riesgo aceptado y documentado).

**Datos de demostración (fuera del alcance funcional del negocio).** Para mostrar el
funcionamiento desde el primer inicio, la API y el instalador incluyen por defecto
datos de ejemplo en bases nuevas (sin clientes ni pedidos): 3 clientes con dirección y favoritos,
1 empleado, 11 pedidos en todos los estados, movimientos de inventario y auditoría. La siembra es
idempotente, nunca modifica una tienda con actividad real y puede desactivarse con
`PETFOOD_SEED_DEMO_DATA=false` (API) o desmarcando la casilla del asistente (escritorio). No se
considera un requisito funcional del negocio sino una ayuda de demostración y pruebas.

### 1.3 Definiciones

| Término | Significado |
|---|---|
| LAN | Red de área local (Wi-Fi o Ethernet) donde conviven el PC anfitrión y los clientes. |
| Anfitrión | PC Windows que ejecuta PetFood Hub y hospeda la API y la base de datos. |
| SKU / Producto | Artículo del catálogo con precio, stock y categoría. |
| Unidades menores | Importes almacenados como enteros (p. ej. COP sin decimales: 45 900 = `$ 45.900`). |
| Pedido | Solicitud de compra de uno o más productos por un cliente. |
| Pedido abierto | Pedido en estado `PENDING`, `CONFIRMED`, `PREPARING`, `READY` o `OUT_FOR_DELIVERY`. |
| RBAC | Control de acceso basado en roles (`ADMIN`, `STAFF`, `CUSTOMER`). |
| Brute force | Ataque de fuerza bruta contra el inicio de sesión. |

### 1.4 Actores y partes interesadas

| Actor | Descripción | Necesidades principales |
|---|---|---|
| Cliente (`CUSTOMER`) | Persona que compra en la tienda web o Android. | Encontrar productos, comprar rápido, seguir su pedido, cancelar mientras esté pendiente. |
| Empleado (`STAFF`) | Personal de mostrador que opera el día a día. | Gestionar pedidos, productos, categorías e inventario; atender clientes. |
| Administrador (`ADMIN`) | Dueño o responsable de la tienda. | Todo lo del empleado + configuración, usuarios, reportes, auditoría y respaldos. |
| Anfitrión / Sistema | PC con PetFood Hub que aloja el servidor. | Operación estable, respaldos, visibilidad del estado del servidor y dirección LAN/QR. |
| Docente / evaluador | Revisor académico del proyecto. | Evidencia de calidad, trazabilidad, métricas y documentación del informe/ISO. |

## 2. Requisitos funcionales

Prioridad MoSCoW: **M** = Must, **S** = Should, **C** = Could.

### 2.1 Catálogo y tienda

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-01 | El sistema muestra el catálogo público de productos activos de categorías activas, con nombre, precio, precio anterior (si está en oferta), descuento, stock, categoría e imagen. | M | `GET /api/v1/products` devuelve solo productos visibles; un producto inactivo o de categoría inactiva no aparece y su detalle responde 404. |
| RF-02 | El cliente puede buscar productos por nombre o descripción sin distinguir mayúsculas ni tildes. | M | Buscar `aves cantoras` y `AVES CANTORAS` devuelve el mismo resultado; la búsqueda usa `petfood_fold`. |
| RF-03 | El cliente puede filtrar por categoría, solo ofertas y destacados, ordenar por precio/nombre/recientes y paginar resultados. | M | Combinaciones de `category`, `on_sale`, `featured`, `sort`, `page` responden con `total`, `pages` y `items` coherentes. |
| RF-04 | La ficha del producto muestra imagen, descripción, disponibilidad, ahorro, categoría, productos relacionados y permite elegir cantidad. | M | La cantidad se limita al stock disponible (máx. 99) y se refleja el total estimado. |
| RF-05 | El sistema expone la configuración pública de la tienda (nombre, eslogan, contacto, dirección, moneda, costo de envío, canales habilitados). | M | `GET /api/v1/settings/public` responde sin autenticación y coincide con lo configurado por el administrador. |

### 2.2 Cuentas y seguridad de sesión

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-06 | Un visitante puede registrarse como cliente con nombre, correo único, teléfono opcional y contraseña segura. | M | Correo duplicado → 409; contraseña débil → 422 con detalle por campo; éxito → 201 y tokens. |
| RF-07 | Un usuario puede iniciar sesión con correo y contraseña, renovar su token de acceso y cerrar sesión revocando el refresh token. | M | Login inválido → 401 genérico; `/auth/refresh` rota el refresh usado; `/auth/logout` revoca el token y su uso posterior falla. |
| RF-08 | El sistema bloquea temporalmente nuevos intentos de inicio de sesión tras varios fallos consecutivos. | M | Tras 5 intentos fallidos responde `429` con cabecera `Retry-After`. |
| RF-09 | Un cliente autenticado puede consultar y actualizar su perfil (nombre, teléfono) y cambiar su contraseña. | M | El cambio de contraseña exige la actual, valida la nueva y revoca las sesiones activas. |
| RF-10 | El cliente puede guardar, editar, marcar como principal y eliminar direcciones de entrega propias. | M | No puede ver ni modificar direcciones de otro usuario (404); la primera dirección queda como principal. |
| RF-11 | El cliente puede marcar y desmarcar productos como favoritos. | S | Los favoritos se listan en el perfil y persisten entre sesiones. |

### 2.3 Carrito, checkout y pedidos

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-12 | El cliente puede agregar productos al carrito, cambiar cantidades, eliminarlos y vaciarlo; el carrito se conserva en el dispositivo. | M | La cantidad nunca supera el stock ni 99 unidades; el carrito web persiste en `localStorage`. |
| RF-13 | El checkout permite elegir entrega a domicilio (con dirección) o recogida en tienda y pago en efectivo o transferencia, según la configuración vigente. | M | Si un canal está deshabilitado no puede seleccionarse; el envío solo se cobra en domicilio. |
| RF-14 | Al confirmar, se crea el pedido con código legible `PF-<año>-<secuencia>`, instantánea de precios/nombres, dirección, notas y costo de envío. | M | El pedido nace `PENDING`, descuenta stock de forma atómica y guarda historial inicial. |
| RF-15 | La creación de pedidos es idempotente mediante `client_order_id`. | M | Reintentar con el mismo `client_order_id` devuelve el mismo pedido sin duplicar ni descontar stock otra vez. |
| RF-16 | Si el stock es insuficiente o un producto no está disponible, el pedido se rechaza con un mensaje claro y sin efectos parciales. | M | Respuesta 409 con detalle del producto y stock; no se crea pedido ni se descuenta stock. |
| RF-17 | El cliente puede consultar su historial, el detalle de cada pedido, su línea de tiempo y cancelar únicamente pedidos en `PENDING`. | M | Cancelar en otro estado → 409; cancelar en `PENDING` devuelve stock y deja el pedido `CANCELLED`. |
| RF-18 | El personal puede listar y filtrar pedidos por estado y buscar por código, cliente o correo; ver el detalle y avanzar el estado según la máquina de estados. | M | Transiciones inválidas → 409; cada cambio guarda historial, nota y auditoría. |
| RF-19 | El personal puede registrar el pago recibido de un pedido pendiente de pago. | M | `payment_status` pasa a `PAID`; si el pedido se entrega, el pago se marca pagado automáticamente. |
| RF-20 | Si un pedido pagado se cancela, su estado de pago pasa a `REFUNDED`. | S | Verificado en la máquina de estados y en la API. |

### 2.4 Administración de catálogo e inventario

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-21 | El personal puede crear, editar, activar/desactivar y eliminar productos, con precio, precio anterior, umbral de stock bajo, categoría, descripción y destacado. | M | Validaciones de precio (>0, anterior > actual) y categoría existente; si el producto tiene pedidos se desactiva en lugar de borrarse. |
| RF-22 | El personal puede subir una imagen por producto (JPG/PNG/WebP, máx. 2 MB) que se valida, redimensiona y optimiza. | M | Archivo inválido → 400; imagen válida → URL `/media/uploads/products/...` servida con 200 y formato JPEG. |
| RF-23 | El personal puede crear, editar, reordenar, activar/ocultar y eliminar categorías sin productos asociados. | M | Eliminar categoría con productos → 409; los slugs son únicos y válidos. |
| RF-24 | El personal puede consultar existencias y registrar ajustes manuales de inventario (entrada/salida) con nota y trazabilidad. | M | Ajuste que dejaría stock negativo → 409; cada ajuste genera movimiento con motivo `ADJUSTMENT` y registro de auditoría. |
| RF-25 | Los pedidos y cancelaciones generan movimientos de inventario automáticos consultables. | M | `ORDER_CREATED` descuenta; `ORDER_CANCELLED` repone; el historial muestra stock resultante. |

### 2.5 Clientes, usuarios, configuración y reportes

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-26 | El personal puede consultar clientes registrados con su contacto, número de pedidos y total pagado. | S | Búsqueda por nombre/correo/teléfono y estadísticas calculadas sobre pedidos `PAID`. |
| RF-27 | El administrador puede listar, crear y editar usuarios internos (rol, estado, contraseña) con protección del último administrador activo. | M | No puede degradarse ni desactivarse a sí mismo ni dejar la tienda sin administradores; al desactivar o cambiar contraseña se revocan sesiones. |
| RF-28 | El administrador puede configurar nombre de tienda, eslogan, contacto, dirección, moneda (código, símbolo, decimales), envío y canales de entrega. | M | No se permite deshabilitar ambos canales; los cambios se reflejan de inmediato en la tienda. |
| RF-29 | El personal puede exportar los pedidos a CSV filtrando por rango de fechas UTC. | S | El archivo incluye BOM UTF-8, encabezados documentados y responde con `Content-Disposition`. |
| RF-30 | El administrador puede consultar la bitácora de auditoría de acciones sensibles (usuarios, productos, pedidos, inventario, configuración). | M | Cada registro incluye actor, acción, entidad, identificador y detalle; filtrable por entidad. |

### 2.6 Panel de indicadores

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-31 | El tablero muestra ventas del día y de 30 días, pedidos abiertos, clientes, productos activos, stock bajo, pedidos por estado, ventas de los últimos 7 días, productos más vendidos y pedidos recientes. | S | `GET /admin/dashboard` devuelve todos los indicadores calculados en tiempo real. |

### 2.7 Aplicación de escritorio y servidor local

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-32 | En la primera ejecución, si no hay administradores, el escritorio muestra un asistente para crear la tienda y la cuenta de administrador antes de iniciar el servidor. | M | No se puede continuar con campos inválidos; al finalizar existe un administrador activo y se inicia sesión. |
| RF-33 | El escritorio inicia, detiene y reinicia el servidor API embebido y muestra su estado, URL local, direcciones LAN y código QR. | M | El servidor escucha en el puerto configurado; si está ocupado se informa el error o se elige un puerto libre al arrancar. |
| RF-34 | El escritorio permite crear respaldos (base + medios), listarlos, verificar su integridad y restaurarlos con copia previa de seguridad. | M | Un ZIP alterado o sin tablas de PetFood se rechaza; restaurar reinicia el servidor y solicita iniciar sesión nuevamente. |
| RF-35 | El escritorio ofrece las secciones administrativas (tablero, pedidos, productos, categorías, inventario, clientes, usuarios, reportes, configuración y auditoría) con inicio de sesión y control de rol. | M | Un `STAFF` no ve Usuarios, Configuración ni Auditoría; un `CUSTOMER` no puede iniciar sesión en el escritorio. |
| RF-36 | El escritorio permite abrir la tienda web en el navegador y muestra la actividad reciente del servidor. | C | Los botones abren la URL local correspondiente cuando el servidor está en ejecución. |

### 2.8 App Android

| ID | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|
| RF-37 | La app permite configurar y probar la URL del servidor PetFood en la LAN y recuerda la última dirección usada. | M | Una URL inválida muestra error de formato; una URL válida carga configuración, categorías y destacados. |
| RF-38 | La app ofrece inicio, catálogo con búsqueda/filtros, detalle de producto, favoritos, carrito, checkout, direcciones, pedidos con seguimiento y cancelación, login y registro. | M | Flujo completo de compra de punta a punta contra la API local. |
| RF-39 | La app muestra los errores de red y de negocio en español y renueva automáticamente la sesión ante un 401. | S | Mensajes claros ante servidor apagado, credenciales inválidas o stock insuficiente. |

## 3. Reglas de negocio

| ID | Regla |
|---|---|
| RN-01 | Todos los importes se almacenan como enteros en unidades menores; la moneda por defecto es COP con 0 decimales (`currency_decimals=0`). |
| RN-02 | Una unidad de producto solo puede venderse si está activa, pertenece a una categoría activa y su stock es suficiente al momento de confirmar el pedido. |
| RN-03 | El descuento de stock y la creación del pedido son atómicos: si una línea falla, el pedido completo se rechaza. |
| RN-04 | Estados y transiciones: `PENDING → CONFIRMED → PREPARING → READY → OUT_FOR_DELIVERY → DELIVERED`; en recogida se omite `OUT_FOR_DELIVERY`; `CANCELLED` es posible desde `PENDING`, `CONFIRMED`, `PREPARING` y `READY`; `DELIVERED` y `CANCELLED` son terminales. |
| RN-05 | El cliente solo puede cancelar en `PENDING`; el personal puede cancelar hasta `READY`. La cancelación repone el stock; si el pedido estaba `PAID`, pasa a `REFUNDED`. |
| RN-06 | Al entregar un pedido, el pago se marca `PAID` automáticamente (efectivo o transferencia verificada en el momento de la entrega). |
| RN-07 | El costo de envío se cobra solo en pedidos a domicilio y se congela en el pedido al momento de crearlo. |
| RN-08 | La primera dirección de un cliente es su dirección principal; marcar otra como principal desmarca las demás. |
| RN-09 | El pedido conserva el nombre y precio de cada producto al momento de la compra, incluso si el producto cambia después. |
| RN-10 | Debe existir al menos un administrador activo; no se puede deshabilitar o cambiar de rol al último administrador. |
| RN-11 | El `client_order_id` de un cliente identifica de forma única un intento de pedido: repetirlo devuelve el pedido existente. |
| RN-12 | La contraseña debe tener entre 8 y 128 caracteres, con al menos una letra y un número; se almacena con Argon2id. |
| RN-13 | Los refresh tokens son opacos, se almacenan hasheados, rotan en cada renovación y se revocan al cerrar sesión, cambiar contraseña, desactivar al usuario o ante reutilización. |

## 4. Requisitos no funcionales

Los RNF se agrupan según las características de calidad de ISO/IEC 25010:2023 y se detallan en
[`docs/iso/iso-25010.md`](iso/iso-25010.md).

| ID | Característica ISO 25010 | Requisito | Métrica / verificación |
|---|---|---|---|
| RNF-01 | Adecuación funcional | El sistema debe cubrir integralmente los flujos de tienda y administración definidos en RF-01 a RF-39. | 100 % de RF prioridad M y S implementados y verificados. |
| RNF-02 | Eficiencia de desempeño | La API debe responder con baja latencia en LAN para decenas de usuarios concurrentes. | p95 < 300 ms con 20 usuarios concurrentes (Locust): medido 110 ms, 0 % errores. |
| RNF-03 | Eficiencia de desempeño | La web debe entregarse optimizada y cargar sin recursos externos. | Bundle JS inicial ≤ 600 kB sin comprimir; sin CDN; medido 507 kB (138 kB gzip). |
| RNF-04 | Compatibilidad | El sistema debe operar en Windows 10/11 x64 como anfitrión y en navegadores modernos (Chrome/Edge/Firefox) y Android 8+ (API 26+). | Pruebas manuales y build Android `minSdk 26`. |
| RNF-05 | Facilidad de uso | La interfaz debe ser comprensible en español, responsive, con estados vacíos, errores claros y acciones destructivas confirmadas. | Revisión heurística y pruebas de usabilidad informales; mensajes en español en todas las plataformas. |
| RNF-06 | Fiabilidad | La base debe usar SQLite en modo WAL con integridad referencial y respaldos verificables. | `PRAGMA foreign_keys=ON`, WAL activo, respaldo con `PRAGMA integrity_check` OK. |
| RNF-07 | Seguridad | Autenticación robusta, RBAC, validación de entradas, protección de fuerza bruta, cabeceras de seguridad y trazabilidad de acciones. | Argon2id, JWT+refresh revocable, `429` tras 5 fallos, CSP y cabeceras, auditoría; Bandit sin hallazgos. |
| RNF-08 | Seguridad | Vaciar dependencias sin vulnerabilidades explotables en el código. | `pip-audit`: 0 vulnerabilidades corregibles; 1 aviso residual de Pillow no explotable (ver ISO 27001). |
| RNF-09 | Mantenibilidad | Código legible, modular y formateado; complejidad baja y pruebas automatizadas. | Ruff 0 avisos; complejidad ciclomática promedio A (3,09); cobertura combinada 88 %. |
| RNF-10 | Mantenibilidad | El proyecto debe documentar decisiones, requisitos, UML, operación y pruebas. | Documentos en `docs/` y ADR; README con inicio rápido. |
| RNF-11 | Portabilidad | La API/escritorio debe ejecutarse desde el código y como ejecutable/instalador Windows autocontenido. | `PetFoodHub-Setup-1.0.0-windows-x64.exe` y ZIP portable; instalación/ejecución/desinstalación verificadas. |
| RNF-12 | Portabilidad | La app Android debe compilar desde el repositorio con Gradle Wrapper y entregar un APK instalable. | `gradlew assembleDebug` genera `app-debug.apk`. |
| RNF-13 | Capacidad de operación | El sistema debe funcionar sin Internet en una LAN privada y mostrar estado del servidor, URL LAN y QR. | Apagando Internet, la tienda y el panel siguen operando. |
| RNF-14 | Capacidad de operación | Las acciones sensibles y errores relevantes deben registrarse en archivo de log y bitácora. | `logs/petfood.log` y tabla `audit_logs`; botón de actividad reciente. |
| RNF-15 | Escalabilidad | SQLite WAL debe soportar decenas de usuarios concurrentes en una tienda pequeña. | Prueba de carga: 20 usuarios concurrentes, 306 solicitudes, 0 fallos, 11,8 req/s. |
| RNF-16 | Accesibilidad | Contraste adecuado, foco visible, etiquetas en formularios y navegación por teclado en componentes clave. | Revisión visual y uso de roles/etiquetas ARIA en la web. |

## 5. Restricciones y supuestos

**Restricciones**

- Stack acordado: Python 3.12 + FastAPI + SQLAlchemy + SQLite; PySide6; React + TypeScript +
  Vite + Tailwind CSS; Kotlin + Jetpack Compose.
- Tiempo de desarrollo académico: 1–2 meses con un equipo pequeño.
- Presupuesto cero: sin servicios de nube ni pasarelas de pago.
- Despliegue en LAN doméstica o de pequeño comercio; el equipo anfitrión es Windows.

**Supuestos**

- Los dispositivos cliente están en la misma red que el PC anfitrión y no hay aislamiento de
  clientes (AP isolation).
- La red local es de confianza: el riesgo de usar HTTP sin TLS se acepta y documenta.
- El equipo anfitrión permanece encendido con PetFood Hub abierto durante la jornada.
- Los pagos por transferencia se verifican manualmente en la cuenta bancaria de la tienda.

## 6. Casos de uso principales

```mermaid
flowchart LR
    C[Cliente] --> CU1((Navegar catálogo))
    C --> CU2((Registrarse / Iniciar sesión))
    C --> CU3((Comprar: carrito y checkout))
    C --> CU4((Seguir y cancelar pedido pendiente))
    C --> CU5((Gestionar direcciones y favoritos))
    E[Empleado] --> CU6((Gestionar pedidos))
    E --> CU7((Gestionar productos y categorías))
    E --> CU8((Ajustar inventario))
    E --> CU9((Atender clientes))
    E --> CU10((Exportar reporte CSV))
    A[Administrador] --> CU6
    A --> CU7
    A --> CU8
    A --> CU11((Configurar tienda y usuarios))
    A --> CU12((Consultar auditoría))
    A --> CU13((Respaldar / restaurar))
    E -.->|hereda| A
```

| CU | Nombre | Actor primario | RF relacionados |
|---|---|---|---|
| CU-01 | Navegar y buscar catálogo | Cliente | RF-01 a RF-05 |
| CU-02 | Registrarse / iniciar sesión / recuperar sesión | Cliente, Personal | RF-06 a RF-09 |
| CU-03 | Comprar (carrito, checkout, pedido) | Cliente | RF-12 a RF-16 |
| CU-04 | Seguir y cancelar pedido | Cliente | RF-17 |
| CU-05 | Gestionar direcciones y favoritos | Cliente | RF-10, RF-11 |
| CU-06 | Gestionar pedidos y pagos | Empleado, Administrador | RF-18 a RF-20 |
| CU-07 | Gestionar productos, imágenes y categorías | Empleado, Administrador | RF-21 a RF-23 |
| CU-08 | Gestionar inventario | Empleado, Administrador | RF-24, RF-25 |
| CU-09 | Consultar clientes | Empleado, Administrador | RF-26 |
| CU-10 | Exportar reporte de ventas | Empleado, Administrador | RF-29 |
| CU-11 | Configurar tienda y usuarios internos | Administrador | RF-27, RF-28 |
| CU-12 | Consultar auditoría y tablero | Administrador / Personal | RF-30, RF-31 |
| CU-13 | Operar servidor, respaldos y restauración | Administrador (escritorio) | RF-32 a RF-36 |

## 7. Trazabilidad resumida

| Módulo | RF | Pruebas principales |
|---|---|---|
| `routers/auth.py`, `security.py`, `throttle.py` | RF-06 a RF-09, RN-12, RN-13 | `apps/api/tests/test_auth.py` (13 pruebas) |
| `routers/catalog.py`, `services/catalog.py` | RF-01 a RF-05 | `apps/api/tests/test_health_catalog.py` |
| `routers/customer.py`, `services/orders.py` | RF-10 a RF-17 | `apps/api/tests/test_orders.py`, `test_customer.py` |
| `routers/admin_catalog.py` | RF-21 a RF-25 | `apps/api/tests/test_admin_catalog.py` |
| `routers/admin_orders.py`, `admin_system.py` | RF-18 a RF-20, RF-26 a RF-31 | `test_admin_catalog.py`, `test_orders.py`, `test_customer.py` |
| `apps/desktop/petfood_desktop/*` | RF-32 a RF-36, RNF-11, RNF-13 | `apps/desktop/tests/` (45 pruebas) |
| `apps/web/src/*` | RF-01 a RF-36 (interfaz) | `apps/web/src/**/*.test.ts(x)` (23 pruebas) |
| `apps/mobile/app/src/*` | RF-37 a RF-39 | `FormattingTest` + compilación lint/APK |

La matriz detallada de pruebas (casos, niveles y resultados) se encuentra en
[`docs/qa/plan-de-pruebas.md`](qa/plan-de-pruebas.md).
