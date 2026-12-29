"""Ejecuta una prueba de carga con Locust contra una instancia temporal de PetFood.

Uso: uv run python scripts/run_loadtest.py [--users 20] [--duration 30s]
Genera: qa/locust-report.html, qa/locust_stats.csv, qa/locust_failures.csv y qa/locust-consola.txt
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "apps" / "desktop"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Prueba de carga Locust para PetFood")
    parser.add_argument("--users", type=int, default=20)
    parser.add_argument("--spawn-rate", type=int, default=5)
    parser.add_argument("--duration", default="30s")
    args = parser.parse_args()

    from petfood_api.config import Settings
    from petfood_desktop.bootstrap import create_first_admin, prepare_database
    from petfood_desktop.config import find_available_port
    from petfood_desktop.server import ApiServer, close_logging

    with tempfile.TemporaryDirectory(prefix="petfood-loadtest-") as tmp:
        port = find_available_port(8300, "127.0.0.1")
        settings = Settings(
            data_dir=Path(tmp) / "PetFood",
            host="127.0.0.1",
            port=port,
            environment="test",
            seed_default_admin=False,
            seed_demo_data=False,  # la prueba de carga crea sus propios usuarios y pedidos
        )
        prepare_database(settings)
        create_first_admin(
            settings,
            name="Admin Carga",
            email="admin@petfood.com",
            password="Admin1234!",
        )
        server = ApiServer(settings)
        if not server.start():
            print("No se pudo iniciar el servidor:", server.last_error)
            return 1
        try:
            env = os.environ.copy()
            env["LOCUST_SKIP_UPDATE_CHECK"] = "1"
            command = [
                sys.executable,
                "-m",
                "locust",
                "-f",
                str(ROOT / "qa" / "locustfile.py"),
                "--headless",
                "--only-summary",
                "-u",
                str(args.users),
                "-r",
                str(args.spawn_rate),
                "-t",
                args.duration,
                "--host",
                server.local_base,
                "--html",
                str(ROOT / "qa" / "locust-report.html"),
                "--csv",
                str(ROOT / "qa" / "locust"),
            ]
            completed = subprocess.run(
                command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=180
            )
            output = (completed.stdout or "") + "\n" + (completed.stderr or "")
            (ROOT / "qa" / "locust-consola.txt").write_text(output, encoding="utf-8")
            print(output[-3500:])
            if completed.returncode != 0:
                print("Locust finalizó con código", completed.returncode)
                return completed.returncode
        finally:
            server.stop()
            close_logging()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
