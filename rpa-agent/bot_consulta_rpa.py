import argparse
import csv
from datetime import datetime, timezone
import json
import os
import urllib.error
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SALIDA_JSON = os.path.join(BASE_DIR, "resultado_rpa.json")
SALIDA_CSV = os.path.join(BASE_DIR, "resultado_rpa.csv")
EXCEPCIONES_JSON = os.path.join(BASE_DIR, "excepciones_rpa.json")


def consultar_ficha(equipo_id: str, incidente_id: str, base_url: str = "http://localhost:8080") -> dict:
    eq = equipo_id.strip().upper()
    url = f"{base_url.rstrip('/')}/api/ficha/{eq}"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            ficha = data.get("ficha", {})
            return {
                "incidente_id": incidente_id,
                "equipo_id": ficha.get("equipo_id", eq),
                "ubicacion": ficha.get("ubicacion", ""),
                "cola_atencion": ficha.get("cola_atencion", ""),
                "estado_ficha": ficha.get("estado_ficha", ""),
                "excepcion": data.get("excepcion"),
                "accion": data.get("accion"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        try:
            err_data = json.loads(body)
        except json.JSONDecodeError:
            err_data = {"error": f"HTTP_{exc.code}"}
        return {
            "incidente_id": incidente_id,
            "equipo_id": eq,
            "ubicacion": "",
            "cola_atencion": "",
            "estado_ficha": "NO_ENCONTRADO",
            "excepcion": err_data.get("error", f"HTTP_{exc.code}"),
            "accion": err_data.get("accion", "DERIVAR_A_REVISION_MANUAL"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def guardar_evidencias(registro: dict) -> None:
    with open(SALIDA_JSON, "w", encoding="utf-8") as f:
        json.dump(registro, f, ensure_ascii=False, indent=2)

    file_exists = os.path.exists(SALIDA_CSV)
    with open(SALIDA_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(registro.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(registro)

    if registro["excepcion"]:
        excepciones = []
        if os.path.exists(EXCEPCIONES_JSON):
            try:
                with open(EXCEPCIONES_JSON, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, list):
                        excepciones = loaded
            except OSError:
                pass
        excepciones.append(registro)
        with open(EXCEPCIONES_JSON, "w", encoding="utf-8") as f:
            json.dump(excepciones, f, ensure_ascii=False, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bot de consulta y exportación para catálogo del Caso 1")
    parser.add_argument("--equipo", default="RACK-01", help="ID del equipo a consultar (ej. RACK-01, RACK-03, RACK-99)")
    parser.add_argument("--incidente", default="INC-001", help="ID de incidente compartido")
    parser.add_argument("--url", default="http://localhost:8080", help="URL base del catálogo")
    args = parser.parse_args()

    res = consultar_ficha(args.equipo, args.incidente, args.url)
    guardar_evidencias(res)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()