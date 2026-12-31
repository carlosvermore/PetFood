# Guion del video de sustentación — PetFood 1.0.0

**Duración objetivo:** 7 a 9 minutos · **Formato:** 1080p (16:9), audio claro · **Idioma:** español
**Enlace del video:** _[pegar aquí el enlace definitivo cuando el equipo lo grabe y publique]_

> El video debe ser **grabado por el equipo** (no se incluye un video prefabricado), con
> **verificación visual habilitada y los cuatro integrantes con cámara activa**. Este guion indica
> qué mostrar, qué decir y en qué orden para cubrir todos los criterios de evaluación.

## 1. Preparación previa (checklist)

- [ ] Ejecutar `uv run python scripts/capture_desktop_screens.py` o preparar una base demo con
      clientes y pedidos en varios estados (el script de capturas crea una base temporal; para el
      video conviene una base fija demo con `%LOCALAPPDATA%\PetFood` o `--data-dir`).
- [ ] Tener listos los artefactos: `release/PetFoodHub-Setup-1.0.0-windows-x64.exe`,
      `release/PetFood-1.0.0-android-debug.apk`.
- [ ] Si instalas desde cero para el video, deja marcada la casilla «Incluir datos de
      demostración» del asistente: el tablero, los pedidos y el inventario aparecerán poblados
      (3 clientes, 1 empleado y 11 pedidos de ejemplo).
- [ ] Abrir en pestañas: tienda web (`http://127.0.0.1:8000/`), panel web (`/admin`), Swagger
      (`/api/docs`), `qa/pytest-report.html`, `qa/coverage/html/index.html`,
      `qa/locust-report.html`, `docs/uml/README.md`.
- [ ] Instalar el APK en un teléfono o emulador y confirmar que conecta con la URL LAN del PC.
- [ ] Cerrar notificaciones, correos y ventanas personales; ocultar la barra de tareas si es
      posible; usar una resolución 1920×1080 al 100 % de escala.
- [ ] Probar audio (micrófono) con una grabación corta; usar OBS Studio, PowerPoint «Grabar
      presentación» o Windows Game Bar (Win+G).
- [ ] Asignar quién narra cada escena y confirmar que **los cuatro integrantes participan con cámara
      activa** explicando el sistema, los hallazgos de calidad y la aplicación de las normas.

## 2. Guion escena por escena

### Escena 0 · Portada (0:00 – 0:35)

**En pantalla:** diapositiva con el logo `petf🐾d`, título «PetFood: sistema multiplataforma de
gestión de pedidos para tiendas de mascotas en red local», nombres de los integrantes, asignatura
Calidad de Software, fecha, enlace al repositorio GitHub.

**Narración sugerida:**
> «Buenos días. Somos _[integrantes]_ del curso de Calidad de Software. Presentamos PetFood, un
> sistema multiplataforma que digitaliza la operación de una tienda de alimentos y productos para
> mascotas, operando en su propia red Wi-Fi sin depender de Internet ni de pasarelas de pago. El
> proyecto aplica ISO 9001, ISO/IEC 27001, ISO/IEC 25010 e ISO/IEC/IEEE 29119.»

### Escena 1 · Problema, alcance y arquitectura (0:35 – 1:35)

**En pantalla:** diagrama de arquitectura (`docs/uml/README.md` §2 y §3): PC anfitrión con
PetFood Hub, API en `:8000`, web y app Android en la LAN.

**Narración sugerida:**
> «El problema: las tiendas pequeñas llevan pedidos y stock en papel o hojas de cálculo, lo que
> provoca errores de inventario y pérdida de historial. PetFood integra tienda y administración en
> cuatro componentes: una API REST en Python con FastAPI y SQLite; una aplicación de escritorio en
> PySide6 que aloja el servidor, muestra la dirección LAN y un código QR, y ofrece el panel
> administrativo; una tienda web en React servida por la misma API; y una app Android nativa en
> Kotlin con Jetpack Compose. El alcance cubre 39 requisitos funcionales y 16 no funcionales, con
> reglas como stock atómico, idempotencia de pedidos y una máquina de estados completa.»

### Escena 2 · Aplicación de escritorio PetFood Hub (1:35 – 4:00)

**En pantalla:** `PetFoodHub.exe` abierto en la sección **Servidor**, luego **Tablero**,
**Pedidos**, **Productos**, **Inventario** y **Configuración**.

