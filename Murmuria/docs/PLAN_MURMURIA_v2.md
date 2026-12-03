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
├── src/net/  (Fase 4)    src/ui/  (Fase 3)
├── tests/   tools/ (simular · ritmo · hola_ventana)   docs/ (plan · arte · decisiones)
```

## 3. Estado de las fases

| Fase | Resultado | Estado |
|---|---|---|
| **0** Preparación | Entorno, esqueleto, config, hola ventana | ✅ (`tools/hola_ventana.py` por probar en tu PC) |
| **1** Motor del pueblo | Mentira se propaga con tiempo; cartas como datos; resolución simultánea | ✅ |
| **2** Partida completa en consola | 6 rondas con bots, informes por jugador, final | ✅ **Hito 1** |
| **3** Interfaz pygame (local) | Se juega en 1 PC | ⏳ siguiente |
| **4** Red | 2 PCs | ⏳ |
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

### Fase 3 — Interfaz pygame (local, estilo papel)
La UI habla con un objeto `Sesion` (`iniciar_ronda → informe+ofertas`, `elegir`, `responder_popup`, `eventos`).
Hoy: `SesionLocal` (motor + bot). En la Fase 4: `SesionRed`. La UI no cambia.
- **3.1** App, escenas (menú, informe, elección, popup, minimapa, resultado, final), temporizador de 12 s y botón.
  *Papel:* helper `recortar(sprite)` = contorno blanco + sombra.
- **3.2** Elección: 3 (+1 especial) cartas como hojas; clic/teclas; 2 cartas = normal + especial; coste visible; cartas no pagables atenuadas; sala de espera con consejos.
- **3.3** Popup del inspector (4 s, si no responde no paga).
- **3.4** Minimapa de 10 s: casas en 2 filas, habitantes, reproducción de los `eventos` (línea animada, destello al subir de nivel); **A ve rumores (🟡🟠🔴), B ve confianza**. Sin IDs `P1…P12` a la vista.
- **3.5** Informes, apertura y final con los textos; estado visual de los puestos.
- **🏁 Hito 2:** partida completa en una PC. Revisión: ¿se lee bien la propagación? ¿12 s alcanzan?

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
