# PLAN DE DESARROLLO v2 — MURMURIA
(reemplaza a `plan_desarrollo_lo_que_dice_la_plaza.md`; reglas en `Murmuria_diseno_v4.md`)

**Estilo de arte:** Paper Mario (hojas recortadas) → ver `docs/ARTE.md`. Aplica desde la Fase 3.

## 1. ¿Cambió la arquitectura?
**Se mantiene** (era buena): motor puro sin `pygame`/`socket`; todo en `config.json` y JSON; cartas como datos;
host autoritativo; un paso = algo ejecutable; `pytest` + un commit por paso.

**Cambia** por el diseño v4:

| Antes (plan v1) | Ahora (v4) |
|---|---|
| Propagación por semana, 12 nodos con 2 confianzas | **Una sola barra** por habitante (`L = 100 − T`) y **propagación con tiempo** dentro de un minimapa de 10 s, ventana de 1.2 s |
| Efectos reales con una semana de retraso | Se resuelven en la misma ronda: `L_final = L_previo + L_mentira − G_B` |
| Economía: clientela/ganancias abstractas | **36 compras/semana**, reparto B/A/NPC, suministros, quiebras con umbrales |
| Pool de comerciantes aleatorio | 4 hombres fijos (B sorteado) + Iselda; 4 NPC con rol |
| Combos, apuesta, eventos, sospecha por nodo | **Eliminados** (combos, apuesta). Sustituidos por delación, inspector, A12 y la cadena de Iselda |
| Generador de cartas con reglas por ronda | **Sorteo** entre las permitidas |
| Informe/UI leen el estado | El motor emite **eventos con tiempo** (`propagar`) que la UI solo reproduce y anima |

Nuevo concepto: **ventanas emergentes** (4 s) = el host pregunta a un jugador (`Partida.ventanas_pendientes()` / `responder()`).

## 2. Estructura
```
murmuria/
├── config.json  requirements.txt  README.md
├── data/  habitantes · comerciantes · canales · mentiras · cartas_A · cartas_B · textos/textos.json
├── src/engine/  config · modelos · creencia · pueblo · condiciones · cartas · partida · informes · bots · registro
├── main.py
├── src/ui/  sesion · papel · visuales · escenas · app
├── src/net/  (Fase 4)
├── tests/   tools/ (simular · ritmo · hola_ventana)   docs/ (plan · arte · decisiones)
```

## 3. Estado de las fases

| Fase | Resultado | Estado |
|---|---|---|
| **0** Preparación | Entorno, esqueleto, config, hola ventana | ✅ (`tools/hola_ventana.py` por probar en tu PC) |
| **1** Motor del pueblo | Mentira se propaga con tiempo; cartas como datos; resolución simultánea | ✅ |
| **2** Partida completa en consola | 6 rondas con bots, informes por jugador, final | ✅ **Hito 1** |
| **3** Interfaz pygame (local) | Se juega en 1 PC contra un bot | ✅ **Hito 2** |
| **4** Red | 2 PCs | ⏳ siguiente |
| **5** Contenido y balance | Textos, más cartas, simulaciones | ⏳ |
| **6** Arte y sonido (Paper Mario) | Sprites, animaciones, audio | ⏳ |
| **7** Empaquetado | `.exe` con PyInstaller | ⏳ |

### Fases 0-2: lo que se hizo (equivale a los pasos 0.1–2.2 del plan v1)
- 0.1 entorno → `requirements.txt`, `tools/hola_ventana.py` · 0.2 esqueleto, `config.json`, tests.
- 1.1 modelos y pueblo · 1.2 creencia y colores · 1.3 propagación temporal (`creencia.propagar`)
- 1.4 cartas como datos (12 + 12, 22 efectos) · 1.5 resolución simultánea (`Partida.resolver`).
- 2.1 bucle de 6 rondas, sorteo de ofertas, bots, registro · 2.2 informes con **lista blanca** y final.
- **41 pruebas** automáticas (incluye: B no recibe datos de A, el orden de elección no altera el resultado, 150 partidas sin errores).

## 4. Próximas fases

### Fase 3 — Interfaz pygame local, estilo papel ✅
Jugar: `python main.py` (menú) · `python main.py --rol A --bot heur --seed 3`.
Capturas de todas las escenas sin ventana: `python tools/capturas.py A|B [seed]` → `docs/capturas/`.

- **Frontera `Sesion`** (`src/ui/sesion.py`): la UI solo habla con ella (`iniciar_ronda · informe · ofertas · elegir · pasiva · popup · responder · resolver · final`). Una prueba impide que la UI importe `Partida`. En la Fase 4 se añade `SesionRed` con la misma interfaz.
- **Escenas** (`escenas.py`): Menú · Informe · Elección (4 cartas, 12 s, 1 carta o normal+especial) · Espera · Popup del inspector (4 s, sin respuesta = no paga) · Minimapa (10 s) · Final.
- **Minimapa con vista filtrada por jugador** (`Partida.vista_minimapa`): A ve rumor (colores, hilos que viajan, destellos, «¡sube!»); B ve solo confianza y sus propios ajustes, **sin hilos ni origen** (probado).
- **Papel recortado** (`papel.py`, `visuales.py`): contorno blanco + sombra, esquinas irregulares, fondo de cartón, cartas que se despliegan, nota que tiembla (popup), **pasar página** entre escenas. Todo sprite se genera en código (placeholders hasta la Fase 6).
- Cada carta muestra **nombre, texto de ambiente, efecto claro, coste y riesgo** (campo `efecto` añadido a `cartas_*.json`).
- Controles: clic o teclas **1-4** (elegir), **Enter/Espacio** (confirmar / continuar), clic en el minimapa = saltar.
- Pruebas: 57 en total (15 nuevas de UI: 6 partidas completas por la interfaz, tiempo agotado, popup, reglas de selección, B sin hilos, etc.).
- **🏁 Hito 2:** partida completa en una PC. *Revisión pendiente de ti:* ¿se lee bien la propagación? ¿12 s alcanzan? ¿falta alguna información en el informe?

### Fase 4 — Red (igual que el plan v1)
4.1 protocolo JSON por línea (`HELLO · ROL · RONDA · ELEGIR · POPUP · RESP · FIN`, con nº de ronda) · 4.2 host autoritativo (vistas filtradas = `generar_informe`) · 4.3 UI sobre `SesionRed`, IP local, desconexión, 2 instancias en `127.0.0.1`. **🏁 Hito 3:** 2 PCs reales.

### Fase 5 — Contenido y balance
Textos variados (informes, estados, finales, consejos), más intermediarios/cartas si hay tiempo, `tools/simular.py` 1000 partidas, partidas con personas, ajustar `config.json` (ver `docs/DECISIONES.md`).

### Fase 6 — Arte y sonido · Fase 7 — `.exe`
Según `docs/ARTE.md` y como en el plan v1 (§7.2).

## 5. Riesgos
| Riesgo | Prevención |
|---|---|
| Ritmo del rumor | `tools/ritmo.py` + `conexion_mult` en config |
| B ve información de A | Lista blanca `CAMPOS_B` + prueba automática |
| Interpretaciones del diseño | `docs/DECISIONES.md` (lista a confirmar) |
| Estilo de papel come tiempo | Placeholders primero (Fase 3), arte al final (Fase 6) |
| Red que no conecta | Probar en las 2 PCs reales en 4.3 |
