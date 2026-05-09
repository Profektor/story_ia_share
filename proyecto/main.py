"""
main.py — Punto de entrada del Generador de Historias.

Este es el único archivo que se ejecuta directamente. Su única
responsabilidad es coordinar el resto de módulos: no contiene
lógica de negocio propia.

Flujo de ejecución:
  1. Carga la configuración (config.json).
  2. Inicializa los módulos (impresora, generador, botón).
  3. Imprime el mensaje de bienvenida.
  4. Entra en el bucle de espera del botón.
  5. Al apagar, libera todos los recursos.
"""

import os
import sys

# Añadimos la carpeta raíz del proyecto al path de Python,
# para que los imports funcionen correctamente desde cualquier lugar.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.config     import cargar_config
from modules.generador  import Generador
from modules.impresora  import Impresora
from modules.boton      import Boton
from modules.portal     import Portal


def main():
    print("=" * 50)
    print("  Generador de Historias — Arrancando...")
    print("=" * 50)

    # ------------------------------------------------------------------
    # 1. Cargar configuración
    # ------------------------------------------------------------------
    try:
        config = cargar_config()
        print(f"[Main] Configuración cargada. Perfil activo: '{config['perfil_activo']}'")
    except FileNotFoundError as e:
        print(f"[Main] ERROR CRÍTICO: {e}")
        sys.exit(1)

    # ------------------------------------------------------------------
    # 2. Inicializar módulos
    # ------------------------------------------------------------------

    # Impresora
    impresora = None
    if config.get('impresora_activada', True):
        try:
            impresora = Impresora(config['impresora'])
        except ConnectionError as e:
            print(f"[Main] AVISO: {e}. El programa continuará sin impresora.")

    # Generador de frases (carga los .txt del perfil activo)
    ruta_perfil = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'data', 'perfiles', config['perfil_activo']
    )
    try:
        generador = Generador(ruta_perfil)
    except FileNotFoundError as e:
        print(f"[Main] ERROR CRÍTICO: {e}")
        sys.exit(1)

    # Botón y LED
    boton = Boton(config['boton'], config['led'])

    # Portal web
    portal = Portal(config)
    portal.iniciar()

    # ------------------------------------------------------------------
    # 3. Mensaje de bienvenida
    # ------------------------------------------------------------------
    bienvenida = config.get('mensaje_bienvenida', 'Lista para generar historias.')
    print(f"[Main] Imprimiendo bienvenida: '{bienvenida}'")
    if impresora:
        impresora.imprimir_centrado(bienvenida)

    # ------------------------------------------------------------------
    # 4. Definir qué hace cada tipo de pulsación
    # ------------------------------------------------------------------

    def al_pulsar_corto():
        """Se ejecuta con cada pulsación corta del botón."""
        if not generador.hay_frases_disponibles():
            mensaje_agotado = config.get(
                'mensaje_sin_frases',
                'Sin mas historias. Reinicia el dispositivo.'
            )
            print(f"[Main] Frases agotadas para esta sesión.")
            if impresora:
                impresora.imprimir(mensaje_agotado)
            return

        frase = generador.generar_frase()
        if frase and impresora:
            impresora.imprimir(frase)

    def al_pulsar_largo():
        """Se ejecuta con la pulsación larga: apagado seguro."""
        print("[Main] Iniciando apagado seguro...")
        if impresora:
            impresora.cerrar()
        boton.limpiar()
        os.system("sudo shutdown -h now")

    # ------------------------------------------------------------------
    # 5. Bucle principal — esperar pulsaciones
    # ------------------------------------------------------------------
    try:
        boton.esperar_pulsacion(
            accion_corta=al_pulsar_corto,
            accion_larga=al_pulsar_largo
        )
    except KeyboardInterrupt:
        # Ctrl+C durante el desarrollo: salida limpia
        print("\n[Main] Interrupción por teclado. Cerrando...")
    finally:
        # Siempre liberamos recursos al salir, pase lo que pase
        if impresora:
            impresora.cerrar()
        boton.limpiar()
        print("[Main] Dispositivo apagado correctamente.")


if __name__ == "__main__":
    main()
