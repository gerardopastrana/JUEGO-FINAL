import pygame
from sprites_animados import construir_animaciones_jugador


class Player:
    """Jugador con animaciones por estado, salto, combate, colisiones por eje y aura de power-ups."""

    def __init__(self, x, y):
        self.animaciones = construir_animaciones_jugador()
        self.estado = "quieto"
        self.frame_index = 0.0
        self.image = self.animaciones["quieto"][0]
        self.rect = self.image.get_rect(center=(x, y))

        # Posición flotante precisa
        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)

        self.direccion = "Derecha"
        self.vel_animacion = 0.24

        # Flags de acción
        self.atacando = False
        self.atacando_hacha = False
        self.atacando_espada = False
        self.disparando = False
        self.curando = False
        self.cubriendo = False
        self.recibiendo_dano = False

        # Salto (eje Z visual + esquiva)
        self.saltando = False
        self.z_altura = 0.0
        self.vel_z = 0.0
        self.ultimo_salto_ms = 0
        self.cooldown_salto_ms = 450

        # Invulnerabilidad tras daño / reaparición
        self.invulnerable_hasta = 0

        # Control para que cada golpe cuerpo a cuerpo dañe una sola vez por animación
        self.golpe_actual_id = 0
        self.enemigos_golpeados_en_ataque = set()

    def obtener_hitbox(self):
        """Hitbox ajustada al cuerpo del personaje player67."""
        return pygame.Rect(
            self.rect.centerx - 17,
            self.rect.centery - 20,
            34,
            46,
        )

    def esta_en_ataque_melee(self):
        return self.atacando or self.atacando_hacha or self.atacando_espada

    def esta_invulnerable(self):
        return pygame.time.get_ticks() < self.invulnerable_hasta or self.z_altura > 14

    def establecer_invulnerable(self, duracion_ms):
        self.invulnerable_hasta = max(self.invulnerable_hasta, pygame.time.get_ticks() + duracion_ms)

    def iniciar_ataque_melee(self, tipo="normal"):
        if self.esta_en_ataque_melee():
            return False
        self.golpe_actual_id += 1
        self.enemigos_golpeados_en_ataque.clear()
        self.frame_index = 0.0
        if tipo == "hacha":
            self.atacando_hacha = True
        elif tipo == "espada":
            self.atacando_espada = True
        else:
            self.atacando = True
        return True

    def atacar(self):
        return self.iniciar_ataque_melee("normal")

    def atacar_hacha(self):
        return self.iniciar_ataque_melee("hacha")

    def atacar_espada(self):
        return self.iniciar_ataque_melee("espada")

    def animar_disparo(self):
        if not self.esta_en_ataque_melee():
            self.disparando = True
            self.frame_index = 0.0

    def saltar(self):
        ahora = pygame.time.get_ticks()
        if not self.saltando and ahora - self.ultimo_salto_ms >= self.cooldown_salto_ms:
            self.saltando = True
            self.vel_z = 8.8
            self.z_altura = 0.1
            self.ultimo_salto_ms = ahora
            self.frame_index = 0.0
            return True
        return False

    def curar(self):
        self.curando = True
        self.frame_index = 0.0

    def cubrir(self):
        if not self.cubriendo:
            self.cubriendo = True
            self.frame_index = 0.0

    def dejar_cubrir(self):
        self.cubriendo = False
        self.frame_index = 0.0

    def activar_dano(self, duracion_invul_ms=850):
        self.recibiendo_dano = True
        self.frame_index = 0.0
        self.establecer_invulnerable(duracion_invul_ms)

    def posicionar(self, x, y):
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.rect.center = (round(self.pos_x), round(self.pos_y))

    def _actualizar_salto(self):
        if not self.saltando:
            return
        self.z_altura += self.vel_z
        self.vel_z -= 0.58
        if self.z_altura <= 0:
            self.z_altura = 0.0
            self.vel_z = 0.0
            self.saltando = False

    def movimiento(self, delta_x, delta_y, collision_rects=None, map_width=None, map_height=None, trinchera_rect=None):
        """Mueve al jugador con colisiones separadas en X e Y dentro de la trinchera."""
        self._actualizar_salto()

        if self.cubriendo:
            delta_x *= 0.35
            delta_y *= 0.35

        # Límites efectivos: zona de trinchera si está activa, o mapa completo
        lim_izq = trinchera_rect.left if trinchera_rect else 0
        lim_der = trinchera_rect.right if trinchera_rect else (map_width if map_width is not None else 99999)
        lim_arr = trinchera_rect.top if trinchera_rect else 0
        lim_aba = trinchera_rect.bottom if trinchera_rect else (map_height if map_height is not None else 99999)

        # Movimiento en X
        if delta_x != 0:
            self.pos_x += delta_x
            self.rect.centerx = round(self.pos_x)
            hb = self.obtener_hitbox()
            if hb.left < lim_izq:
                self.pos_x += (lim_izq - hb.left)
            elif hb.right > lim_der:
                self.pos_x -= (hb.right - lim_der)
            self.rect.centerx = round(self.pos_x)
            hb = self.obtener_hitbox()
            if collision_rects:
                for muro in collision_rects:
                    if hb.colliderect(muro):
                        if delta_x > 0:
                            self.pos_x -= (hb.right - muro.left)
                        elif delta_x < 0:
                            self.pos_x += (muro.right - hb.left)
                        self.rect.centerx = round(self.pos_x)
                        hb = self.obtener_hitbox()

        # Movimiento en Y
        if delta_y != 0:
            self.pos_y += delta_y
            self.rect.centery = round(self.pos_y)
            hb = self.obtener_hitbox()
            if hb.top < lim_arr:
                self.pos_y += (lim_arr - hb.top)
            elif hb.bottom > lim_aba:
                self.pos_y -= (hb.bottom - lim_aba)
            self.rect.centery = round(self.pos_y)
            hb = self.obtener_hitbox()
            if collision_rects:
                for muro in collision_rects:
                    if hb.colliderect(muro):
                        if delta_y > 0:
                            self.pos_y -= (hb.bottom - muro.top)
                        elif delta_y < 0:
                            self.pos_y += (muro.bottom - hb.top)
                        self.rect.centery = round(self.pos_y)
                        hb = self.obtener_hitbox()

        if delta_x < 0:
            self.direccion = "Izquierda"
        elif delta_x > 0:
            self.direccion = "Derecha"

        # Selección de estado de animación por prioridad
        frame_actual = self.animaciones["quieto"][0]

        if self.recibiendo_dano:
            self.estado = "daño"
            frames = self.animaciones["daño"]
            self.frame_index += 0.30
            if self.frame_index >= len(frames):
                self.frame_index = 0.0
                self.recibiendo_dano = False
            frame_actual = frames[int(self.frame_index) % len(frames)]

        elif self.atacando:
            self.estado = "atacar"
            frames = self.animaciones["atacar"]
            self.frame_index += self.vel_animacion
            if self.frame_index >= len(frames):
                self.frame_index = 0.0
                self.atacando = False
            frame_actual = frames[int(self.frame_index) % len(frames)]

        elif self.atacando_hacha:
            self.estado = "atacar"
            frames = self.animaciones["atacar_hacha"]
            self.frame_index += 0.30
            if self.frame_index >= len(frames):
                self.frame_index = 0.0
                self.atacando_hacha = False
            frame_actual = frames[int(self.frame_index) % len(frames)]

        elif self.atacando_espada:
            self.estado = "atacar"
            frames = self.animaciones["atacar_espada"]
            self.frame_index += self.vel_animacion
            if self.frame_index >= len(frames):
                self.frame_index = 0.0
                self.atacando_espada = False
            frame_actual = frames[int(self.frame_index) % len(frames)]

        elif self.disparando:
            self.estado = "disparar"
            frames = self.animaciones["disparar"]
            self.frame_index += 0.32
            if self.frame_index >= len(frames):
                self.frame_index = 0.0
                self.disparando = False
            frame_actual = frames[int(self.frame_index) % len(frames)]

        elif self.curando:
            self.estado = "curar"
            frames = self.animaciones["curar"]
            self.frame_index += self.vel_animacion
            if self.frame_index >= len(frames):
                self.frame_index = 0.0
                self.curando = False
            frame_actual = frames[int(self.frame_index) % len(frames)]

        elif self.cubriendo:
            self.estado = "cubrir"
            frames = self.animaciones["cubrir"]
            self.frame_index += 0.16
            if self.frame_index >= len(frames):
                self.frame_index = len(frames) - 1
            frame_actual = frames[int(self.frame_index)]

        elif self.saltando:
            self.estado = "saltar"
            frames = self.animaciones["saltar"]
            self.frame_index += 0.22
            if self.frame_index >= len(frames):
                self.frame_index = len(frames) - 1
            frame_actual = frames[int(self.frame_index)]

        elif delta_x != 0 or delta_y != 0:
            self.estado = "caminar"
            frames = self.animaciones["caminar"]
            self.frame_index = (self.frame_index + 0.22) % len(frames)
            frame_actual = frames[int(self.frame_index)]

        else:
            self.estado = "quieto"
            frames = self.animaciones["quieto"]
            self.frame_index = (self.frame_index + 0.10) % len(frames)
            frame_actual = frames[int(self.frame_index)]

        if self.direccion == "Izquierda":
            self.image = pygame.transform.flip(frame_actual, True, False)
        else:
            self.image = frame_actual

    def obtener_hitbox_ataque(self):
        """Área efectiva del ataque cuerpo a cuerpo según hacia donde mira el jugador."""
        hb = self.obtener_hitbox()
        if self.direccion == "Derecha":
            return pygame.Rect(hb.centerx - 8, hb.top - 10, 56, hb.height + 20)
        return pygame.Rect(hb.centerx - 48, hb.top - 10, 56, hb.height + 20)

    def dibujar(self, interfaz, camera_x=0, camera_y=0, zoom=1.0, estado_global=None):
        # Sombra en el suelo (se achica al saltar)
        escala_sombra = max(0.45, 1.0 - self.z_altura / 60.0)
        sw = int(38 * escala_sombra * zoom)
        sh = int(14 * escala_sombra * zoom)
        sx_centro = (self.rect.centerx - camera_x) * zoom
        sy_pies = (self.rect.bottom - 6 - camera_y) * zoom
        sombra = pygame.Surface((max(4, sw), max(4, sh)), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 110), sombra.get_rect())
        interfaz.blit(sombra, (sx_centro - sw // 2, sy_pies - sh // 2))

        # Auras de power-ups activos
        if estado_global:
            cx = int(sx_centro)
            cy = int((self.rect.centery - self.z_altura - camera_y) * zoom)
            if estado_global.tiene_powerup("escudo"):
                pygame.draw.circle(interfaz, (80, 190, 255), (cx, cy), int(30 * zoom), 2)
            if estado_global.tiene_powerup("furia"):
                pygame.draw.circle(interfaz, (255, 100, 60), (cx, cy), int(26 * zoom), 2)
            if estado_global.tiene_powerup("velocidad"):
                pygame.draw.circle(interfaz, (120, 255, 180), (cx, cy), int(22 * zoom), 1)

        # Parpadeo durante invulnerabilidad
        ahora = pygame.time.get_ticks()
        if ahora < self.invulnerable_hasta and (ahora // 75) % 2 == 0:
            return

        draw_x = (self.rect.x - camera_x) * zoom
        draw_y = (self.rect.y - self.z_altura - camera_y) * zoom
        interfaz.blit(
            pygame.transform.scale(
                self.image,
                (int(self.rect.width * zoom), int(self.rect.height * zoom)),
            ),
            (draw_x, draw_y),
        )
