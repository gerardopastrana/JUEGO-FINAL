import pygame
from items import obtener_icono_objeto


INFO_ITEMS = {
    "botiquin": {
        "nombre": "Botiquín Médico",
        "desc": "Restaura +40 de Salud al instante.",
        "max_stack": 6,
        "usable": True,
    },
    "municion": {
        "nombre": "Caja de Munición",
        "desc": "Recarga +25 balas Pistola / +40 Metralla.",
        "max_stack": 6,
        "usable": True,
    },
    "power_furia": {
        "nombre": "Cristal de Furia",
        "desc": "Duplica tu daño (2x) durante 12 segundos.",
        "max_stack": 4,
        "usable": True,
    },
    "power_velocidad": {
        "nombre": "Runa de Velocidad",
        "desc": "Aumenta +40% tu velocidad durante 10 segundos.",
        "max_stack": 4,
        "usable": True,
    },
    "power_escudo": {
        "nombre": "Orbe de Escudo",
        "desc": "Reduce el daño recibido en 65% por 12 segundos.",
        "max_stack": 4,
        "usable": True,
    },
    "llave": {
        "nombre": "Llave del Portal",
        "desc": "Desbloquea el Portal de salida al completar el nivel.",
        "max_stack": 5,
        "usable": False,
    },
}


class Inventario:
    """Inventario visual de 8 ranuras: almacenar, seleccionar, utilizar y descartar objetos."""

    CAPACIDAD = 8
    COLUMNAS = 4

    def __init__(self):
        self.slots = [None] * self.CAPACIDAD
        self.seleccion_idx = 0
        self.reiniciar()

    def reiniciar(self):
        self.slots = [None] * self.CAPACIDAD
        self.seleccion_idx = 0
        self.agregar("botiquin", 1)

    def agregar(self, tipo, cantidad=1):
        if tipo not in INFO_ITEMS:
            return False, "Objeto desconocido"
        max_stack = INFO_ITEMS[tipo]["max_stack"]

        # 1. Apilar en ranura existente del mismo tipo
        for slot in self.slots:
            if slot and slot["tipo"] == tipo and slot["cantidad"] < max_stack:
                espacio = max_stack - slot["cantidad"]
                añadir = min(cantidad, espacio)
                slot["cantidad"] += añadir
                cantidad -= añadir
                if cantidad <= 0:
                    return True, f"+{INFO_ITEMS[tipo]['nombre']} almacenado"

        # 2. Colocar en primera ranura vacía
        while cantidad > 0:
            vacia = next((i for i, s in enumerate(self.slots) if s is None), None)
            if vacia is None:
                return False, "Inventario lleno"
            añadir = min(cantidad, max_stack)
            self.slots[vacia] = {"tipo": tipo, "cantidad": añadir}
            cantidad -= añadir

        return True, f"+{INFO_ITEMS[tipo]['nombre']} almacenado"

    def contar(self, tipo):
        return sum(s["cantidad"] for s in self.slots if s and s["tipo"] == tipo)

    def consumir_tipo(self, tipo, cantidad=1):
        for i, slot in enumerate(self.slots):
            if slot and slot["tipo"] == tipo:
                tomar = min(cantidad, slot["cantidad"])
                slot["cantidad"] -= tomar
                cantidad -= tomar
                if slot["cantidad"] <= 0:
                    self.slots[i] = None
                if cantidad <= 0:
                    return True
        return False

    def mover_seleccion(self, dx=0, dy=0):
        col = self.seleccion_idx % self.COLUMNAS
        fila = self.seleccion_idx // self.COLUMNAS
        filas = (self.CAPACIDAD + self.COLUMNAS - 1) // self.COLUMNAS
        col = (col + dx) % self.COLUMNAS
        fila = (fila + dy) % filas
        nuevo = fila * self.COLUMNAS + col
        if 0 <= nuevo < self.CAPACIDAD:
            self.seleccion_idx = nuevo

    def obtener_seleccionado(self):
        return self.slots[self.seleccion_idx]

    def usar_seleccionado(self, estado, player, audio):
        slot = self.slots[self.seleccion_idx]
        if not slot:
            return False, "Ranura vacía"

        tipo = slot["tipo"]
        if tipo == "botiquin":
            if estado.salud >= estado.salud_max:
                return False, "Tu salud ya está al máximo"
            estado.salud = min(estado.salud_max, estado.salud + 40)
            player.curar()
            audio.reproducir("curar")
            msg = "Botiquín utilizado (+40 Salud)"
        elif tipo == "municion":
            estado.municion_pistola = min(estado.municion_pistola + 25, estado.municion_pistola_max)
            if estado.metralla_obtenida:
                estado.municion_metralla = min(estado.municion_metralla + 40, estado.municion_metralla_max)
            audio.reproducir("recoleccion")
            msg = "Munición recargada"
        elif tipo == "power_furia":
            estado.activar_powerup("furia", 12000)
            audio.reproducir("recoleccion")
            msg = "Cristal de Furia activado (Daño x2)"
        elif tipo == "power_velocidad":
            estado.activar_powerup("velocidad", 10000)
            audio.reproducir("recoleccion")
            msg = "Runa de Velocidad activada (+40% Vel.)"
        elif tipo == "power_escudo":
            estado.activar_powerup("escudo", 12000)
            audio.reproducir("escudo")
            msg = "Orbe de Escudo activado (-65% Daño)"
        elif tipo == "llave":
            return False, "La llave abre el Portal automáticamente al acercarte"
        else:
            return False, "No se puede usar este objeto"

        slot["cantidad"] -= 1
        if slot["cantidad"] <= 0:
            self.slots[self.seleccion_idx] = None
        estado.agregar_notificacion(msg, (130, 255, 175))
        return True, msg

    def descartar_seleccionado(self, estado):
        slot = self.slots[self.seleccion_idx]
        if not slot:
            return False, "Nada que descartar"
        tipo = slot["tipo"]
        if tipo == "llave":
            return False, "No puedes descartar la Llave del Portal"

        nombre = INFO_ITEMS[tipo]["nombre"]
        slot["cantidad"] -= 1
        if slot["cantidad"] <= 0:
            self.slots[self.seleccion_idx] = None
        estado.objetos_perdidos += 1
        estado.agregar_notificacion(f"Descartado: {nombre}", (255, 160, 110))
        return True, f"Descartado: {nombre}"

    def perder_al_morir(self, estado):
        """Al perder una vida, se pierde 1 objeto consumible almacenado (si existe)."""
        for i, slot in enumerate(self.slots):
            if slot and slot["tipo"] != "llave":
                slot["cantidad"] -= 1
                estado.objetos_perdidos += 1
                if slot["cantidad"] <= 0:
                    self.slots[i] = None
                return True
        return False
