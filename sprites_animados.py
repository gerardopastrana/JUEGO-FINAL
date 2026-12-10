import math
import pygame


def cargar_frames_hoja(ruta, ancho_frame, alto_frame, cantidad=None, escala=None):
    """Carga una hoja de sprites horizontal y devuelve la lista de frames."""
    sheet = pygame.image.load(ruta).convert_alpha()
    sheet_w, sheet_h = sheet.get_size()
    if cantidad is None:
        cantidad = max(1, sheet_w // ancho_frame)
    max_posible = max(1, sheet_w // ancho_frame)
    cantidad = min(cantidad, max_posible)

    frames = []
    for i in range(cantidad):
        frame = pygame.Surface((ancho_frame, alto_frame), pygame.SRCALPHA)
        frame.blit(sheet, (0, 0), (i * ancho_frame, 0, ancho_frame, min(alto_frame, sheet_h)))
        if escala is not None:
            frame = pygame.transform.smoothscale(frame, escala)
        frames.append(frame)
    return frames


def _transformar_anclado_abajo(base_surf, scale_x=1.0, scale_y=1.0, angulo=0.0, offset_x=0, offset_y=0):
    """Transforma un sprite manteniendo los pies anclados cerca de la base del lienzo."""
    w, h = base_surf.get_size()
    canvas = pygame.Surface((w, h), pygame.SRCALPHA)

    nw = max(4, int(round(w * scale_x)))
    nh = max(4, int(round(h * scale_y)))
    scaled = pygame.transform.smoothscale(base_surf, (nw, nh))
    if abs(angulo) > 0.1:
        scaled = pygame.transform.rotate(scaled, angulo)

    rect = scaled.get_rect()
    rect.midbottom = (w // 2 + int(offset_x), h - 2 + int(offset_y))
    canvas.blit(scaled, rect)
    return canvas


def _tinte_preservando_alfa(surf, color_rgb, intensidad=0.55):
    """Aplica un flash de color únicamente a los píxeles visibles del sprite."""
    copia = surf.copy()
    w, h = copia.get_size()
    overlay = pygame.Surface((w, h), pygame.SRCALPHA)
    overlay.fill((*color_rgb, int(255 * intensidad)))
    # Usar BLEND_RGBA_MULT con blanco para mantener alfa? Más rápido: mask surface
    mask = pygame.mask.from_surface(surf)
    mask_surf = mask.to_surface(setcolor=(*color_rgb, int(255 * intensidad)), unsetcolor=(0, 0, 0, 0))
    copia.blit(mask_surf, (0, 0))
    return copia


def generar_animaciones_desde_base(base_surf, walk_frames_reales=None, color_ataque=(255, 190, 70)):
    """
    Construye el diccionario completo de 5 estados animados:
    - quieto
    - caminar
    - saltar
    - atacar
    - daño
    """
    w, h = base_surf.get_size()

    # 1. QUIETO (respiración suave, 5 frames)
    quieto = []
    for i in range(5):
        fase = math.sin((i / 5.0) * 2 * math.pi)
        sx = 1.0 - 0.025 * fase
        sy = 1.0 + 0.035 * fase
        quieto.append(_transformar_anclado_abajo(base_surf, sx, sy))

    # 2. CAMINAR (si tiene spritesheet real lo usa, si no genera ciclo dinámico de 6 frames)
    if walk_frames_reales:
        caminar = walk_frames_reales
    else:
        caminar = []
        parametros = [
            (1.02, 0.96, 4.0, -2, 0),
            (0.98, 1.03, 2.0, 0, -3),
            (1.00, 1.00, -2.0, 2, -1),
            (1.03, 0.95, -4.5, 2, 0),
            (0.97, 1.04, -1.5, 0, -3),
            (1.00, 1.00, 2.5, -1, -1),
        ]
        for sx, sy, ang, ox, oy in parametros:
            caminar.append(_transformar_anclado_abajo(base_surf, sx, sy, ang, ox, oy))

    # 3. SALTAR (agache -> impulso -> aire -> caída -> aterrizaje, 6 frames)
    saltar = [
        _transformar_anclado_abajo(base_surf, 1.12, 0.84, 3, 0, 2),
        _transformar_anclado_abajo(base_surf, 0.90, 1.12, -5, 2, -4),
        _transformar_anclado_abajo(base_surf, 0.95, 1.05, -8, 3, -6),
        _transformar_anclado_abajo(base_surf, 0.98, 1.02, 4, 2, -4),
        _transformar_anclado_abajo(base_surf, 0.94, 1.06, 6, 1, -2),
        _transformar_anclado_abajo(base_surf, 1.14, 0.86, 0, 0, 2),
    ]

    # 4. ATACAR / DISPARAR (preparación -> embestida con destello de ataque -> recuperación, 6 frames)
    atacar = []
    ataque_params = [
        (1.04, 0.96, 10, -5, 0, False),
        (1.00, 1.00, 12, -6, 0, False),
        (1.08, 0.94, -14, 8, -2, True),
        (1.06, 0.96, -10, 7, -1, True),
        (1.02, 0.99, -4, 3, 0, False),
        (1.00, 1.00, 0, 0, 0, False),
    ]
    for idx, (sx, sy, ang, ox, oy, con_arco) in enumerate(ataque_params):
        frame = _transformar_anclado_abajo(base_surf, sx, sy, ang, ox, oy)
        if con_arco:
            arco = pygame.Surface((w, h), pygame.SRCALPHA)
            cx = int(w * 0.72)
            cy = int(h * 0.48)
            radio = max(8, int(min(w, h) * 0.28))
            pygame.draw.arc(
                arco,
                (*color_ataque, 220),
                (cx - radio, cy - radio, radio * 2, radio * 2),
                -0.9,
                0.9,
                max(3, w // 18),
            )
            frame.blit(arco, (0, 0))
        atacar.append(frame)

    # 5. DAÑO (retroceso + parpadeo rojo/blanco, 5 frames)
    daño = []
    dano_params = [
        (0.95, 1.05, 12, -5, -2, (255, 255, 255), 0.70),
        (1.05, 0.93, 14, -6, 0, (255, 60, 60), 0.65),
        (0.98, 1.02, 8, -3, -1, (255, 255, 255), 0.55),
        (1.02, 0.98, 4, -1, 0, (255, 70, 70), 0.40),
        (1.00, 1.00, 0, 0, 0, (255, 120, 120), 0.20),
    ]
    for sx, sy, ang, ox, oy, col, inten in dano_params:
        f = _transformar_anclado_abajo(base_surf, sx, sy, ang, ox, oy)
        daño.append(_tinte_preservando_alfa(f, col, inten))

    return {
        "quieto": quieto,
        "caminar": caminar,
        "saltar": saltar,
        "atacar": atacar,
        "daño": daño,
    }


_CACHE_ENEMIGOS = {}


# Catálogo de los 5 tipos de enemigos requeridos (1 sprite único por tipo + 5 estados animados)
CATALOGO_ENEMIGOS = {
    "zombi_putrefacto": {
        "nombre": "Zombi Errante",
        "ruta": "assets/sprites/zomb.png",
        "es_hoja": False,
        "flip_base": False,
        "escala": (74, 74),
        "velocidad": 2.0,
        "salud": 110,
        "daño": 12,
        "rango": 310,
        "rango_ataque": 52,
        "distancia": False,
        "puntos": 100,
        "color_ataque": (180, 255, 110),
    },
    "esqueleto_acechador": {
        "nombre": "Necrófago Rápido",
        "ruta": "assets/sprites/zombi.png",
        "es_hoja": False,
        "flip_base": True,
        "escala": (66, 74),
        "velocidad": 2.7,
        "salud": 95,
        "daño": 14,
        "rango": 360,
        "rango_ataque": 54,
        "distancia": False,
        "puntos": 130,
        "color_ataque": (130, 255, 180),
    },
    "caballero_oscuro": {
        "nombre": "Caballero Oscuro",
        "ruta": "assets/sprites/Knight_Walk.png",
        "es_hoja": True,
        "frame_w": 96,
        "frame_h": 84,
        "cantidad": 8,
        "flip_base": False,
        "escala": (76, 68),
        "velocidad": 2.5,
        "salud": 150,
        "daño": 16,
        "rango": 380,
        "rango_ataque": 58,
        "distancia": False,
        "puntos": 160,
        "color_ataque": (160, 210, 255),
    },
    "minotauro_guerrero": {
        "nombre": "Minotauro Guerrero",
        "ruta": "assets/sprites/Guerrero.png",
        "es_hoja": False,
        "flip_base": False,
        "escala": (82, 82),
        "velocidad": 1.9,
        "salud": 220,
        "daño": 22,
        "rango": 340,
        "rango_ataque": 66,
        "distancia": False,
        "puntos": 220,
        "color_ataque": (255, 110, 70),
    },
    "dragon_ancestral": {
        "nombre": "Dragón Ancestral",
        "ruta": "assets/sprites/Dragón.png",
        "es_hoja": False,
        "flip_base": True,  # El sprite original mira a la izquierda; voltear para mirar a la derecha
        "escala": (94, 82),
        "velocidad": 2.1,
        "salud": 280,
        "daño": 20,
        "rango": 460,
        "rango_ataque": 260,
        "distancia": True,  # Dispara bolas de fuego
        "puntos": 320,
        "color_ataque": (255, 140, 40),
    },
}


def obtener_animaciones_enemigo(tipo_clave):
    """Devuelve (y cachea) las animaciones por estado de un tipo de enemigo."""
    if tipo_clave in _CACHE_ENEMIGOS:
        return _CACHE_ENEMIGOS[tipo_clave]

    cfg = CATALOGO_ENEMIGOS[tipo_clave]
    escala = cfg["escala"]

    if cfg.get("es_hoja"):
        frames_walk = cargar_frames_hoja(
            cfg["ruta"],
            cfg["frame_w"],
            cfg["frame_h"],
            cfg.get("cantidad"),
            escala=escala,
        )
        if cfg.get("flip_base"):
            frames_walk = [pygame.transform.flip(f, True, False) for f in frames_walk]
        base = frames_walk[0]
        anims = generar_animaciones_desde_base(
            base,
            walk_frames_reales=frames_walk,
            color_ataque=cfg["color_ataque"],
        )
    else:
        img = pygame.image.load(cfg["ruta"]).convert_alpha()
        img = pygame.transform.smoothscale(img, escala)
        if cfg.get("flip_base"):
            img = pygame.transform.flip(img, True, False)
        anims = generar_animaciones_desde_base(
            img,
            walk_frames_reales=None,
            color_ataque=cfg["color_ataque"],
        )

    _CACHE_ENEMIGOS[tipo_clave] = anims
    return anims


def _crear_arco_ataque(w, h, color, grosor=5, radio_mult=0.32):
    arco = pygame.Surface((w, h), pygame.SRCALPHA)
    cx = int(w * 0.70)
    cy = int(h * 0.50)
    radio = max(10, int(min(w, h) * radio_mult))
    pygame.draw.arc(
        arco,
        (*color, 230),
        (cx - radio, cy - radio, radio * 2, radio * 2),
        -1.0,
        1.0,
        grosor,
    )
    return arco


def _dibujar_espada_en_frame(surf, ang_deg, cx, cy, largo=26):
    rad = math.radians(ang_deg)
    hx = cx + math.cos(rad) * 6
    hy = cy + math.sin(rad) * 6
    px = cx + math.cos(rad) * largo
    py = cy + math.sin(rad) * largo
    pygame.draw.line(surf, (130, 80, 40), (cx, cy), (hx, cy + (hy - cy)), 4)
    pygame.draw.line(surf, (220, 235, 250), (hx, hy), (px, py), 4)
    pygame.draw.line(surf, (255, 255, 255), (hx, hy), (px, py), 1)
    # Guarda de la espada
    perp = rad + math.pi / 2
    gx1 = hx + math.cos(perp) * 5
    gy1 = hy + math.sin(perp) * 5
    gx2 = hx - math.cos(perp) * 5
    gy2 = hy - math.sin(perp) * 5
    pygame.draw.line(surf, (220, 190, 80), (gx1, gy1), (gx2, gy2), 3)


def _dibujar_hacha_en_frame(surf, ang_deg, cx, cy, largo=25):
    rad = math.radians(ang_deg)
    px = cx + math.cos(rad) * largo
    py = cy + math.sin(rad) * largo
    pygame.draw.line(surf, (125, 75, 35), (cx, cy), (px, py), 4)
    perp = rad + math.pi / 2
    hx1 = px + math.cos(perp) * 8
    hy1 = py + math.sin(perp) * 8
    hx2 = px - math.cos(perp) * 4
    hy2 = py - math.sin(perp) * 4
    punta = (px + math.cos(rad) * 6, py + math.sin(rad) * 6)
    pygame.draw.polygon(surf, (205, 215, 225), [(hx1, hy1), (hx2, hy2), punta])
    pygame.draw.polygon(surf, (255, 255, 255), [(hx1, hy1), (hx2, hy2), punta], 1)


def _dibujar_escudo_en_frame(surf, cx, cy, escala=1.0):
    rw = max(10, int(14 * escala))
    rh = max(16, int(24 * escala))
    rect = pygame.Rect(cx - rw // 2, cy - rh // 2, rw, rh)
    pygame.draw.ellipse(surf, (55, 115, 200), rect)
    pygame.draw.ellipse(surf, (185, 225, 255), rect, 2)
    pygame.draw.line(surf, (215, 235, 255), (cx, rect.top + 3), (cx, rect.bottom - 3), 2)


def _dibujar_pocion_en_frame(surf, cx, cy, inclinacion=0.0):
    botella = pygame.Surface((18, 22), pygame.SRCALPHA)
    pygame.draw.rect(botella, (195, 235, 255), (6, 2, 6, 5))
    pygame.draw.circle(botella, (50, 225, 115), (9, 14), 7)
    pygame.draw.circle(botella, (190, 255, 215), (9, 14), 7, 1)
    if abs(inclinacion) > 1:
        botella = pygame.transform.rotate(botella, inclinacion)
    surf.blit(botella, botella.get_rect(center=(int(cx), int(cy))))


def _recortar_parte(surf, x0, y0, x1, y1):
    """Recorta una región del sprite manteniendo el mismo tamaño de lienzo para facilitar pivotes."""
    w, h = surf.get_size()
    parte = pygame.Surface((w, h), pygame.SRCALPHA)
    rect = pygame.Rect(x0, y0, max(1, x1 - x0), max(1, y1 - y0))
    parte.blit(surf, (x0, y0), rect)
    return parte


def _rotar_en_pivote(surf, pivote, angulo, dx=0, dy=0, sx=1.0, sy=1.0):
    """Rota/escala una capa alrededor de su pivote anatómico y la desplaza (dx, dy)."""
    w, h = surf.get_size()
    # Extraer bounding box no vacío para evitar rotar lienzo entero innecesariamente
    bbox = surf.get_bounding_rect()
    if bbox.width == 0 or bbox.height == 0:
        return pygame.Surface((w, h), pygame.SRCALPHA)

    recorte = surf.subsurface(bbox).copy()
    if abs(sx - 1.0) > 0.01 or abs(sy - 1.0) > 0.01:
        nw = max(2, int(round(recorte.get_width() * sx)))
        nh = max(2, int(round(recorte.get_height() * sy)))
        recorte = pygame.transform.smoothscale(recorte, (nw, nh))

    # Vector desde el centro del recorte hasta el pivote
    cx_rec = bbox.centerx
    cy_rec = bbox.centery
    vx = cx_rec - pivote[0]
    vy = cy_rec - pivote[1]

    rad = math.radians(-angulo)
    rx = vx * math.cos(rad) - vy * math.sin(rad)
    ry = vx * math.sin(rad) + vy * math.cos(rad)

    rotada = pygame.transform.rotate(recorte, angulo) if abs(angulo) > 0.2 else recorte
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    dest = rotada.get_rect(center=(round(pivote[0] + rx + dx), round(pivote[1] + ry + dy)))
    out.blit(rotada, dest)
    return out


def _componer_player67(partes, pose):
    """Compone un frame articulado de player67 combinando piernas, brazos, torso y cabeza."""
    w, h = partes["size"]
    lienzo = pygame.Surface((w, h), pygame.SRCALPHA)

    def blit_parte(clave, pivote, ang=0.0, dx=0.0, dy=0.0, sx=1.0, sy=1.0):
        p = _rotar_en_pivote(partes[clave], pivote, ang, dx, dy, sx, sy)
        lienzo.blit(p, (0, 0))

    # Orden de profundidad: brazo trasero -> pierna trasera -> pierna delantera -> torso -> cabeza -> brazo delantero
    bi = pose.get("brazo_izq", (0, 0, 0))
    pi = pose.get("pierna_izq", (0, 0, 0))
    pd = pose.get("pierna_der", (0, 0, 0))
    tr = pose.get("torso", (0, 0, 0, 1.0, 1.0))
    cb = pose.get("cabeza", (0, 0, 0))
    bd = pose.get("brazo_der", (0, 0, 0))

    blit_parte("brazo_izq", (24, 32), bi[0], bi[1], bi[2])
    blit_parte("pierna_izq", (27, 49), pi[0], pi[1], pi[2])
    blit_parte("pierna_der", (36, 49), pd[0], pd[1], pd[2])
    blit_parte("torso", (31, 46), tr[0], tr[1], tr[2], tr[3] if len(tr) > 3 else 1.0, tr[4] if len(tr) > 4 else 1.0)
    blit_parte("cabeza", (31, 27), cb[0], cb[1], cb[2])
    blit_parte("brazo_der", (39, 32), bd[0], bd[1], bd[2])

    return lienzo


def construir_animaciones_jugador():
    """
    Carga al personaje principal player67.png, lo articula en partes anatómicas
    (cabeza, torso, brazos y piernas) y genera animaciones fluidas por estado:
    quieto, caminar, saltar, atacar, atacar_hacha, atacar_espada, disparar, daño, curar y cubrir.
    """
    raw = pygame.image.load("assets/sprites/player67.png").convert_alpha()
    w, h = 64, 72
    base = pygame.transform.smoothscale(raw, (w, h))

    partes = {
        "size": (w, h),
        "cabeza": _recortar_parte(base, 0, 0, w, 29),
        "torso": _recortar_parte(base, 23, 26, 39, 50),
        "brazo_izq": _recortar_parte(base, 0, 28, 25, 50),
        "brazo_der": _recortar_parte(base, 37, 28, w, 50),
        "pierna_izq": _recortar_parte(base, 0, 47, 31, h),
        "pierna_der": _recortar_parte(base, 30, 47, w, h),
    }

    # 1. QUIETO (6 frames: respiración natural, leve balanceo de brazos y cabeza)
    quieto = []
    for i in range(6):
        s = math.sin((i / 6.0) * 2 * math.pi)
        c = math.cos((i / 6.0) * 2 * math.pi)
        quieto.append(_componer_player67(partes, {
            "torso": (0, 0, 0.7 * s, 1.0 - 0.02 * s, 1.0 + 0.03 * s),
            "cabeza": (1.5 * c, 0, 1.1 * s),
            "brazo_izq": (3.0 * s, 0, 0.8 * s),
            "brazo_der": (-3.0 * s, 0, 0.8 * s),
            "pierna_izq": (0, 0, 0),
            "pierna_der": (0, 0, 0),
        }))

    # 2. CAMINAR (8 frames: zancada alternada de piernas + braceo opuesto + rebote de torso/cabeza)
    caminar = []
    for i in range(8):
        t = (i / 8.0) * 2 * math.pi
        paso = math.sin(t)
        rebote = -abs(math.cos(t)) * 3.0
        lev_izq = max(0.0, -math.cos(t)) * 3.5
        lev_der = max(0.0, math.cos(t)) * 3.5
        caminar.append(_componer_player67(partes, {
            "pierna_izq": (18 * paso, -4.5 * paso, -lev_izq),
            "pierna_der": (-18 * paso, 4.5 * paso, -lev_der),
            "brazo_izq": (-20 * paso, 3.0 * paso, rebote * 0.6),
            "brazo_der": (20 * paso, -3.0 * paso, rebote * 0.6),
            "torso": (-5, 0.5, rebote, 1.0, 1.0),
            "cabeza": (-3 + 2.5 * math.sin(t * 2), 0.8, rebote * 1.1),
        }))

    # 3. SALTAR (6 frames: agache -> impulso aéreo -> caída -> aterrizaje)
    saltar = [
        # Agache previo
        _componer_player67(partes, {
            "pierna_izq": (12, -1, 1),
            "pierna_der": (-12, 1, 1),
            "torso": (-6, 0, 4, 1.06, 0.90),
            "cabeza": (-4, 1, 5),
            "brazo_izq": (22, -3, 4),
            "brazo_der": (20, -2, 4),
        }),
        # Despegue
        _componer_player67(partes, {
            "pierna_izq": (-14, -2, -3),
            "pierna_der": (16, 2, -5),
            "torso": (-4, 1, -4, 0.96, 1.06),
            "cabeza": (4, 1, -5),
            "brazo_izq": (-32, -2, -5),
            "brazo_der": (36, 3, -6),
        }),
        # Punto máximo en el aire
        _componer_player67(partes, {
            "pierna_izq": (-20, -2, -5),
            "pierna_der": (22, 3, -6),
            "torso": (-2, 1, -6, 1.0, 1.02),
            "cabeza": (2, 1, -6),
            "brazo_izq": (-42, -3, -6),
            "brazo_der": (44, 3, -7),
        }),
        # Descenso
        _componer_player67(partes, {
            "pierna_izq": (-10, -1, -3),
            "pierna_der": (12, 2, -3),
            "torso": (3, 1, -3, 1.0, 1.0),
            "cabeza": (-2, 1, -3),
            "brazo_izq": (-24, -2, -3),
            "brazo_der": (26, 2, -3),
        }),
        # Aterrizaje amortiguado
        _componer_player67(partes, {
            "pierna_izq": (10, -2, 1),
            "pierna_der": (-10, 2, 1),
            "torso": (-7, 0, 4, 1.08, 0.88),
            "cabeza": (-5, 1, 5),
            "brazo_izq": (18, -2, 3),
            "brazo_der": (-18, 2, 3),
        }),
        # Recuperación
        _componer_player67(partes, {
            "pierna_izq": (2, 0, 0),
            "pierna_der": (-2, 0, 0),
            "torso": (-1, 0, 1, 1.02, 0.98),
            "cabeza": (0, 0, 1),
            "brazo_izq": (4, 0, 0),
            "brazo_der": (-4, 0, 0),
        }),
    ]

    # 4. ATAQUES CUERPO A CUERPO (normal, hacha, espada) con giro de torso, paso adelante y brazo activo
    def _crear_combo_melee(tipo="normal"):
        frames = []
        poses = [
            # Preparación atrás
            {"pierna_izq": (-10, -2, 0), "pierna_der": (10, 1, 0), "torso": (10, -2, 0, 1.0, 1.0), "cabeza": (8, -2, 0), "brazo_izq": (18, -2, 0), "brazo_der": (48, -3, -3), "ang_arma": -115, "arco": False},
            {"pierna_izq": (-12, -3, 0), "pierna_der": (12, 2, 0), "torso": (12, -3, 0, 1.0, 1.0), "cabeza": (10, -3, 0), "brazo_izq": (22, -2, 0), "brazo_der": (65, -3, -4), "ang_arma": -75, "arco": False},
            # Corte / impacto
            {"pierna_izq": (14, -3, 0), "pierna_der": (-16, 4, -1), "torso": (-13, 3, 1, 1.04, 0.97), "cabeza": (-8, 4, 1), "brazo_izq": (-24, -2, 1), "brazo_der": (-52, 5, 1), "ang_arma": 12, "arco": True},
            {"pierna_izq": (12, -2, 0), "pierna_der": (-14, 3, 0), "torso": (-9, 2, 1, 1.02, 0.99), "cabeza": (-5, 3, 1), "brazo_izq": (-18, -1, 1), "brazo_der": (-35, 4, 1), "ang_arma": 40, "arco": True},
            # Seguimiento
            {"pierna_izq": (6, -1, 0), "pierna_der": (-6, 1, 0), "torso": (-4, 1, 0, 1.0, 1.0), "cabeza": (-2, 1, 0), "brazo_izq": (-8, 0, 0), "brazo_der": (-16, 2, 0), "ang_arma": 25, "arco": False},
            {"pierna_izq": (0, 0, 0), "pierna_der": (0, 0, 0), "torso": (0, 0, 0, 1.0, 1.0), "cabeza": (0, 0, 0), "brazo_izq": (0, 0, 0), "brazo_der": (0, 0, 0), "ang_arma": 5, "arco": False},
        ]
        for p in poses:
            f = _componer_player67(partes, p)
            if p["arco"]:
                col = (255, 165, 65) if tipo == "hacha" else (125, 230, 255) if tipo == "espada" else (180, 225, 255)
                f.blit(_crear_arco_ataque(w, h, col, grosor=6 if tipo == "hacha" else 5), (0, 0))
            if tipo == "hacha":
                _dibujar_hacha_en_frame(f, p["ang_arma"], 40 + p["brazo_der"][1], 36 + p["brazo_der"][2])
            elif tipo == "espada":
                _dibujar_espada_en_frame(f, p["ang_arma"], 40 + p["brazo_der"][1], 37 + p["brazo_der"][2])
            frames.append(f)
        return frames

    atacar = _crear_combo_melee("normal")
    atacar_hacha = _crear_combo_melee("hacha")
    atacar_espada = _crear_combo_melee("espada")

    # 5. DISPARAR (5 frames: brazo extendido apuntando + retroceso + destello)
    disparar = []
    disp_poses = [
        {"pierna_izq": (6, -1, 0), "pierna_der": (-6, 1, 0), "torso": (-3, 0, 0, 1.0, 1.0), "cabeza": (-2, 1, 0), "brazo_izq": (-10, 1, -1), "brazo_der": (52, 3, -3), "flash": False},
        {"pierna_izq": (8, -1, 0), "pierna_der": (-8, 1, 0), "torso": (4, -2, 0, 0.98, 1.02), "cabeza": (3, -2, 0), "brazo_izq": (-6, -1, -1), "brazo_der": (66, 0, -4), "flash": True},
        {"pierna_izq": (6, -1, 0), "pierna_der": (-6, 1, 0), "torso": (1, -1, 0, 1.0, 1.0), "cabeza": (1, -1, 0), "brazo_izq": (-8, 0, -1), "brazo_der": (56, 2, -3), "flash": True},
        {"pierna_izq": (3, 0, 0), "pierna_der": (-3, 0, 0), "torso": (0, 0, 0, 1.0, 1.0), "cabeza": (0, 0, 0), "brazo_izq": (-4, 0, 0), "brazo_der": (32, 1, -2), "flash": False},
        {"pierna_izq": (0, 0, 0), "pierna_der": (0, 0, 0), "torso": (0, 0, 0, 1.0, 1.0), "cabeza": (0, 0, 0), "brazo_izq": (0, 0, 0), "brazo_der": (0, 0, 0), "flash": False},
    ]
    for p in disp_poses:
        f = _componer_player67(partes, p)
        if p["flash"]:
            destello = pygame.Surface((w, h), pygame.SRCALPHA)
            mx, my = w - 6, 33
            pygame.draw.circle(destello, (255, 230, 90, 225), (mx, my), 7)
            pygame.draw.circle(destello, (255, 255, 220, 245), (mx, my), 3)
            f.blit(destello, (0, 0))
        disparar.append(f)

    # 6. CURARSE (6 frames: inclina cabeza, alza brazo con poción verde y partículas)
    curar = []
    curar_poses = [
        {"torso": (0, 0, 0, 1.0, 1.0), "cabeza": (0, 0, 0), "brazo_izq": (4, 0, 0), "brazo_der": (20, 1, -1), "px": 43, "py": 40, "incl": 0},
        {"torso": (3, 0, -1, 1.0, 1.01), "cabeza": (6, -1, -1), "brazo_izq": (6, 0, 0), "brazo_der": (52, 2, -4), "px": 44, "py": 31, "incl": 24},
        {"torso": (5, -1, -1, 0.99, 1.02), "cabeza": (12, -2, -1), "brazo_izq": (8, 0, 0), "brazo_der": (72, 1, -6), "px": 43, "py": 25, "incl": 48},
        {"torso": (5, -1, -1, 0.99, 1.02), "cabeza": (12, -2, -1), "brazo_izq": (8, 0, 0), "brazo_der": (70, 1, -6), "px": 43, "py": 25, "incl": 46},
        {"torso": (2, 0, 0, 1.0, 1.0), "cabeza": (5, -1, 0), "brazo_izq": (4, 0, 0), "brazo_der": (40, 1, -3), "px": 44, "py": 33, "incl": 18},
        {"torso": (0, 0, 0, 1.0, 1.0), "cabeza": (0, 0, 0), "brazo_izq": (0, 0, 0), "brazo_der": (10, 0, 0), "px": 43, "py": 40, "incl": 0},
    ]
    for i, p in enumerate(curar_poses):
        p_full = {**p, "pierna_izq": (0, 0, 0), "pierna_der": (0, 0, 0)}
        f = _componer_player67(partes, p_full)
        _dibujar_pocion_en_frame(f, p["px"], p["py"], p["incl"])
        aura = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (80, 255, 130, 135), (10, h - 18 - i * 7, w - 20, 12), 2)
        pygame.draw.circle(aura, (160, 255, 180, 210), (16 + i * 7, h - 22 - i * 6), 3)
        f.blit(aura, (0, 0))
        curar.append(f)

    # 7. CUBRIR CON ESCUDO (6 frames: postura ancha agachada + alza brazo con escudo azul)
    cubrir = []
    escudo_poses = [
        {"pierna_izq": (8, -2, 1), "pierna_der": (-8, 2, 1), "torso": (-4, 0, 2, 1.03, 0.96), "cabeza": (-2, 1, 2), "brazo_izq": (14, -2, 2), "brazo_der": (26, 2, 0), "ex": 41, "ey": 43, "esc": 0.80, "barrera": False},
        {"pierna_izq": (12, -3, 1), "pierna_der": (-12, 3, 1), "torso": (-7, 0, 3, 1.05, 0.93), "cabeza": (-4, 1, 3), "brazo_izq": (18, -2, 3), "brazo_der": (46, 3, -2), "ex": 44, "ey": 38, "esc": 0.95, "barrera": False},
        {"pierna_izq": (14, -3, 2), "pierna_der": (-14, 3, 2), "torso": (-9, 0, 4, 1.07, 0.91), "cabeza": (-6, 2, 4), "brazo_izq": (20, -2, 4), "brazo_der": (62, 4, -4), "ex": 46, "ey": 35, "esc": 1.10, "barrera": True},
        {"pierna_izq": (14, -3, 2), "pierna_der": (-14, 3, 2), "torso": (-9, 0, 4, 1.07, 0.91), "cabeza": (-6, 2, 4), "brazo_izq": (20, -2, 4), "brazo_der": (64, 4, -4), "ex": 47, "ey": 34, "esc": 1.14, "barrera": True},
        {"pierna_izq": (14, -3, 2), "pierna_der": (-14, 3, 2), "torso": (-8, 0, 4, 1.06, 0.92), "cabeza": (-5, 2, 4), "brazo_izq": (19, -2, 4), "brazo_der": (60, 4, -3), "ex": 46, "ey": 35, "esc": 1.10, "barrera": True},
        {"pierna_izq": (12, -3, 2), "pierna_der": (-12, 3, 2), "torso": (-8, 0, 3, 1.05, 0.92), "cabeza": (-5, 2, 3), "brazo_izq": (18, -2, 3), "brazo_der": (58, 3, -3), "ex": 45, "ey": 36, "esc": 1.08, "barrera": True},
    ]
    for p in escudo_poses:
        f = _componer_player67(partes, p)
        _dibujar_escudo_en_frame(f, p["ex"], p["ey"], p["esc"])
        if p["barrera"]:
            barrera = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.arc(barrera, (110, 210, 255, 200), (w // 2 - 2, 10, 28, h - 18), -1.15, 1.15, 3)
            f.blit(barrera, (0, 0))
        cubrir.append(f)

    # 8. DAÑO (5 frames: sacudida hacia atrás + brazos abiertos + destello rojo/blanco)
    daño = []
    dano_poses = [
        {"pierna_izq": (-8, -2, 0), "pierna_der": (14, 2, -3), "torso": (15, -4, -1, 0.96, 1.04), "cabeza": (18, -5, -2), "brazo_izq": (-28, -3, -2), "brazo_der": (-32, 3, -2), "col": (255, 255, 255), "int": 0.72},
        {"pierna_izq": (-10, -3, 0), "pierna_der": (16, 2, -2), "torso": (18, -5, 0, 1.04, 0.94), "cabeza": (20, -6, 0), "brazo_izq": (-34, -4, -1), "brazo_der": (-36, 4, -1), "col": (255, 65, 65), "int": 0.65},
        {"pierna_izq": (-6, -2, 0), "pierna_der": (10, 1, -1), "torso": (11, -3, 0, 1.0, 1.0), "cabeza": (12, -3, 0), "brazo_izq": (-20, -2, 0), "brazo_der": (-20, 2, 0), "col": (255, 255, 255), "int": 0.50},
        {"pierna_izq": (-3, -1, 0), "pierna_der": (5, 1, 0), "torso": (5, -1, 0, 1.0, 1.0), "cabeza": (6, -1, 0), "brazo_izq": (-10, -1, 0), "brazo_der": (-10, 1, 0), "col": (255, 70, 70), "int": 0.35},
        {"pierna_izq": (0, 0, 0), "pierna_der": (0, 0, 0), "torso": (0, 0, 0, 1.0, 1.0), "cabeza": (0, 0, 0), "brazo_izq": (0, 0, 0), "brazo_der": (0, 0, 0), "col": (255, 120, 120), "int": 0.15},
    ]
    for p in dano_poses:
        f = _componer_player67(partes, p)
        daño.append(_tinte_preservando_alfa(f, p["col"], p["int"]))

    return {
        "quieto": quieto,
        "caminar": caminar,
        "saltar": saltar,
        "atacar": atacar,
        "atacar_hacha": atacar_hacha,
        "atacar_espada": atacar_espada,
        "disparar": disparar,
        "daño": daño,
        "curar": curar,
        "cubrir": cubrir,
    }
