import pygame
from configuracion import nombre_tecla


class TutorialInteractivo:
    """Tutorial contextual paso a paso durante los primeros niveles (1 y 2) en trinchera."""

    PASOS = [
        ("mover", "Defensa en Trinchera", lambda cfg: f"Permanece en la trinchera y muévete con {nombre_tecla(cfg.tecla_de('arriba'))}/{nombre_tecla(cfg.tecla_de('izquierda'))}/{nombre_tecla(cfg.tecla_de('abajo'))}/{nombre_tecla(cfg.tecla_de('derecha'))} o Flechas."),
        ("atacar", "Combate contra Oleadas", lambda cfg: f"Apunta con el Mouse y Clic Izq. para disparar, o usa {nombre_tecla(cfg.tecla_de('hacha'))}/{nombre_tecla(cfg.tecla_de('espada'))} (melee)."),
        ("saltar", "Esquiva / Salto", lambda cfg: f"Pulsa {nombre_tecla(cfg.tecla_de('saltar'))} para saltar y esquivar ataques enemigos."),
        ("inventario", "Inventario visual", lambda cfg: f"Recoge botiquines, munición o power-ups y pulsa {nombre_tecla(cfg.tecla_de('inventario'))} para abrir tu Inventario."),
        ("escudo", "Escudo Protector", lambda cfg: f"Mantén {nombre_tecla(cfg.tecla_de('escudo'))} para cubrirte cuando los monstruos lleguen a la trinchera."),
    ]

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.paso_idx = 0
        self.completados = set()
        self.oculto = False
        self.ultimo_avance_ms = 0

    def registrar_accion(self, clave_accion):
        if self.oculto or self.esta_terminado():
            return
        self.completados.add(clave_accion)
        while self.paso_idx < len(self.PASOS) and self.PASOS[self.paso_idx][0] in self.completados:
            self.paso_idx += 1
            self.ultimo_avance_ms = pygame.time.get_ticks()

    def esta_terminado(self):
        return self.paso_idx >= len(self.PASOS)

    def dibujar(self, ventana, config, nivel_actual, font_sm, font_xs):
        if self.oculto or not config.tutorial_activo or nivel_actual > 2 or self.esta_terminado():
            return

        clave, titulo, texto_fn = self.PASOS[self.paso_idx]
        texto = texto_fn(config)
        w = ventana.get_width()

        ancho = min(610, w - 40)
        x = (w - ancho) // 2
        y = ventana.get_height() - 96

        caja = pygame.Surface((ancho, 58), pygame.SRCALPHA)
        caja.fill((16, 26, 44, 215))
        ventana.blit(caja, (x, y))
        pygame.draw.rect(ventana, (90, 210, 255), (x, y, ancho, 58), width=2, border_radius=10)

        t_enc = font_sm.render(
            f"TUTORIAL ({self.paso_idx + 1}/{len(self.PASOS)}) — {titulo}",
            True,
            (120, 235, 255),
        )
        ventana.blit(t_enc, (x + 14, y + 7))

        t_desc = font_xs.render(texto, True, (235, 242, 250))
        ventana.blit(t_desc, (x + 14, y + 31))
