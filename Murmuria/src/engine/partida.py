"""Partida de Murmuria: el motor completo (reglas puras, sin pygame ni socket)."""
import random
import zlib
from dataclasses import dataclass, field
from typing import Dict, List

from .cartas import cargar_cartas, sortear_ofertas
from .config import cargar_config, cargar_datos
from .creencia import Siembra, base_directa, color, nivel, propagar, NOMBRES
from .modelos import Mundo, Oferta, Popup
from .pueblo import construir_habitantes, construir_negocios
from .registro import Registro

JUG = ("A", "B")


@dataclass
class Ronda:
    n: int
    D_A0: int
    ofertas: Dict[str, List[Oferta]] = field(default_factory=dict)
    elecciones: Dict[str, List[Oferta]] = field(default_factory=dict)
    respuestas: Dict[str, bool] = field(default_factory=dict)
    siembras: list = field(default_factory=list)
    ops: list = field(default_factory=list)
    delaciones: list = field(default_factory=list)
    impulso: Dict[str, float] = field(default_factory=lambda: {"A": 1.0, "B": 1.0})
    ganancia_delta: Dict[str, int] = field(default_factory=lambda: {"A": 0, "B": 0})
    tributo: int = 0
    forzadas: list = field(default_factory=list)
    revelar_canal: bool = False
    inspector_log: list = field(default_factory=list)


def _clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


