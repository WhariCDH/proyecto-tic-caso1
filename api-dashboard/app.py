from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import html
import json
import os
from urllib.parse import urlparse

UMBRAL_C = float(os.getenv("TEMP_UMBRAL_C", "30.0"))
PORT = int(os.getenv("PORT", "8000"))
HISTORIAL_FILE = os.getenv("HISTORIAL_FILE", "/tmp/historial_lecturas.json")

LECTURAS: list[dict] = []


def cargar_historial() -> None:
    if os.path.exists(HISTORIAL_FILE):
        try:
            with open(HISTORIAL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    LECTURAS.extend(data)
        except OSError:
            pass


def guardar_historial() -> None:
    try:
        os.makedirs(os.path.dirname(HISTORIAL_FILE), exist_ok=True)
        with open(HISTORIAL_FILE, "w", encoding="utf-8") as f:
            json.dump(LECTURAS, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def evaluar_lectura(payload: dict) -> dict:
    if "equipo_id" not in payload or not str(payload["equipo_id"]).strip():
        raise ValueError("El campo 'equipo_id' es obligatorio.")
    if "temperatura_c" not in payload:
        raise ValueError("El campo 'temperatura_c' es obligatorio.")

    equipo_id = str(payload["equipo_id"]).strip()
    temp_c = float(payload["temperatura_c"])
    ts = payload.get("timestamp") or datetime.now(timezone.utc).isoformat()
    alerta = temp_c > UMBRAL_C
    incidente_id = payload.get("incidente_id") or (f"INC-{len(LECTURAS) + 1:03d}" if alerta else None)

    registro = {
        "lectura_id": f"LEC-{len(LECTURAS) + 1:03d}",
        "equipo_id": equipo_id,
        "temperatura_c": round(temp_c, 2),
        "timestamp": ts,
        "alerta": alerta,
        "incidente_id": incidente_id,
        "estado": "ALERTA (>30°C)" if alerta else "NORMAL / HISTORIAL",
    }
    LECTURAS.append(registro)
    guardar_historial()
    return registro


def render_dashboard() -> str:
    filas = []
    for item in reversed(LECTURAS):
        badge = "ALERTA" if item["alerta"] else "OK"
        color = "#b91c1c" if item["alerta"] else "#15803d"
        filas.append(
            "<tr>"
            f"<td>{html.escape(str(item['lectura_id']))}</td>"
            f"<td>{html.escape(str(item['equipo_id']))}</td>"
            f"<td>{item['temperatura_c']} °C</td>"
            f"<td>{html.escape(str(item['timestamp']))}</td>"
            f"<td style='color:{color};font-weight:bold;'>{badge}</td>"
            f"<td>{html.escape(str(item['incidente_id'] or '-'))}</td>"
            "</tr>"
        )

    cuerpo_tabla = "\n".join(filas) if filas else "<tr><td colspan='6'>Sin lecturas registradas aún.</td></tr>"
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Tablero IoT - Caso 1 (RACK-01)</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 2rem; background: #f8fafc; color: #0f172a; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 0.6rem; text-align: left; }}
    th {{ background: #e2e8f0; }}
  </style>
</head>
<body>
  <h1>Monitoreo de Temperatura - Laboratorio TIC</h1>
  <p>Umbral de alerta: <strong>&gt; {UMBRAL_C} °C</strong> (30.0 °C queda en historial sin alerta)</p>
  <table>
    <thead>
      <tr>
        <th>ID Lectura</th>
        <th>Equipo</th>
        <th>Temperatura</th>
        <th>Hora (UTC)</th>
        <th>Estado</th>
        <th>Incidente</th>
      </tr>
    </thead>
    <tbody>
      {cuerpo_tabla}
    </tbody>
  </table>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, body: dict | list) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, code: int, content: str) -> None:
        raw = content.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            self._send_html(200, render_dashboard())
        elif path == "/lecturas":
            self._send_json(200, LECTURAS)
        elif path == "/health":
            self._send_json(200, {"status": "ok", "umbral_c": UMBRAL_C})
        else:
            self._send_json(404, {"error": "Ruta no encontrada"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path != "/lecturas":
            self._send_json(404, {"error": "Ruta no encontrada"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
            registro = evaluar_lectura(payload)
            self._send_json(201, registro)
        except (json.JSONDecodeError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})


def run() -> None:
    cargar_historial()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Servicio escuchando en http://0.0.0.0:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run()