# Generador de Historias — Documentación

Dispositivo físico para talleres de animación a la lectura.
Genera premisas narrativas combinando frases de tres categorías
e imprime el resultado en una impresora térmica al pulsar un botón.

---

## Estructura del proyecto

```
proyecto/
├── main.py                        ← Punto de entrada. Ejecutar esto.
├── historias.service              ← Servicio para arranque automático
│
├── modules/
│   ├── config.py                  ← Carga y guarda config.json
│   ├── generador.py               ← Gestión de frases sin repetición
│   ├── impresora.py               ← Comunicación con impresora térmica
│   ├── boton.py                   ← Botón GPIO y LED de estado
│   ├── voz.py                     ← (futuro) Síntesis de voz
│   └── portal.py                  ← (futuro) Portal cautivo web
│
├── data/
│   ├── config.json                ← Configuración del dispositivo
│   └── perfiles/
│       ├── 1eso/
│       │   ├── detonantes.txt
│       │   ├── protagonistas.txt
│       │   └── conflictos.txt
│       └── adultos/
│           ├── detonantes.txt
│           ├── protagonistas.txt
│           └── conflictos.txt
│
└── logs/                          ← (opcional) Registros de sesión
```

---

## Instalación en la Raspberry Pi Zero 2W

### 1. Copiar el proyecto
```bash
# Desde tu ordenador, copiar la carpeta a la Pi:
scp -r proyecto/ pi@<IP_DE_LA_PI>:/home/pi/
```

### 2. Instalar dependencias
```bash
# En la Raspberry Pi:
pip3 install pyserial RPi.GPIO
```

### 3. Verificar permisos del puerto serie
```bash
# Añadir el usuario pi al grupo dialout para acceder al puerto serie:
sudo usermod -a -G dialout pi
```

### 4. Activar el puerto serie en la Pi
```bash
# Ejecutar el configurador:
sudo raspi-config
# Ir a: Interface Options → Serial Port
# "Login shell over serial?" → No
# "Serial port hardware enabled?" → Yes
```

### 5. Instalar el servicio de arranque automático
```bash
# Copiar el archivo de servicio:
sudo cp /home/pi/proyecto/historias.service /etc/systemd/system/

# Activar el servicio:
sudo systemctl daemon-reload
sudo systemctl enable historias.service
sudo systemctl start historias.service

# Ver los logs en tiempo real:
journalctl -u historias.service -f
```

---

## Gestión de frases

Los archivos .txt dentro de cada perfil contienen las premisas,
**una por línea**. Pueden tener cualquier número de frases (se
recomienda al menos 20 por archivo para una sesión rica).

Las frases se combinan en el orden: `detonante, protagonista, conflicto.`

Para **añadir un nuevo perfil**, crear una carpeta nueva dentro de
`data/perfiles/` con sus tres archivos, y cambiar `perfil_activo`
en `config.json`.

---

## Cambiar el perfil activo manualmente

Editar `data/config.json` y cambiar el valor de `perfil_activo`:
```json
{
    "perfil_activo": "adultos"
}
```

---

## Notas sobre la codificación de la impresora

Si los caracteres con tilde o la letra `ñ` no se imprimen correctamente,
cambiar en `config.json`:
```json
"codificacion": "latin-1"
```
