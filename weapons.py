import math
import pygame
import constantes as ks


class Weapon:
    def __init__(self, escala=(40, 20)):
        self.imagen_png = pygame.image.load(ks.GUN_PATH).convert_alpha()
        self.imagen_png = pygame.transform.scale(self.imagen_png, escala)
        self.imagen = self.imagen_png
        self.forma = self.imagen.get_rect()
        self.offset_x = 18
        self.offset_y = 6
        self.angle = 0.0
        self.giro_izquierda = False

    def update(self, player, camera_x=0.0, camera_y=0.0, zoom=1.0):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        world_mouse_x = camera_x + mouse_x / max(0.01, zoom)
        world_mouse_y = camera_y + mouse_y / max(0.01, zoom)

        if player.direccion.lower() == "izquierda":
            anchor_x = player.rect.centerx - self.offset_x
            self.giro_izquierda = True
            base_image = pygame.transform.flip(self.imagen_png, True, False)
        else:
            anchor_x = player.rect.centerx + self.offset_x
            self.giro_izquierda = False
            base_image = self.imagen_png

        anchor_y = player.rect.centery + self.offset_y - getattr(player, "z_altura", 0)

        dx = world_mouse_x - anchor_x
        dy = world_mouse_y - anchor_y

        angle_rad = math.atan2(dy, dx)
        angle_deg = math.degrees(angle_rad)
        self.angle = angle_deg

        arma_rotada = pygame.transform.rotate(base_image, -angle_deg)
        self.imagen = arma_rotada
        self.forma = arma_rotada.get_rect(center=(anchor_x, anchor_y))

    def dibujar(self, interfaz):
        interfaz.blit(self.imagen, self.forma)


class Bullet(pygame.sprite.Sprite):
    def __init__(
        self,
        x,
        y,
        angle,
        flip=False,
        escala=(20, 10),
        velocidad=ks.VELOCIDAD_BULLET,
        damage=25,
    ):
        super().__init__()
        imagen = pygame.image.load(ks.BULLET_PATH).convert_alpha()
        imagen = pygame.transform.scale(imagen, escala)
        imagen = pygame.transform.rotate(imagen, -angle)
        self.image = imagen
        self.rect = self.image.get_rect(center=(int(round(x)), int(round(y))))
        self.velocidad = velocidad
        self.damage = damage

        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)

        rad = math.radians(angle)
        self.vel_x = velocidad * math.cos(rad)
        self.vel_y = velocidad * math.sin(rad)

    def update(self, collision_rects=None, map_width=2000, map_height=2000):
        self.pos_x += self.vel_x
        self.pos_y += self.vel_y
        self.rect.centerx = round(self.pos_x)
        self.rect.centery = round(self.pos_y)

        if collision_rects:
            for muro in collision_rects:
                if self.rect.colliderect(muro):
                    self.kill()
                    return

        if (
            self.rect.right < 0
            or self.rect.left > map_width
            or self.rect.bottom < 0
            or self.rect.top > map_height
        ):
            self.kill()

    def dibujar(self, interfaz):
        interfaz.blit(self.image, self.rect)
