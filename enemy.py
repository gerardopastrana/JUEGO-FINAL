import math
import random
import pygame
from sprites_animados import CATALOGO_ENEMIGOS, obtener_animaciones_enemigo


# ---------------------------------------------------------------------------
# AJUSTE DE DIFICULTAD (sube/baja estos valores para calibrar el juego)
# 1.0 = valores originales del catálogo
# ---------------------------------------------------------------------------
FACTOR_VELOCIDAD = 0.80         # velocidad base de los enemigos
FACTOR_SALUD = 0.75             # vida base
FACTOR_DANO = 0.65              # daño base
ESCALA_OLEADA_VELOCIDAD = 0.02  # antes 0.04
ESCALA_OLEADA_SALUD = 0.60      # antes 1.0 (multiplicaba toda la vida)
ESCALA_OLEADA_DANO = 0.04       # antes 0.08
COOLDOWN_GOLPE_MS = 1700        # antes 1150 (tiempo entre golpes cuerpo a cuerpo)
COOLDOWN_DISPARO_MS = 3200      # antes 2100 (tiempo entre disparos a distancia)
VELOCIDAD_PROYECTIL = 4.2       # antes 6.2
DANO_PROYECTIL_BASE = 10        # antes 15
MULT_PERSECUCION = 0.95         # antes 1.08 (más lento que el jugador al perseguir)
PROB_SALTO_WAYPOINTS = 0.01     # antes 0.02
PROB_SALTO_FSM = 0.012          # antes 0.03
COOLDOWN_SALTO_MS = 4000        # antes 2400
IMPULSO_SALTO = 1.35            # antes 1.65
IMPULSO_SALTO_FSM = 1.45        # antes 1.8
TIEMPO_ALERTA_MS = 600          # antes 380 (más tiempo para reaccionar)


class ProyectilEnemigo(pygame.sprite.Sprite):
    """Proyectil disparado por enemigos a distancia (ej. Dragón Ancestral)."""

    def __init__(self, x, y, target_x, target_y, speed=VELOCIDAD_PROYECTIL,
                 damage=DANO_PROYECTIL_BASE, color=(255, 110, 40)):
        super().__init__()
        self.image = pygame.Surface((18, 18), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (9, 9), 8)
        pygame.draw.circle(self.image, (255, 235, 140), (9, 9), 4)
        self.rect = self.image.get_rect(center=(int(round(x)), int(round(y))))

        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)
        dx = target_x - self.pos_x
        dy = target_y - self.pos_y
        dist = max(1.0, math.hypot(dx, dy))
        self.vel_x = (dx / dist) * speed
        self.vel_y = (dy / dist) * speed
        self.damage = damage
        self.lifetime = 150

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

        self.lifetime -= 1
        if (
            self.lifetime <= 0
            or self.rect.right < 0
            or self.rect.left > map_width
            or self.rect.bottom < 0
            or self.rect.top > map_height
        ):
            self.kill()


