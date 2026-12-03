# Decisiones de implementación (Fases 0-2) — lo que hay que confirmar

El diseño v4 deja huecos o frases con dos lecturas. Esto es lo que **asumí en el código**; todo es editable
(`config.json` o `data/`). Marcado con ✅ lo que es literal del diseño y con ⚠️ lo que es interpretación mía.

| # | Tema | Lo que hace el motor |
|---|---|---|
| 1 | ⚠️ Umbral para transmitir | Se mira el aporte **de esa mentira** (`L_mentira ≥ 30`), no la `L` total. Con eso la delación (×0.6) y la resistencia (×0.5) dejan a la chismosa/barbero en "sin influencia", como dice §10 |
| 2 | ⚠️ `(1 + L/200)` | Se aplica al **contacto directo** (§7.4). En la propagación entre habitantes **no** (§7.5 literal). Hay un interruptor: `propagacion.susc_en_propagacion` |
| 3 | ⚠️ Tiempos del minimapa | El diseño da 10 s y 1.2 s pero no el viaje entre habitantes. Puse `viaje_s = 1.8` y contactos directos escalonados (0.4 s + 0.25 s). Resultado: ≈3 saltos, como pide §11.3 |
| 4 | ⚠️ Grafo del pueblo | `data/habitantes.json` (12 nodos, ~22 conexiones). `conexion_mult = 0.6` calibrado para ≈2-3 rojos en la ronda 2 con campaña fuerte (`tools/ritmo.py`) |
| 5 | ⚠️ Delación | Sus consecuencias (D_A +10, marca, −1 receptor) se aplican **al cerrar la ronda** y se anuncian en la siguiente. El −1 receptor alcanza a los 3 intermediarios **y al inspector** |
| 6 | ⚠️ `D_A +2` | Lo llevan A1, A2, A3, A6, A7 y A10. La evidencia (A4, A5) no ("sin sospecha") |
| 7 | ⚠️ B6 «Preguntar en la taberna» | Informa del canal del rumor **de esa misma ronda** (si no hubo, el último conocido) y da +1 indicio |
| 8 | ⚠️ B12 | Aparece como 4.ª carta **solo la ronda siguiente** a B11 (como en §21) |
| 9 | ⚠️ Iselda quebrada | Entrega su dinero a B y da el bono de +15 **aunque no fuera aliada** (§6.3 no lo condiciona) |
| 10 | ⚠️ Tributo de A12 | Una sola vez, esa ronda, al repartirse las compras |
| 11 | ⚠️ A12 y B10 sobre el mismo NPC | Se resuelven en orden fijo (A12 y luego B10); B10 no puede elegir un NPC ya quebrado esa ronda |
| 12 | ⚠️ Compras NPC | Se sortea cuántas de las compras van a NPC (`round(s_NPC × total)`); el resto se disputa entre A y B por habitante. Las compras de un habitante en rojo (la 1.ª) nunca se sortean para NPC |
| 13 | ⚠️ Informe de A sobre el inspector | A solo sabe que "el inspector hizo su ronda"; no se le dice si B pagó |
| 14 | ✅ | Cartas, costes, umbrales, quiebras, finales y fórmulas de caja: tal cual el diseño v4 |

## Extensiones al vocabulario de efectos
El §17 define 16 efectos. Para expresar A12, B10, B11 y B12 como datos añadí 6:
`tributo`, `riesgo_delacion`, `marcar_golpe`, `bono_proxima`, `cadena`, `alianza`.

## Balance (referencia, 400 partidas por celda, bots simples; **no** es el balance final)
| A \ B | azar | heurístico |
|---|---|---|
| azar | A 17 % · B 75 % · empate 9 % | A 11 % · B 85 % |
| heurístico | A 44 % · B 47 % · empate 9 % | A 28 % · B 67 % |

Lectura: un A que no miente casi siempre pierde (intencional, §24). El ritmo de rumores es el del diseño,
pero a B le sobra margen con bots que juegan limpio. Se afina en la Fase 6 con `config.json`.
