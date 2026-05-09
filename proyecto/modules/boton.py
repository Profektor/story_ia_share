"""
boton.py — Gestión del botón físico y el LED de estado vía GPIO.

Detecta dos tipos de pulsación:
  - Pulsación corta: genera e imprime una nueva historia.
  - Pulsación larga: apaga el dispositivo de forma segura.

El LED sirve como indicador visual de estado para el usuario.
"""

import time
import os

# Importamos RPi.GPIO con manejo de error para poder desarrollar/probar
# el código en un ordenador normal sin Raspberry Pi.
try:
    import RPi.GPIO as GPIO
    GPIO_DISPONIBLE = True
except ImportError:
    GPIO_DISPONIBLE = False
    print("[Boton] AVISO: RPi.GPIO no disponible. Modo simulación activo.")


class Boton:
    """
    Gestiona el botón físico y el LED de estado.
    
    Uso:
        boton = Boton(config['boton'], config['led'])
        boton.esperar_pulsacion(
            accion_corta=mi_funcion,
            accion_larga=otra_funcion
        )
        boton.limpiar()
    """

    def __init__(self, config_boton, config_led):
        """
        Configura los pines GPIO del botón y el LED.
        
        Args:
            config_boton (dict): Sección 'boton' del config.json.
            config_led (dict):   Sección 'led' del config.json.
        """
        self.pin_boton          = config_boton['pin_gpio']
        self.tiempo_pulsacion_larga = config_boton['tiempo_pulsacion_larga']
        self.pin_led            = config_led['pin_gpio']

        if GPIO_DISPONIBLE:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.pin_boton, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            GPIO.setup(self.pin_led, GPIO.OUT)
            self.led_encendido(True)
            print(f"[Boton] GPIO configurado. Botón en pin {self.pin_boton}, LED en pin {self.pin_led}.")

    def led_encendido(self, estado):
        """
        Enciende o apaga el LED.
        
        Args:
            estado (bool): True para encender, False para apagar.
        """
        if GPIO_DISPONIBLE:
            GPIO.output(self.pin_led, estado)

    def parpadear_led(self, veces=3, intervalo=0.3):
        """
        Hace parpadear el LED como confirmación visual.
        
        Args:
            veces (int):     Número de parpadeos.
            intervalo (float): Duración de cada encendido/apagado en segundos.
        """
        for _ in range(veces):
            self.led_encendido(False)
            time.sleep(intervalo)
            self.led_encendido(True)
            time.sleep(intervalo)

    def esperar_pulsacion(self, accion_corta, accion_larga=None):
        """
        Bucle principal de escucha del botón.
        
        Se queda esperando indefinidamente. Cuando detecta una pulsación:
          - Si es corta: ejecuta accion_corta().
          - Si es larga: ejecuta accion_larga() y sale del bucle.
        
        Args:
            accion_corta  (callable): Función a ejecutar en pulsación corta.
            accion_larga  (callable): Función a ejecutar en pulsación larga
                                      (por defecto: apagado del sistema).
        """
        print("[Boton] Esperando pulsación...")

        while True:
            # Leemos el estado del botón (LOW = pulsado, por la resistencia pull-up)
            if GPIO_DISPONIBLE:
                boton_pulsado = GPIO.input(self.pin_boton) == GPIO.LOW
            else:
                # En modo simulación, nunca se pulsa (útil para pruebas de arranque)
                boton_pulsado = False

            if boton_pulsado:
                tiempo_inicio = time.time()

                # Esperamos a que se suelte el botón, midiendo cuánto tiempo pasa
                while GPIO_DISPONIBLE and GPIO.input(self.pin_boton) == GPIO.LOW:
                    tiempo_transcurrido = time.time() - tiempo_inicio
                    if tiempo_transcurrido >= self.tiempo_pulsacion_larga:
                        # --- PULSACIÓN LARGA: apagado ---
                        print("[Boton] Pulsación larga detectada. Apagando...")
                        self.led_encendido(False)
                        if accion_larga:
                            accion_larga()
                        else:
                            os.system("sudo shutdown -h now")
                        return  # Salimos del bucle
                    time.sleep(0.05)

                duracion = time.time() - tiempo_inicio

                if duracion < self.tiempo_pulsacion_larga:
                    # --- PULSACIÓN CORTA: generar historia ---
                    print("[Boton] Pulsación corta detectada.")
                    self.parpadear_led(veces=2, intervalo=0.15)
                    accion_corta()

            time.sleep(0.1)  # Pequeña pausa para no saturar la CPU

    def limpiar(self):
        """Libera los recursos GPIO. Llamar siempre al terminar el programa."""
        if GPIO_DISPONIBLE:
            GPIO.cleanup()
            print("[Boton] GPIO liberado.")
