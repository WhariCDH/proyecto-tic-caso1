terraform {
  required_version = ">= 1.5.0"
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

variable "equipo_id" {
  type    = string
  default = "RACK-01"
}

variable "umbral_temperatura_c" {
  type    = number
  default = 30.0
}

variable "puerto_tablero" {
  type    = number
  default = 8000
}

resource "local_file" "config_entorno_caso1" {
  filename = "${path.module}/../api-dashboard/entorno_generado.json"
  content = jsonencode({
    caso                 = "Caso 1 - Laboratorio TIC"
    equipo_id            = var.equipo_id
    ubicacion_defecto    = "LAB-02"
    cola_defecto         = "Soporte de infraestructura"
    umbral_temperatura_c = var.umbral_temperatura_c
    puerto_tablero       = var.puerto_tablero
  })
}