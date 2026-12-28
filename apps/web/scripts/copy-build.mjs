// Copia el build de la web dentro del paquete de la API para servirlo en la misma URL.
import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const dist = resolve(here, "..", "dist");
const target = resolve(here, "..", "..", "api", "petfood_api", "static", "web");

if (!existsSync(dist)) {
  console.error("No existe dist/. Ejecuta vite build primero.");
  process.exit(1);
}

rmSync(target, { recursive: true, force: true });
mkdirSync(target, { recursive: true });
cpSync(dist, target, { recursive: true });
console.log(`Web copiada a ${target}`);
