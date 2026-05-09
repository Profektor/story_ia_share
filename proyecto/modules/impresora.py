"""
impresora.py — Comunicación con la impresora térmica vía UART/Serie.

Gestiona la conexión serial y el envío de texto. Aísla todo lo
relacionado con el puerto serie en un único lugar, de modo que si
en el futuro cambia el modelo de impresora o su protocolo, solo
hay que modificar este módulo.
"""

import serial
import time
import textwrap

# Tabla de transliteración: reemplaza caracteres que la impresora
# no puede mostrar por sus equivalentes ASCII legibles.
TRANSLITERACION = str.maketrans(
    'áéíóúÁÉÍÓÚàèìòùÀÈÌÒÙäëïöüÄËÏÖÜâêîôûÂÊÎÔÛñÑ¿¡',
    'aeiouAEIOUaeiouAEIOUaeiouAEIOUaeiouAEIOUnN?!'
)

def transliterar(texto):
    """Convierte caracteres especiales del español a ASCII básico."""
    return texto.translate(TRANSLITERACION)


# Ancho en caracteres de la impresora térmica (ajustar si es necesario)
ANCHO_IMPRESORA = 32


# Secuencias de control ESC/POS estándar para impresoras térmicas.
# Estas secuencias de bytes le indican a la impresora cómo formatear el texto.
ESC = b'\x1b'
INIT_PRINTER    = ESC + b'\x40'        # Inicializar impresora
FEED_AND_CUT    = b'\n\n\n'            # Avance de papel (sin corte automático)
ALIGN_CENTER    = ESC + b'\x61\x01'    # Alinear texto al centro
ALIGN_LEFT      = ESC + b'\x61\x00'   # Alinear texto a la izquierda


class Impresora:
    """
    Gestiona la conexión con la impresora térmica UART.
    
    Uso:
        impresora = Impresora(config['impresora'])
        impresora.imprimir("Texto a imprimir")
        impresora.cerrar()
    """

    def __init__(self, config_impresora):
        """
        Abre la conexión serial con los parámetros del config.json.
        
        Args:
            config_impresora (dict): Sección 'impresora' del config.json.
        """
        self.puerto      = config_impresora['puerto']
        self.baudrate    = config_impresora['baudrate']
        self.codificacion = config_impresora['codificacion']
        self.conexion    = None
        self._conectar()

    def _conectar(self):
        """Abre el puerto serie. Lanza excepción si no es posible."""
        try:
            self.conexion = serial.Serial(
                self.puerto,
                self.baudrate,
                timeout=1
            )
            # Inicializamos la impresora y cancelamos el modo chino
            self.conexion.write(INIT_PRINTER)
            self.conexion.write(b'\x1C\x2E')   # FS. — cancela modo chino GB18030
            self.conexion.write(b'\x1b\x52\x00')  # Charset Western
            time.sleep(0.1)
            print(f"[Impresora] Conectada en {self.puerto} a {self.baudrate} baudios.")
        except serial.SerialException as e:
            raise ConnectionError(f"No se pudo conectar a la impresora en {self.puerto}: {e}")

    def imprimir(self, texto):
        """
        Envía un texto a la impresora.
        
        Intenta primero con la codificación configurada (utf-8).
        Si la impresora no soporta utf-8, intenta con latin-1 como
        alternativa (algunas impresoras térmicas lo requieren).
        
        Args:
            texto (str): El texto a imprimir.
        """
        if not self.conexion or not self.conexion.is_open:
            print("[Impresora] ERROR: La conexión no está disponible.")
            return

        try:
            # Ajustamos el texto para que no corte palabras
            # y transliteramos caracteres especiales que la impresora no soporta
            texto_limpio = transliterar(texto)
            texto_ajustado = textwrap.fill(texto_limpio, width=ANCHO_IMPRESORA)
            # Alineamos a la izquierda y enviamos el texto
            self.conexion.write(ALIGN_LEFT)
            self.conexion.write(f"{texto_ajustado}".encode('ascii', errors='replace'))
            # Avance de papel para que la frase quede separada del borde
            self.conexion.write(FEED_AND_CUT)
            time.sleep(0.5)  # Pequeña pausa para que la impresora procese
            print(f"[Impresora] Texto enviado correctamente.")
        except Exception as e:
            print(f"[Impresora] ERROR al imprimir: {e}")

    def imprimir_centrado(self, texto):
        """
        Envía un texto centrado (útil para el mensaje de bienvenida).
        
        Args:
            texto (str): El texto a imprimir centrado.
        """
        if not self.conexion or not self.conexion.is_open:
            return
        try:
            texto_limpio = transliterar(texto)
            self.conexion.write(ALIGN_CENTER)
            self.conexion.write(f"{texto_limpio}".encode('ascii', errors='replace'))
            self.conexion.write(FEED_AND_CUT)
            time.sleep(0.5)
            # Volvemos a alineación izquierda por defecto
            self.conexion.write(ALIGN_LEFT)
        except Exception as e:
            print(f"[Impresora] ERROR al imprimir centrado: {e}")

    def cerrar(self):
        """Cierra la conexión serial de forma segura."""
        if self.conexion and self.conexion.is_open:
            self.conexion.close()
            print("[Impresora] Conexión cerrada.")