**Acciones en vivo (mostrar y narrar):**

1. **Servidor** (1:35 – 2:15): estado «En ejecución», URL local y dirección LAN, código QR,
   botones Iniciar/Detener/Reiniciar, respaldo con «Crear respaldo ahora», actividad reciente.
   > «El escritorio es el anfitrión: un solo instalador levanta la API y la tienda web. Aquí el
   > tendero ve la dirección IP para los clientes, el QR, el estado del servicio y puede crear o
   > restaurar respaldos verificados en un clic. Si el puerto 8000 está ocupado, el sistema elige
   > otro automáticamente.»
   > (Opcional: pulsar «Crear respaldo ahora» y mostrar el ZIP en la tabla.)
2. **Tablero** (2:15 – 2:40): KPIs (ventas de hoy, 30 días, pedidos abiertos, clientes), gráfico
   semanal, pedidos por estado, productos más vendidos y pedidos recientes.
   > «El tablero resume la operación en tiempo real: ventas de hoy y del mes, pedidos abiertos,
   > stock bajo, gráfico de los últimos siete días y productos más vendidos.»
3. **Pedidos** (2:40 – 3:25): seleccionar un pedido pendiente, mostrar el detalle (cliente,
   entrega, pago, productos, historial), escribir una nota, pulsar «Confirmar pedido», mostrar
   cómo cambian los botones; luego «Iniciar preparación», «Marcar como listo», «Enviar a
   domicilio» o «Marcar como entregado» según el caso, y «Registrar pago recibido». Mostrar un
   pedido cancelado y que el stock se repuso (Inventario).
   > «La bandeja sigue la máquina de estados: pendiente, confirmado, en preparación, listo, en
   > camino y entregado, o cancelado. Cada acción queda en el historial y en la auditoría; al
   > entregar, el pago se marca pagado, y al cancelar se devuelve el stock.»
4. **Productos e Inventario** (3:25 – 3:50): abrir «Nuevo producto» (o editar uno): campos y carga
   de imagen; luego Inventario: registrar una entrada +5 con nota y mostrar el movimiento en la
   tabla inferior.
   > «El catálogo permite crear y editar productos con imagen optimizada; el inventario registra
   > cada entrada, salida, venta y cancelación con trazabilidad.»
5. **Configuración y Auditoría** (3:50 – 4:00): mostrar brevemente configuración de moneda y
   envío, y la bitácora de auditoría.
   > «La configuración de la tienda y la bitácora de auditoría están disponibles solo para
   > administradores; los empleados no ven estas secciones.»

### Escena 3 · Tienda web y panel web (4:00 – 5:20)

**En pantalla:** navegador en `http://127.0.0.1:8000/`.

**Acciones en vivo:**

1. Inicio y catálogo (4:00 – 4:25): mostrar hero, categorías, destacados; buscar «aves» (sin
   tilde) y filtrar «Solo ofertas».
   > «La web se sirve desde la misma API. La búsqueda ignora mayúsculas y tildes, y el catálogo
   > filtra por categoría, ofertas y orden.»
2. Compra (4:25 – 5:00): abrir un producto, agregar dos unidades al carrito, ir al carrito,
   continuar; registrarse o iniciar sesión como cliente; en checkout elegir «Recoger en tienda» o
   «Entrega a domicilio», agregar una dirección, método de pago, notas y confirmar; mostrar la
   pantalla de confirmación con el código `PF-...`, la línea de tiempo y el botón «Cancelar
   pedido» mientras esté pendiente.
   > «El cliente compra en pocos pasos. El pedido queda pendiente, con precio y stock congelados;
   > puede seguir cada cambio de estado y cancelar solo mientras está pendiente.»
3. Panel web (5:00 – 5:20): abrir `/admin`, iniciar sesión como administrador, mostrar tablero y
   bandeja de pedidos; redimensionar la ventana para evidenciar el diseño responsive.
   > «El personal también puede administrar desde el navegador; comparte la misma API y permisos
   > que el escritorio.»

### Escena 4 · App Android (5:20 – 6:25)

**En pantalla:** teléfono o emulador con la app PetFood instalada.

**Acciones en vivo:**

1. Pantalla de conexión: escribir la URL LAN que muestra el escritorio y pulsar «Conectar con mi
   tienda».
   > «La app se conecta a la dirección de la red local; el escritorio la muestra con un código QR
   > para copiarla fácilmente.»
