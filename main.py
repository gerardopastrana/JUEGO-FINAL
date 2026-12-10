import math
import os
import random
import pygame
from pytmx.util_pygame import load_pygame

import constantes as const
from audio import AudioManager
from configuracion import ACCIONES_ORDEN, Configuracion
from enemy import Enemy
from estado_global import EstadoGlobal
from inventario import Inventario
from items import ObjetoRecolectable, PortalNivel
from player import Player
from tutorial import TutorialInteractivo
from ui import UIManager
from weapons import Bullet, Weapon


def asegurar_tilesets_mapas():
    """Genera texturas de respaldo 1672x941 solo si faltan los PNG de day1..day4."""
    base = "assets/tiles"
    especificaciones = [
        ("Campo de batalla en ruinas WWII.png", (76, 68, 54), (58, 50, 40), (96, 86, 68)),
        ("Cementerio bélico bajo la luna.png", (42, 48, 62), (28, 34, 48), (64, 74, 92)),
        ("zobies.png", (128, 114, 84), (96, 86, 66), (72, 102, 120)),
        ("Trinchera entre niebla tóxica.png", (52, 68, 52), (38, 50, 38), (82, 118, 72)),
        
    ]
    for nombre, col_base, col_osc, col_det in especificaciones:
        ruta = os.path.join(base, nombre)
        if os.path.exists(ruta):
            continue
        surf = pygame.Surface((1672, 941))
        surf.fill(col_base)
        rng = random.Random(nombre)
        # Franja de suelo / cráteres / tablones de trinchera
        for _ in range(180):
            cx = rng.randint(0, 1672)
            cy = rng.randint(0, 941)
            r = rng.randint(12, 48)
            pygame.draw.circle(surf, col_osc, (cx, cy), r)
            pygame.draw.circle(surf, col_det, (cx, cy), max(4, r // 2), 2)
        for y in range(0, 941, 64):
            pygame.draw.line(surf, col_osc, (0, y), (1672, y), 2)
        for x in range(0, 1672, 96):
            pygame.draw.line(surf, col_osc, (x, 0), (x, 941), 1)
        pygame.image.save(surf, ruta)


def _punto_en_poligono(x, y, poly):
    dentro = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            dentro = not dentro
        j = i
    return dentro


def _poligono_a_rects(puntos, celda=18):
    """Convierte un polígono de Tiled en rectángulos ajustados para colisiones precisas."""
    xs = [p[0] for p in puntos]
    ys = [p[1] for p in puntos]
    min_x, max_x = int(min(xs)), int(max(xs))
    min_y, max_y = int(min(ys)), int(max(ys))
    rects = []
    for x in range(min_x, max_x + 1, celda):
        for y in range(min_y, max_y + 1, celda):
            cx = x + celda * 0.5
            cy = y + celda * 0.5
            if _punto_en_poligono(cx, cy, puntos):
                rects.append(pygame.Rect(x, y, celda, celda))
    if not rects and max_x > min_x and max_y > min_y:
        rects.append(pygame.Rect(min_x, min_y, max(8, max_x - min_x), max(8, max_y - min_y)))
    return rects


def extraer_datos_mapa(tmx):
    """Extrae rectángulos y polígonos de colisión, además de rutas, desde las capas del .tmx."""
    colisiones = []
    rutas = []

    for layer in tmx.layers:
        nombre = getattr(layer, "name", "").lower()
        if "collision" in nombre or "colision" in nombre:
            for obj in layer:
                if hasattr(obj, "points") and obj.points and len(obj.points) >= 3:
                    pts = [(float(p[0]), float(p[1])) for p in obj.points]
                    colisiones.extend(_poligono_a_rects(pts))
                elif hasattr(obj, "width") and hasattr(obj, "height") and obj.width > 0 and obj.height > 0:
                    colisiones.append(pygame.Rect(obj.x, obj.y, obj.width, obj.height))
        elif "ruta" in nombre or "route" in nombre or "path" in nombre:
            for obj in layer:
                if hasattr(obj, "points") and obj.points and len(obj.points) > 1:
                    rutas.append([(float(p[0]), float(p[1])) for p in obj.points])

    if not colisiones:
        for obj in tmx.objects:
            if hasattr(obj, "points") and obj.points and len(obj.points) >= 3:
                pts = [(float(p[0]), float(p[1])) for p in obj.points]
                colisiones.extend(_poligono_a_rects(pts))
            elif hasattr(obj, "width") and hasattr(obj, "height") and obj.width > 0 and obj.height > 0:
                colisiones.append(pygame.Rect(obj.x, obj.y, obj.width, obj.height))

    return colisiones, rutas


def punto_libre(x, y, collision_rects, radio=22):
    rect = pygame.Rect(x - radio, y - radio, radio * 2, radio * 2)
    return not any(rect.colliderect(m) for m in collision_rects)


def buscar_posicion_libre(
    collision_rects,
    area_rect,
    preferido=None,
    evitar_punto=None,
    dist_min=100,
    radio=22,
):
    if preferido and area_rect.collidepoint(preferido) and punto_libre(preferido[0], preferido[1], collision_rects, radio):
        if not evitar_punto or math.hypot(preferido[0] - evitar_punto[0], preferido[1] - evitar_punto[1]) >= dist_min:
            return preferido

    x0 = area_rect.left + radio + 6
    x1 = max(x0 + 10, area_rect.right - radio - 6)
    y0 = area_rect.top + radio + 6
    y1 = max(y0 + 10, area_rect.bottom - radio - 6)

    for _ in range(140):
        x = random.randint(x0, x1)
        y = random.randint(y0, y1)
        if not punto_libre(x, y, collision_rects, radio):
            continue
        if evitar_punto and math.hypot(x - evitar_punto[0], y - evitar_punto[1]) < dist_min:
            continue
        return (x, y)

    # Segundo intento sin restricción de distancia mínima
    for _ in range(80):
        x = random.randint(x0, x1)
        y = random.randint(y0, y1)
        if punto_libre(x, y, collision_rects, radio):
            return (x, y)

    return area_rect.center


class JuegoSupervivencia:
    """Controlador principal del juego de supervivencia en trinchera por oleadas (5 niveles)."""

    def __init__(self):
        pygame.init()
        asegurar_tilesets_mapas()

        self.config = Configuracion()
        self.window = None
        self.aplicar_pantalla()
        pygame.display.set_caption("Bastión de Oleadas - Defensa en Trinchera (5 Niveles)")
        self.reloj = pygame.time.Clock()

        self.audio = AudioManager()
        self.audio.aplicar_configuracion(self.config)

        self.estado = EstadoGlobal(total_niveles=len(const.NIVELES_CONFIG))
        self.inventario = Inventario()
        self.tutorial = TutorialInteractivo()
        self.ui = UIManager()

        self.pantalla = "INICIO"  # INICIO, JUGANDO, PAUSA, INVENTARIO, CONFIG, GAME_OVER, VICTORIA
        self.pantalla_retorno_cfg = "INICIO"
        self.mostrar_controles = False

        self.cfg_cursor = 0
        self.cfg_submodo_controles = False
        self.cfg_esperando_tecla = None

        self.player = Player(180, 320)
        self.arma = Weapon(escala=(40, 20))
        self.bullets = pygame.sprite.Group()
        self.proyectiles_enemigos = pygame.sprite.Group()

        self.tmx_data = None
        self.map_width = 960
        self.map_height = 640
        self.trinchera_rect = pygame.Rect(24, 30, 300, 580)
        self.collision_rects = []
        self.rutas_actuales = []
        self.spawn_jugador = (160, 320)

        self.enemigos = []
        self.objetos = []
        self.portal = None
        self.llave_generada_nivel = False

        self.nivel_idx = 0
        self.oleada_idx = 0
        self.esperando_oleada_hasta = 0
        self.banner_titulo = ""
        self.banner_subtitulo = ""
        self.banner_hasta = 0

        self.mostrar_arma = False
        self.tiempo_arma = 0
        self.mouse_presionado = False
        self.ultimo_disparo = 0
        self.ultimo_paso = 0
        self.CADENCIA_NORMAL = 240
        self.CADENCIA_METRALLA = 90

        self.mover_izq = self.mover_der = self.mover_arr = self.mover_aba = False
        self.proximo_spawn_item = 0

        self.camera_x = 0.0
        self.camera_y = 0.0
        self.zoom = 0.95
        self.color_fondo = (20, 26, 34)

    def aplicar_pantalla(self):
        res = self.config.obtener_resolucion()
        flags = pygame.FULLSCREEN if self.config.pantalla_completa else 0
        self.window = pygame.display.set_mode(res, flags)

    def iniciar_nueva_partida(self):
        params = self.config.obtener_params_dificultad()
        self.estado.reiniciar(
            vidas_iniciales=params["vidas"],
            puntaje_mult=params["puntaje_mult"],
            dificultad=self.config.dificultad,
        )
        self.inventario.reiniciar()
        self.tutorial.reiniciar()
        self.mover_izq = self.mover_der = self.mover_arr = self.mover_aba = False
        self.mouse_presionado = False
        self.cargar_nivel(0)
        self.pantalla = "JUGANDO"

    def cargar_nivel(self, idx):
        self.nivel_idx = idx
        cfg = const.NIVELES_CONFIG[idx]
        self.estado.nivel_actual = cfg["numero"]
        self.estado.nombre_nivel = cfg["nombre"]
        self.estado.tiempo_nivel_ms = 0
        self.estado.enemigos_eliminados_nivel = 0
        self.estado.total_oleadas = len(cfg["oleadas"])
        self.oleada_idx = 0
        self.estado.oleada_actual = 1

        self.tmx_data = load_pygame(cfg["mapa"])
        self.map_width = self.tmx_data.width * self.tmx_data.tilewidth
        self.map_height = self.tmx_data.height * self.tmx_data.tileheight
        self.collision_rects, self.rutas_actuales = extraer_datos_mapa(self.tmx_data)

        self.trinchera_rect = pygame.Rect(*cfg["trinchera"])
        self.zoom = 0.78 if self.map_width >= 1200 else 0.96

        preferido = (self.trinchera_rect.centerx, self.trinchera_rect.centery)
        self.spawn_jugador = buscar_posicion_libre(
            self.collision_rects,
            self.trinchera_rect,
            preferido=preferido,
            dist_min=0,
        )
        self.player.posicionar(*self.spawn_jugador)
        self.player.establecer_invulnerable(1500)

        # El portal aparece dentro de la trinchera al despejar las oleadas
        pos_portal = buscar_posicion_libre(
            self.collision_rects,
            self.trinchera_rect,
            evitar_punto=self.spawn_jugador,
            dist_min=110,
            radio=28,
        )
        self.portal = PortalNivel(*pos_portal)
        self.llave_generada_nivel = False

        self.bullets.empty()
        self.proyectiles_enemigos.empty()
        self.objetos.clear()
        self.enemigos.clear()

        self._generar_suministro_inicial()
        self._iniciar_oleada(0)

        ahora = pygame.time.get_ticks()
        self.proximo_spawn_item = ahora + 8500
        self.esperando_oleada_hasta = 0
        self.banner_titulo = f"NIVEL {cfg['numero']}: {cfg['nombre'].upper()}"
        self.banner_subtitulo = f"Defiende la trinchera • {len(cfg['oleadas'])} oleadas aproximándose"
        self.banner_hasta = ahora + 3000

        self.audio.reproducir_musica_nivel(cfg["musica"])

    def _generar_suministro_inicial(self):
        for tipo in ["municion", "botiquin"]:
            px, py = buscar_posicion_libre(
                self.collision_rects,
                self.trinchera_rect,
                evitar_punto=self.spawn_jugador,
                dist_min=70,
            )
            self.objetos.append(ObjetoRecolectable(px, py, tipo))

        if not self.estado.metralla_obtenida:
            mx, my = buscar_posicion_libre(
                self.collision_rects,
                self.trinchera_rect,
                evitar_punto=self.spawn_jugador,
                dist_min=90,
            )
            self.objetos.append(ObjetoRecolectable(mx, my, "metralla", duracion_ms=45000))

    def _calcular_enemigos_restantes_nivel(self):
        cfg = const.NIVELES_CONFIG[self.nivel_idx]
        pendientes_oleadas = sum(o["cantidad"] for o in cfg["oleadas"][self.oleada_idx + 1 :])
        vivos = sum(1 for e in self.enemigos if e.alive)
        return vivos + pendientes_oleadas

    def _iniciar_oleada(self, oleada_idx):
        self.oleada_idx = oleada_idx
        self.estado.oleada_actual = oleada_idx + 1
        cfg_nivel = const.NIVELES_CONFIG[self.nivel_idx]
        cfg_oleada = cfg_nivel["oleadas"][oleada_idx]
        params_dif = self.config.obtener_params_dificultad()

        # Área de despliegue en el lado opuesto del campo de batalla (fuera de la trinchera)
        campo_spawn = pygame.Rect(
            min(self.map_width - 140, self.trinchera_rect.right + 160),
            36,
            max(100, self.map_width - min(self.map_width - 140, self.trinchera_rect.right + 160) - 36),
            max(120, self.map_height - 72),
        )

        modos = [Enemy.MODO_AB, Enemy.MODO_WAYPOINTS, Enemy.MODO_FSM]
        mult = (1.0 + (self.nivel_idx * 0.14) + (oleada_idx * 0.10)) * params_dif["enemigo_hp"]

        self.enemigos = []
        for i in range(cfg_oleada["cantidad"]):
            tipo = cfg_oleada["tipos"][i % len(cfg_oleada["tipos"])]
            modo = modos[i % len(modos)]

            ex, ey = buscar_posicion_libre(
                self.collision_rects,
                campo_spawn,
                evitar_punto=self.player.rect.center,
                dist_min=260,
                radio=24,
            )

            # Rutas de aproximación hacia la trinchera según el tipo de patrullaje
            ty_trinchera = random.randint(self.trinchera_rect.top + 40, self.trinchera_rect.bottom - 40)
            tx_borde = self.trinchera_rect.right + 12
            if modo == Enemy.MODO_AB:
                ruta = [(ex, ey), (tx_borde, ty_trinchera)]
            else:
                mid_x = (ex + tx_borde) // 2
                mid_y = max(50, min(self.map_height - 50, (ey + ty_trinchera) // 2 + random.randint(-70, 70)))
                ruta = [(ex, ey), (mid_x, mid_y), (tx_borde, ty_trinchera)]

            enemigo = Enemy(
                ex,
                ey,
                tipo_clave=tipo,
                modo_patrulla=modo,
                ruta=ruta,
                multiplicador_oleada=mult,
            )
            enemigo.speed *= params_dif["enemigo_vel"]
            enemigo.damage = max(4, int(enemigo.damage * params_dif["enemigo_dano"]))
            self.enemigos.append(enemigo)

        self.estado.enemigos_restantes = self._calcular_enemigos_restantes_nivel()

    def _disparar(self):
        if not self.estado.gastar_municion():
            return
        self.arma.update(self.player, self.camera_x, self.camera_y, self.zoom)
        dano_bala = 50 if self.estado.tiene_powerup("furia") else 25
        self.bullets.add(Bullet(self.arma.forma.centerx, self.arma.forma.centery, self.arma.angle, damage=dano_bala))
        self.player.animar_disparo()
        self.mostrar_arma = True
        self.tiempo_arma = 18
        self.audio.reproducir("disparo")
        self.ultimo_disparo = pygame.time.get_ticks()
        self.tutorial.registrar_accion("atacar")

    def _soltar_drop_enemigo(self, enemigo, es_ultimo_del_nivel=False):
        dx, dy = enemigo.rect.centerx, enemigo.rect.centery
        if not punto_libre(dx, dy, self.collision_rects, radio=16):
            dx, dy = buscar_posicion_libre(
                self.collision_rects,
                pygame.Rect(0, 0, self.map_width, self.map_height),
                evitar_punto=self.player.rect.center,
                dist_min=40,
            )
        if es_ultimo_del_nivel and not self.llave_generada_nivel:
            self.objetos.append(ObjetoRecolectable(dx, dy, "llave"))
            self.llave_generada_nivel = True
            self.estado.agregar_notificacion("¡Cayó la Llave del Portal!", (255, 225, 80))
            return

        r = random.random()
        if r < 0.30:
            tipo = "municion"
        elif r < 0.48:
            tipo = "botiquin"
        elif r < 0.62:
            tipo = random.choice(["power_furia", "power_velocidad", "power_escudo"])
        else:
            return
        self.objetos.append(ObjetoRecolectable(dx, dy, tipo))

    def _procesar_muerte_enemigo(self, enemigo):
        self.enemigos.remove(enemigo)
        self.estado.registrar_enemigo_eliminado(enemigo.puntos)
        self.estado.enemigos_restantes = self._calcular_enemigos_restantes_nivel()
        es_ultimo = (
            self.oleada_idx == len(const.NIVELES_CONFIG[self.nivel_idx]["oleadas"]) - 1
            and len(self.enemigos) == 0
        )
        self._soltar_drop_enemigo(enemigo, es_ultimo_del_nivel=es_ultimo)

    def _recoger_objeto(self, obj):
        t = obj.tipo
        self.estado.objetos_recolectados += 1
        self.estado.puntaje += 50

        if t == "metralla":
            self.estado.metralla_obtenida = True
            self.estado.arma_actual = "metralla"
            self.estado.municion_metralla = min(self.estado.municion_metralla + 60, self.estado.municion_metralla_max)
            self.audio.reproducir("nivel_up")
            self.estado.agregar_notificacion("¡Metralla desbloqueada!", (110, 255, 175))
            return

        if t == "municion":
            self.estado.municion_pistola = min(self.estado.municion_pistola + 15, self.estado.municion_pistola_max)
            if self.estado.metralla_obtenida:
                self.estado.municion_metralla = min(self.estado.municion_metralla + 25, self.estado.municion_metralla_max)
            ok, _ = self.inventario.agregar("municion", 1)
            self.audio.reproducir("recoleccion")
            self.estado.agregar_notificacion(
                "+Munición y Caja guardada en Inventario" if ok else "+Munición recolectada",
                (255, 230, 110),
            )
            return

        ok, msg = self.inventario.agregar(t, 1)
        if t == "llave":
            self.estado.llaves = self.inventario.contar("llave")
            self.audio.reproducir("llave")
            self.estado.agregar_notificacion("¡Llave guardada en Inventario!", (255, 220, 70))
        elif ok:
            self.estado.botiquines = self.inventario.contar("botiquin")
            self.audio.reproducir("recoleccion")
            self.estado.agregar_notificacion(msg, (120, 255, 165))
        else:
            if t == "botiquin":
                self.estado.salud = min(self.estado.salud_max, self.estado.salud + 35)
                self.estado.agregar_notificacion("Inventario lleno: Botiquín aplicado (+35)", (120, 255, 165))
            elif t.startswith("power_"):
                self.estado.activar_powerup(t.replace("power_", ""), 12000)
                self.estado.agregar_notificacion("Inventario lleno: Power-up activado", (255, 190, 90))
            self.audio.reproducir("recoleccion")

    def _aplicar_dano_al_jugador(self, cantidad):
        if self.player.esta_invulnerable() or self.pantalla != "JUGANDO":
            return
        if self.player.cubriendo:
            cantidad = max(2, int(cantidad * 0.30))
            self.audio.reproducir("escudo")
        else:
            self.audio.reproducir("golpe")

        self.estado.registrar_dano_jugador(cantidad)
        self.player.activar_dano(850)

        if self.estado.salud <= 0:
            reaparece = self.estado.registrar_muerte_jugador()
            self.inventario.perder_al_morir(self.estado)
            self.estado.botiquines = self.inventario.contar("botiquin")
            self.audio.reproducir("muerte")
            if reaparece:
                self.player.posicionar(*self.spawn_jugador)
                self.player.establecer_invulnerable(2400)
                self.proyectiles_enemigos.empty()
                ahora = pygame.time.get_ticks()
                self.banner_titulo = "¡HAS CAÍDO!"
                self.banner_subtitulo = f"Reapareciendo en la trinchera... Vidas: {self.estado.vidas}"
                self.banner_hasta = ahora + 2200
            else:
                self.pantalla = "GAME_OVER"
                self.audio.detener("pasos")
                self.audio.detener_musica()
                self.audio.reproducir("game_over")

    def _abrir_config(self, retorno):
        self.pantalla_retorno_cfg = retorno
        self.pantalla = "CONFIG"
        self.cfg_cursor = 0
        self.cfg_submodo_controles = False
        self.cfg_esperando_tecla = None
        self.audio.detener("pasos")

    def _manejar_eventos_config(self, event):
        if self.cfg_esperando_tecla is not None:
            if event.type == pygame.KEYDOWN:
                if event.key != pygame.K_ESCAPE:
                    self.config.asignar_tecla(self.cfg_esperando_tecla, event.key)
                    self.config.guardar()
                self.cfg_esperando_tecla = None
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.cfg_submodo_controles:
                    self.cfg_submodo_controles = False
                    self.cfg_cursor = 6
                else:
                    self.config.guardar()
                    self.pantalla = self.pantalla_retorno_cfg
                    if self.pantalla == "JUGANDO":
                        self.audio.reanudar_musica()
                return

            if not self.cfg_submodo_controles:
                total = 8
                if event.key == pygame.K_UP:
                    self.cfg_cursor = (self.cfg_cursor - 1) % total
                elif event.key == pygame.K_DOWN:
                    self.cfg_cursor = (self.cfg_cursor + 1) % total
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    delta = -1 if event.key == pygame.K_LEFT else 1
                    self._ajustar_opcion_config(self.cfg_cursor, delta)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.cfg_cursor == 6:
                        self.cfg_submodo_controles = True
                        self.cfg_cursor = 0
                    elif self.cfg_cursor == 7:
                        self.config.volumen_musica = 0.45
                        self.config.volumen_sfx = 0.85
                        self.config.resolucion_idx = 0
                        self.config.pantalla_completa = False
                        self.config.dificultad = "Normal"
                        self.config.tutorial_activo = True
                        self.config.restablecer_controles()
                        self.audio.aplicar_configuracion(self.config)
                        self.aplicar_pantalla()
                        self.config.guardar()
                    else:
                        self._ajustar_opcion_config(self.cfg_cursor, 1)
            else:
                total = len(ACCIONES_ORDEN) + 1
                if event.key == pygame.K_UP:
                    self.cfg_cursor = (self.cfg_cursor - 1) % total
                elif event.key == pygame.K_DOWN:
                    self.cfg_cursor = (self.cfg_cursor + 1) % total
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.cfg_cursor == len(ACCIONES_ORDEN):
                        self.config.restablecer_controles()
                        self.config.guardar()
                    else:
                        self.cfg_esperando_tecla = ACCIONES_ORDEN[self.cfg_cursor][0]

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.ui.cfg_btn_volver and self.ui.cfg_btn_volver.collidepoint(pos):
                if self.cfg_submodo_controles:
                    self.cfg_submodo_controles = False
                    self.cfg_cursor = 6
                else:
                    self.config.guardar()
                    self.pantalla = self.pantalla_retorno_cfg
                return
            for idx, r in enumerate(self.ui.cfg_row_rects):
                if r.collidepoint(pos):
                    self.cfg_cursor = idx
                    if not self.cfg_submodo_controles:
                        if idx == 6:
                            self.cfg_submodo_controles = True
                            self.cfg_cursor = 0
                        elif idx in (0, 1):
                            bar_x = r.right - 220
                            frac = max(0.0, min(1.0, (pos[0] - bar_x) / 135.0))
                            if idx == 0:
                                self.config.volumen_musica = round(frac, 2)
                            else:
                                self.config.volumen_sfx = round(frac, 2)
                            self.audio.aplicar_configuracion(self.config)
                            self.config.guardar()
                        else:
                            self._ajustar_opcion_config(idx, 1)
                    else:
                        if idx == len(ACCIONES_ORDEN):
                            self.config.restablecer_controles()
                            self.config.guardar()
                        else:
                            self.cfg_esperando_tecla = ACCIONES_ORDEN[idx][0]
                    break

    def _ajustar_opcion_config(self, idx, delta):
        if idx == 0:
            self.config.volumen_musica = round(max(0.0, min(1.0, self.config.volumen_musica + 0.1 * delta)), 2)
            self.audio.aplicar_configuracion(self.config)
        elif idx == 1:
            self.config.volumen_sfx = round(max(0.0, min(1.0, self.config.volumen_sfx + 0.1 * delta)), 2)
            self.audio.aplicar_configuracion(self.config)
            self.audio.reproducir("recoleccion")
        elif idx == 2:
            self.config.cambiar_resolucion(delta)
            self.aplicar_pantalla()
        elif idx == 3:
            self.config.pantalla_completa = not self.config.pantalla_completa
            self.aplicar_pantalla()
        elif idx == 4:
            self.config.cambiar_dificultad(delta)
        elif idx == 5:
            self.config.tutorial_activo = not self.config.tutorial_activo
        self.config.guardar()

    def _manejar_eventos_inventario(self, event):
        tecla_inv = self.config.tecla_de("inventario")
        if event.type == pygame.KEYDOWN:
            if event.key in (tecla_inv, pygame.K_ESCAPE):
                self.pantalla = "JUGANDO"
                return
            if event.key == pygame.K_LEFT:
                self.inventario.mover_seleccion(-1, 0)
            elif event.key == pygame.K_RIGHT:
                self.inventario.mover_seleccion(1, 0)
            elif event.key == pygame.K_UP:
                self.inventario.mover_seleccion(0, -1)
            elif event.key == pygame.K_DOWN:
                self.inventario.mover_seleccion(0, 1)
            elif pygame.K_1 <= event.key <= pygame.K_8:
                self.inventario.seleccion_idx = event.key - pygame.K_1
            elif event.key in (pygame.K_RETURN, pygame.K_u):
                self.inventario.usar_seleccionado(self.estado, self.player, self.audio)
                self.estado.botiquines = self.inventario.contar("botiquin")
            elif event.key in (pygame.K_x, pygame.K_DELETE):
                self.inventario.descartar_seleccionado(self.estado)
                self.estado.botiquines = self.inventario.contar("botiquin")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for idx, r in enumerate(self.ui.inv_slot_rects):
                if r.collidepoint(pos):
                    self.inventario.seleccion_idx = idx
                    return
            if self.ui.inv_btn_usar and self.ui.inv_btn_usar.collidepoint(pos):
                self.inventario.usar_seleccionado(self.estado, self.player, self.audio)
                self.estado.botiquines = self.inventario.contar("botiquin")
            elif self.ui.inv_btn_descartar and self.ui.inv_btn_descartar.collidepoint(pos):
                self.inventario.descartar_seleccionado(self.estado)
                self.estado.botiquines = self.inventario.contar("botiquin")
            elif self.ui.inv_btn_cerrar and self.ui.inv_btn_cerrar.collidepoint(pos):
                self.pantalla = "JUGANDO"

    def _manejar_eventos(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if self.pantalla == "CONFIG":
                self._manejar_eventos_config(event)
                continue

            if self.pantalla == "INVENTARIO":
                self._manejar_eventos_inventario(event)
                continue

            if self.pantalla == "INICIO":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.iniciar_nueva_partida()
                    elif event.key == pygame.K_c:
                        self.mostrar_controles = not self.mostrar_controles
                    elif event.key == pygame.K_o:
                        self._abrir_config("INICIO")
                    elif event.key == pygame.K_ESCAPE:
                        return False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    btns = self.ui.inicio_btns
                    if btns.get("jugar") and btns["jugar"].collidepoint(event.pos):
                        self.iniciar_nueva_partida()
                    elif btns.get("config") and btns["config"].collidepoint(event.pos):
                        self._abrir_config("INICIO")
                    elif btns.get("controles") and btns["controles"].collidepoint(event.pos):
                        self.mostrar_controles = not self.mostrar_controles
                    elif btns.get("salir") and btns["salir"].collidepoint(event.pos):
                        return False
                continue

            if self.pantalla in ("GAME_OVER", "VICTORIA"):
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_r, pygame.K_RETURN):
                        self.iniciar_nueva_partida()
                    elif event.key == pygame.K_m:
                        self.pantalla = "INICIO"
                    elif event.key == pygame.K_ESCAPE:
                        return False
                continue

            if event.type == pygame.KEYDOWN:
                k_pausa = self.config.tecla_de("pausa")
                if event.key in (k_pausa, pygame.K_ESCAPE):
                    if self.pantalla == "JUGANDO":
                        self.pantalla = "PAUSA"
                        self.audio.detener("pasos")
                        self.audio.pausar_musica()
                    elif self.pantalla == "PAUSA":
                        self.pantalla = "JUGANDO"
                        self.audio.reanudar_musica()
                    continue

                if self.pantalla == "PAUSA":
                    if event.key == pygame.K_r:
                        self.iniciar_nueva_partida()
                    elif event.key == pygame.K_o:
                        self._abrir_config("PAUSA")
                    elif event.key == pygame.K_q:
                        self.audio.detener_musica()
                        self.pantalla = "INICIO"
                    continue

                if event.key == pygame.K_o:
                    self._abrir_config("JUGANDO")
                    continue

                if event.key == self.config.tecla_de("inventario"):
                    self.pantalla = "INVENTARIO"
                    self.audio.detener("pasos")
                    self.tutorial.registrar_accion("inventario")
                    continue

                if event.key in (pygame.K_LEFT, self.config.tecla_de("izquierda")):
                    self.mover_izq = True
                if event.key in (pygame.K_RIGHT, self.config.tecla_de("derecha")):
                    self.mover_der = True
                if event.key in (pygame.K_UP, self.config.tecla_de("arriba")):
                    self.mover_arr = True
                if event.key in (pygame.K_DOWN, self.config.tecla_de("abajo")):
                    self.mover_aba = True

                if event.key == self.config.tecla_de("saltar"):
                    if self.player.saltar():
                        self.audio.reproducir("salto")
                        self.tutorial.registrar_accion("saltar")
                if event.key == self.config.tecla_de("escudo"):
                    self.player.cubrir()
                    self.audio.reproducir("escudo")
                    self.tutorial.registrar_accion("escudo")
                if event.key == self.config.tecla_de("hacha"):
                    if self.player.atacar_hacha():
                        self.audio.reproducir("hacha")
                        self.tutorial.registrar_accion("atacar")
                if event.key == self.config.tecla_de("espada"):
                    if self.player.atacar_espada():
                        self.audio.reproducir("espada")
                        self.tutorial.registrar_accion("atacar")
                if event.key == self.config.tecla_de("curar"):
                    if self.inventario.contar("botiquin") > 0 and self.estado.salud < self.estado.salud_max:
                        self.inventario.consumir_tipo("botiquin", 1)
                        self.estado.botiquines = self.inventario.contar("botiquin")
                        self.estado.salud = min(self.estado.salud_max, self.estado.salud + 40)
                        self.player.curar()
                        self.audio.reproducir("curar")
                        self.estado.agregar_notificacion("Botiquín usado (+40 Salud)", (120, 255, 150))
                        self.tutorial.registrar_accion("inventario")
                if event.key == self.config.tecla_de("cambiar_arma"):
                    if self.estado.arma_actual == "normal" and self.estado.metralla_obtenida:
                        self.estado.arma_actual = "metralla"
                    else:
                        self.estado.arma_actual = "normal"

            if event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, self.config.tecla_de("izquierda")):
                    self.mover_izq = False
                if event.key in (pygame.K_RIGHT, self.config.tecla_de("derecha")):
                    self.mover_der = False
                if event.key in (pygame.K_UP, self.config.tecla_de("arriba")):
                    self.mover_arr = False
                if event.key in (pygame.K_DOWN, self.config.tecla_de("abajo")):
                    self.mover_aba = False
                if event.key == self.config.tecla_de("escudo"):
                    self.player.dejar_cubrir()

            if self.pantalla == "JUGANDO":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.mouse_presionado = True
                    if self.estado.arma_actual == "normal":
                        self._disparar()
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.mouse_presionado = False

        return True

    def _actualizar_juego(self, dt_ms):
        ahora = pygame.time.get_ticks()
        self.estado.actualizar_tiempo(dt_ms)

        if self.mouse_presionado and self.estado.arma_actual == "metralla":
            if ahora - self.ultimo_disparo >= self.CADENCIA_METRALLA:
                self._disparar()

        vel_mov = const.DELTA * (1.4 if self.estado.tiene_powerup("velocidad") else 1.0)
        dx = dy = 0.0
        if self.mover_arr:
            dy -= vel_mov
        if self.mover_aba:
            dy += vel_mov
        if self.mover_der:
            dx += vel_mov
        if self.mover_izq:
            dx -= vel_mov
        if dx != 0 and dy != 0:
            inv = 1.0 / math.sqrt(2)
            dx *= inv
            dy *= inv

        if dx != 0 or dy != 0:
            self.tutorial.registrar_accion("mover")
            if not self.player.saltando and ahora - self.ultimo_paso > 320:
                self.audio.detener("pasos")
                self.audio.reproducir("pasos")
                self.ultimo_paso = ahora
        else:
            self.audio.detener("pasos")

        # Movimiento libre por el escenario respetando las colisiones del mapa (.tmx)
        self.player.movimiento(
            dx,
            dy,
            self.collision_rects,
            self.map_width,
            self.map_height,
        )

        if self.mostrar_arma:
            self.arma.update(self.player, self.camera_x, self.camera_y, self.zoom)
            self.tiempo_arma -= 1
            if self.tiempo_arma <= 0:
                self.mostrar_arma = False

        self.bullets.update(self.collision_rects, self.map_width, self.map_height)
        self.proyectiles_enemigos.update(self.collision_rects, self.map_width, self.map_height)

        mapa_rect = pygame.Rect(0, 0, self.map_width, self.map_height)
        if ahora >= self.proximo_spawn_item:
            tipo = random.choice(["municion", "municion", "botiquin", "power_furia", "power_velocidad", "power_escudo"])
            ix, iy = buscar_posicion_libre(
                self.collision_rects,
                mapa_rect,
                evitar_punto=self.player.rect.center,
                dist_min=110,
            )
            self.objetos.append(ObjetoRecolectable(ix, iy, tipo))
            self.proximo_spawn_item = ahora + random.randint(9000, 14000)

        hb_jugador = self.player.obtener_hitbox()
        for obj in self.objetos[:]:
            if obj.esta_expirado(ahora):
                self.objetos.remove(obj)
                self.estado.objetos_perdidos += 1
                continue
            if hb_jugador.colliderect(obj.rect):
                self.objetos.remove(obj)
                self._recoger_objeto(obj)

        for bala in list(self.bullets):
            if not bala.alive():
                continue
            for enemigo in self.enemigos[:]:
                if enemigo.alive and bala.rect.colliderect(enemigo.obtener_hitbox()):
                    kdx = 1.0 if bala.vel_x > 0 else -1.0
                    kdy = 1.0 if bala.vel_y > 0 else -1.0
                    enemigo.recibir_daño(bala.damage, kdx, kdy)
                    bala.kill()
                    self.audio.reproducir("golpe")
                    if not enemigo.alive:
                        self._procesar_muerte_enemigo(enemigo)
                    break

        if self.player.esta_en_ataque_melee():
            hitbox_melee = self.player.obtener_hitbox_ataque()
            dano_base = 42 if self.player.atacando_hacha else 35 if self.player.atacando_espada else 28
            if self.estado.tiene_powerup("furia"):
                dano_base *= 2
            for enemigo in self.enemigos[:]:
                eid = id(enemigo)
                if enemigo.alive and eid not in self.player.enemigos_golpeados_en_ataque:
                    if hitbox_melee.colliderect(enemigo.obtener_hitbox()):
                        self.player.enemigos_golpeados_en_ataque.add(eid)
                        kdx = 1.0 if self.player.direccion == "Derecha" else -1.0
                        enemigo.recibir_daño(dano_base, kdx, 0)
                        self.audio.reproducir("golpe")
                        if not enemigo.alive:
                            self._procesar_muerte_enemigo(enemigo)

        for enemigo in self.enemigos:
            if not enemigo.alive:
                continue
            antes_disp = enemigo.ultimo_disparo_ms
            enemigo.actualizar(
                hb_jugador,
                self.collision_rects,
                self.map_width,
                self.map_height,
                proyectiles_enemigos=self.proyectiles_enemigos,
                otros_enemigos=self.enemigos,
            )
            if enemigo.ultimo_disparo_ms != antes_disp:
                self.audio.reproducir("fuego")

            if hb_jugador.colliderect(enemigo.obtener_hitbox()) and enemigo.puede_dañar():
                self.audio.reproducir("monstruo")
                self._aplicar_dano_al_jugador(enemigo.damage)

        for proj in list(self.proyectiles_enemigos):
            if hb_jugador.colliderect(proj.rect):
                proj.kill()
                self._aplicar_dano_al_jugador(proj.damage)

        cfg_nivel = const.NIVELES_CONFIG[self.nivel_idx]
        if len(self.enemigos) == 0 and self.pantalla == "JUGANDO":
            if self.oleada_idx + 1 < len(cfg_nivel["oleadas"]):
                if self.esperando_oleada_hasta == 0:
                    self.esperando_oleada_hasta = ahora + 2600
                    self.banner_titulo = f"¡OLEADA {self.oleada_idx + 1} RESISTIDA!"
                    self.banner_subtitulo = f"Preparando oleada {self.oleada_idx + 2}..."
                    self.banner_hasta = self.esperando_oleada_hasta
                    sx, sy = buscar_posicion_libre(self.collision_rects, self.trinchera_rect)
                    self.objetos.append(ObjetoRecolectable(sx, sy, "municion"))
                elif ahora >= self.esperando_oleada_hasta:
                    self.esperando_oleada_hasta = 0
                    self._iniciar_oleada(self.oleada_idx + 1)
            else:
                if not self.portal.activo:
                    self.portal.activo = True
                    if not self.llave_generada_nivel:
                        kx, ky = buscar_posicion_libre(self.collision_rects, self.trinchera_rect)
                        self.objetos.append(ObjetoRecolectable(kx, ky, "llave"))
                        self.llave_generada_nivel = True
                    self.banner_titulo = "¡TRINCHERA ASEGURADA!"
                    self.banner_subtitulo = "Recoge la Llave y entra al Portal"
                    self.banner_hasta = ahora + 3200

        # Transición de nivel al cruzar el Portal con la Llave
        if self.portal and self.portal.activo and hb_jugador.colliderect(self.portal.rect):
            if self.inventario.contar("llave") > 0:
                self.inventario.consumir_tipo("llave", 1)
                self.estado.llaves = self.inventario.contar("llave")
                self.estado.puntaje += int(350 * self.estado.puntaje_mult)
                self.audio.reproducir("nivel_up")
                if self.nivel_idx + 1 < len(const.NIVELES_CONFIG):
                    self.cargar_nivel(self.nivel_idx + 1)
                else:
                    self.pantalla = "VICTORIA"
                    self.audio.detener("pasos")
                    self.audio.detener_musica()
                    self.audio.reproducir("victoria")

    def _dibujar_mundo(self):
        win_w, win_h = self.window.get_size()
        view_w = win_w / self.zoom
        view_h = win_h / self.zoom

        if self.map_width <= view_w:
            self.camera_x = -(view_w - self.map_width) / 2
        else:
            self.camera_x = self.player.rect.centerx - view_w / 2
            self.camera_x = max(0, min(self.camera_x, self.map_width - view_w))

        if self.map_height <= view_h:
            self.camera_y = -(view_h - self.map_height) / 2
        else:
            self.camera_y = self.player.rect.centery - view_h / 2
            self.camera_y = max(0, min(self.camera_y, self.map_height - view_h))

        self.window.fill(self.color_fondo)

        start_x = max(0, int(self.camera_x // self.tmx_data.tilewidth) - 1)
        start_y = max(0, int(self.camera_y // self.tmx_data.tileheight) - 1)
        end_x = min(self.tmx_data.width - 1, int((self.camera_x + view_w) // self.tmx_data.tilewidth) + 2)
        end_y = min(self.tmx_data.height - 1, int((self.camera_y + view_h) // self.tmx_data.tileheight) + 2)

        tile_w = int(self.tmx_data.tilewidth * self.zoom) + 1
        tile_h = int(self.tmx_data.tileheight * self.zoom) + 1

        for layer in self.tmx_data.visible_layers:
            if hasattr(layer, "tiles"):
                for x, y, gid in layer:
                    if start_x <= x <= end_x and start_y <= y <= end_y:
                        tile = self.tmx_data.get_tile_image_by_gid(gid)
                        if tile:
                            pos_x = (x * self.tmx_data.tilewidth - self.camera_x) * self.zoom
                            pos_y = (y * self.tmx_data.tileheight - self.camera_y) * self.zoom
                            self.window.blit(pygame.transform.scale(tile, (tile_w, tile_h)), (pos_x, pos_y))

        ahora = pygame.time.get_ticks()

        if self.portal:
            self.portal.dibujar(
                self.window,
                self.camera_x,
                self.camera_y,
                self.zoom,
                self.inventario.contar("llave") > 0,
                ahora,
                self.ui.font_xs,
            )

        for obj in self.objetos:
            obj.dibujar(self.window, self.camera_x, self.camera_y, self.zoom, ahora)

        for enemigo in self.enemigos:
            enemigo.dibujar(self.window, self.camera_x, self.camera_y, self.zoom)

        for bala in self.bullets:
            self.window.blit(
                pygame.transform.scale(bala.image, (int(bala.rect.width * self.zoom), int(bala.rect.height * self.zoom))),
                ((bala.rect.x - self.camera_x) * self.zoom, (bala.rect.y - self.camera_y) * self.zoom),
            )

        for proj in self.proyectiles_enemigos:
            self.window.blit(
                pygame.transform.scale(proj.image, (int(proj.rect.width * self.zoom), int(proj.rect.height * self.zoom))),
                ((proj.rect.x - self.camera_x) * self.zoom, (proj.rect.y - self.camera_y) * self.zoom),
            )

        if self.mostrar_arma and self.pantalla == "JUGANDO":
            self.window.blit(
                pygame.transform.scale(self.arma.imagen, (int(self.arma.forma.width * self.zoom), int(self.arma.forma.height * self.zoom))),
                ((self.arma.forma.x - self.camera_x) * self.zoom, (self.arma.forma.y - self.camera_y) * self.zoom),
            )

        self.player.dibujar(self.window, self.camera_x, self.camera_y, self.zoom, self.estado)

        llave_obj = next((o for o in self.objetos if o.tipo == "llave"), None)
        self.ui.dibujar_hud(
            self.window,
            self.estado,
            self.config,
            self.inventario,
            self.player.rect,
            self.camera_x,
            self.camera_y,
            self.zoom,
            portal=self.portal,
            llave_obj=llave_obj,
        )

        self.tutorial.dibujar(self.window, self.config, self.estado.nivel_actual, self.ui.font_sm, self.ui.font_xs)

        if ahora < self.banner_hasta:
            self.ui.dibujar_banner_central(self.window, self.banner_titulo, self.banner_subtitulo)

    def ejecutar(self):
        corriendo = True
        while corriendo:
            dt_ms = self.reloj.tick(const.FPS)
            ahora = pygame.time.get_ticks()

            corriendo = self._manejar_eventos()
            if not corriendo:
                break

            if self.pantalla == "INICIO":
                self.ui.dibujar_pantalla_inicio(self.window, self.config, self.mostrar_controles, ahora)
            elif self.pantalla == "CONFIG":
                if self.pantalla_retorno_cfg == "INICIO":
                    self.ui.dibujar_pantalla_inicio(self.window, self.config, False, ahora)
                else:
                    self._dibujar_mundo()
                self.ui.dibujar_menu_configuracion(
                    self.window,
                    self.config,
                    self.cfg_cursor,
                    self.cfg_submodo_controles,
                    self.cfg_esperando_tecla,
                )
            else:
                if self.pantalla == "JUGANDO":
                    self._actualizar_juego(dt_ms)
                self._dibujar_mundo()

                if self.pantalla == "INVENTARIO":
                    self.ui.dibujar_inventario(self.window, self.inventario, self.estado, self.config)
                elif self.pantalla == "PAUSA":
                    self.ui.dibujar_tablero_estadisticas(self.window, self.estado, self.inventario, self.config, modo="PAUSA")
                elif self.pantalla == "GAME_OVER":
                    self.ui.dibujar_tablero_estadisticas(self.window, self.estado, self.inventario, self.config, modo="GAME_OVER")
                elif self.pantalla == "VICTORIA":
                    self.ui.dibujar_tablero_estadisticas(self.window, self.estado, self.inventario, self.config, modo="VICTORIA")

            pygame.display.update()

        pygame.quit()


if __name__ == "__main__":
    JuegoSupervivencia().ejecutar()
