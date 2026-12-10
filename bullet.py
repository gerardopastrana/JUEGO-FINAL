import pygame

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, direction, speed=9):
        super().__init__()
        
        # Tamaño y color del disparo
        self.image = pygame.Surface((12, 6), pygame.SRCALPHA)
        self.image.fill((255, 230, 80))  # Amarillo dorado
        
        self.rect = self.image.get_rect(center=(x, y))
        self.direction = direction
        self.speed = speed
        self.lifetime = 70  # cuánto tiempo vive el disparo

    def update(self):
        if self.direction == "Derecha":
            self.rect.x += self.speed
        elif self.direction == "Izquierda":
            self.rect.x -= self.speed

        self.lifetime -= 1
        if self.lifetime <= 0:
            self.kill()