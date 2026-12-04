# Murmuria (Fases 0-3: motor + interfaz local)

Juego de 2 jugadores (A: Don Aurelio, B: comerciante) sobre rumores y comercio. Reglas: `Murmuria_diseno_v4.md`.
Arte (desde Fase 3): **estilo Paper Mario, hojas recortadas** → `docs/ARTE.md`.

## Uso
```
pip install pygame-ce pytest
python main.py                # JUGAR (menú: eliges A o B contra un bot)
python main.py --rol B --bot azar --seed 3
python -m pytest tests -q     # 57 pruebas (la UI se prueba sin ventana)
python tools/capturas.py A 5  # capturas de todas las escenas -> docs/capturas/
python tools/simular.py                      # una partida con registro legible
python tools/simular.py -n 500 --botA heur   # estadísticas de balance
python tools/ritmo.py                        # ritmo de la mentira (rojos por ronda)
```
Todo el balance está en `config.json`; cartas y textos en `data/`.
Compatible con Python 3.10+. Más: `docs/PLAN_MURMURIA_v2.md`, `docs/DECISIONES.md`.
