# Calidad del proyecto PetFood — enfoque ISO

Este directorio aplica cuatro normas internacionales al proyecto académico **PetFood**:

| Norma | Enfoque | Documento | Evidencia principal |
|---|---|---|---|
| **ISO 9001:2015** | Sistema de gestión de la calidad (procesos, liderazgo, mejora) | [`iso-9001.md`](iso-9001.md) | Política y objetivos de calidad, matriz de procesos, no conformidades y acciones correctivas, auditoría interna |
| **ISO/IEC 27001:2022** | Sistema de gestión de seguridad de la información | [`iso-27001.md`](iso-27001.md) | Inventario de activos, evaluación y tratamiento de riesgos, controles del Anexo A, Bandit/pip-audit |
| **ISO/IEC 25010:2023** | Modelo de calidad del producto | [`iso-25010.md`](iso-25010.md) | Evaluación cuantitativa por característica, cobertura, carga, mantenibilidad |
| **ISO/IEC/IEEE 29119** | Pruebas de software | [`iso-29119.md`](iso-29119.md) | Política, estrategia y plan de pruebas, matriz de trazabilidad, resultados |

## Mapa visual de relaciones

```mermaid
flowchart LR
    R[Requisitos<br/>docs/requisitos.md] --> D[Diseño<br/>UML + ADR]
    D --> C[Código<br/>API · Desktop · Web · Mobile]
    C --> P[Pruebas<br/>ISO 29119]
    P --> M[Métricas<br/>ISO 25010]
    C --> S[Seguridad<br/>ISO 27001]
    M --> G[Gestión de calidad<br/>ISO 9001]
    S --> G
    G -->|Mejora continua| R
    G -->|Acciones correctivas| D
```

## Principales resultados de calidad (versión 1.0.0)

| Indicador | Resultado | Fuente |
|---|---|---|
| Requisitos funcionales implementados | 39 / 39 (100 %) | `docs/requisitos.md` |
| Requisitos no funcionales verificados | 16 / 16 | `docs/iso/iso-25010.md` |
| Pruebas automatizadas Python (API + escritorio) | 84 aprobadas, 0 fallidas | `qa/pytest-report.html` |
| Datos de demostración por defecto | 3 clientes, 1 empleado y 11 pedidos; semilla idempotente solo en bases nuevas | `qa/pytest-report.html` (`test_demo_data.py`) |
| Cobertura combinada (ramas) | 88 % | `qa/coverage/index.html`, `qa/coverage/coverage.xml` |
| Pruebas web | 23 aprobadas | `qa/web-tests.txt` |
| Pruebas unitarias Android | 6 aprobadas | `qa/mobile-unit-tests.xml` |
| Prueba funcional E2E en vivo (API + web + respaldo) | 154 verificaciones, 0 fallidas | `qa/qa-funcional-e2e.txt` |
| Lint Python (Ruff) | 0 errores / 0 avisos | `scripts/quality.ps1` |
| Lint TypeScript (ESLint) | 0 errores | `qa/web-lint.txt` |
| Análisis estático de seguridad (Bandit) | 0 hallazgos | `qa/bandit-report.txt` |
| Vulnerabilidades de dependencias (pip-audit) | 0 corregibles; 1 residual mitigada (Pillow, no explotable) | `qa/pip-audit.txt` |
| Complejidad ciclomática promedio (Radon) | A (3,09) | `qa/radon-cc.txt` |
| Prueba de carga (20 usuarios, 30 s) | 306 solicitudes, 0 fallos, p95 = 110 ms | `qa/locust-report.html` |
| Lint Android | 0 errores, 23 avisos | `qa/mobile-lint-results.txt` |
| Instalador de escritorio | 51,5 MB; instalación, ejecución y desinstalación verificadas | `release/PetFoodHub-Setup-1.0.0-windows-x64.exe` |
| APK Android | 10,6 MB; `com.petfood.app` v1.0.0 (minSdk 26, targetSdk 35) | `release/PetFood-1.0.0-android-debug.apk` |

## Nota sobre los datos

Los valores de pruebas, cobertura y carga fueron medidos el **2026-12-28** en Windows 11 x64 con
Python 3.12.16, Node.js 26.15.1, JDK 17.0.21 y Android SDK 35. Los reportes completos están en
[`qa/`](../../qa/) y las capturas de la aplicación de escritorio en
[`docs/evidencias/desktop/`](../evidencias/desktop/).
