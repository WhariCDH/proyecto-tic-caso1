import argparse
from datetime import datetime, timezone
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TICKETS_FILE = os.path.join(BASE_DIR, "tickets_aprobados.json")
EVIDENCIA_FILE = os.path.join(BASE_DIR, "ultimo_resultado_ia.json")

CATALOGO_RACKS = {
    "RACK-01": {"ubicacion": "LAB-02", "cola_atencion": "Soporte de infraestructura"},
}


def transcribir_nota(texto_manual: str | None, ruta_audio: str | None) -> tuple[str, str]:
    if texto_manual and texto_manual.strip():
        return texto_manual.strip(), "texto_directo"
    if ruta_audio:
        nombre = os.path.basename(ruta_audio)
        return f"El rack RACK-01 llegó a 31,2 grados (fuente audio: {nombre})", "simulacion_stt_local"
    return "El rack RACK-01 llegó a 31,2 grados", "nota_voz_ejemplo_caso1"


def extraer_datos_ia(transcripcion: str, temp_forzada: float | None, incidente_id: str) -> dict:
    match_rack = re.search(r"\b(RACK-\d+)\b", transcripcion, re.IGNORECASE)
    equipo_id = match_rack.group(1).upper() if match_rack else "RACK-01"

    if temp_forzada is not None:
        temp_c = float(temp_forzada)
    else:
        match_temp = re.search(r"(\d+(?:[.,]\d+)?)\s*grados?", transcripcion, re.IGNORECASE)
        if not match_temp:
            raise ValueError("No se pudo detectar la temperatura en la transcripción.")
        temp_c = float(match_temp.group(1).replace(",", "."))

    ficha = CATALOGO_RACKS.get(equipo_id)
    alerta = temp_c > 30.0
    cola = (
        ficha["cola_atencion"]
        if (ficha and alerta)
        else ("Revision manual" if not ficha else "Historial (sin alerta)")
    )

    resumen = (
        f"Temperatura de {temp_c:.1f} °C detectada en {equipo_id} (> 30.0 °C). Derivar a {cola}."
        if alerta
        else f"Temperatura de {temp_c:.1f} °C en {equipo_id} no supera el umbral de 30.0 °C; queda en historial."
    )

    payload = {
        "incidente_id": incidente_id if alerta else None,
        "equipo_id": equipo_id,
        "temperatura_c": round(temp_c, 2),
        "resumen": resumen,
        "cola_atencion": cola,
        "alerta": alerta,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    validar_esquema_json(payload)
    return payload


def validar_esquema_json(data: dict) -> None:
    campos_obligatorios = ["equipo_id", "temperatura_c", "resumen", "cola_atencion"]
    for campo in campos_obligatorios:
        if campo not in data or data[campo] in (None, ""):
            raise ValueError(f"Validación JSON fallida: falta o está vacío '{campo}'.")
    if not isinstance(data["temperatura_c"], (int, float)):
        raise ValueError("Validación JSON fallida: 'temperatura_c' debe ser numérico.")


def guardar_evidencia_json(data: dict) -> None:
    with open(EVIDENCIA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def registrar_ticket_aprobado(data: dict, aprobado: bool, operador: str) -> dict:
    tickets = []
    if os.path.exists(TICKETS_FILE):
        try:
            with open(TICKETS_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    tickets = loaded
        except OSError:
            pass

    registro = {
        **data,
        "aprobacion_humana": aprobado,
        "operador": operador,
        "estado_registro": "TICKET_REGISTRADO" if aprobado else "RECHAZADO_POR_OPERADOR",
        "registrado_en": datetime.now(timezone.utc).isoformat(),
    }
    tickets.append(registro)
    with open(TICKETS_FILE, "w", encoding="utf-8") as f:
        json.dump(tickets, f, ensure_ascii=False, indent=2)
    return registro


def main() -> None:
    parser = argparse.ArgumentParser(description="Procesador IA de nota de voz y validación JSON (Caso 1)")
    parser.add_argument("--texto", default=None, help="Texto transcrito de la nota de voz")
    parser.add_argument("--audio", default=None, help="Ruta de archivo de audio de ejemplo")
    parser.add_argument("--temp", type=float, default=None, help="Temperatura opcional para forzar prueba")
    parser.add_argument("--incidente", default="INC-001", help="ID de incidente compartido")
    parser.add_argument("--operador", default="Encargado LAB-02", help="Nombre o rol de quien aprueba")
    parser.add_argument(
        "--aprobar",
        choices=["ask", "yes", "no"],
        default="ask",
        help="Modo de aprobación humana: ask (interactivo), yes, no",
    )
    args = parser.parse_args()

    transcripcion, origen_audio = transcribir_nota(args.texto, args.audio)
    resultado_json = extraer_datos_ia(transcripcion, args.temp, args.incidente)
    guardar_evidencia_json(resultado_json)

    print("=== TRANSCRIPCIÓN ===")
    print(f'Origen: {origen_audio} | Texto: "{transcripcion}"')
    print("\n=== JSON VALIDADO ===")
    print(json.dumps(resultado_json, ensure_ascii=False, indent=2))

    if not resultado_json["alerta"]:
        print("\nTemperatura <= 30.0 °C: no requiere abrir incidente ni ticket.")
        return

    if args.aprobar == "ask":
        resp = input("\n¿Aprueba registrar el ticket para este incidente? (s/n): ").strip().lower()
        aprobado = resp in ("s", "si", "sí", "y", "yes")
    else:
        aprobado = args.aprobar == "yes"

    ticket = registrar_ticket_aprobado(resultado_json, aprobado, args.operador)
    print("\n=== REGISTRO DE APROBACIÓN ===")
    print(json.dumps(ticket, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()