"""Escenas de la interfaz. La UI solo habla con `app.sesion` (ver sesion.py)."""
import math
import pygame
from . import tema as T
from . import papel as P
from . import visuales as V
from visual import reacciones


# ------------------------------------------------------------------ utilidades
def cabecera(s, app, titulo, dinero=None):
    s.blit(P.hoja(420, 50, T.CREMA, semilla=3), (14, 6))
    P.texto(s, titulo, P.fuente(34, True), T.TINTA, (34, 22))
    if dinero is not None:
        s.blit(P.hoja(200, 50, T.CREMA, semilla=5), (T.W - 226, 6))
        pygame.draw.circle(s, T.DORADO, (T.W - 196, 32), 15)
        pygame.draw.circle(s, T.BLANCO, (T.W - 196, 32), 15, 2)
        P.texto(s, "%d" % dinero, P.fuente(38, True), T.TINTA, (T.W - 172, 23))


def nivel_color(v, um=(30, 55, 80)):
    k = "rojo" if v >= um[2] else "naranja" if v >= um[1] else "amarillo" if v >= um[0] else "sin_influencia"
    return k, T.NIVEL[k]


def conf_color(t):
    k = "confiado" if t >= 70 else "neutral" if t >= 40 else "desconfiado"
    return k, T.CONF[k]


class Escena:
    def __init__(self, app):
        self.app, self.sig, self.t = app, None, 0.0

    def evento(self, e):
        pass

    def actualizar(self, dt):
        self.t += dt

    def dibujar(self, s):
        s.blit(P.fondo_carton(), (0, 0))