class Enemy:
    """
    Enemigo con:
    - 5 estados animados: quieto, caminar, saltar, atacar (o disparar), daño
    - 3 modos de patrullaje: patrulla_ab, patrulla_waypoints, patrulla_fsm
      (si no se indica modo, se elige uno al azar)
    - Rutas cerradas (circuito) o abiertas (ida y vuelta)
    """

    MODO_AB = "patrulla_ab"
    MODO_WAYPOINTS = "patrulla_waypoints"
    MODO_FSM = "patrulla_fsm"
    MODOS = (MODO_AB, MODO_WAYPOINTS, MODO_FSM)

    # Estados de la Máquina de Estados (FSM)
    FSM_QUIETO = "QUIETO"
    FSM_PATRULLAR = "PATRULLAR"
    FSM_ALERTA = "ALERTA"
    FSM_PERSEGUIR = "PERSEGUIR"
    FSM_SALTAR = "SALTAR"
    FSM_ATACAR = "ATACAR"
    FSM_DANO = "DAÑO"

    def __init__(
        self,
        x,
        y,
        tipo_clave="zombi_putrefacto",
        modo_patrulla=None,          # None = modo aleatorio
        ruta=None,
        multiplicador_oleada=1.0,
        rango_deteccion=None,        # None = usa el rango del catálogo
        ruta_cerrada=True,           # True = circuito, False = ida y vuelta
        waypoint_inicial=0,          # punto de la ruta donde empieza
    ):
        self.tipo_clave = tipo_clave
        cfg = CATALOGO_ENEMIGOS[tipo_clave]
        self.nombre = cfg["nombre"]
        self.animaciones = obtener_animaciones_enemigo(tipo_clave)

        self.estado_anim = "quieto"
        self.frame_index = 0.0
        self.image = self.animaciones["quieto"][0]
        self.rect = self.image.get_rect(center=(int(round(x)), int(round(y))))

        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)

        oleada = multiplicador_oleada - 1.0
        self.speed = cfg["velocidad"] * FACTOR_VELOCIDAD * (1.0 + ESCALA_OLEADA_VELOCIDAD * oleada)
        self.max_health = max(1, int(cfg["salud"] * FACTOR_SALUD * (1.0 + ESCALA_OLEADA_SALUD * oleada)))
        self.health = self.max_health
        self.damage = max(1, int(cfg["daño"] * FACTOR_DANO * (1.0 + ESCALA_OLEADA_DANO * oleada)))

        # Rango de detección: si no se especifica, usa el del catálogo.
        # Así los enemigos patrullan en vez de perseguir siempre.
        self.detection_range = rango_deteccion if rango_deteccion else cfg["rango"]
        # Histéresis: una vez que te persigue, te pierde a mayor distancia
        self.rango_perdida = self.detection_range * 1.35
        self.attack_range = cfg["rango_ataque"]
        self.es_distancia = cfg["distancia"]
        self.puntos = cfg["puntos"]
        self.alive = True

        self.direccion = "derecha"
        if modo_patrulla is None:
            modo_patrulla = random.choice(self.MODOS)
        self.modo_patrulla = modo_patrulla

        # Detección de atasco (enemigo pegado a un muro durante la patrulla)
        self._ult_pos_patrulla = (self.pos_x, self.pos_y)
        self._atascado = 0

        # Configurar puntos A <-> B o ruta de Waypoints
        self.ruta = [tuple(p) for p in ruta] if ruta else []
        if self.modo_patrulla == self.MODO_AB:
            if len(self.ruta) >= 2:
                self.punto_a = self.ruta[0]
                self.punto_b = self.ruta[-1]
            else:
                radio = random.randint(90, 170)
                if random.random() < 0.5:   # patrulla horizontal
                    self.punto_a = (self.pos_x - radio, self.pos_y)
                    self.punto_b = (self.pos_x + radio, self.pos_y)
                else:                        # patrulla vertical
                    self.punto_a = (self.pos_x, self.pos_y - radio)
                    self.punto_b = (self.pos_x, self.pos_y + radio)
            self.objetivo_ab = 1  # 0 -> A, 1 -> B
            self.pausa_ab_hasta = 0
        elif len(self.ruta) < 2:
            # Circuito de 4 waypoints de tamaño y orientación aleatorios
            w = random.randint(90, 160)
            h = random.randint(70, 130)
            sx = random.choice((-1, 1))
            sy = random.choice((-1, 1))
            self.ruta = [
                (self.pos_x, self.pos_y),
                (self.pos_x + sx * w, self.pos_y),
                (self.pos_x + sx * w, self.pos_y + sy * h),
                (self.pos_x, self.pos_y + sy * h),
            ]
            ruta_cerrada = True  # el circuito generado aquí siempre es cerrado

        self.ruta_cerrada = ruta_cerrada
        self.waypoint_index = waypoint_inicial % max(1, len(self.ruta))
        self.waypoint_direction = 1
        self.persiguiendo = False

        # Máquina de Estados (FSM)
        self.fsm_estado = self.FSM_PATRULLAR
        self.fsm_timer_hasta = pygame.time.get_ticks() + random.randint(1500, 3000)

        # Salto / embestida
        self.saltando = False
        self.z_altura = 0.0
        self.vel_z = 0.0
        self.salto_vel_x = 0.0
        self.salto_vel_y = 0.0
        self.ultimo_salto_ms = 0

        # Daño y ataque
        self.recibiendo_dano_hasta = 0
        self.atacando_hasta = 0
        self.last_hit_time = 0
        self.hit_cooldown = COOLDOWN_GOLPE_MS
        self.ultimo_disparo_ms = 0
        self.cooldown_disparo_ms = COOLDOWN_DISPARO_MS

    def obtener_hitbox(self):
        return self.rect.inflate(-16, -14)

    def recibir_daño(self, cantidad, knockback_dx=0.0, knockback_dy=0.0):
        if not self.alive:
            return
        self.health = max(0, self.health - cantidad)
        ahora = pygame.time.get_ticks()
        self.recibiendo_dano_hasta = ahora + 260
        self.frame_index = 0.0
        if self.modo_patrulla == self.MODO_FSM:
            self.fsm_estado = self.FSM_DANO
            self.fsm_timer_hasta = ahora + 260

        # Pequeño retroceso seguro
        if knockback_dx != 0 or knockback_dy != 0:
            self.pos_x += knockback_dx * 6
            self.pos_y += knockback_dy * 6
            self.rect.center = (round(self.pos_x), round(self.pos_y))

        if self.health <= 0:
            self.alive = False

    def puede_dañar(self):
        ahora = pygame.time.get_ticks()
        if ahora - self.last_hit_time >= self.hit_cooldown:
            self.last_hit_time = ahora
            self.atacando_hasta = ahora + 340
            self.frame_index = 0.0
            return True
        return False

    def iniciar_salto(self, ndx, ndy, impulso=IMPULSO_SALTO):
        ahora = pygame.time.get_ticks()
        if self.saltando or ahora - self.ultimo_salto_ms < COOLDOWN_SALTO_MS:
            return False
        self.saltando = True
        self.z_altura = 0.1
        self.vel_z = 7.2
        self.salto_vel_x = ndx * self.speed * impulso
        self.salto_vel_y = ndy * self.speed * impulso
        self.ultimo_salto_ms = ahora
        self.frame_index = 0.0
        return True

    def mover(self, ndx, ndy, collision_rects, map_width=1280, map_height=960, velocidad_mult=1.0):
        """Mueve al enemigo aplicando colisiones por separado en X e Y y límites del mapa."""
        paso = self.speed * velocidad_mult

        # Eje X
        self.pos_x += ndx * paso
        self.rect.centerx = round(self.pos_x)
        hb = self.obtener_hitbox()
        if hb.left < 0:
            self.pos_x += -hb.left
        elif hb.right > map_width:
            self.pos_x -= (hb.right - map_width)
        self.rect.centerx = round(self.pos_x)
        hb = self.obtener_hitbox()

        for muro in collision_rects:
            if not self.saltando and hb.colliderect(muro):
                if ndx > 0:
                    self.pos_x -= (hb.right - muro.left)
                elif ndx < 0:
                    self.pos_x += (muro.right - hb.left)
                self.rect.centerx = round(self.pos_x)
                hb = self.obtener_hitbox()

        # Eje Y
        self.pos_y += ndy * paso
        self.rect.centery = round(self.pos_y)
        hb = self.obtener_hitbox()
        if hb.top < 0:
            self.pos_y += -hb.top
        elif hb.bottom > map_height:
            self.pos_y -= (hb.bottom - map_height)
        self.rect.centery = round(self.pos_y)
        hb = self.obtener_hitbox()

        for muro in collision_rects:
            if not self.saltando and hb.colliderect(muro):
                if ndy > 0:
                    self.pos_y -= (hb.bottom - muro.top)
                elif ndy < 0:
                    self.pos_y += (muro.bottom - hb.top)
                self.rect.centery = round(self.pos_y)
                hb = self.obtener_hitbox()

        if ndx < -0.05:
            self.direccion = "izquierda"
        elif ndx > 0.05:
            self.direccion = "derecha"

    def _mover_hacia_punto(self, tx, ty, collision_rects, map_width, map_height, velocidad_mult=1.0):
        dx = tx - self.rect.centerx
        dy = ty - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist <= 1e-3:
            return 0.0
        self.mover(dx / dist, dy / dist, collision_rects, map_width, map_height, velocidad_mult)
        return dist

    def _rango_actual(self, persiguiendo):
        """Histéresis: si ya te persigue, te pierde a mayor distancia."""
        return self.rango_perdida if persiguiendo else self.detection_range

    def _detectar_atasco(self):
        """Devuelve True si lleva varios frames sin avanzar (pegado a un muro)."""
        movido = math.hypot(self.pos_x - self._ult_pos_patrulla[0],
                            self.pos_y - self._ult_pos_patrulla[1])
        self._ult_pos_patrulla = (self.pos_x, self.pos_y)
        self._atascado = self._atascado + 1 if movido < 0.2 else 0
        if self._atascado > 25:
            self._atascado = 0
            return True
        return False

    def _avanzar_waypoint(self):
        """Pasa al siguiente punto: circuito si la ruta es cerrada, ida y vuelta si es abierta."""
        n = len(self.ruta)
        if n < 2:
            return
        if self.ruta_cerrada:
            self.waypoint_index = (self.waypoint_index + 1) % n
            return
        siguiente = self.waypoint_index + self.waypoint_direction
        if siguiente >= n or siguiente < 0:
            self.waypoint_direction *= -1
            siguiente = self.waypoint_index + self.waypoint_direction
        self.waypoint_index = siguiente

    # ------------------------------------------------------------------
    # PATRULLA A <-> B
    # ------------------------------------------------------------------
    def _actualizar_patrulla_ab(self, player_rect, collision_rects, map_width, map_height, ahora):
        dx = player_rect.centerx - self.rect.centerx
        dy = player_rect.centery - self.rect.centery
        dist_jug = math.hypot(dx, dy)

        if self._rango_actual(self.persiguiendo) > dist_jug > 12:
            self.persiguiendo = True
            self._mover_hacia_punto(player_rect.centerx, player_rect.centery, collision_rects, map_width, map_height)
            return True

        self.persiguiendo = False
        if ahora < self.pausa_ab_hasta:
            return False  # Quieto en extremo A o B

        objetivo = self.punto_b if self.objetivo_ab == 1 else self.punto_a
        dist_obj = math.hypot(objetivo[0] - self.rect.centerx, objetivo[1] - self.rect.centery)
        if dist_obj <= max(12.0, self.speed * 2.5) or self._detectar_atasco():
            self.objetivo_ab = 0 if self.objetivo_ab == 1 else 1
            self.pausa_ab_hasta = ahora + 650
            return False

        self._mover_hacia_punto(objetivo[0], objetivo[1], collision_rects, map_width, map_height, 0.85)
        return True

    # ------------------------------------------------------------------
    # PATRULLA POR WAYPOINTS
    # ------------------------------------------------------------------
    def _actualizar_patrulla_waypoints(self, player_rect, collision_rects, map_width, map_height):
        dx = player_rect.centerx - self.rect.centerx
        dy = player_rect.centery - self.rect.centery
        dist_jug = math.hypot(dx, dy)

        if self._rango_actual(self.persiguiendo) > dist_jug > 12:
            self.persiguiendo = True
            if 95 < dist_jug < 165 and random.random() < PROB_SALTO_WAYPOINTS:
                self.iniciar_salto(dx / dist_jug, dy / dist_jug)
            self._mover_hacia_punto(player_rect.centerx, player_rect.centery, collision_rects, map_width, map_height)
            return True

        if self.persiguiendo:
            self.persiguiendo = False
            # Retomar el waypoint más cercano
            self.waypoint_index = min(
                range(len(self.ruta)),
                key=lambda i: math.hypot(self.ruta[i][0] - self.rect.centerx, self.ruta[i][1] - self.rect.centery),
            )

        tx, ty = self.ruta[self.waypoint_index]
        dist_wp = math.hypot(tx - self.rect.centerx, ty - self.rect.centery)
        if dist_wp <= max(12.0, self.speed * 2.5) or self._detectar_atasco():
            self._avanzar_waypoint()
            tx, ty = self.ruta[self.waypoint_index]

        self._mover_hacia_punto(tx, ty, collision_rects, map_width, map_height, 0.90)
        return True

    # ------------------------------------------------------------------
    # PATRULLA CON MÁQUINA DE ESTADOS (FSM)
    # ------------------------------------------------------------------
    def _actualizar_patrulla_fsm(self, player_rect, collision_rects, map_width, map_height, ahora, proyectiles_enemigos):
        dx = player_rect.centerx - self.rect.centerx
        dy = player_rect.centery - self.rect.centery
        dist_jug = math.hypot(dx, dy)

        if ahora < self.recibiendo_dano_hasta:
            self.fsm_estado = self.FSM_DANO
            return False

        # Transiciones de la Máquina de Estados
        if self.saltando:
            self.fsm_estado = self.FSM_SALTAR
            return True

        persiguiendo = self.fsm_estado in (self.FSM_ALERTA, self.FSM_PERSEGUIR, self.FSM_ATACAR)

        if dist_jug <= self.attack_range:
            self.fsm_estado = self.FSM_ATACAR
        elif dist_jug <= self._rango_actual(persiguiendo):
            if self.fsm_estado in (self.FSM_QUIETO, self.FSM_PATRULLAR, self.FSM_DANO):
                self.fsm_estado = self.FSM_ALERTA
                self.fsm_timer_hasta = ahora + TIEMPO_ALERTA_MS
            elif self.fsm_estado == self.FSM_ALERTA and ahora >= self.fsm_timer_hasta:
                self.fsm_estado = self.FSM_PERSEGUIR
            elif self.fsm_estado == self.FSM_ATACAR:
                # Salió del rango de ataque pero sigue dentro del de detección
                self.fsm_estado = self.FSM_PERSEGUIR
        else:
            if self.fsm_estado in (self.FSM_PERSEGUIR, self.FSM_ALERTA, self.FSM_ATACAR):
                self.fsm_estado = self.FSM_PATRULLAR
                self.fsm_timer_hasta = ahora + random.randint(1800, 3200)

        # Acciones por estado FSM
        if self.fsm_estado == self.FSM_QUIETO:
            if ahora >= self.fsm_timer_hasta:
                self.fsm_estado = self.FSM_PATRULLAR
                self.fsm_timer_hasta = ahora + random.randint(2000, 3500)
            return False

        if self.fsm_estado == self.FSM_PATRULLAR:
            if ahora >= self.fsm_timer_hasta:
                self.fsm_estado = self.FSM_QUIETO
                self.fsm_timer_hasta = ahora + random.randint(600, 1200)
                return False
            tx, ty = self.ruta[self.waypoint_index]
            if (
                math.hypot(tx - self.rect.centerx, ty - self.rect.centery) <= max(12.0, self.speed * 2.5)
                or self._detectar_atasco()
            ):
                self._avanzar_waypoint()
                tx, ty = self.ruta[self.waypoint_index]
            self._mover_hacia_punto(tx, ty, collision_rects, map_width, map_height, 0.80)
            return True

        if self.fsm_estado == self.FSM_ALERTA:
            self.direccion = "izquierda" if dx < 0 else "derecha"
            return False

        if self.fsm_estado == self.FSM_PERSEGUIR:
            if not self.es_distancia and 90 < dist_jug < 175 and random.random() < PROB_SALTO_FSM:
                if self.iniciar_salto(dx / max(1.0, dist_jug), dy / max(1.0, dist_jug), impulso=IMPULSO_SALTO_FSM):
                    self.fsm_estado = self.FSM_SALTAR
                    return True
            self._mover_hacia_punto(
                player_rect.centerx, player_rect.centery, collision_rects, map_width, map_height, MULT_PERSECUCION
            )
            return True

        if self.fsm_estado == self.FSM_ATACAR:
            self.direccion = "izquierda" if dx < 0 else "derecha"
            if self.es_distancia:
                if ahora - self.ultimo_disparo_ms >= self.cooldown_disparo_ms:
                    self.ultimo_disparo_ms = ahora
                    self.atacando_hasta = ahora + 380
                    self.frame_index = 0.0
                    if proyectiles_enemigos is not None:
                        proyectiles_enemigos.add(
                            ProyectilEnemigo(
                                self.rect.centerx,
                                self.rect.centery - 6,
                                player_rect.centerx,
                                player_rect.centery,
                                damage=self.damage,
                            )
                        )
                return False
            else:
                if dist_jug > 22:
                    self._mover_hacia_punto(
                        player_rect.centerx, player_rect.centery, collision_rects, map_width, map_height, 1.0
                    )
                    return True
                return False

        return False

    def _actualizar_salto(self, collision_rects, map_width, map_height):
        if not self.saltando:
            return
        self.z_altura += self.vel_z
        self.vel_z -= 0.55
        self.mover(
            self.salto_vel_x / max(0.1, self.speed),
            self.salto_vel_y / max(0.1, self.speed),
            collision_rects,
            map_width,
            map_height,
            velocidad_mult=1.0,
        )
        if self.z_altura <= 0:
            self.z_altura = 0.0
            self.vel_z = 0.0
            self.saltando = False
            # Evitar quedar atascado dentro de un muro al aterrizar
            hb = self.obtener_hitbox()
            for muro in collision_rects:
                if hb.colliderect(muro):
                    if hb.centerx < muro.centerx:
                        self.pos_x -= (hb.right - muro.left)
                    else:
                        self.pos_x += (muro.right - hb.left)
                    self.rect.center = (round(self.pos_x), round(self.pos_y))
                    hb = self.obtener_hitbox()

    def actualizar_animacion(self, en_movimiento):
        if not self.alive:
            return

        ahora = pygame.time.get_ticks()
        if ahora < self.recibiendo_dano_hasta:
            nuevo_estado = "daño"
            vel = 0.30
        elif ahora < self.atacando_hasta:
            nuevo_estado = "atacar"
            vel = 0.28
        elif self.saltando:
            nuevo_estado = "saltar"
            vel = 0.24
        elif en_movimiento:
            nuevo_estado = "caminar"
            vel = 0.22
        else:
            nuevo_estado = "quieto"
            vel = 0.12

        if nuevo_estado != self.estado_anim:
            self.estado_anim = nuevo_estado
            self.frame_index = 0.0

        frames = self.animaciones[self.estado_anim]
        self.frame_index = (self.frame_index + vel) % len(frames)
        frame = frames[int(self.frame_index)]

        if self.direccion == "izquierda":
            self.image = pygame.transform.flip(frame, True, False)
        else:
            self.image = frame

    def dibujar(self, superficie, camera_x, camera_y, zoom, font_tag=None):
        if not self.alive:
            return

        # Sombra en suelo
        escala_sombra = max(0.45, 1.0 - self.z_altura / 55.0)
        sw = max(6, int(self.rect.width * 0.55 * escala_sombra * zoom))
        sh = max(4, int(14 * escala_sombra * zoom))
        sx_c = (self.rect.centerx - camera_x) * zoom
        sy_b = (self.rect.bottom - 4 - camera_y) * zoom
        sombra = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 105), sombra.get_rect())
        superficie.blit(sombra, (sx_c - sw // 2, sy_b - sh // 2))

        sx = (self.rect.x - camera_x) * zoom
        sy = (self.rect.y - self.z_altura - camera_y) * zoom
        superficie.blit(
            pygame.transform.scale(
                self.image,
                (int(self.rect.width * zoom), int(self.rect.height * zoom)),
            ),
            (sx, sy),
        )

        self.dibujar_barra_vida(superficie, camera_x, camera_y, zoom, font_tag)

    def dibujar_barra_vida(self, superficie, camera_x, camera_y, zoom, font_tag=None):
        if not self.alive:
            return

        bar_width = 48
        bar_height = 6
        x = (self.rect.centerx - camera_x) * zoom - bar_width // 2
        y = (self.rect.top - self.z_altura - camera_y) * zoom - 12

        pygame.draw.rect(superficie, (170, 35, 35), (x, y, bar_width, bar_height))
        vida_actual = (self.health / max(1, self.max_health)) * bar_width
        pygame.draw.rect(superficie, (45, 205, 55), (x, y, vida_actual, bar_height))
        pygame.draw.rect(superficie, (20, 20, 20), (x, y, bar_width, bar_height), 1)

    def actualizar(
        self,
        player_rect,
        collision_rects,
        map_width=1280,
        map_height=960,
        proyectiles_enemigos=None,
        otros_enemigos=None,
    ):
        if not self.alive:
            return

        ahora = pygame.time.get_ticks()
        en_movimiento = False

        if self.saltando:
            self._actualizar_salto(collision_rects, map_width, map_height)
            en_movimiento = True
        elif ahora < self.recibiendo_dano_hasta:
            en_movimiento = False
        elif self.modo_patrulla == self.MODO_AB:
            en_movimiento = self._actualizar_patrulla_ab(player_rect, collision_rects, map_width, map_height, ahora)
        elif self.modo_patrulla == self.MODO_WAYPOINTS:
            en_movimiento = self._actualizar_patrulla_waypoints(player_rect, collision_rects, map_width, map_height)
        else:
            en_movimiento = self._actualizar_patrulla_fsm(
                player_rect, collision_rects, map_width, map_height, ahora, proyectiles_enemigos
            )

        # Separación suave entre enemigos para evitar apilamiento total
        if otros_enemigos:
            for otro in otros_enemigos:
                if otro is self or not otro.alive:
                    continue
                dx = self.pos_x - otro.pos_x
                dy = self.pos_y - otro.pos_y
                dist = math.hypot(dx, dy)
                if 0 < dist < 28:
                    self.mover(dx / dist, dy / dist, collision_rects, map_width, map_height, velocidad_mult=0.25)

        self.actualizar_animacion(en_movimiento)