class Partida:
    def __init__(self, cfg=None, seed=None, nombre_B=None):
        self.cfg = cfg or cargar_config()
        self.seed = seed
        self.rng = random.Random(seed)
        self.habitantes = construir_habitantes(self.cfg)
        self.negocios, self.nombre_B = construir_negocios(self.cfg, self.rng, nombre_B)
        self.mundo = Mundo()
        self.cartas = cargar_cartas()
        self.canales = cargar_datos("canales.json")
        self.mentiras = cargar_datos("mentiras.json")
        self.textos = cargar_datos("textos/textos.json")
        self.cfg_incremento = self.cfg.get("coste_intermediario_incremento", 20)
        self.log = Registro()
        self.ronda = None
        self.terminada = False
        self.final = None
        self.avisos = {"A": [], "B": []}        # vigentes (informe de esta ronda)
        self._pend = {"A": [], "B": []}         # para el informe de la ronda siguiente
        self.ultimo = None                      # resumen de la ronda anterior
        self.jugadas = []                       # (ronda, jugador, [ids]) para estadísticas
        self._iselda_quebro_ahora = False
        self.log.add("=== MURMURIA · seed=%s · B=%s ===" % (seed, self.nombre_B))

    # ------------------------------------------------------------ utilidades
    def variante(self, clave, opciones, extra=""):
        """Elige una frase de una lista de forma determinista (semilla+clave+ronda) SIN tocar self.rng,
        así variar los textos nunca cambia el desarrollo de una partida."""
        if isinstance(opciones, str):
            return opciones
        k = zlib.crc32(("%s|%s|%s|%s" % (self.seed, clave, self.mundo.ronda, extra)).encode("utf-8"))
        return opciones[k % len(opciones)]

    def aviso(self, clave, **fmt):
        txt = self.variante("aviso:" + clave, self.textos["avisos"][clave], repr(sorted(fmt.items())))
        return txt.format(**fmt) if fmt else txt

    def L_media(self):
        return sum(h.L for h in self.habitantes) / len(self.habitantes)

    def puntuacion(self):
        p = self.cfg["puntuacion"]
        d = self.negocios["A"].dinero - self.negocios["B"].dinero
        E = _clamp((d - p["delta0"]) / p["E_div"], -100, 100)
        R = (self.L_media() - 50) * 2
        return {"E": E, "R": R, "S": p["w_E"] * E + p["w_R"] * R}

    def marcador(self):
        """Quién va ganando, en 5 estados (siempre suma 6; basta calcular A y B = 6 - A):
        1) 3-3 empate · 2) A 4-2 · 3) A 5-1 · 4) B 4-2 (A=2) · 5) B 5-1 (A=1).
        Sale de la puntuación provisional S; la primera semana arranca en 3-3 (aún no pasó nada)."""
        m = self.cfg["marcador"]
        S = self.puntuacion()["S"]
        if (m.get("inicio_empate") and self.mundo.ronda <= 1) or abs(S) <= m["leve"]:
            estado, a = 1, 3
        elif S > 0:
            estado, a = (3, 5) if S > m["fuerte"] else (2, 4)
        else:
            estado, a = (5, 1) if -S > m["fuerte"] else (4, 2)
        return {"estado": estado, "A": a, "B": 6 - a}

    def casi_empate(self):
        lo, hi = self.cfg["casi_empate"]
        return lo <= self.puntuacion()["S"] <= hi

    def npc_vivos(self):
        return [n for n in self.negocios.values() if n.rol == "NPC" and n.activo]

    def _aviso(self, para, txt, pend=True):
        dest = self._pend if pend else self.avisos
        for j in (JUG if para == "ambos" else (para,)):
            dest[j].append(txt)

    # ---------------------------------------------------------- inicio ronda
    def iniciar_ronda(self):
        if self.terminada:
            return False
        m = self.mundo
        if m.ronda >= self.cfg["rondas"]:
            self._finalizar()
            return False
        m.ronda += 1
        self.avisos, self._pend = self._pend, {"A": [], "B": []}
        self._iselda_quebro_ahora = False
        self.log.add("\n--- RONDA %d ---" % m.ronda)
        if m.ronda > 1 and self._quiebras_inicio():
            return False
        self._arrastre()
        self.ronda = Ronda(n=m.ronda, D_A0=m.D_A)
        for j in JUG:
            self.ronda.ofertas[j] = sortear_ofertas(self, j)
        A, B = self.negocios["A"], self.negocios["B"]
        self.log.add("Cajas: A=%d B=%d (%s) · L̄=%.1f · S=%.1f · D_A=%d%s" % (
            A.dinero, B.dinero, self.nombre_B, self.L_media(), self.puntuacion()["S"],
            m.D_A, " · A DELATADO" if m.A_delatado else ""))
        for j in JUG:
            self.log.add("Ofertas %s: %s" % (j, ", ".join(
                "%s(%d%s)" % (o.id, o.coste, "" if o.puede else " ✗") for o in self.ronda.ofertas[j])))
        return True

    def _quiebras_inicio(self):
        A, B = self.negocios["A"], self.negocios["B"]
        if A.dinero <= A.umbral_quiebra or B.dinero <= B.umbral_quiebra:
            self._finalizar()
            return True
        for n in self.npc_vivos():
            if n.dinero <= n.umbral_quiebra:
                n.activo = False
                if n.id == "Iselda" and n.aliada:       # solo si juega la alianza (B12)
                    B.dinero += n.dinero
                    self._iselda_quebro_ahora = True
                    self.avisos["B"].append(self.aviso("iselda_quiebra"))
                    self.log.add("Iselda (aliada) quiebra: %d monedas pasan a B" % n.dinero)
                else:                                    # Iselda sin alianza = un NPC más
                    A.dinero += n.dinero // 2
                    self.log.add("%s quiebra: A recibe %d" % (n.nombre, n.dinero // 2))
                n.dinero, n.aliada = 0, False
                for j in JUG:
                    self.avisos[j].append(self.aviso("quiebra_npc", nombre=n.nombre))
        return False

    def _arrastre(self):
        m, c = self.mundo, self.cfg
        isel = self.negocios.get("Iselda")
        for h in self.habitantes:
            if h.L >= c["pesos"]["rojo"]:
                h.L = h.L / c["arrastre_rojo"]["div"] + c["arrastre_rojo"]["suma"]
            else:
                bono = c["bono_confianza"]
                if m.bono_B10:
                    bono = -c["bono_confianza"]
                if self._iselda_quebro_ahora:
                    bono = c["bono_iselda_quiebra"]
                elif isel and isel.activo and isel.aliada and h.id >= 7:
                    bono = c["bono_iselda_aliada_total"]
                h.L -= bono
            h.L = _clamp(h.L)
        m.bono_B10 = False

    # -------------------------------------------------------------- elección
    def elegir(self, jugador, ids):
        r = self.ronda
        if jugador in r.elecciones:
            raise ValueError("ya eligió")
        ofs = {o.id: o for o in r.ofertas[jugador]}
        if not ids or len(ids) > 2 or len(set(ids)) != len(ids) or any(i not in ofs for i in ids):
            raise ValueError("elección inválida")
        sel = [ofs[i] for i in ids]
        if len(sel) == 2 and sorted(o.especial for o in sel) != [False, True]:
            raise ValueError("solo una normal + la especial")
        if sum(o.coste for o in sel) > self.negocios[jugador].dinero:
            raise ValueError("no alcanza el dinero")
        for o in sel:   # el coste se descuenta al confirmar (§2.2)
            self.negocios[jugador].dinero -= o.coste
        r.elecciones[jugador] = sel
        self.jugadas.append((self.mundo.ronda, jugador, list(ids)))
        self.log.add("%s elige %s (caja %d)" % (jugador, "+".join(ids), self.negocios[jugador].dinero))

    def pasiva(self, jugador):
        """Acción pasiva (tiempo agotado): atender el negocio, sin efecto."""
        if jugador not in self.ronda.elecciones:
            self.ronda.elecciones[jugador] = []
            self.log.add("%s: acción pasiva" % jugador)

    def ventanas_pendientes(self):
        r, ins = self.ronda, self.cfg["inspector"]
        pops = []
        for o in r.elecciones.get("A", []):
            if any(e["efecto"] == "inspector" and e["modo"] == "A_contrata" for e in o.carta["efectos"]) \
                    and "B" not in r.respuestas:
                pops.append(Popup("B", "inspector_exige", ins["exigencia_comerciantes"],
                                  "El inspector te exige %d. ¿Pagas?" % ins["exigencia_comerciantes"]))
        for o in r.elecciones.get("B", []):
            if any(e["efecto"] == "inspector" and e["modo"] == "B_contrata" for e in o.carta["efectos"]) \
                    and "A" not in r.respuestas:
                pops.append(Popup("A", "inspector_exige", ins["exigencia_a_A"],
                                  "El inspector exige %d para no revelar tus mentiras. ¿Pagas?" % ins["exigencia_a_A"]))
        return pops

    def responder(self, jugador, paga):
        self.ronda.respuestas[jugador] = bool(paga)

    # -------------------------------------------------------------- selectores
    def _seleccionar(self, sel):
        H = self.habitantes[:]
        self.rng.shuffle(H)                       # desempates al azar
        if sel == "todos":
            return H
        if sel == "azar6":
            return H[:6]
        if sel == "dudan6":
            return sorted(H, key=lambda h: -h.L)[:6]
        if sel == "menos3":
            return sorted(H, key=lambda h: h.L)[:3]
        if sel == "L_ge_55":
            return [h for h in H if h.L >= 55]
        if sel == "L_ge_30_max6":
            return sorted([h for h in H if h.L >= 30], key=lambda h: -h.L)[:6]
        raise ValueError(sel)

    # ----------------------------------------------------------------- efectos
    def _aplicar_efectos(self, jugador, of):
        for ef in of.carta["efectos"]:
            getattr(self, "_ef_" + ef["efecto"])(jugador, of, ef)

    def _encolar_siembra(self, canal_id, mentira):
        r, m = self.ronda, self.mundo
        can = self.canales[canal_id]
        uso = m.usos.get(canal_id, 0)
        n = can["receptores"][min(uso, len(can["receptores"]) - 1)]
        if m.A_delatado and can["intermediario"]:
            n = max(1, n - 1)
        r.siembras.append({"uid": "R%d-%d" % (r.n, len(r.siembras) + 1), "mentira": mentira,
                           "canal": canal_id, "n": n})
        m.usos[canal_id] = uso + 1
        m.ultimo_canal = canal_id
        if can["delacion_uso"] and uso + 1 == can["delacion_uso"]:
            r.delaciones.append("3.er uso de %s" % can["nombre"])

    def _ef_sembrar(self, j, of, ef):
        ment = of.mentira if ef["mentira"] == "@auto" else ef["mentira"]
        self._encolar_siembra(ef["canal"], ment)

    def _ef_inspector(self, j, of, ef):
        r, ins = self.ronda, self.cfg["inspector"]
        if ef["modo"] == "A_contrata":
            monto = ins["exigencia_comerciantes"]
            B = self.negocios["B"]
            b_paga = r.respuestas.get("B", False) and B.dinero >= monto
            if b_paga:
                B.dinero -= monto
            pagan = 0
            for n in self.npc_vivos():
                if self.rng.random() < ins["prob_npc_paga"]:
                    n.dinero -= monto
                    pagan += 1
            r.inspector_log.append("B %s; %d NPC pagaron" % ("pagó" if b_paga else "NO pagó", pagan))
            usos = self.mundo.usos_inspector_A
            self.mundo.usos_inspector_A += 1
            self.mundo.usos["inspector"] = usos
            if not b_paga:
                self._encolar_siembra("inspector", "irregularidad")
            self.mundo.usos["inspector"] = usos + 1
            self._aviso("A", self.aviso("pago_inspector"))
        else:
            monto = ins["exigencia_a_A"]
            A = self.negocios["A"]
            self.mundo.B_uso_inspector = True
            if r.respuestas.get("A", False) and A.dinero >= monto:
                A.dinero -= monto
                r.inspector_log.append("A pagó al inspector de B")
            else:
                r.delaciones.append("el inspector de B")
                r.inspector_log.append("A NO pagó: delación")

    def _ef_dinero(self, j, of, ef):
        self.negocios[j].dinero += ef["valor"]

    def _ef_descredito_A(self, j, of, ef):
        self.mundo.D_A = max(0, self.mundo.D_A + ef["valor"])

    def _ef_indicio(self, j, of, ef):
        self.mundo.indicios_B += ef["valor"]

    def _ef_revelar(self, j, of, ef):
        self.ronda.revelar_canal = True

    def _ef_impulso(self, j, of, ef):
        self.ronda.impulso[ef["negocio"]] *= ef["mult"]

    def _ef_ganancia_compra(self, j, of, ef):
        self.ronda.ganancia_delta[ef["negocio"]] += ef["delta"]

    def _ef_resistencia(self, j, of, ef):
        self.mundo.rho = ef["valor"]

    def _ef_quitar_delacion(self, j, of, ef):
        self.mundo.A_delatado = False
        self.mundo.forzar_A11 = False

    def _ef_transferir(self, j, of, ef):
        self.negocios[ef["de"]].dinero -= ef["monto"]
        self.negocios[ef["a"]].dinero += ef["monto"]

    def _ef_desconfianza(self, j, of, ef):
        self.ronda.ops.append({"modo": "dir_add", "a": ef["a"], "valor": ef["valor"]})

    def _ef_fijar_desconfianza(self, j, of, ef):
        self.ronda.ops.append({"modo": "dir_fijar", "a": ef["a"], "valor": ef["valor"]})

    def _ef_confianza(self, j, of, ef):
        self.ronda.ops.append({"modo": "G", "a": ef["a"], "valor": ef["valor"]})

    def _ef_reducir_desconfianza(self, j, of, ef):
        self.ronda.ops.append({"modo": "G", "a": ef["a"], "valor": ef["valor"]})

    def _ef_quiebra(self, j, of, ef):
        r = self.ronda
        cands = [n for n in self.npc_vivos() if n.id not in r.forzadas]
        if ef["objetivo"] == "npc_hombre":
            cands = [n for n in cands if n.genero == "H"]
        else:
            cands = [n for n in cands if n.id != "Iselda"]
        if not cands:
            self.log.add("%s: el objetivo desapareció, la carta no hace nada" % of.id)
            return
        t = self.rng.choice(cands)
        dueño = self.negocios[ef["para"]]
        if ef["robo"] == "mitad":
            toma = t.dinero // 2
        else:
            toma = min(ef["robo"], t.dinero)
        t.dinero -= toma
        dueño.dinero += toma
        extra = int(max(0, t.dinero) * ef.get("resto", 0))
        dueño.dinero += extra
        r.forzadas.append(t.id)
        self.log.add("%s: %s se lleva %d (+%d) de %s, que quiebra" % (of.id, ef["para"], toma, extra, t.nombre))
        for k in JUG:
            self._aviso(k, self.aviso("quiebra_npc", nombre=t.nombre))

    def _ef_tributo(self, j, of, ef):
        self.ronda.tributo = self.cfg["golpe"]["tributo"]

    def _ef_riesgo_delacion(self, j, of, ef):
        g = self.cfg["golpe"]
        p = g["p_descubierto_alto"] if self.L_media() >= g["umbral_L"] else g["p_descubierto"]
        if self.rng.random() < p:
            self.ronda.delaciones.append("Un buen golpe")

    def _ef_marcar_golpe(self, j, of, ef):
        self.mundo.golpe_usado = True

    def _ef_bono_proxima(self, j, of, ef):
        self.mundo.bono_B10 = True

    def _ef_cadena(self, j, of, ef):
        self.mundo.cadena = "ayudo"
        self.mundo.ronda_B11 = self.mundo.ronda

    def _ef_alianza(self, j, of, ef):
        self.mundo.cadena = "aliada"
        isel = self.negocios.get("Iselda")
        if isel and isel.activo:
            isel.aliada = True

    # ---------------------------------------------------------------- minimapa
    def _minimapa(self):
        r, m, c = self.ronda, self.mundo, self.cfg
        for h in self.habitantes:
            h.reiniciar()
        for op in r.ops:
            for h in self._seleccionar(op["a"]):
                if op["modo"] == "dir_add":
                    h.L_dir += op["valor"]
                elif op["modo"] == "dir_fijar":
                    h.L_dir += max(0, op["valor"] - h.L)
                else:
                    h.G_B += op["valor"]
        ajustes = [{"t": 0.3, "tipo": "ajuste", "a": h.id, "dir": round(h.L_dir, 1), "G": round(h.G_B, 1)}
                   for h in self.habitantes if h.L_dir or h.G_B]
        sembras = []
        for s in r.siembras:
            can = self.canales[s["canal"]]
            b = base_directa(can["F"], can["mult"], m.rho, r.D_A0, m.A_delatado, c)
            sembras.append(Siembra(s["uid"], s["mentira"], s["canal"], s["n"], can["genero"], b))
        eventos = sorted(ajustes + propagar(self.habitantes, sembras, c, self.rng), key=lambda e: e["t"])
        L_prev = {h.id: h.L for h in self.habitantes}
        for h in self.habitantes:
            h.L = _clamp(h.L + h.L_mentira() - h.G_B)
        return eventos, L_prev

    # ------------------------------------------------------------------ compras
    def _compras(self):
        r, c = self.ronda, self.cfg
        H = self.habitantes
        Lmed = self.L_media()
        panico = Lmed >= c["umbral_panico"]
        k = c["compras_panico"] if panico else c["compras_por_habitante"]
        total = len(H) * k
        npcs = self.npc_vivos()
        rep, pw = c["reparto"], c["pesos"]
        s = self.rng.uniform(*rep["npc"]) * max(0.0, 1 - rep["npc_factor_L"] * Lmed / 100) if npcs else 0.0
        n_npc = round(s * total)
        forzadas = {(h.id, 0) for h in H if h.L >= pw["rojo"]}
        cand = [(h.id, i) for h in H for i in range(k) if (h.id, i) not in forzadas]
        n_npc = min(n_npc, len(cand))
        npc_slots = set(self.rng.sample(cand, n_npc)) if n_npc else set()
        gl = c["ganancia_compra"]
        gan, cnt = {"A": 0, "B": 0}, {"A": 0, "B": 0}
        D_A = self.mundo.D_A
        ru = pw["ruido"]
        for h in H:
            mult = {"A": 1.0, "B": 1.0}
            for i in range(k):
                sl = (h.id, i)
                if sl in npc_slots:
                    continue
                if sl in forzadas:
                    dest = "A"
                else:
                    wB = rep["base_B"] * (1 - pw["B_L"] * h.L / 100) * mult["B"] * r.impulso["B"] \
                        * self.rng.uniform(1 - ru, 1 + ru)
                    wA = rep["base_A"] * (1 + pw["A_L"] * h.L / 100) * (1 - D_A / pw["A_D_div"]) \
                        * mult["A"] * r.impulso["A"] * self.rng.uniform(1 - ru, 1 + ru)
                    dest = "B" if self.rng.random() * (wA + wB) < wB else "A"
                gan[dest] += self.rng.randint(*gl) + r.ganancia_delta[dest]
                cnt[dest] += 1
                f = pw["repetir_B_confiado"] if (dest == "B" and h.T >= pw["T_confiado"]) else pw["repetir"]
                mult[dest] *= f
        npc_gan = {}
        if npcs:
            tot = sum(self.rng.randint(*gl) for _ in range(n_npc))
            base, resto = divmod(tot, len(npcs))
            extra = set(self.rng.sample([n.id for n in npcs], resto))
            for n in npcs:
                npc_gan[n.id] = base + (1 if n.id in extra else 0)
                n.dinero += npc_gan[n.id]
                n.compras_ultima = n_npc / len(npcs)
        if r.tributo:
            A = self.negocios["A"]
            for n in npcs:
                t = min(r.tributo, n.dinero)
                n.dinero -= t
                A.dinero += t
        self.negocios["A"].dinero += gan["A"]
        self.negocios["B"].dinero += gan["B"]
        self.negocios["A"].compras_ultima = cnt["A"]
        self.negocios["B"].compras_ultima = cnt["B"]
        return {"panico": panico, "k": k, "compras": cnt, "ganancias": gan, "n_npc": n_npc,
                "npc_gan": npc_gan, "Lmed": Lmed}

    def _suministros(self):
        sm, out = self.cfg["suministros"], {}
        for n in self.negocios.values():
            if not n.activo:
                continue
            if n.rol in JUG:
                v = self.rng.randint(*sm["AB"])
            elif n.id == "Iselda" and n.aliada:
                v = sm["iselda_aliada"]
            else:
                v = self.rng.randint(*sm["NPC"])
            n.dinero -= v
            out[n.id] = v
        return out

    # ----------------------------------------------------------------- resolver
    def resolver(self):
        r, m = self.ronda, self.mundo
        for j in JUG:
            self.pasiva(j)
        L_inicio = {h.id: h.L for h in self.habitantes}
        for j in JUG:                                  # orden canónico: A y luego B
            for of in r.elecciones[j]:
                self._aplicar_efectos(j, of)
        eventos, L_prev = self._minimapa()
        for tid in r.forzadas:                          # al cerrar el minimapa
            n = self.negocios[tid]
            n.activo, n.por_carta, n.aliada = False, True, False
        comp = self._compras()
        sumin = self._suministros()
        for why in r.delaciones:                        # §7.2: se anuncia la ronda siguiente
            self.mundo.D_A += self.cfg["descredito"]["delacion"]
            m.A_delatado = True
            m.forzar_A11 = True
            self._aviso("ambos", self.aviso("delacion"))
            self.log.add("DELACIÓN (%s)" % why)
        rojo = self.cfg["pesos"]["rojo"]
        rojos = [h.id for h in self.habitantes if h.L >= rojo and L_inicio[h.id] < rojo]
        if rojos:
            self._aviso("A", self.aviso("rojo_A"))
        if r.revelar_canal:
            canal = r.siembras[-1]["canal"] if r.siembras else m.ultimo_canal
            if canal is None:
                txt = "En la taberna nadie sabe de ningún rumor todavía."
            elif canal.startswith("evidencia"):
                txt = "En la taberna dicen que alguien dejó una prueba falsa para dañarte."
            else:
                txt = "En la taberna dicen que el rumor salió de: %s." % self.canales[canal]["nombre"]
            self._aviso("B", txt)
        niv = {NOMBRES[k]: 0 for k in NOMBRES}
        for h in self.habitantes:
            niv[color(h.L, self.cfg["umbrales_color"])] += 1
        mentiras = []
        for s in r.siembras:
            mx = max((h.Lm.get(s["uid"], 0) for h in self.habitantes), default=0)
            mentiras.append({"mentira": s["mentira"], "canal": s["canal"],
                             "nivel_max": color(mx, self.cfg["umbrales_color"]),
                             "alcanzados": sum(1 for h in self.habitantes if h.Lm.get(s["uid"], 0) > 0)})
        self.ultimo = {"ronda": r.n, "compras": comp, "suministros": sumin, "niveles": niv,
                       "mentiras": mentiras, "rojos": len(rojos), "Lmed_final": self.L_media(),
                       "eventos": eventos, "L0": L_inicio, "L1": {h.id: h.L for h in self.habitantes}}
        self._log_ronda(r, eventos, comp, sumin, niv)
        m.rho = 0.0
        if m.ronda >= self.cfg["rondas"]:
            self._finalizar()
        return self.ultimo

    def _log_ronda(self, r, eventos, comp, sumin, niv):
        self.log.add("Minimapa: %d eventos (%d contactos)" % (
            len(eventos), sum(1 for e in eventos if e["tipo"] == "contacto")))
        for ins in r.inspector_log:
            self.log.add("Inspector: " + ins)
        self.log.add("Niveles: " + ", ".join("%s=%d" % kv for kv in niv.items()) +
                     " · L̄=%.1f%s" % (comp["Lmed"], " · PÁNICO" if comp["panico"] else ""))
        self.log.add("Compras A=%d B=%d NPC=%d · +A %d +B %d" % (
            comp["compras"]["A"], comp["compras"]["B"], comp["n_npc"],
            comp["ganancias"]["A"], comp["ganancias"]["B"]))
        self.log.add("Cajas al cierre: " + ", ".join(
            "%s=%d" % (n.id, n.dinero) for n in self.negocios.values()))

    # -------------------------------------------------------------------- final
    def _finalizar(self):
        if self.terminada:
            return
        A, B = self.negocios["A"], self.negocios["B"]
        qa, qb = A.dinero <= A.umbral_quiebra, B.dinero <= B.umbral_quiebra
        p = self.puntuacion()
        if qa and qb:
            res, motivo = "empate", "quiebran_ambos"
        elif qa:
            res, motivo = "B", "quiebra_A"
        elif qb:
            res, motivo = "A", "quiebra_B"
        else:
            lim = self.cfg["empate_final"]
            res = "A" if p["S"] > lim else "B" if p["S"] < -lim else "empate"
            motivo = "puntuacion"
        self.final = {"resultado": res, "motivo": motivo, "S": p["S"], "E": p["E"], "R": p["R"],
                      "dinero_A": A.dinero, "dinero_B": B.dinero, "L_media": self.L_media(),
                      "rondas_jugadas": self.mundo.ronda}
        self.terminada = True
        self.log.add("\n=== FINAL: %s (%s) S=%.1f E=%.1f R=%.1f · A=%d B=%d ===" % (
            res, motivo, p["S"], p["E"], p["R"], A.dinero, B.dinero))

    # ------------------------------------------------------------------ helpers
    def vista_minimapa(self, jugador):
        """Lo que cada jugador puede ver del minimapa (la UI solo reproduce esto).
        A: rumor (L), hilos de contagio y sus efectos directos.
        B: solo confianza (T=100-L) y sus propios ajustes; sin origen ni hilos.
        FORMATO JSON-NATIVO: nada de diccionarios con claves numéricas (JSON las convierte en texto);
        los habitantes van como lista de registros {id, genero, V0, V1, vecinos}."""
        u = self.ultimo
        base = {"duracion": self.cfg["minimapa_s"], "ronda": u["ronda"],
                "viaje": self.cfg["propagacion"]["viaje_s"]}
        if jugador == "A":
            ev = []
            for e in u["eventos"]:
                if e["tipo"] in ("contacto", "cierre", "ignorado"):
                    ev.append(dict(e))
                elif e["tipo"] == "ajuste" and e["dir"]:
                    ev.append({"t": e["t"], "tipo": "ajuste", "a": e["a"], "delta": e["dir"]})
            base["vista"] = "rumor"
            base["habitantes"] = [{"id": h.id, "genero": h.genero, "V0": u["L0"][h.id], "V1": u["L1"][h.id],
                                   "vecinos": [j for j, _ in h.vecinos]} for h in self.habitantes]
        else:
            ev = [{"t": e["t"], "tipo": "ajuste", "a": e["a"], "delta": e["G"]}
                  for e in u["eventos"] if e["tipo"] == "ajuste" and e["G"]]
            base["vista"] = "confianza"
            base["habitantes"] = [{"id": h.id, "genero": h.genero, "V0": 100 - u["L0"][h.id],
                                   "V1": 100 - u["L1"][h.id], "vecinos": []} for h in self.habitantes]
        base["eventos"] = ev
        return base

    def informes(self):
        from .informes import generar_informe
        return {j: generar_informe(self, j) for j in JUG}

    def jugar(self, bots):
        """Partida completa con dos políticas (bots)."""
        while self.iniciar_ronda():
            for j in JUG:
                ids = bots[j].elegir(self, j, self.ronda.ofertas[j])
                if ids:
                    self.elegir(j, ids)
                else:
                    self.pasiva(j)
            for pop in self.ventanas_pendientes():
                self.responder(pop.jugador, bots[pop.jugador].responder(self, pop))
            self.resolver()
        return self.final

