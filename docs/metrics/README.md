# Métricas de calidad — PetFood 1.0.0

**Fecha de medición:** 2026-12-28 · **Versión:** 1.0.0 · Todas las cifras provienen de herramientas
ejecutadas sobre el código final y son reproducibles con `scripts/quality.ps1`.

## 1. Tablero ejecutivo

| Dimensión | Indicador | Valor | Meta | Estado |
|---|---|---|---|---|
| Funcionalidad | Requisitos funcionales implementados | 39/39 (100 %) | 100 % | Cumplido |
| Pruebas | Pruebas automatizadas aprobadas | 113/113 (100 %) | 100 % | Cumplido |
| Funcionalidad E2E | Verificaciones funcionales en vivo | 154/154 (100 %) | 100 % | Cumplido |
| Datos demo | Semilla en bases nuevas | 3 clientes · 1 empleado · 11 pedidos | — | Cumplido |
| Cobertura | Cobertura de ramas API + escritorio | **88 %** | ≥ 80 % | Cumplido |
| Estático | Hallazgos Ruff + ESLint + Bandit | 0 | 0 | Cumplido |
| Seguridad | Vulnerabilidades corregibles (pip-audit) | 0 (+1 residual no explotable) | 0 | Cumplido con salvedad |
| Desempeño | Latencia p95 con 20 usuarios (LAN) | 110 ms | < 300 ms | Cumplido |
| Desempeño | Errores en prueba de carga | 0 / 306 (0 %) | < 1 % | Cumplido |
| Mantenibilidad | Complejidad ciclomática promedio (Radon) | 3,09 (A) | ≤ 5 (A) | Cumplido |
| Mantenibilidad | Índice de mantenibilidad (Radon MI) | Mayoría A; 2 módulos B | ≥ A/B | Cumplido |
| Proceso | No conformidades cerradas | 7/7 | 100 % | Cumplido |
| Entrega | Instalador, ZIP y APK verificados | 3/3 | 3 | Cumplido |

## 2. Pruebas y cobertura

| Suite | Archivos / pruebas | Aprobadas | Tiempo | Evidencia |
|---|---|---|---|---|
| pytest API | `test_health_catalog.py` (8), `test_auth.py` (7), `test_admin_catalog.py` (6), `test_orders.py` (10), `test_customer.py` (3), `test_demo_data.py` (5) | 39/39 | ~80 s | `qa/pytest-report.html` |
| pytest escritorio | `test_config_and_formatting.py` (9), `test_bootstrap_and_backups.py` (7), `test_api_client_and_server.py` (11), `test_ui_pages.py` (10), `test_ui_shell.py` (8) | 45/45 | ~80 s | `qa/pytest-report.html` |
| Vitest web | `format.test.ts` (12), `api.test.ts` (5), `CartContext.test.tsx` (4), `Login.test.tsx` (2) | 23/23 | ~4 s | `qa/web-tests.txt` |
| JUnit Android | `FormattingTest.kt` (6) | 6/6 | ~1 min | `qa/mobile-unit-tests.xml` |
| **Total** | **113 pruebas** | **113 (100 %)** | ~3 min | — |
| E2E funcional en vivo | `scripts/qa_e2e.py` (bloques A–H) | 154/154 verificaciones | ~1 min | `qa/qa-funcional-e2e.txt` |

### Cobertura Python por módulo (ramas, extracto)

| Módulo | Cobertura |
|---|---|
| `apps/api/petfood_api/models.py` | 98 % |
| `apps/api/petfood_api/services/catalog.py` | 98 % |
| `apps/api/petfood_api/services/orders.py` | 95 % |
| `apps/api/petfood_api/routers/admin_orders.py` | 96 % |
| `apps/api/petfood_api/routers/admin_system.py` | 96 % |
| `apps/api/petfood_api/routers/customer.py` | 97 % |
| `apps/api/petfood_api/routers/auth.py` | 91 % |
| `apps/api/petfood_api/schemas.py` | 91 % |
| `apps/api/petfood_api/demo.py` | 92 % |
| `apps/desktop/.../bootstrap.py` | 98 % |
| `apps/desktop/.../orders_page.py` | 95 % |
| `apps/desktop/.../settings_page.py` | 90 % |
| `apps/desktop/.../main_window.py` | 88 % |
| `apps/desktop/.../backups.py` | 91 % |
| **Total combinado (6 403 sentencias, 1 172 ramas)** | **88 %** |

Los módulos con menor cobertura son `app.py` de escritorio (37 %, punto de entrada con arranque de
Qt difícil de automatizar sin interfaz interactiva), `widgets.py` (75 %, helpers visuales) y
`setup_wizard.py`/`theme.py` (94–100 %). Ninguno concentra reglas de negocio críticas.

## 3. Calidad estática y seguridad

