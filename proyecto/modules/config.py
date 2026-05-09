"""
config.py — Carga y gestión de la configuración del dispositivo.

Este módulo lee el archivo config.json y pone los ajustes a disposición
del resto del programa. Es el único punto donde se accede a ese archivo,
lo que facilita futuros cambios (portal web, cambio de perfil, etc.).
"""

import json
import os

# Ruta al archivo de configuración, relativa a la raíz del proyecto.
RUTA_CONFIG = os.path.join(os.path.dirname(__file__), '..', 'data', 'config.json')


def cargar_config():
    """
    Lee config.json y devuelve su contenido como diccionario Python.
    Si el archivo no existe o está mal formado, lanza un error claro.
    """
    ruta = os.path.abspath(RUTA_CONFIG)
    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No se encontró el archivo de configuración en: {ruta}")
    
    with open(ruta, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    return config


def guardar_config(config):
    """
    Guarda el diccionario de configuración en config.json.
    Útil para cuando el portal web cambie el perfil activo u otros ajustes.
    """
    ruta = os.path.abspath(RUTA_CONFIG)
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=4)
