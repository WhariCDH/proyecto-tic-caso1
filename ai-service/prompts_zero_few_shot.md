# Comparativa de Prompts — Caso 1 (RACK-01)

## Regla del caso
- Umbral de alerta: temperatura > 30.0 °C.
- Si temperatura <= 30.0 °C (incluye 30.0 °C): no abre incidente.
- Campos obligatorios del JSON: `equipo_id`, `temperatura_c`, `resumen`, `cola_atencion`.

## 1. Zero-shot (sin ejemplos)
```text
Extrae la información del incidente entre los delimitadores <<< >>> y devuelve únicamente un JSON válido con las claves: equipo_id, temperatura_c, resumen, cola_atencion. Si la temperatura supera 30.0 °C, asigna la cola "Soporte de infraestructura".

<<<
Nota de voz transcrita: "El rack RACK-01 llegó a 31,2 grados" | Lectura sensor: 31.2 °C
>>>