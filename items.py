import math
import pygame
import constantes as const


def _crear_icono_botiquin():
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.rect(surf, (235, 240, 245), (3, 5, 26, 22), border_radius=5)
    pygame.draw.rect(surf, (190, 40, 45), (3, 5, 26, 22), width=2, border_radius=5)
    pygame.draw.rect(surf, (215, 45, 50), (13, 9, 6, 14))
    pygame.draw.rect(surf, (215, 45, 50), (9, 13, 14, 6))
    return surf


def _crear_icono_llave():
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.circle(surf, (255, 215, 60), (10, 14), 7, 3)
    pygame.draw.rect(surf, (255, 215, 60), (16, 12, 13, 4))
    pygame.draw.rect(surf, (255, 215, 60), (22, 16, 3, 5))
    pygame.draw.rect(surf, (255, 215, 60), (26, 16, 3, 4))
    return surf


def _crear_icono_powerup(color, letra):
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.polygon(surf, color, [(16, 2), (28, 12), (22, 29), (10, 29), (4, 12)])
    pygame.draw.polygon(surf, (255, 255, 255), [(16, 2), (28, 12), (22, 29), (10, 29), (4, 12)], 2)
    font = pygame.font.SysFont("arial", 13, bold=True)
    txt = font.render(letra, True, (255, 255, 255))
    surf.blit(txt, txt.get_rect(center=(16, 16)))
    return surf


_CACHE_ICONOS = {}


def obtener_icono_objeto(tipo):
    if tipo in _CACHE_ICONOS:
        return _CACHE_ICONOS[tipo]

    if tipo == "municion":
        img = pygame.image.load(const.MUNICION_PATH).convert_alpha()
        img = pygame.transform.smoothscale(img, (32, 32))
    elif tipo == "metralla":
        img = pygame.image.load(const.METRALLA_PATH).convert_alpha()
        img = pygame.transform.smoothscale(img, (46, 22))
    elif tipo == "botiquin":
        img = _crear_icono_botiquin()
    elif tipo == "llave":
        img = _crear_icono_llave()
    elif tipo == "power_furia":
        img = _crear_icono_powerup((230, 70, 50), "2X")
    elif tipo == "power_velocidad":
        img = _crear_icono_powerup((50, 205, 165), "SP")
    elif tipo == "power_escudo":
        img = _crear_icono_powerup((70, 150, 245), "SH")
    else:
        img = _crear_icono_powerup((200, 140, 255), "?")

    _CACHE_ICONOS[tipo] = img
    return img


class ObjetoRecolectable:
    """Objeto en el mapa con animación de flotación y tiempo de expiración opcional."""

    NOMBRES = {
        "botiquin": "Botiquín",
        "municion": "Munición",
        "llave": "Llave del Portal",
        "metralla": "Metralla",
        "power_furia": "Cristal Furia (Daño x2)",
        "power_velocidad": "Impulso de Velocidad",
        "power_escudo": "Escudo Mágico",
    }

    COLORES_AURA = {
        "botiquin": (90, 240, 120),
        "municion": (255, 220, 80),
        "llave": (255, 215, 40),
        "metralla": (110, 255, 170),
        "power_furia": (255, 90, 70),
        "power_velocidad": (70, 240, 200),
        "power_escudo": (90, 180, 255),
    }

    def __init__(self, x, y, tipo, duracion_ms=26000):
        self.tipo = tipo
        self.image = obtener_icono_objeto(tipo)
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        self.creado_ms = pygame.time.get_ticks()
        # Las llaves nunca expiran para no bloquear el nivel
        self.expira_ms = None if tipo == "llave" else (self.creado_ms + duracion_ms)

    def esta_expirado(self, ahora_ms):
        return self.expira_ms is not None and ahora_ms >= self.expira_ms

    def dibujar(self, superficie, camera_x, camera_y, zoom, ahora_ms):
        # Parpadeo si está por desaparecer (últimos 4 seg)
        if self.expira_ms is not None and self.expira_ms - ahora_ms < 4000:
            if (ahora_ms // 140) % 2 == 0:
                return

        bob = math.sin((ahora_ms - self.creado_ms) * 0.006) * 4
        cx = int((self.rect.centerx - camera_x) * zoom)
        cy = int((self.rect.centery + bob - camera_y) * zoom)
        color = self.COLORES_AURA.get(self.tipo, (255, 255, 255))

        radio = max(12, int(20 * zoom))
        aura = pygame.Surface((radio * 2 + 4, radio * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(aura, (*color, 55), (radio + 2, radio + 2), radio)
        pygame.draw.circle(aura, (*color, 170), (radio + 2, radio + 2), radio, 2)
        superficie.blit(aura, (cx - radio - 2, cy - radio - 2))

        w = max(8, int(self.rect.width * zoom))
        h = max(8, int(self.rect.height * zoom))
        img_esc = pygame.transform.scale(self.image, (w, h))
        superficie.blit(img_esc, (cx - w // 2, cy - h // 2))


class PortalNivel:
    """Puerta / Portal de transición entre niveles tras completar todas las oleadas."""

    def __init__(self, x, y):
        self.rect = pygame.Rect(0, 0, 68, 68)
        self.rect.center = (int(x), int(y))
        self.activo = False

    def dibujar(self, superficie, camera_x, camera_y, zoom, tiene_llave, ahora_ms, font):
        if not self.activo:
            return

        cx = int((self.rect.centerx - camera_x) * zoom)
        cy = int((self.rect.centery - camera_y) * zoom)
        pulso = 4 * math.sin(ahora_ms * 0.008)
        radio = max(18, int((34 + pulso) * zoom))

        color_ext = (70, 255, 160) if tiene_llave else (255, 190, 60)
        color_int = (180, 255, 230) if tiene_llave else (255, 230, 140)

        surf = pygame.Surface((radio * 2 + 12, radio * 2 + 12), pygame.SRCALPHA)
        centro = (radio + 6, radio + 6)
        pygame.draw.circle(surf, (*color_ext, 80), centro, radio)
        pygame.draw.circle(surf, (*color_ext, 230), centro, radio, 4)
        pygame.draw.circle(surf, (*color_int, 160), centro, max(6, radio // 2), 3)
        superficie.blit(surf, (cx - radio - 6, cy - radio - 6))

        etiqueta = "¡PORTAL ABIERTO!" if tiene_llave else "PORTAL (Requiere Llave)"
        txt = font.render(etiqueta, True, color_ext)
        superficie.blit(txt, txt.get_rect(center=(cx, cy - radio - 14)))
