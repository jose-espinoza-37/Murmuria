# Lo que dice la plaza

Juego de 2 jugadores asimétricos (A: comerciante rico que miente / B: comerciante honesto), 6 semanas.
Plan completo en `plan_desarrollo_lo_que_dice_la_plaza.md`. Diseño en `diseno_comerciante_mentiroso_v2.md`.

## Estado: Fases 0, 1 y 2 completas (motor + partida en consola)

## Puesta en marcha

Windows:
```
py -0                              :: ver versiones de Python instaladas
py -3.10 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```
Linux / macOS:
```
python3.10 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Comandos útiles (con el entorno activo)

| Comando | Qué hace |
|---|---|
| `python tools/verificar_entorno.py` | Comprueba Python, pygame-ce, pytest y config.json |
| `python hola_ventana.py` | Abre una ventana de prueba (ESC para salir) |
| `pytest` | Corre las ~49 pruebas del motor |
| `python tools/simular.py --seed 4 --ver --informes` | Una partida entre bots con registro interno e informes |
| `python tools/simular.py -n 1000 --bot-A agresivo --bot-B prudente` | 1000 partidas y estadísticas de balance |

Bots: `aleatorio`, `agresivo`, `prudente`.

## Dónde tocar cada cosa
- **Números de balance:** `config.json` (umbrales, propagación, economía...).
- **Cartas, mentiras, nodos, textos:** `data/*.json` (no hace falta programar).
- **Reglas:** `src/engine/` (sin pygame ni red).