# ------------------------------------------------------------------------ menú
class Menu(Escena):
    def __init__(self, app):
        super().__init__(app)
        self.b_a = P.Boton((340, 326, 600, 60), "Jugar como Don Aurelio (el que susurra)")
        self.b_b = P.Boton((340, 396, 600, 60), "Jugar como comerciante (el que sufre)")
        self.b_red = P.Boton((340, 466, 600, 60), "Partida en red (2 PCs)", T.DORADO)
        self.b_bot = P.Boton((340, 536, 600, 50), "", tam=26)
        self.b_ayuda = P.Boton((340, 604, 290, 52), "Cómo jugar", tam=30)
        self.b_salir = P.Boton((650, 604, 290, 52), "Salir", tam=30)
        self._actualizar_bot()

    def _actualizar_bot(self):
        self.b_bot.etiqueta = "Rival (modo local): " + ("astuto" if self.app.bot == "heur" else "al azar") + "  (clic para cambiar)"
        self.b_bot._cache.clear()

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.b_a.clic(e.pos):
                self.app.nueva_partida("A")
            elif self.b_b.clic(e.pos):
                self.app.nueva_partida("B")
            elif self.b_red.clic(e.pos):
                self.sig = MenuRed(self.app)
            elif self.b_bot.clic(e.pos):
                self.app.bot = "azar" if self.app.bot == "heur" else "heur"
                self._actualizar_bot()
            elif self.b_ayuda.clic(e.pos):
                self.sig = Ayuda(self.app, lambda: Menu(self.app))
            elif self.b_salir.clic(e.pos):
                self.app.salir = True

    def dibujar(self, s):
        super().dibujar(s)
        ang = math.sin(self.t * 1.2) * 1.2
        titulo = P.hoja(760, 210, T.CREMA, semilla=11, rayas=None)
        t = pygame.Surface((760, 210), pygame.SRCALPHA)
        img = P.fuente(150, True).render("MURMURIA", True, T.TINTA)
        t.blit(img, ((760 - img.get_width()) // 2, 20))
        P.texto(t, "Una mentira bien contada vale más que una moneda.", P.fuente(32), T.TINTA_SUAVE,
                (0, 150), 760, centrado=True)
        titulo.blit(t, (titulo.get_width() // 2 - 380, titulo.get_height() // 2 - 105))
        titulo = pygame.transform.rotozoom(titulo, ang, 1.0)
        s.blit(titulo, ((T.W - titulo.get_width()) // 2, 60))
        a, b = self.app.avatar("A"), self.app.avatar("B")
        a.poner_estado("malvado" if self.b_a.rect.collidepoint(self.app.mouse) else "confiado")
        b.poner_estado("feliz" if self.b_b.rect.collidepoint(self.app.mouse) else "neutral")
        a.dibujar(s, (170, 704), 0.62)
        b.dibujar(s, (1110, 704), 0.62, flip=True)
        for b in (self.b_a, self.b_b, self.b_red, self.b_bot, self.b_ayuda, self.b_salir):
            b.dibujar(s, self.app.mouse)


# --------------------------------------------------------------------- informe
class Informe(Escena):
    def __init__(self, app):
        super().__init__(app)
        self.inf = app.sesion.informe()
        if self.inf.get("marcador"):
            app.poner_marcador(self.inf["marcador"])
        self.btn = P.Boton((T.W // 2 - 260, 640, 380, 58), "A elegir  >>", T.DORADO, 36)

    def evento(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_F1:
            self.sig = Ayuda(self.app, lambda: Informe(self.app))
            return
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.btn.clic(e.pos)) or \
                (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE)):
            a = self.app.sesion
            a.listo()
            self.sig = Eleccion(self.app) if a.puede_elegir() else Espera(self.app, "inicio")

    def _barra(self, s, x, y, w, frac, col):
        pygame.draw.rect(s, T.CREMA_OSC, (x, y, w, 16)); pygame.draw.rect(s, col, (x, y, int(w * frac), 16))
        pygame.draw.rect(s, T.TINTA_SUAVE, (x, y, w, 16), 1)

    def dibujar(self, s):
        super().dibujar(s)
        a, inf = self.app.sesion, self.inf
        cabecera(s, self.app, "Semana %d de %d" % (inf["ronda"], a.total_rondas), inf["dinero"])
        self.app.dibujar_marcador(s)
        # personaje del jugador (columna derecha), con la expresión que toca según el marcador
        av = self.app.avatar(a.rol)
        av.dibujar(s, (1160, 706), 0.62)
        # hoja izquierda
        s.blit(P.hoja(500, 540, T.CREMA, semilla=21, rayas=(226, 214, 184)), (36, 80))
        x, y = 66, 104
        P.texto(s, "Informe de la semana", P.fuente(40, True), T.TINTA, (x, y)); y += 48
        if inf.get("texto_apertura"):
            y += P.texto(s, inf["texto_apertura"], P.fuente(25), T.TINTA, (x, y), 440) + 10
        y += P.texto(s, inf["estado"], P.fuente(27, True), (150, 70, 50), (x, y), 440) + 8
        if inf["ronda"] > 1:
            y += P.texto(s, "Compras de la semana pasada: %d" % inf["compras_ultima"], P.fuente(25), T.TINTA,
                         (x, y), 440) + 6
        for av_txt in inf["avisos"]:
            y += P.texto(s, "- " + av_txt, P.fuente(24), T.TINTA, (x, y), 440) + 4
        # hoja derecha (distinta por rol)
        s.blit(P.hoja(500, 540, (250, 244, 228), semilla=33, rayas=(226, 214, 184)), (548, 80))
        x, y = 578, 104
        if a.rol == "A":
            P.texto(s, "El rumor en la plaza", P.fuente(38, True), T.TINTA, (x, y)); y += 52
            for k, nombre in (("rojo", "Lo dan por cierto"), ("naranja", "Lo creen con fuerza"),
                              ("amarillo", "Les ronda la duda"), ("sin_influencia", "Sin influencia")):
                n = inf["habitantes_por_nivel"][k]
                pygame.draw.circle(s, T.NIVEL[k], (x + 14, y + 14), 14); pygame.draw.circle(s, T.BLANCO, (x + 14, y + 14), 14, 2)
                P.texto(s, "%d" % n, P.fuente(34, True), T.TINTA, (x + 40, y + 4))
                P.texto(s, nombre, P.fuente(25), T.TINTA, (x + 76, y + 8))
                self._barra(s, x + 290, y + 7, 150, n / 12, T.NIVEL[k]); y += 40
            y += 12
            for m in inf["mentiras"]:
                y += P.texto(s, m["nombre"] + " (%d alcanzados)" % m["alcanzados"], P.fuente(25, True), (150, 60, 50),
                             (x, y), 440)
                if m["texto"]:
                    y += P.texto(s, m["texto"], P.fuente(23), T.TINTA, (x + 10, y), 420) + 6
        else:
            P.texto(s, "La confianza del pueblo", P.fuente(38, True), T.TINTA, (x, y)); y += 52
            P.texto(s, "Confianza media: %d / 100" % inf["confianza_media"], P.fuente(29, True), T.TINTA, (x, y))
            self._barra(s, x, y + 38, 440, inf["confianza_media"] / 100, T.VERDE); y += 70
            for k, nombre in (("confiados", "Confían en ti"), ("neutrales", "Indecisos"), ("desconfiados", "Desconfían")):
                col = T.CONF[{"confiados": "confiado", "neutrales": "neutral", "desconfiados": "desconfiado"}[k]]
                n = inf["habitantes_por_confianza"][k]
                pygame.draw.circle(s, col, (x + 14, y + 14), 14); pygame.draw.circle(s, T.BLANCO, (x + 14, y + 14), 14, 2)
                P.texto(s, "%d" % n, P.fuente(34, True), T.TINTA, (x + 40, y + 4))
                P.texto(s, nombre, P.fuente(25), T.TINTA, (x + 76, y + 8))
                self._barra(s, x + 290, y + 7, 150, n / 12, col); y += 40
            y += 10
            if inf.get("sintomas"):
                y += P.texto(s, inf["sintomas"], P.fuente(25), T.TINTA, (x, y), 440) + 8
            y += P.texto(s, "Indicios reunidos: %d" % inf["indicios"], P.fuente(25), T.TINTA_SUAVE, (x, y), 440)
        # puestos (hoja izquierda, abajo)
        x, y = 66, 470
        P.texto(s, "Los puestos de la plaza:", P.fuente(26, True), T.TINTA_SUAVE, (x, y)); y += 30
        for nom, est in inf["negocios"].items():
            pygame.draw.rect(s, T.ESTADO_PUESTO[est], (x, y + 3, 16, 16)); pygame.draw.rect(s, T.BLANCO, (x, y + 3, 16, 16), 1)
            P.texto(s, "%s - %s" % (nom, est), P.fuente(24), T.TINTA, (x + 26, y))
            y += 24
        self.btn.dibujar(s, self.app.mouse)
        P.texto(s, "F1: cómo jugar", P.fuente(22), T.BLANCO, (24, T.H - 30))


# -------------------------------------------------------------------- elección
class Eleccion(Escena):
    W_C, H_C = 262, 392

    
    def __init__(self, app):
        super().__init__(app)
        a = app.sesion
        self.ofs = a.ofertas()
        self.caja = a.informe()["dinero"]
        self.tiempo = a.tiempo_eleccion
        self.sel = []

        self.nm = [i for i, o in enumerate(self.ofs) if not o.especial]
        self.hay_esp = any(o.especial for o in self.ofs)
        self.rects = self._rects()

        self.listo = False
        self.fase = "reparto"
        self.t_anim = 0.0

        # Duraciones de las animaciones
        self.t_reparto = 0.48
        self.t_revelado = 0.65
        self.t_retirada = 0.90
        self.separacion = 0.15

        # Reverso correspondiente al jugador A o B
        ruta = (
            self.app.visual.assets / "cartas" /
            ("reverso_%s.png" % a.rol)
        )
        reverso = self.app.visual.imagen(ruta)

        self.reverso = (
            pygame.transform.smoothscale(
                reverso, (self.W_C, self.H_C)
            )
            if reverso is not None else None
        )

        self.retirada_indices = []

        self.b_ok = P.Boton(
            (T.W // 2 + 100, 640, 330, 58),
            "Confirmar", T.DORADO, 36, activo=False
        )
        self.b_pasar = P.Boton(
            (T.W // 2 - 300, 640, 380, 58),
            "Atender el negocio (pasar)", tam=28
        )


    def _rects(self):
        n = len(self.ofs)
        esp = [i for i, o in enumerate(self.ofs) if o.especial]
        gap = 14
        tot = n * self.W_C + (n - 1) * gap + (30 if esp else 0)
        x = (T.W - tot) // 2
        out = []
        for i, o in enumerate(self.ofs):
            if o.especial:
                x += 30
            out.append(pygame.Rect(x, 104, self.W_C, self.H_C)); x += self.W_C + gap
        return out

    def coste_sel(self, extra=None):
        idx = self.sel + ([extra] if extra is not None else [])
        return sum(self.ofs[i].coste for i in idx)

    def asequible(self, i):
        return self.ofs[i].coste <= self.caja

    def alternar(self, i):
        """Reglas: 1 carta cualquiera, o 1 normal + la especial; el total debe alcanzar."""
        o = self.ofs[i]
        if i in self.sel:
            self.sel.remove(i)
        elif self.asequible(i):
            resto = [j for j in self.sel if self.ofs[j].especial != o.especial]   # lo compatible
            if resto and sum(self.ofs[j].coste for j in resto) + o.coste > self.caja:
                resto = []                                                         # no cabe el combo
            self.sel = resto + [i]
        self.b_ok.activo = bool(self.sel)
        self._reaccionar()

    def _reaccionar(self):
        """El personaje reacciona al tipo de carta que vas eligiendo (y vuelve a su ánimo al soltarla)."""
        a = self.app.sesion
        tipos = {self.ofs[i].carta["tipo"] for i in self.sel}
        if tipos & {"mentira", "evidencia", "especial"} and a.rol == "A":
            self.app.reaccionar("A", "elegir_mentira", 30)
        elif tipos & {"buena", "media"} and a.rol == "B":
            self.app.reaccionar("B", "elegir_buena", 30)
        else:
            self.app.avatar(a.rol).poner_estado(self.app.estado_base(a.rol))


    def confirmar(self):
        if self.listo or not self.sel or self.fase != "elegir":
            return

        self.listo = True
        self.fase = "retirada"
        self.t_anim = 0.0
        self.retirada_indices = list(self.sel)


    def pasar(self):
        if self.listo:
            return
        self.listo = True
        self.app.sesion.pasiva()
        self.sig = Espera(self.app)


    def evento(self, e):
        if self.fase != "elegir" or self.listo:
            return

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in reversed(range(len(self.ofs))):
                if self.rects[i].collidepoint(e.pos):
                    self.alternar(i)
                    return

            if self.b_ok.clic(e.pos):
                self.confirmar()
            elif self.b_pasar.clic(e.pos):
                self.pasar()

        elif e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                i = e.key - pygame.K_1
                if i < len(self.ofs):
                    self.alternar(i)

            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.confirmar()



    def actualizar(self, dt):
        super().actualizar(dt)

        if self.fase == "reparto":
            self.t_anim += dt

            duracion = (
                (len(self.ofs) - 1) * self.separacion
                + self.t_reparto
            )

            if self.t_anim >= duracion:
                self.fase = "revelado"
                self.t_anim = 0.0

        elif self.fase == "revelado":
            self.t_anim += dt

            duracion = (
                (len(self.ofs) - 1) * 0.09
                + self.t_revelado
            )

            if self.t_anim >= duracion:
                self.fase = "elegir"
                self.t_anim = 0.0

        elif self.fase == "retirada":
            self.t_anim += dt

            duracion = (
                (len(self.retirada_indices) - 1) * 0.08
                + self.t_retirada
            )

            if self.t_anim >= duracion:
                a = self.app.sesion
                a.elegir([
                    self.ofs[i].id
                    for i in self.retirada_indices
                ])
                self.sig = Espera(self.app)

        elif self.fase == "elegir" and not self.listo:
            self.tiempo -= dt

            if self.tiempo <= 0:
                self.pasar()
  

    def dibujar(self, s):
        super().dibujar(s)

        a = self.app.sesion
        gasto = self.coste_sel()

        cabecera(
            s, self.app,
            "Semana %d - tu jugada" % a.ronda,
            self.caja - gasto
        )

        self.app.dibujar_marcador(s)
        self.app.avatar(a.rol).dibujar(s, (118, 712), 0.5)

        P.barra_tiempo(
            s,
            (T.W // 2 - 250, 22, 500, 20),
            self.tiempo / a.tiempo_eleccion
        )

        P.texto(
            s, "%d s" % max(0, math.ceil(self.tiempo)),
            P.fuente(30, True), T.TINTA,
            (T.W // 2 + 262, 20)
        )

        for i, o in enumerate(self.ofs):
            r = self.rects[i]

            # -------------------------------------------------
            # 1. REPARTO: las cartas llegan desde arriba
            # -------------------------------------------------
            if self.fase == "reparto":
                p = (
                    self.t_anim - i * self.separacion
                ) / self.t_reparto

                p = max(0.0, min(1.0, p))
                ease = 1 - (1 - p) ** 3

                if p <= 0:
                    continue

                y = -self.H_C - 20 + (
                    r.y + self.H_C + 20
                ) * ease

                img = self.reverso

                if img is None:
                    img = V.carta(
                        o, a.etiqueta_mentira(o),
                        self.caja, self.W_C, self.H_C,
                        visual=self.app.visual
                    )

                s.blit(img, (r.x, int(y)))
                continue

            # -------------------------------------------------
            # 2. REVELADO: las cartas giran y muestran su texto
            # -------------------------------------------------
            if self.fase == "revelado":
                p = (
                    self.t_anim - i * 0.09
                ) / self.t_revelado

                p = max(0.0, min(1.0, p))

                if p <= 0:
                    img = self.reverso
                    if img is None:
                        img = V.carta(
                            o, a.etiqueta_mentira(o),
                            self.caja, self.W_C, self.H_C,
                            visual=self.app.visual
                        )
                    s.blit(img, r)
                    continue

                giro = p
                ancho_factor = max(
                    0.006,
                    abs(1 - 2 * giro)
                )

                if giro < 0.5 or self.reverso is None:
                    cara = self.reverso or V.carta(
                        o, a.etiqueta_mentira(o),
                        self.caja, self.W_C, self.H_C,
                        visual=self.app.visual
                    )
                else:
                    cara = V.carta(
                        o, a.etiqueta_mentira(o),
                        self.caja, self.W_C, self.H_C,
                        visual=self.app.visual
                    )

                ancho = max(
                    2, int(self.W_C * ancho_factor)
                )

                img = pygame.transform.smoothscale(
                    cara, (ancho, self.H_C)
                )

                s.blit(img, img.get_rect(center=r.center))
                continue

            # -------------------------------------------------
            # 3. ELEGIR: las cartas muestran su contenido
            # -------------------------------------------------
            if self.fase == "elegir":
                face = V.carta(
                    o, a.etiqueta_mentira(o),
                    self.caja, self.W_C, self.H_C,
                    visual=self.app.visual
                )

                ok = self.asequible(i)

                if not ok:
                    face = V.apagar(face)

                sobre = (
                    r.collidepoint(self.app.mouse)
                    and ok
                )

                dy = -26 if i in self.sel else (
                    -12 if sobre else 0
                )

                img = face

                if sobre:
                    img = pygame.transform.rotozoom(
                        face,
                        math.sin(self.t * 6) * 1.2,
                        1.02
                    )

                cx = r.centerx
                cy = r.centery + dy

                if i in self.sel:
                    halo = pygame.Surface(
                        (self.W_C + 24, self.H_C + 24),
                        pygame.SRCALPHA
                    )
                    pygame.draw.rect(
                        halo,
                        T.DORADO + (200,),
                        halo.get_rect(),
                        border_radius=14
                    )
                    s.blit(
                        halo,
                        halo.get_rect(center=(cx, cy))
                    )

                s.blit(
                    img,
                    img.get_rect(center=(cx, cy))
                )

                P.texto(
                    s, "[%d]" % (i + 1),
                    P.fuente(24, True), T.BLANCO,
                    (r.x + 8, r.y + self.H_C + 14)
                )

                if o.especial:
                    P.texto(
                        s,
                        "4.ª carta: se juega junto a otra",
                        P.fuente(22, True),
                        T.BLANCO,
                        (r.x - 20, r.y - 26),
                        self.W_C + 40,
                        centrado=True
                    )

                continue

            # -------------------------------------------------
            # 4. RETIRADA: las elegidas giran y bajan
            # -------------------------------------------------
            if self.fase == "retirada":
                if i not in self.retirada_indices:
                    face = V.carta(
                        o, a.etiqueta_mentira(o),
                        self.caja, self.W_C, self.H_C,
                        visual=self.app.visual
                    )
                    s.blit(face, r)
                    continue

                orden = self.retirada_indices.index(i)

                p = (
                    self.t_anim - orden * 0.08
                ) / self.t_retirada

                p = max(0.0, min(1.0, p))

                # Giro de frente a reverso
                giro = min(1.0, p * 2)
                factor = max(
                    0.025,
                    abs(1 - 2 * giro)
                )

                if giro < 0.5 or self.reverso is None:
                    cara = V.carta(
                        o, a.etiqueta_mentira(o),
                        self.caja, self.W_C, self.H_C,
                        visual=self.app.visual
                    )
                else:
                    cara = self.reverso

                ancho = max(
                    2, int(self.W_C * factor)
                )

                img = pygame.transform.smoothscale(
                    cara, (ancho, self.H_C)
                )

                # Deslizamiento hacia abajo después del giro
                movimiento = max(0.0, (p - 0.35) / 0.65)
                movimiento = min(1.0, movimiento)
                movimiento = movimiento ** 2 * (
                    3 - 2 * movimiento
                )

                y = r.y + int(650 * movimiento)

                s.blit(img, img.get_rect(
                    center=(r.centerx, y + self.H_C // 2)
                ))

        # -------------------------------------------------
        # Información y botones
        # -------------------------------------------------
        info = "Elige una carta"

        if self.hay_esp:
            info += " (o una normal + la especial)"

        if self.sel:
            info = (
                "Coste total: %d  ·  Te quedarían: %d"
                % (gasto, self.caja - gasto)
            )

        if self.fase == "reparto":
            info = "El crupier está repartiendo las cartas..."
        elif self.fase == "revelado":
            info = "Revelando las cartas..."

        P.texto(
            s, info,
            P.fuente(30, True),
            T.BLANCO,
            (0, 600), T.W,
            centrado=True
        )

        self.b_ok.dibujar(s, self.app.mouse)
        self.b_pasar.dibujar(s, self.app.mouse)

# ----------------------------------------------------------------------- espera
class Espera(Escena):
    """modo 'inicio': esperar a que el rival termine de leer el informe.
       modo 'post': esperar a que el rival juegue / se resuelva la semana."""
    def __init__(self, app, modo="post", minimo=1.5):
        super().__init__(app)
        self.modo, self.minimo = modo, minimo

    def dibujar(self, s):
        super().dibujar(s)
        s.blit(P.hoja(760, 220, T.CREMA, semilla=8), (260, 230))
        if self.modo == "inicio":
            P.texto(s, "Listo.", P.fuente(46, True), T.TINTA, (260, 262), 760, centrado=True)
            P.texto(s, "Esperando a que el otro jugador termine de leer…", P.fuente(30), T.TINTA, (260, 320), 760, centrado=True)
        else:
            P.texto(s, "Jugada hecha.", P.fuente(46, True), T.TINTA, (260, 262), 760, centrado=True)
            P.texto(s, "Esperando a que el otro jugador termine…", P.fuente(32), T.TINTA, (260, 320), 760, centrado=True)
        P.texto(s, self.app.sesion.consejo(self.app.sesion.ronda), P.fuente(26), T.TINTA_SUAVE, (290, 380), 700,
                centrado=True)
        P.texto(s, "." * (1 + int(self.t * 2) % 3), P.fuente(40, True), T.TINTA, (260, 420), 760, centrado=True)

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.sig or self.t < self.minimo and self.modo == "post":
            return
        a = self.app.sesion
        if self.modo == "inicio":
            if a.puede_elegir():
                self.sig = Eleccion(self.app)
        else:
            est = a.estado_post()
            if est == "popup":
                self.sig = Popup(self.app, a.popup())
            elif est == "resultado":
                self.sig = Minimapa(self.app)


class EsperaRonda(Escena):
    """Esperando a que llegue la siguiente semana desde el servidor."""
    def actualizar(self, dt):
        super().actualizar(dt)
        if self.sig:
            return
        r = self.app.sesion.iniciar_ronda()
        if r == "ok":
            self.sig = Informe(self.app)
        elif r == "fin":
            self.sig = Final(self.app)

    def dibujar(self, s):
        super().dibujar(s)
        s.blit(P.hoja(760, 160, T.CREMA, semilla=9), (260, 270))
        P.texto(s, "Pasa la semana…", P.fuente(46, True), T.TINTA, (260, 300), 760, centrado=True)
        P.texto(s, "Esperando al otro jugador" + "." * (1 + int(self.t * 2) % 3), P.fuente(30), T.TINTA_SUAVE,
                (260, 360), 760, centrado=True)


# ------------------------------------------------------------------------ popup
class Popup(Escena):
    def __init__(self, app, pop):
        super().__init__(app)
        self.pop, self.tiempo = pop, app.sesion.tiempo_popup
        app.reaccionar(app.sesion.rol, "popup", 30)
        self.b_si = P.Boton((410, 440, 220, 60), "Pagar %d" % pop["monto"], T.DORADO, 34, activo=pop["puede"])
        self.b_no = P.Boton((650, 440, 220, 60), "No pagar", tam=34)
        self.hecho = False

    def _resp(self, paga):
        if self.hecho:
            return
        self.hecho = True
        self.app.sesion.responder(paga)
        self.app.avatar(self.app.sesion.rol).poner_estado(self.app.estado_base(self.app.sesion.rol))
        self.sig = Espera(self.app, "post", 0.0)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.b_si.clic(e.pos):
                self._resp(True)
            elif self.b_no.clic(e.pos):
                self._resp(False)

    def actualizar(self, dt):
        super().actualizar(dt)
        self.tiempo -= dt
        if self.tiempo <= 0:
            self._resp(False)               # sin respuesta = no paga

    def dibujar(self, s):
        super().dibujar(s)
        ang = math.sin(self.t * 9) * 1.5 if self.t < 0.6 else 0
        nota = P.hoja(640, 300, (252, 232, 170), semilla=17)
        n2 = pygame.Surface((640, 300), pygame.SRCALPHA)
        P.texto(n2, "¡URGENTE!", P.fuente(54, True), T.ROJO_T, (0, 20), 640, centrado=True)
        P.texto(n2, self.pop["texto"], P.fuente(34), T.TINTA, (30, 100), 580, centrado=True)
        if not self.pop["puede"]:
            P.texto(n2, "No te alcanza el dinero.", P.fuente(26, True), T.ROJO_T, (0, 210), 640, centrado=True)
        nota.blit(n2, ((nota.get_width() - 640) // 2, (nota.get_height() - 300) // 2))
        nota = pygame.transform.rotozoom(nota, ang, 1.0)
        s.blit(nota, nota.get_rect(center=(T.W // 2 - 60, 330)))
        self.app.avatar(self.app.sesion.rol).dibujar(s, (1130, 700), 0.7)
        P.barra_tiempo(s, (T.W // 2 - 250, 560, 500, 22), self.tiempo / self.app.sesion.tiempo_popup)
        self.b_si.dibujar(s, self.app.mouse); self.b_no.dibujar(s, self.app.mouse)


# --------------------------------------------------------------------- minimapa
CENTRO = (640, 388)
RX, RY = 330, 138


def pos_hab(i):
    ang = -math.pi / 2 + (i - 1) * 2 * math.pi / 12
    return (CENTRO[0] + RX * math.cos(ang), CENTRO[1] + RY * math.sin(ang))


class Minimapa(Escena):
    def __init__(self, app):
        super().__init__(app)
        a = app.sesion
        self.v = a.resolver()
        self.rol = a.rol
        self.neg = a.negocios()
        self.nombre_prop = None
        self.dur = self.v["duracion"]
        self.settle = 1.0
        self.t_fin = self.dur + self.settle
        self.btn = P.Boton((T.W // 2 - 190, 648, 380, 56), "Continuar  >>", T.DORADO, 34, activo=False)
        self.fin = False
        self.ev = sorted(self.v["eventos"], key=lambda e: e["t"])
        hs = self.v["habitantes"]                       # lista de registros (formato JSON-nativo)
        self.V0 = {int(h["id"]): h["V0"] for h in hs}
        self.V1 = {int(h["id"]): h["V1"] for h in hs}
        self.gen = {int(h["id"]): h["genero"] for h in hs}
        self.vec = {int(h["id"]): [int(j) for j in h["vecinos"]] for h in hs}

    def valor(self, hid, t):
        v, V0, V1 = self.v, self.V0, self.V1
        val = V0[hid]
        for e in self.ev:
            if e["t"] > t:
                break
            if e["a"] != hid:
                continue
            if v["vista"] == "rumor" and e["tipo"] in ("contacto", "ajuste"):
                val += e["delta"]
            elif v["vista"] == "confianza" and e["tipo"] == "ajuste":
                val += e["delta"]
        val = max(0.0, min(100.0, val))
        k = (t - (self.dur - 1.2)) / 1.2          # asentamiento al valor final del motor
        if k > 0:
            k = min(1.0, k)
            val = val + (V1[hid] - val) * k
        return val

    def saltar(self):
        self.t = self.t_fin

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.fin and self.btn.clic(e.pos):
                self.siguiente()
            elif not self.fin:
                self.saltar()
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.siguiente() if self.fin else self.saltar()

    def siguiente(self):
        r = self.app.sesion.iniciar_ronda()
        self.sig = {"ok": Informe, "fin": Final}.get(r, EsperaRonda)(self.app)

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.t >= self.t_fin and not self.fin:
            self.fin = True
            self.btn.activo = True

    # ---- dibujo
    def _puestos(self, s):
        nombres = [n for n in self.neg]
        a = self.app.sesion
        propio = "Don Aurelio Valcárcel" if self.rol == "A" else a.nombre_B
        npc = [n for n in nombres if n != propio]
        slots = [(320, 124, npc[0:1]), (640, 124, npc[1:2]), (960, 124, npc[2:3]),
                 (320, 650, ["__tuyo"]), (640, 650, npc[3:4]), (960, 650, ["__rival"])]
        for x, y, nm in slots:
            if not nm:
                continue
            n = nm[0]
            if n == "__tuyo":
                spr = V.puesto("Don Aurelio" if self.rol == "A" else propio, self.neg[propio], tuyo=True)
            elif n == "__rival":
                spr = V.puesto("?", "bueno", misterio=True)
            else:
                spr = V.puesto(n, self.neg[n])
            s.blit(spr, spr.get_rect(center=(x, y)))

    def dibujar(self, s):
        super().dibujar(s)
        a, t = self.app.sesion, min(self.t, self.dur)
        vista = self.v["vista"]
        cabecera(s, self.app, "Semana %d - la plaza" % a.ronda)
        self.app.dibujar_marcador(s)
        self.app.avatar(self.rol).dibujar(s, (104, 700), 0.5)
        self._reacciones(t)
        P.barra_tiempo(s, (T.W // 2 - 250, 22, 500, 20), 1 - t / self.dur, (120, 150, 190))
        # plaza (suelo de papel)
        plaza = pygame.Surface((860, 380), pygame.SRCALPHA)
        pygame.draw.ellipse(plaza, (226, 208, 168, 255), plaza.get_rect())
        pygame.draw.ellipse(plaza, T.BLANCO, plaza.get_rect(), 4)
        s.blit(plaza, plaza.get_rect(center=(CENTRO[0], CENTRO[1] + 6)))
        self._puestos(s)
        if vista == "rumor":                # A ve los hilos del pueblo
            for i, vs in self.vec.items():
                for j in vs:
                    if j > i:
                        pygame.draw.line(s, (200, 180, 140), pos_hab(i), pos_hab(j), 1)
        conteo = {}
        for hid in sorted(self.V0):
            val = self.valor(hid, t)
            col = nivel_color(val) if vista == "rumor" else conf_color(val)
            conteo[col[0]] = conteo.get(col[0], 0) + 1
            x, y = pos_hab(hid)
            s.blit(V.disco(col[1]), V.disco(col[1]).get_rect(center=(x, y + 36)))
            fig = V.figura(self.gen[hid])
            ang = math.sin(self.t * 2.2 + hid) * 3
            img = pygame.transform.rotozoom(fig, ang, 1.0)
            s.blit(img, img.get_rect(midbottom=(x, y + 40)))
        if vista == "rumor":
            self._efectos_rumor(s, t)
        else:
            self._efectos_confianza(s, t)
        self._leyenda(s, vista, conteo)
        if not self.fin:
            P.texto(s, "(clic para saltar)", P.fuente(22), T.BLANCO, (T.W - 190, T.H - 30))
        else:
            self.btn.dibujar(s, self.app.mouse)

    def _reacciones(self, t):
        """Tu personaje reacciona cuando algo te pasa en el minimapa (A: sube un rumor; B: gana/pierde confianza)."""
        if not hasattr(self, "_ya"):
            self._ya = set()
        for i, e in enumerate(self.ev):
            if i in self._ya or e["t"] > t:
                continue
            self._ya.add(i)
            if self.rol == "A" and e["tipo"] == "contacto" and e.get("sube"):
                self.app.reaccionar("A", "rojo" if e.get("nivel") == "rojo" else "elegir_mentira", 1.2)
            elif self.rol == "B" and e["tipo"] == "ajuste":
                self.app.avatar("B").poner_estado("feliz" if e["delta"] > 0 else "asustado", 1.2)

    def _efectos_rumor(self, s, t):
        viaje = self.v.get("viaje", 1.8)
        for e in self.ev:
            if e["tipo"] == "contacto":
                de = e["de"]
                fin = pos_hab(e["a"])
                if isinstance(de, str):         # canal: llega desde el centro de la plaza
                    ini, dur = CENTRO, 0.9
                else:
                    ini, dur = pos_hab(de), viaje
                t0 = e["t"] - dur
                if t < t0:
                    continue
                p = min(1.0, (t - t0) / dur)
                cab = (ini[0] + (fin[0] - ini[0]) * p, ini[1] + (fin[1] - ini[1]) * p - 20)
                cola = (ini[0] + (fin[0] - ini[0]) * max(0, p - 0.35), ini[1] + (fin[1] - ini[1]) * max(0, p - 0.35) - 20)
                if p < 1.0:
                    rayo = self.app.visual.efecto("rayo_mentira")      # tu arte (assets/efectos/rayo_mentira.png)
                    if rayo is not None:
                        rayo.dibujar_entre(s, cola, cab, self.t, grosor=30)
                    else:                                              # reserva si aún no existe
                        pygame.draw.line(s, T.BLANCO, cola, cab, 9)
                        pygame.draw.line(s, (176, 56, 48), cola, cab, 5)
                        pygame.draw.circle(s, (176, 56, 48), (int(cab[0]), int(cab[1])), 7)
                        pygame.draw.circle(s, T.BLANCO, (int(cab[0]), int(cab[1])), 7, 2)
                elif t - e["t"] < 0.5:           # destello de llegada
                    dest = self.app.visual.efecto("destello_sube") if e["sube"] else None
                    if dest is not None:
                        dest.dibujar_en(s, (int(fin[0]), int(fin[1]) - 20), t - e["t"], 1.0)
                    else:
                        r = int(16 + 34 * (t - e["t"]) / 0.5)
                        pygame.draw.circle(s, T.BLANCO, (int(fin[0]), int(fin[1]) - 20), r, 3)
                    if e["sube"]:
                        P.texto(s, "¡sube!", P.fuente(28, True), T.ROJO_T, (fin[0], fin[1] - 66), None, True)
                if isinstance(de, str) and 0 <= t - t0 < 1.6:
                    P.texto(s, de.replace("_", " ").capitalize(), P.fuente(22), T.BLANCO, (fin[0], fin[1] - 84), None, True)
            elif e["tipo"] == "cierre" and e["transmite"] and 0 <= t - e["t"] < 0.6:
                x, y = pos_hab(e["a"])
                pulso = self.app.visual.efecto("pulso_cierre")
                if pulso is not None:
                    pulso.dibujar_en(s, (int(x), int(y) - 20), t - e["t"], 1.0)
                else:
                    pygame.draw.circle(s, T.BLANCO, (int(x), int(y) - 20), int(20 + 40 * (t - e["t"]) / 0.6), 2)
            elif e["tipo"] == "ajuste" and 0 <= t - e["t"] < 1.2:
                x, y = pos_hab(e["a"])
                P.texto(s, "+%d" % e["delta"], P.fuente(30, True), T.ROJO_T, (x, y - 70 - 20 * (t - e["t"])), None, True)

    def _efectos_confianza(self, s, t):
        for e in self.ev:
            if e["tipo"] == "ajuste" and 0 <= t - e["t"] < 1.4:
                x, y = pos_hab(e["a"])
                col = T.VERDE if e["delta"] > 0 else (140, 100, 160)
                P.texto(s, "%+d" % e["delta"], P.fuente(32, True), col, (x, y - 70 - 24 * (t - e["t"])), None, True)
                ef = self.app.visual.efecto("confianza_mas" if e["delta"] > 0 else "confianza_menos")
                if ef is not None:
                    ef.dibujar_en(s, (int(x), int(y) - 20), t - e["t"], 1.0)
                else:
                    pygame.draw.circle(s, col, (int(x), int(y) - 20), int(18 + 30 * (t - e["t"]) / 1.4), 3)

    def _leyenda(self, s, vista, conteo):
        s.blit(P.hoja(196, 150, T.CREMA, semilla=2), (10, 250))
        if vista == "rumor":
            items = [("rojo", "Dan por cierto"), ("naranja", "Lo creen"), ("amarillo", "Dudan"), ("sin_influencia", "Sin influencia")]
            cols = T.NIVEL
            titulo = "El rumor"
        else:
            items = [("confiado", "Confían"), ("neutral", "Indecisos"), ("desconfiado", "Desconfían")]
            cols = T.CONF
            titulo = "La confianza"
        P.texto(s, titulo, P.fuente(26, True), T.TINTA, (22, 262))
        y = 292
        for k, nom in items:
            pygame.draw.circle(s, cols[k], (32, y + 9), 9); pygame.draw.circle(s, T.BLANCO, (32, y + 9), 9, 2)
            P.texto(s, "%d  %s" % (conteo.get(k, 0), nom), P.fuente(22), T.TINTA, (48, y))
            y += 26


# ------------------------------------------------------------------------ final
class Final(Escena):
    def __init__(self, app):
        super().__init__(app)
        self.f = app.sesion.final()
        self._reaccionar_final()
        self.b_otra = P.Boton((330, 624, 300, 58), "Jugar de nuevo", T.DORADO, 32)
        self.b_salir = P.Boton((650, 624, 300, 58), "Salir", tam=32)

    def _reaccionar_final(self):
        rol, f = self.app.sesion.rol, self.f
        otro = "B" if rol == "A" else "A"
        yo = f["yo"]["titulo"]                                   # victoria | derrota | empate | quiebra
        rival = {"victoria": "derrota", "derrota": "victoria", "empate": "empate", "quiebra": "victoria"}[yo]
        for r, ev in ((rol, yo), (otro, rival)):
            self.app.avatar(r).poner_estado(reacciones.por_evento(self.app.visual, r, ev) or "neutral")
        for r, ev in ((rol, yo), (otro, rival)):
            if ev == "victoria":
                self.app.avatar(r).accion("celebrar")
        self._t_celebra = 0.0

    def actualizar(self, dt):
        super().actualizar(dt)
        self._t_celebra += dt
        if self._t_celebra > 3.0:                               # repite la celebración del ganador
            self._t_celebra = 0.0
            for r in "AB":
                if self.app.avatar(r).estado == "feliz":
                    self.app.avatar(r).accion("celebrar")

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.b_otra.clic(e.pos):
                self.app.volver_menu()
            elif self.b_salir.clic(e.pos):
                self.app.salir = True

    def dibujar(self, s):
        super().dibujar(s)
        f, a = self.f, self.app.sesion
        titulo = {"victoria": "¡VICTORIA!", "derrota": "DERROTA", "empate": "EMPATE", "quiebra": "QUIEBRA"}[f["yo"]["titulo"]]
        col = {"victoria": (70, 140, 70), "derrota": T.ROJO_T, "empate": T.TINTA, "quiebra": T.ROJO_T}[f["yo"]["titulo"]]
        s.blit(P.hoja(900, 520, T.CREMA, semilla=44, rayas=(226, 214, 184)), (190, 70))
        P.texto(s, titulo, P.fuente(110, True), col, (190, 92), 900, centrado=True)
        P.texto(s, f["yo"]["texto"], P.fuente(32), T.TINTA, (240, 215), 800, centrado=True)
        y = 300
        P.texto(s, "Así terminó la plaza", P.fuente(34, True), T.TINTA_SUAVE, (190, y), 900, centrado=True); y += 44
        filas = [("Don Aurelio Valcárcel", "%d monedas" % f["dinero_A"]),
                 (f["nombre_B"], "%d monedas" % f["dinero_B"]),
                 ("Confianza del pueblo en B", "%d / 100" % round(100 - f["L_media"])),
                 ("Semanas jugadas", "%d" % f["rondas"])]
        if f["motivo"].startswith("quiebra"):
            filas.append(("Motivo", "quiebra de " + ("Don Aurelio" if f["motivo"] == "quiebra_A" else f["nombre_B"])))
        for k, v in filas:
            P.texto(s, k, P.fuente(30), T.TINTA, (300, y)); P.texto(s, v, P.fuente(30, True), T.TINTA, (720, y)); y += 40
        self.app.avatar("A").dibujar(s, (100, 706), 0.62)
        self.app.avatar("B").dibujar(s, (1180, 706), 0.62, flip=True)
        self.b_otra.dibujar(s, self.app.mouse); self.b_salir.dibujar(s, self.app.mouse)


# ================================================================== RED (Fase 4)
class MenuRed(Escena):
    def __init__(self, app):
        super().__init__(app)
        self.b_a = P.Boton((340, 270, 600, 62), "Crear partida - yo soy Don Aurelio (A)")
        self.b_b = P.Boton((340, 346, 600, 62), "Crear partida - yo soy el comerciante (B)")
        self.b_un = P.Boton((340, 440, 600, 62), "Unirme a la partida de otro jugador", T.DORADO)
        self.b_vol = P.Boton((540, 560, 200, 52), "Volver", tam=30)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.b_a.clic(e.pos):
                self.app.crear_red("A")
            elif self.b_b.clic(e.pos):
                self.app.crear_red("B")
            elif self.b_un.clic(e.pos):
                self.sig = UnirseIP(self.app)
            elif self.b_vol.clic(e.pos):
                self.sig = Menu(self.app)

    def dibujar(self, s):
        super().dibujar(s)
        s.blit(P.hoja(820, 120, T.CREMA, semilla=12), (230, 60))
        P.texto(s, "Partida en red", P.fuente(72, True), T.TINTA, (230, 78), 820, centrado=True)
        P.texto(s, "Uno crea la partida y el otro se une con su IP (misma red Wi-Fi o LAN).", P.fuente(26),
                T.TINTA_SUAVE, (230, 148), 820, centrado=True)
        for b in (self.b_a, self.b_b, self.b_un, self.b_vol):
            b.dibujar(s, self.app.mouse)


def parsear_destino(txt, puerto_def):
    """'192.168.1.5' o '192.168.1.5:7777' -> (ip, puerto). Lanza ValueError si no sirve."""
    txt = txt.strip()
    if not txt:
        raise ValueError("Escribe la IP del anfitrión.")
    host, _, pt = txt.partition(":")
    if not host or any(c.isspace() for c in host):
        raise ValueError("IP no válida.")
    if pt:
        if not pt.isdigit() or not (1 <= int(pt) <= 65535):
            raise ValueError("Puerto no válido.")
        return host, int(pt)
    return host, puerto_def


class UnirseIP(Escena):
    def __init__(self, app):
        super().__init__(app)
        self.txt = app.ultima_ip
        self.msg = ""
        self.b_ok = P.Boton((340, 470, 280, 60), "Conectar", T.DORADO, 34)
        self.b_vol = P.Boton((660, 470, 280, 60), "Volver", tam=34)

    def conectar(self):
        try:
            host, puerto = parsear_destino(self.txt, self.app.cfg["red"]["puerto"])
        except ValueError as e:
            self.msg = str(e)
            return
        self.app.guardar_ip(self.txt)
        self.app.unirse_red(host, puerto)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.b_ok.clic(e.pos):
                self.conectar()
            elif self.b_vol.clic(e.pos):
                self.sig = MenuRed(self.app)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RETURN:
                self.conectar()
            elif e.key == pygame.K_ESCAPE:
                self.sig = MenuRed(self.app)
            elif e.key == pygame.K_BACKSPACE:
                self.txt = self.txt[:-1]
            elif e.unicode and e.unicode in "0123456789.:abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_" \
                    and len(self.txt) < 60:
                self.txt += e.unicode

    def dibujar(self, s):
        super().dibujar(s)
        s.blit(P.hoja(820, 390, T.CREMA, semilla=13), (230, 150))
        P.texto(s, "IP del anfitrión", P.fuente(56, True), T.TINTA, (230, 172), 820, centrado=True)
        P.texto(s, "Te la dice quien creó la partida (ej. 192.168.1.23). Puerto opcional: 192.168.1.23:7777",
                P.fuente(24), T.TINTA_SUAVE, (260, 240), 760, centrado=True)
        caja = pygame.Rect(300, 320, 680, 64)
        pygame.draw.rect(s, T.BLANCO, caja); pygame.draw.rect(s, T.TINTA, caja, 3)
        cursor = "|" if int(self.t * 2) % 2 == 0 else " "
        P.texto(s, self.txt + cursor, P.fuente(46, True), T.TINTA, (caja.x + 14, caja.y + 14))
        if self.msg:
            P.texto(s, self.msg, P.fuente(26, True), T.ROJO_T, (230, 400), 820, centrado=True)
        self.b_ok.dibujar(s, self.app.mouse); self.b_vol.dibujar(s, self.app.mouse)


class Sala(Escena):
    """Sala de espera: el anfitrión muestra su IP; el invitado espera a que empiece."""
    def __init__(self, app, ips=None, puerto=None):
        super().__init__(app)
        self.ips, self.puerto = ips or [], puerto
        self.b_cancel = P.Boton((540, 590, 200, 52), "Cancelar", tam=30)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.b_cancel.clic(e.pos):
            self.app.volver_menu()

    def actualizar(self, dt):
        super().actualizar(dt)
        a = self.app.sesion
        if a is not None and a.iniciado and not self.sig:
            r = a.iniciar_ronda()
            if r == "ok":
                self.sig = Informe(self.app)
            elif r == "fin":
                self.sig = Final(self.app)

    def dibujar(self, s):
        super().dibujar(s)
        a = self.app.sesion
        s.blit(P.hoja(860, 400, T.CREMA, semilla=14), (210, 150))
        if self.ips:
            P.texto(s, "Sala creada", P.fuente(60, True), T.TINTA, (210, 170), 860, centrado=True)
            P.texto(s, "Dile al otro jugador que se una a:", P.fuente(30), T.TINTA, (210, 245), 860, centrado=True)
            for i, ip in enumerate(self.ips[:3]):
                P.texto(s, "%s : %s" % (ip, self.puerto), P.fuente(50, True), (150, 70, 50), (210, 290 + i * 54), 860, True)
            P.texto(s, "Debe estar en la misma red. Si no conecta, abre el puerto %s en el firewall." % self.puerto,
                    P.fuente(22), T.TINTA_SUAVE, (240, 470), 800, centrado=True)
        else:
            P.texto(s, "Conectado", P.fuente(60, True), T.TINTA, (210, 190), 860, centrado=True)
            P.texto(s, "Esperando a que empiece la partida…", P.fuente(32), T.TINTA, (210, 290), 860, centrado=True)
            if a is not None and a.rol:
                P.texto(s, "Tu papel: " + ("Don Aurelio" if a.rol == "A" else "comerciante"), P.fuente(32, True),
                        T.TINTA, (210, 350), 860, centrado=True)
        est = "Esperando al otro jugador" if (a is None or not a.iniciado) else "¡Empezando!"
        P.texto(s, est + "." * (1 + int(self.t * 2) % 3), P.fuente(30, True), T.TINTA_SUAVE, (210, 510), 860, centrado=True)
        self.b_cancel.dibujar(s, self.app.mouse)


class ErrorRed(Escena):
    def __init__(self, app, msg):
        super().__init__(app)
        self.msg = msg
        self.b = P.Boton((490, 480, 300, 60), "Volver al menú", T.DORADO, 32)

    def evento(self, e):
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.b.clic(e.pos)) or \
                (e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN):
            self.app.volver_menu()

    def dibujar(self, s):
        super().dibujar(s)
        s.blit(P.hoja(800, 280, T.CREMA, semilla=15), (240, 180))
        P.texto(s, "Se cortó la conexión", P.fuente(56, True), T.ROJO_T, (240, 205), 800, centrado=True)
        P.texto(s, self.msg, P.fuente(30), T.TINTA, (270, 295), 740, centrado=True)
        self.b.dibujar(s, self.app.mouse)


# ------------------------------------------------------------------------ ayuda
class Ayuda(Escena):
    """Cómo jugar: páginas de papel. Desde el menú muestra todo; en partida, lo general + tu papel."""
    def __init__(self, app, volver):
        super().__init__(app)
        from engine.config import cargar_datos
        rol = getattr(app.sesion, "rol", None) if app.sesion else None
        self.pags = [p for p in cargar_datos("textos/ayuda.json") if p["rol"] in (None, rol) or rol is None]
        self.i, self.volver = 0, volver
        self.b_ant = P.Boton((300, 628, 220, 56), "< Anterior", tam=30)
        self.b_sig = P.Boton((760, 628, 220, 56), "Siguiente >", T.DORADO, 30)
        self.b_cerrar = P.Boton((540, 628, 200, 56), "Cerrar", tam=30)

    def _ir(self, d):
        self.i = max(0, min(len(self.pags) - 1, self.i + d))

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.b_ant.clic(e.pos):
                self._ir(-1)
            elif self.b_sig.clic(e.pos):
                self._ir(1)
            elif self.b_cerrar.clic(e.pos):
                self.sig = self.volver()
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RIGHT:
                self._ir(1)
            elif e.key == pygame.K_LEFT:
                self._ir(-1)
            elif e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                self.sig = self.volver()

    def dibujar(self, s):
        super().dibujar(s)
        pg = self.pags[self.i]
        s.blit(P.hoja(960, 540, T.CREMA, semilla=30 + self.i, rayas=(226, 214, 184)), (160, 70))
        P.texto(s, pg["titulo"], P.fuente(62, True), T.TINTA, (190, 96))
        y = 176
        for par in pg["texto"]:
            y += P.texto(s, par, P.fuente(29), T.TINTA, (200, y), 880) + 12
        P.texto(s, "%d / %d" % (self.i + 1, len(self.pags)), P.fuente(26, True), T.TINTA_SUAVE, (980, 566))
        self.b_ant.activo = self.i > 0
        self.b_sig.activo = self.i < len(self.pags) - 1
        for b in (self.b_ant, self.b_sig, self.b_cerrar):
            b.dibujar(s, self.app.mouse)
