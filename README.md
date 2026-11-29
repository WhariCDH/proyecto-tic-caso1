# Proyecto Final — Herramientas TIC (Caso 1: Laboratorio TIC)

Implementación integral para el **Caso 1: Laboratorio TIC** (`RACK-01`, ubicación `LAB-02`, umbral de alerta `> 30.0 °C`, cola `Soporte de infraestructura`).

## Estructura del repositorio

```text
proyecto-tic-caso1/
├── .github/workflows/ci.yml       # Pipeline CI/CD (pruebas, Docker, control de seguridad, despliegue simulado)
├── ai-service/
│   ├── prompts_zero_few_shot.md   # Comparativa zero-shot, one-shot y few-shot
│   ├── process_voice_and_json.py  # Transcripción simulada, validación JSON y aprobación humana
│   ├── ultimo_resultado_ia.json   # Evidencia del último JSON validado
│   └── tickets_aprobados.json     # Evidencia de aprobación/rechazo de ticket
├── api-dashboard/
│   ├── Dockerfile                 # Imagen del tablero web
│   └── app.py                     # API y vista HTML en http://localhost:8000
├── iac/
│   └── main.tf                    # Definición declarativa de configuración del entorno (Terraform)
├── iot-sim/
│   └── publish_readings.py        # Simulador de lecturas del sensor de temperatura
├── rpa-agent/
│   ├── catalogo.html              # Interfaz web del catálogo de equipos
│   ├── catalogo_server.py         # Servidor local en http://localhost:8080
│   ├── bot_consulta_rpa.py        # Consulta de ficha, exportación CSV/JSON y registro de excepciones
│   ├── resultado_rpa.json         # Evidencia última consulta en JSON
│   ├── resultado_rpa.csv          # Evidencia acumulada de consultas en CSV
│   └── excepciones_rpa.json       # Evidencia de casos con excepción (ej. RACK-99)
├── tests/
│   └── test_logica_caso1.py       # Pruebas automáticas unitarias/funcionales
├── .env.example                   # Plantilla de variables de entorno
└── README.md
```

## Cómo levantar y probar el proyecto

### 1. Tablero IoT en Docker y simulador de lecturas
```powershell
docker build -t tic-caso1-dashboard ./api-dashboard
docker run -d --name tic-dashboard -p 8000:8000 tic-caso1-dashboard
python .\iot-sim\publish_readings.py
```
Abrir en el navegador: `http://localhost:8000`

### 2. Servicio de IA, prompts y aprobación humana
```powershell
python .\ai-service\process_voice_and_json.py
```

### 3. Catálogo local y bot de consulta / excepciones
En una terminal (dejar corriendo):
```powershell
python .\rpa-agent\catalogo_server.py
```
Abrir en el navegador: `http://localhost:8080/catalogo.html`

En otra terminal:
```powershell
python .\rpa-agent\bot_consulta_rpa.py --equipo RACK-01 --incidente INC-001
python .\rpa-agent\bot_consulta_rpa.py --equipo RACK-99 --incidente INC-002
```

### 4. Pruebas automáticas
```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

## Dónde están las evidencias
- **Tablero IoT y alertas:** captura de `http://localhost:8000` mostrando `30.0 °C` (`OK`) y `31.2 °C` (`ALERTA`, `INC-001`) y salida de Docker/simulador.
- **Prompts e IA:** `ai-service/prompts_zero_few_shot.md`, `ai-service/ultimo_resultado_ia.json` y `ai-service/tickets_aprobados.json`.
- **RPA y excepciones:** `rpa-agent/resultado_rpa.json`, `rpa-agent/resultado_rpa.csv`, `rpa-agent/excepciones_rpa.json` y capturas de `RACK-01` / `RACK-99`.
- **IaC, pruebas y CI/CD:** `iac/main.tf`, `tests/test_logica_caso1.py`, `.github/workflows/ci.yml` y ejecución de `unittest` / GitHub Actions.