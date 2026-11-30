"""Paso 0.1: comprueba que el entorno está bien. Ejecutar con el entorno activo:  python tools/verificar_entorno.py"""
import sys
from pathlib import Path

ok = True
print(f"Python {sys.version.split()[0]}  ({sys.executable})")
if sys.version_info < (3, 10):
    print("  ✗ Se necesita Python 3.10 o superior"); ok = False
else:
    print("  ✓ versión compatible")
if ".venv" not in sys.executable and "venv" not in sys.prefix.lower():
    print("  ⚠ No parece que estés dentro del entorno .venv (actívalo antes de instalar paquetes)")

for modulo, nombre in (("pygame", "pygame-ce"), ("pytest", "pytest")):
    try:
        m = __import__(modulo)
        print(f"  ✓ {nombre} {getattr(m, 'version', None) and getattr(m.version, 'ver', '') or getattr(m, '__version__', '')}")
    except ImportError:
        print(f"  ✗ falta {nombre}   →  pip install {nombre}"); ok = False

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    from engine.config import cargar_config
    cfg = cargar_config()
    print(f"  ✓ config.json leído (semanas = {cfg['semanas_total']}, tiempo = {cfg['tiempo_eleccion_seg']} s)")
except Exception as e:
    print("  ✗ no se pudo leer config.json:", e); ok = False

print("\nTodo listo." if ok else "\nHay cosas por arreglar (ver ✗).")