| Herramienta | Alcance | Resultado | Evidencia |
|---|---|---|---|
| Ruff (lint + formato) | `apps/api`, `apps/desktop` (~10 100 líneas Python prod) | 0 errores, 0 avisos; formato aplicado | `scripts/quality.ps1` |
| ESLint | `apps/web` | 0 errores | `qa/web-lint.txt` |
| TypeScript (`tsc --noEmit`) | `apps/web` | 0 errores | `qa/web-build.txt` |
| Android Lint | `apps/mobile` | 0 errores, 23 avisos (iconos duplicados, versiones, etc.) | `qa/mobile-lint-results.txt` |
| Bandit | 9 628 líneas Python | **0 hallazgos** (alta/media/baja) | `qa/bandit-report.txt` |
| pip-audit | 118 paquetes | 0 corregibles; 1 residual: `pillow 13.0.0 CVE-2026-137940` (ImageMath, no usado) | `qa/pip-audit.txt`, `qa/pip-audit.json` |
| Radon CC | 554 bloques | Promedio **A (3,09)**; 2 módulos en B (12,8) | `qa/radon-cc.txt` |
| Radon MI | Módulos Python | Rango A en su mayoría; B en `schemas.py` y `pages/products_page.py` | `qa/radon-mi.txt` |

**Evolución de la seguridad de dependencias:** la primera corrida de `pip-audit` detectó **43
avisos** en Pillow 12.3.0 (con corrección en 13.0.0). Se actualizó la restricción a
`pillow>=13.0,<14.0`, se reinstaló (13.0.0) y se repitió la auditoría: quedó 1 aviso sin parche
(`CVE-2026-137940`) cuyo vector de explotación (ImageMath) no se utiliza; el procesamiento de
imágenes se limita además a 25 MP y se recodifica a JPEG RGB.

## 4. Desempeño

### Prueba de carga (Locust 2.48, 20 usuarios, 30 s)

| Indicador | Valor |
|---|---|
| Solicitudes totales | 306 |
| Fallos | 0 (0,00 %) |
| Rendimiento promedio | 11,8 req/s |
| Mediana (p50) | 22 ms |
| p95 / p99 | 110 ms / 190 ms |
| Máximo | 430 ms (`POST /api/v1/auth/register` por Argon2id) |
| Endpoints más rápidos | `/health`, `/categories`, `/favorites` (p50 11–19 ms) |
| `POST /api/v1/orders` | p50 86 ms, p95 165 ms |

Evidencia: `qa/locust-report.html`, `qa/locust_stats.csv`, `qa/locust_failures.csv`,
`qa/locust-consola.txt`.

### Tamaño de artefactos

| Artefacto | Tamaño | Observación |
|---|---|---|
| JS inicial web | 507,5 kB (137,7 kB gzip) | React + Router + iconos + lógica; sin CDNs |
| CSS web | 60,5 kB (10,3 kB gzip) | Tailwind v4 depurado |
| APK Android (debug) | 10,57 MB | Compose + Material 3 + Coil + OkHttp |
| Instalador Windows | 51,45 MB | Inno Setup 7 + LZMA2 |
| ZIP portable | 68,86 MB | Carpeta PyInstaller comprimida |
| Carpeta PyInstaller | 153,9 MB | PySide6 + Python + API + web + datos semilla |
| Tiempo de arranque empaquetado | < 5 s en pruebas locales | Hasta health-check OK |

## 5. Tamaño y composición del código

| Componente | Archivos | Líneas aprox. | Tecnología |
|---|---|---|---|
| API (producción) | 30 | 4 199 | Python 3.12, FastAPI, SQLAlchemy |
| API (pruebas) | 8 | 1 329 | pytest, httpx |
| Escritorio (producción) | 27 | 5 946 | Python, PySide6 |
| Escritorio (pruebas) | 7 | 1 585 | pytest, pytest-qt |
| Web (`src/`, incluye pruebas) | 44 | 8 668 | TypeScript, React, Tailwind |
| Android (`src/`, incluye pruebas) | 12 | 4 004 | Kotlin, Jetpack Compose |
| Scripts de calidad/automatización | 3 | 687 | Python (capturas, carga, semillas) |
| **Total aproximado** | **131** | **26 418** | — |

## 6. Métricas de proceso

| Métrica | Valor |
|---|---|
| Duración del proyecto | 6 semanas (1,5 meses) |
| Requisitos funcionales / no funcionales | 39 / 16 |
| Reglas de negocio | 13 |
| Casos de uso | 13 |
| Decisiones de arquitectura (ADR) | 11 |
| Defectos/no conformidades detectados y corregidos | 7 (todos cerrados) |
| Densidad de defectos | ≈ 0,26 por KLOC (7 / 26,4 KLOC) |
| Cobertura de requisitos por pruebas | 39/39 RF (100 %) |
| Eslabones de trazabilidad requisito → prueba | 16 filas en matriz (todos los RF cubiertos) |
| Pruebas por RF (promedio) | ≈ 2,9 (113/39) |

> La densidad de defectos es baja porque las pruebas y el análisis estático se ejecutaron de forma
> incremental; los 7 defectos corresponden a los hallazgos registrados en las no conformidades
> (varios de ellos detectados por pruebas automatizadas y revisión visual).

## 7. Cómo regenerar estas métricas

```powershell
powershell -ExecutionPolicy Bypass -File scripts\quality.ps1
uv run python scripts\run_loadtest.py --users 20 --duration 30s
cd apps/mobile; .\gradlew.bat testDebugUnitTest lintDebug assembleDebug
```

Los reportes se sobrescriben en `qa/` y `qa/coverage/`. La prueba de carga genera
`qa/locust-report.html` y archivos CSV; las capturas de escritorio se regeneran con
`uv run python scripts\capture_desktop_screens.py`.
