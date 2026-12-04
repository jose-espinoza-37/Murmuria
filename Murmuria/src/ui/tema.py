"""Constantes visuales (paleta de papel). Ver docs/ARTE.md."""
W, H = 1280, 720

TINTA = (52, 40, 34)
TINTA_SUAVE = (112, 94, 80)
CREMA = (247, 240, 222)
CREMA_OSC = (232, 220, 192)
CARTON = (188, 146, 98)
CARTON_OSC = (160, 120, 78)
BLANCO = (255, 253, 247)
DORADO = (232, 178, 52)
VERDE = (96, 168, 98)
ROJO_T = (200, 62, 52)

# creencia (lo que ve A): tinta sobre papel
NIVEL = {"sin_influencia": (206, 200, 188), "amarillo": (240, 200, 48),
         "naranja": (236, 132, 40), "rojo": (206, 50, 46)}
# confianza (lo que ve B)
CONF = {"confiado": (98, 170, 100), "neutral": (214, 196, 140), "desconfiado": (128, 104, 150)}

# estado visual de los puestos
ESTADO_PUESTO = {"excelente": (96, 168, 98), "bueno": (150, 190, 100), "regular": (226, 196, 80),
                 "malo": (226, 140, 60), "critico": (200, 70, 60), "cerrado": (120, 112, 106)}
TIPO_CARTA = {"mentira": ("Mentira", (206, 90, 80)), "evidencia": ("Evidencia", (190, 120, 70)),
              "apoyo": ("Apoyo", (120, 100, 160)), "buena": ("Buena acción", (96, 168, 98)),
              "media": ("Táctica", (80, 140, 170)), "sucia": ("Jugada sucia", (140, 110, 70)),
              "traicion": ("Traición", (120, 60, 70)), "cadena": ("Historia", (200, 120, 160)),
              "especial": ("ESPECIAL", (232, 178, 52))}
