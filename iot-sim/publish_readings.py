import argparse
from datetime import datetime, timezone
import json
import os
import urllib.error
import urllib.request

API_URL = os.getenv("INGEST_URL", "http://localhost:8000/lecturas")

LECTURAS_BASE = [
    ("RACK-01", 26.8, None),
    ("RACK-01", 27.0, None),
    ("RACK-01", 29.5, None),
    ("RACK-01", 30.0, None),
    ("RACK-01", 31.2, "INC-001"),
]


def enviar_lectura(equipo_id: str, temperatura_c: float, incidente_id: str | None = None, url: str = API_URL) -> dict:
    payload = {
        "equipo_id": equipo_id,
        "temperatura_c": temperatura_c,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "incidente_id": incidente_id,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"No se pudo conectar a {url}: {exc}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulador IoT de temperatura para Caso 1")
    parser.add_argument("--equipo", default="RACK-01", help="ID del equipo (ej. RACK-01 o RACK-999)")
    parser.add_argument("--temp", type=float, help="Temperatura en °C para una prueba puntual")
    parser.add_argument("--incidente", default=None, help="ID de incidente opcional (ej. INC-001)")
    parser.add_argument("--url", default=API_URL, help="Endpoint POST /lecturas")
    args = parser.parse_args()

    if args.temp is not None:
        inc_id = args.incidente or ("INC-001" if args.temp > 30.0 else None)
        res = enviar_lectura(args.equipo, args.temp, inc_id, args.url)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    for equipo_id, temp_c, inc_id in LECTURAS_BASE:
        res = enviar_lectura(equipo_id, temp_c, inc_id, args.url)
        print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()