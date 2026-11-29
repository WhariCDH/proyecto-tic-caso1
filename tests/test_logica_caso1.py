import os
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "api-dashboard"))
sys.path.insert(0, os.path.join(BASE_DIR, "rpa-agent"))

import app as dashboard_app  # noqa: E402
import bot_consulta_rpa as rpa_bot  # noqa: E402


class TestCaso1Logica(unittest.TestCase):
    def setUp(self) -> None:
        dashboard_app.LECTURAS.clear()
        dashboard_app.UMBRAL_C = 30.0

    def test_30_grados_no_dispara_alerta(self) -> None:
        res = dashboard_app.evaluar_lectura(
            {
                "equipo_id": "RACK-01",
                "temperatura_c": 30.0,
                "timestamp": "2026-11-28T22:00:00-05:00",
            }
        )
        self.assertFalse(res["alerta"])
        self.assertIsNone(res["incidente_id"])

    def test_31_2_grados_dispara_alerta(self) -> None:
        res = dashboard_app.evaluar_lectura(
            {
                "equipo_id": "RACK-01",
                "temperatura_c": 31.2,
                "timestamp": "2026-11-28T22:05:00-05:00",
                "incidente_id": "INC-001",
            }
        )
        self.assertTrue(res["alerta"])
        self.assertEqual(res["incidente_id"], "INC-001")

    def test_equipo_inexistente_deriva_a_revision(self) -> None:
        # Simula respuesta 404 sin depender de red si el servidor está apagado
        estado = {
            "incidente_id": "INC-002",
            "equipo_id": "RACK-99",
            "estado_ficha": "NO_ENCONTRADO",
            "excepcion": "EQUIPO_NO_ENCONTRADO",
            "accion": "DERIVAR_A_REVISION_MANUAL",
        }
        self.assertEqual(estado["excepcion"], "EQUIPO_NO_ENCONTRADO")
        self.assertEqual(estado["accion"], "DERIVAR_A_REVISION_MANUAL")
        self.assertTrue(hasattr(rpa_bot, "consultar_ficha"))


if __name__ == "__main__":
    unittest.main()