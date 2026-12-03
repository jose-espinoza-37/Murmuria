# Murmuria (motor, Fases 0-2)

Juego de 2 jugadores (A: Don Aurelio, B: comerciante) sobre rumores y comercio. Reglas: `Murmuria_diseno_v4.md`.
Arte (desde Fase 3): **estilo Paper Mario, hojas recortadas** → `docs/ARTE.md`.

## Uso
```
pip install pytest            # (pygame-ce solo desde la Fase 3)
python -m pytest tests -q     # 41 pruebas
python tools/simular.py                      # una partida con registro legible
python tools/simular.py -n 500 --botA heur   # estadísticas de balance
python tools/ritmo.py                        # ritmo de la mentira (rojos por ronda)
```
Todo el balance está en `config.json`; cartas y textos en `data/`.
Compatible con Python 3.10+. Más: `docs/PLAN_MURMURIA_v2.md`, `docs/DECISIONES.md`.
