# Evidencias visuales — PetFood Hub (escritorio)

Capturas generadas automáticamente con `uv run python scripts/capture_desktop_screens.py`, que
crea una base temporal de demostración con 3 clientes, 9 pedidos en distintos estados (pendiente,
en preparación, confirmado, entregado y cancelado), un ajuste de inventario y fechas distribuidas
en la última semana para el gráfico del tablero. El estilo se aplica con la hoja QSS real
(`petfood_desktop/theme.py`) y las fuentes del sistema.

| Archivo | Sección | Qué muestra |
|---|---|---|
| `desktop/01-tablero.png` | Tablero | KPIs, alerta de stock bajo, gráfico semanal, pedidos por estado, top productos y pedidos recientes. |
| `desktop/02-servidor.png` | Servidor | Estado, URL local y LAN, QR, respaldos y actividad reciente. |
| `desktop/03-pedidos.png` | Pedidos | Bandeja con filtros, detalle del pedido, etiquetas de estado y acciones según la máquina de estados. |
| `desktop/04-productos.png` | Productos | Tabla con precios, descuentos, stock, estado y paginación. |
| `desktop/05-inventario.png` | Inventario | KPIs, ajuste de entrada/salida, existencias y movimientos. |
| `desktop/06-categorias.png` | Categorías | Listado con íconos, slug, productos y estado. |
| `desktop/07-clientes.png` | Clientes | Contacto, pedidos y total pagado. |
| `desktop/08-usuarios.png` | Usuarios | Cuentas internas, roles y estado (solo administradores). |
| `desktop/09-reportes.png` | Reportes | Exportación CSV por rango de fechas y columnas del archivo. |
| `desktop/10-configuracion.png` | Configuración | Identidad, moneda, envío y canales de entrega (solo administradores). |
| `desktop/11-auditoria.png` | Auditoría | Bitácora de acciones sensibles (solo administradores). |

Las capturas fueron verificadas visualmente durante el desarrollo; sirven como evidencia de
interfaz para el informe del proyecto, el plan de pruebas y la sustentación.
