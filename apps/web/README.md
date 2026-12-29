# PetFood Web (`apps/web`)

Aplicación web de **React 19 + TypeScript + Vite 6 + Tailwind CSS v4** con dos experiencias en la
misma SPA:

- **Tienda para clientes** (`/`): catálogo, búsqueda, detalle de producto, carrito, checkout,
  cuenta, pedidos, direcciones y favoritos.
- **Administración** (`/admin`): tablero, pedidos, productos, categorías, inventario, clientes,
  usuarios, reportes, configuración y auditoría (requiere rol `ADMIN` o `STAFF`).

En producción **no es un servidor separado**: el build se copia dentro de la API y se sirve en
`http://<IP-del-PC>:8000/` y `/admin`.

## Requisitos

- **Node.js 20 LTS o superior** y npm.
- La **API en ejecución** en `http://localhost:8000` (ver [`apps/api/README.md`](../api/README.md)).
- En Windows, si PowerShell bloquea `npm.ps1`, usa `npm.cmd` en lugar de `npm`.

## Desarrollo

```powershell
cd apps\web
npm ci
npm run dev
```

- Vite sirve en `http://localhost:5173`.
- Las rutas `/api` y `/media` se redirigen por proxy a `http://localhost:8000`.
- Arranca primero la API; si no está disponible, las páginas mostrarán errores de conexión.

## Compilar para producción

```powershell
cd apps\web
npm run build
```

El script `build` ejecuta TypeScript (`tsc --noEmit`) y `vite build`; el script `postbuild`
(`scripts/copy-build.mjs`) copia `dist/` a `apps/api/petfood_api/static/web`. Tras compilar, la
web se sirve directamente desde la API en `http://localhost:8000/` y `http://localhost:8000/admin`
sin necesidad de Vite.

Para probar el build en un servidor estático con el mismo proxy:

```powershell
npm run preview
```

(servidor en `http://localhost:4173`).

## Pruebas y calidad

```powershell
npm run lint    # ESLint
npm run test    # Vitest (23 pruebas)
npm run build   # TypeScript + Vite + copia a la API
```

## Rutas principales

| Ruta | Vista |
|---|---|
| `/` | Inicio de la tienda |
| `/tienda` | Catálogo con filtros y búsqueda |
| `/producto/:slug` | Detalle del producto |
| `/carrito`, `/checkout` | Carrito y finalización del pedido |
| `/ingresar`, `/registro` | Inicio de sesión y registro de clientes |
| `/cuenta`, `/cuenta/pedidos`, `/cuenta/pedidos/:id`, `/cuenta/direcciones`, `/cuenta/favoritos` | Área del cliente |
| `/admin` | Tablero administrativo |
| `/admin/pedidos`, `/admin/productos`, `/admin/categorias`, `/admin/inventario`, `/admin/clientes`, `/admin/usuarios`, `/admin/reportes`, `/admin/configuracion`, `/admin/auditoria` | Módulos de administración |

## Estructura

- `src/`: componentes, páginas, contexto de autenticación y carrito, cliente HTTP de la API.
- `src/test/`: configuración de Vitest y pruebas.
- `scripts/copy-build.mjs`: copia el build a la API.
- `vite.config.ts`: puertos, proxy `/api` y `/media`, y configuración de Vitest.
- `package.json` / `package-lock.json`: dependencias y scripts.

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `npm` no se puede cargar por la política de ejecución | PowerShell bloquea `npm.ps1` | Usa `npm.cmd run dev` o `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| Errores de API en `:5173` | La API no está en el puerto 8000 | Arranca la API antes de `npm run dev`. |
| El build falla | Dependencias viejas o Node desactualizado | Usa Node.js 20+ y ejecuta `npm ci`. |
| Los cambios no aparecen en `:8000` | Falta recompilar la web embebida | Ejecuta `npm run build` y recarga la página. |
