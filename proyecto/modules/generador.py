"""
generador.py — Carga y gestión de las premisas narrativas.

Al arrancar la sesión, carga los tres archivos .txt del perfil activo
y baraja su contenido. Cada llamada a generar_frase() devuelve una
combinación única. Una vez usada, una premisa no vuelve a aparecer
hasta el próximo arranque del dispositivo.
"""

import os
import random


class Generador:
    """
    Gestiona las listas de premisas de una sesión.
    
    Al instanciarse, carga y baraja las frases del perfil indicado.
    Las frases usadas se eliminan de la lista en memoria, por lo que
    no pueden repetirse dentro de la misma sesión.
    """

    def __init__(self, ruta_perfil):
        """
        Carga las tres listas de premisas desde los archivos .txt.
        
        Args:
            ruta_perfil (str): Ruta a la carpeta del perfil activo.
                               Ejemplo: 'data/perfiles/1eso'
        """
        self.detonantes   = self._cargar_lista(ruta_perfil, 'detonantes.txt')
        self.protagonistas = self._cargar_lista(ruta_perfil, 'protagonistas.txt')
        self.conflictos   = self._cargar_lista(ruta_perfil, 'conflictos.txt')

        # Barajamos las listas al inicio para que el orden sea impredecible
        random.shuffle(self.detonantes)
        random.shuffle(self.protagonistas)
        random.shuffle(self.conflictos)

        print(f"[Generador] Sesión iniciada con {len(self.detonantes)} detonantes, "
              f"{len(self.protagonistas)} protagonistas, {len(self.conflictos)} conflictos.")

    def _cargar_lista(self, ruta_perfil, nombre_archivo):
        """
        Lee un archivo .txt y devuelve sus líneas como lista,
        ignorando líneas vacías y espacios sobrantes.
        """
        ruta_completa = os.path.join(ruta_perfil, nombre_archivo)
        
        if not os.path.exists(ruta_completa):
            raise FileNotFoundError(f"No se encontró el archivo: {ruta_completa}")
        
        with open(ruta_completa, 'r', encoding='utf-8') as f:
            lineas = [linea.strip() for linea in f.readlines()]
        
        # Filtramos líneas vacías y limpiamos puntuación final
        # para evitar dobles comas o puntos al concatenar las premisas
        return [linea.rstrip('.,;: ') for linea in lineas if linea]

    def hay_frases_disponibles(self):
        """
        Devuelve True si aún quedan frases en las tres listas.
        Cuando cualquiera de las tres se agota, ya no se pueden
        generar combinaciones completas.
        """
        return (len(self.detonantes) > 0 and
                len(self.protagonistas) > 0 and
                len(self.conflictos) > 0)

    def generar_frase(self):
        """
        Extrae una premisa de cada lista (sin reponerla) y las combina.
        
        Returns:
            str: La frase completa combinada, lista para imprimir o leer.
            None: Si alguna lista se ha agotado.
        """
        if not self.hay_frases_disponibles():
            return None
        
        # pop() extrae y elimina el último elemento de la lista barajada,
        # garantizando que no se repita en esta sesión.
        detonante    = self.detonantes.pop()
        protagonista = self.protagonistas.pop()
        conflicto    = self.conflictos.pop()
        
        frase = f"{detonante}, {protagonista}, {conflicto}."
        
        print(f"[Generador] Frase generada: {frase}")
        print(f"[Generador] Frases restantes: {len(self.detonantes)}")
        
        return frase
