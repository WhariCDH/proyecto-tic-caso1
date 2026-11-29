from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(BASE_DIR, "catalogo.html")
PORT = int(os.getenv("CATALOGO_PORT", "8080"))

CATALOGO = {
    "RACK-01": {
        "equipo_id": "RACK-01",
        "ubicacion": "LAB-02",
        "cola_atencion": "Soporte de infraestructura",
        "estado_ficha": "COMPLETA",
    },
    "RACK-02": {
        "equipo_id": "RACK-02",
        "ubicacion": "LAB-01",
        "cola_atencion": "Soporte de infraestructura",
        "estado_ficha": "COMPLETA",
    },
    "RACK-03": {
        "equipo_id": "RACK-03",
        "ubicacion": "LAB-02",
        "cola_atencion": "",
        "estado_ficha": "INCOMPLETA",
    },
}


class CatalogoHandler(BaseHTTPRequestHandler):
    def _send_bytes(self, code: int, content_type: str, data: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path in ("/", "/catalogo.html"):
            with open(HTML_PATH, "rb") as f:
                self._send_bytes(200, "text/html; charset=utf-8", f.read())
            return

        if path.startswith("/api/ficha/"):
            equipo_id = path.split("/api/ficha/", 1)[1].strip().upper()
            ficha = CATALOGO.get(equipo_id)
            if not ficha:
                err = {
                    "ok": False,
                    "error": "EQUIPO_NO_ENCONTRADO",
                    "equipo_id": equipo_id,
                    "accion": "DERIVAR_A_REVISION_MANUAL",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                self._send_bytes(404, "application/json; charset=utf-8", json.dumps(err, ensure_ascii=False).encode("utf-8"))
                return

            incompleta = not ficha["ubicacion"] or not ficha["cola_atencion"]
            resp = {
                "ok": not incompleta,
                "ficha": ficha,
                "excepcion": "FICHA_INCOMPLETA" if incompleta else None,
                "accion": "DERIVAR_A_REVISION_MANUAL" if incompleta else "CONTINUAR_CON_APROBACION",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            self._send_bytes(200, "application/json; charset=utf-8", json.dumps(resp, ensure_ascii=False).encode("utf-8"))
            return

        self._send_bytes(404, "application/json; charset=utf-8", b'{"error":"Ruta no encontrada"}')


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), CatalogoHandler)
    print(f"Catálogo local listo en http://localhost:{PORT}/catalogo.html")
    server.serve_forever()


if __name__ == "__main__":
    main()