2. Inicio y tienda: mostrar categorías, destacados, buscar, abrir un producto, ajustar cantidad,
   agregar al carrito y marcarlo como favorito (iniciar sesión o registrarse).
3. Carrito y checkout: elegir recogida o domicilio, método de pago y confirmar; mostrar el
   detalle del pedido con su seguimiento.
4. Pedidos y cuenta: mostrar la lista de pedidos, direcciones y favoritos.
   > «La app Android replica la experiencia de compra con Kotlin y Jetpack Compose: catálogo,
   > carrito, checkout, seguimiento de pedidos, direcciones y favoritos, renovando la sesión de
   > forma automática.»

### Escena 5 · Calidad, pruebas y seguridad (6:25 – 7:50)

**En pantalla:** alternar rápidamente entre reportes abiertos en el navegador.

1. `qa/pytest-report.html` y terminal (o `qa/pytest-consola.txt`): «84 pruebas de Python
   aprobadas, 39 de API y 45 de escritorio con interfaz Qt real».
2. `qa/coverage/html/index.html`: «cobertura de ramas del 88 %; pedidos, catálogo e inventario
   superan el 94 %».
3. `qa/web-tests.txt` y `qa/mobile-unit-tests.xml`: «23 pruebas web y 6 unitarias Android, para
   un total de 113 pruebas automatizadas sin fallos, más 154 verificaciones funcionales E2E».
4. `qa/locust-report.html`: «prueba de carga con 20 usuarios concurrentes: 306 solicitudes, cero
   errores, percentil 95 de 110 milisegundos».
5. `qa/bandit-report.txt`, `qa/pip-audit.txt`, `qa/radon-cc.txt` (o tabla de métricas en
   diapositiva): «Bandit sin hallazgos, pip-audit sin vulnerabilidades corregibles —queda un aviso
   residual de Pillow que no se explota porque no usamos ImageMath— y complejidad promedio A».
6. Diapositiva con el mapeo ISO (9001, 27001, 25010, 29119) y el enlace a `docs/`.

**Narración sugerida:**
> «La calidad se verifica con evidencia reproducible: 113 pruebas automatizadas aprobadas,
> cobertura de ramas del 88 %, análisis estático sin hallazgos de seguridad, complejidad promedio
> A y una prueba de carga con cero errores y 110 milisegundos en el percentil 95. El proceso está
> documentado según ISO 9001, con siete no conformidades detectadas y cerradas; ISO 27001, con
> matriz de 18 riesgos y controles; ISO 25010, con evaluación por característica; y 29119, con
> plan y matriz de trazabilidad. Todo se regenera con un script de calidad reproducible.»

### Escena 6 · Cierre (7:50 – 8:20)

**En pantalla:** diapositiva final con conclusiones, enlaces (repositorio GitHub, video,
`release/README.md`) y agradecimiento.

**Narración sugerida:**
> «En conclusión, PetFood demuestra que un equipo pequeño puede entregar una solución
> multiplataforma completa, operable en red local y con calidad medida. Quedan como trabajo futuro
> TLS en la red local, pruebas instrumentadas en Android y firma digital de los artefactos.
> Muchas gracias.»

## 3. Rúbrica de cobertura del video

| Criterio | Escena | Tiempo aprox. |
|---|---|---|
| Contexto, problema y objetivos | 0–1 | 1:35 |
| Arquitectura y decisiones de diseño | 1 | 0:60 |
| Demo funcional escritorio | 2 | 2:25 |
| Demo funcional web | 3 | 1:20 |
| Demo funcional móvil | 4 | 1:05 |
| Pruebas, métricas y normas ISO | 5 | 1:25 |
| Conclusiones y trabajo futuro | 6 | 0:30 |

## 4. Después de grabar

1. Editar si es necesario (recortar pausas, zoom al código/diagramas; subtítulos opcionales).
2. Subir el video a YouTube (no listado), Google Drive o OneDrive con permiso de lectura para el
   docente.
3. Reemplazar los marcadores `[pegar aquí el enlace...]` en `README.md`, `docs/informe/informe.md`
   y este documento; actualizar los datos de portada y regenerar `docs/informe/PetFood_Informe.docx`
   con `uv run python scripts/build_informe_docx.py`.
4. Hacer commit y push al repositorio GitHub.
