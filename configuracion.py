import json
import os
import pygame


DIFICULTADES = {
    "Fácil": {
        "enemigo_hp": 0.75,
        "enemigo_dano": 0.70,
        "enemigo_vel": 0.88,
        "puntaje_mult": 0.85,
        "vidas": 4,
    },
    "Normal": {
        "enemigo_hp": 1.00,
        "enemigo_dano": 1.00,
        "enemigo_vel": 1.00,
        "puntaje_mult": 1.00,
        "vidas": 3,
    },
    "Difícil": {
        "enemigo_hp": 1.35,
        "enemigo_dano": 1.35,
        "enemigo_vel": 1.15,
        "puntaje_mult": 1.50,
        "vidas": 2,
    },
}

RESOLUCIONES = [
    (900, 700),
    (1024, 768),
    (1280, 720),
    (1280, 800),
]

ACCIONES_ORDEN = [
    ("arriba", "Mover arriba"),
    ("abajo", "Mover abajo"),
    ("izquierda", "Mover izquierda"),
    ("derecha", "Mover derecha"),
    ("saltar", "Saltar / Esquivar"),
    ("hacha", "Ataque Hacha"),
    ("espada", "Ataque Espada"),
    ("escudo", "Escudo (mantener)"),
    ("curar", "Usar Botiquín rápido"),
    ("cambiar_arma", "Cambiar Arma"),
    ("inventario", "Abrir Inventario"),
    ("pausa", "Pausar juego"),
]


def nombre_tecla(codigo):
    nombre = pygame.key.name(codigo).upper()
    reemplazos = {
        "SPACE": "ESPACIO",
        "RETURN": "ENTER",
        "ESCAPE": "ESC",
        "LEFT": "FLECHA IZQ",
        "RIGHT": "FLECHA DER",
        "UP": "FLECHA ARR",
        "DOWN": "FLECHA ABA",
        "LSHIFT": "SHIFT IZQ",
        "RSHIFT": "SHIFT DER",
        "LCTRL": "CTRL IZQ",
    }
    return reemplazos.get(nombre, nombre)


class Configuracion:
    """Almacena volumen, resolución, dificultad, tutorial y mapeo de controles."""

    RUTA_DEFAULT = "config.json"

    def __init__(self):
        self.volumen_musica = 0.45
        self.volumen_sfx = 0.85
        self.resolucion_idx = 0
        self.pantalla_completa = False
        self.dificultad = "Normal"
        self.tutorial_activo = True
        self.controles = self.controles_por_defecto()
        self.cargar()

    @staticmethod
    def controles_por_defecto():
        return {
            "arriba": pygame.K_w,
            "abajo": pygame.K_s,
            "izquierda": pygame.K_a,
            "derecha": pygame.K_d,
            "saltar": pygame.K_SPACE,
            "hacha": pygame.K_r,
            "espada": pygame.K_t,
            "escudo": pygame.K_e,
            "curar": pygame.K_h,
            "cambiar_arma": pygame.K_q,
            "inventario": pygame.K_i,
            "pausa": pygame.K_p,
        }

    def restablecer_controles(self):
        self.controles = self.controles_por_defecto()

    def obtener_resolucion(self):
        idx = max(0, min(self.resolucion_idx, len(RESOLUCIONES) - 1))
        return RESOLUCIONES[idx]

    def obtener_params_dificultad(self):
        return DIFICULTADES.get(self.dificultad, DIFICULTADES["Normal"])

    def cambiar_dificultad(self, delta=1):
        lista = list(DIFICULTADES.keys())
        idx = lista.index(self.dificultad) if self.dificultad in lista else 1
        self.dificultad = lista[(idx + delta) % len(lista)]

    def cambiar_resolucion(self, delta=1):
        self.resolucion_idx = (self.resolucion_idx + delta) % len(RESOLUCIONES)

    def tecla_de(self, accion):
        return self.controles.get(accion, self.controles_por_defecto()[accion])

    def asignar_tecla(self, accion, nueva_tecla):
        # Si otro comando ya usaba esa tecla, intercambiar para evitar conflictos
        vieja = self.controles.get(accion)
        for otra_acc, code in list(self.controles.items()):
            if otra_acc != accion and code == nueva_tecla:
                self.controles[otra_acc] = vieja
        self.controles[accion] = nueva_tecla

    def guardar(self, ruta=None):
        ruta = ruta or self.RUTA_DEFAULT
        data = {
            "volumen_musica": round(self.volumen_musica, 2),
            "volumen_sfx": round(self.volumen_sfx, 2),
            "resolucion_idx": self.resolucion_idx,
            "pantalla_completa": self.pantalla_completa,
            "dificultad": self.dificultad,
            "tutorial_activo": self.tutorial_activo,
            "controles": self.controles,
        }
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def cargar(self, ruta=None):
        ruta = ruta or self.RUTA_DEFAULT
        if not os.path.exists(ruta):
            return
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.volumen_musica = max(0.0, min(1.0, float(data.get("volumen_musica", 0.45))))
            self.volumen_sfx = max(0.0, min(1.0, float(data.get("volumen_sfx", 0.85))))
            self.resolucion_idx = int(data.get("resolucion_idx", 0)) % len(RESOLUCIONES)
            self.pantalla_completa = bool(data.get("pantalla_completa", False))
            dif = data.get("dificultad", "Normal")
            if dif in DIFICULTADES:
                self.dificultad = dif
            self.tutorial_activo = bool(data.get("tutorial_activo", True))
            ctrl = data.get("controles", {})
            base = self.controles_por_defecto()
            for k, v in base.items():
                if k in ctrl and isinstance(ctrl[k], int):
                    base[k] = ctrl[k]
            self.controles = base
        except Exception:
            pass
