import math
import pygame
from configuracion import ACCIONES_ORDEN, nombre_tecla
from inventario import INFO_ITEMS
from items import obtener_icono_objeto
from sprites_animados import CATALOGO_ENEMIGOS, obtener_animaciones_enemigo


class UIManager:
    """Gestiona pantalla de inicio, HUD, tablero de estadísticas, inventario visual y menú de configuración."""

    def __init__(self):
        self.font_xs = pygame.font.SysFont("arial", 14)
        self.font_sm = pygame.font.SysFont("arial", 16, bold=True)
        self.font_md = pygame.font.SysFont("arial", 22, bold=True)
        self.font_lg = pygame.font.SysFont("arial", 34, bold=True)
        self.font_xl = pygame.font.SysFont("arial", 48, bold=True)

        # Rects interactivos calculados al dibujar (para clics con mouse)
        self.inv_slot_rects = []
        self.inv_btn_usar = None
        self.inv_btn_descartar = None
        self.inv_btn_cerrar = None

        self.cfg_row_rects = []
        self.cfg_btn_volver = None
        self.inicio_btns = {}

    def dibujar_pantalla_inicio(self, ventana, config, mostrar_controles=False, ahora_ms=0):
        w, h = ventana.get_size()
        ventana.fill((14, 18, 28))
        self.inicio_btns = {}

        for x in range(0, w, 45):
            pygame.draw.line(ventana, (22, 28, 42), (x, 0), (x, h))
        for y in range(0, h, 45):
            pygame.draw.line(ventana, (22, 28, 42), (0, y), (w, y))

        panel = pygame.Rect(50, 36, w - 100, h - 72)
        pygame.draw.rect(ventana, (20, 26, 40), panel, border_radius=18)
        pygame.draw.rect(ventana, (80, 150, 235), panel, width=3, border_radius=18)

        titulo = self.font_xl.render("BASTIÓN DE OLEADAS", True, (255, 215, 90))
        ventana.blit(titulo, titulo.get_rect(center=(w // 2, panel.y + 58)))

        sub = self.font_md.render(
            f"Supervivencia • 5 Niveles • Dificultad: {config.dificultad}",
            True,
            (170, 215, 255),
        )
        ventana.blit(sub, sub.get_rect(center=(w // 2, panel.y + 102)))
        pygame.draw.line(ventana, (60, 95, 145), (panel.x + 50, panel.y + 128), (panel.right - 50, panel.y + 128), 2)

        if mostrar_controles:
            controles = [
                (f"{nombre_tecla(config.tecla_de('arriba'))}/{nombre_tecla(config.tecla_de('izquierda'))}/{nombre_tecla(config.tecla_de('abajo'))}/{nombre_tecla(config.tecla_de('derecha'))} o Flechas", "Mover personaje"),
                ("Mouse + Clic Izq.", "Apuntar y disparar"),
                (nombre_tecla(config.tecla_de("saltar")), "Saltar / esquivar ataques"),
                (f"{nombre_tecla(config.tecla_de('hacha'))} / {nombre_tecla(config.tecla_de('espada'))}", "Hacha / Espada cuerpo a cuerpo"),
                (nombre_tecla(config.tecla_de("escudo")), "Mantener escudo protector"),
                (nombre_tecla(config.tecla_de("inventario")), "Abrir Inventario visual (usar/descartar)"),
                (f"{nombre_tecla(config.tecla_de('curar'))} / {nombre_tecla(config.tecla_de('cambiar_arma'))}", "Botiquín rápido / Cambiar Arma"),
                (nombre_tecla(config.tecla_de("pausa")), "Pausar juego y Tablero"),
            ]
            y = panel.y + 150
            tit_c = self.font_md.render("CONTROLES ACTUALES", True, (130, 255, 170))
            ventana.blit(tit_c, tit_c.get_rect(center=(w // 2, y)))
            y += 34
            for tecla, desc in controles:
                caja_t = pygame.Rect(w // 2 - 250, y - 3, 210, 27)
                pygame.draw.rect(ventana, (35, 48, 72), caja_t, border_radius=6)
                pygame.draw.rect(ventana, (90, 145, 220), caja_t, width=1, border_radius=6)
                ventana.blit(self.font_xs.render(tecla, True, (255, 230, 130)), (caja_t.x + 10, y + 1))
                ventana.blit(self.font_xs.render(desc, True, (225, 235, 245)), (caja_t.right + 16, y + 1))
                y += 33
        else:
            desc = self.font_xs.render(
                "Sobrevive a 5 niveles de oleadas, resuelve mecanismos y administra tu inventario para abrir cada portal.",
                True,
                (215, 225, 240),
            )
            ventana.blit(desc, desc.get_rect(center=(w // 2, panel.y + 154)))

            claves = list(CATALOGO_ENEMIGOS.keys())
            espacio = (panel.width - 80) // len(claves)
            start_x = panel.x + 40 + espacio // 2
            cy = panel.y + 255
            for idx, clave in enumerate(claves):
                cx = start_x + idx * espacio
                card = pygame.Rect(cx - 56, cy - 60, 112, 128)
                pygame.draw.rect(ventana, (28, 36, 54), card, border_radius=10)
                pygame.draw.rect(ventana, (65, 100, 150), card, width=1, border_radius=10)
                anims = obtener_animaciones_enemigo(clave)
                frames = anims["quieto"]
                frame = frames[(ahora_ms // 160 + idx) % len(frames)]
                img = pygame.transform.smoothscale(frame, (64, 64))
                ventana.blit(img, img.get_rect(center=(cx, cy - 10)))
                nombre = CATALOGO_ENEMIGOS[clave]["nombre"].split()[0]
                t_nom = self.font_xs.render(nombre, True, (240, 245, 255))
                ventana.blit(t_nom, t_nom.get_rect(center=(cx, cy + 44)))

            resumen = [
                "• Defiende la trinchera en 5 escenarios (Mapas 1, 2, 3, 4 y Zona Z)",
                "• Inventario visual de 8 ranuras para almacenar, seleccionar, usar y descartar objetos",
                "• Tutorial contextual en los primeros niveles y menú de configuración completo",
            ]
            y_r = panel.y + 345
            for linea in resumen:
                txt = self.font_xs.render(linea, True, (175, 220, 200))
                ventana.blit(txt, txt.get_rect(center=(w // 2, y_r)))
                y_r += 24

        pulso = int(15 * math.sin(ahora_ms * 0.006))
        btn_jugar = pygame.Rect(w // 2 - 165, panel.bottom - 140, 330, 48)
        pygame.draw.rect(ventana, (40, 145, 95), btn_jugar, border_radius=10)
        pygame.draw.rect(ventana, (140, 255, 185 + pulso), btn_jugar, width=2, border_radius=10)
        t_jugar = self.font_md.render("[ENTER] INICIAR PARTIDA", True, (255, 255, 255))
        ventana.blit(t_jugar, t_jugar.get_rect(center=btn_jugar.center))
        self.inicio_btns["jugar"] = btn_jugar

        btn_cfg = pygame.Rect(w // 2 - 230, panel.bottom - 76, 150, 36)
        btn_ctrl = pygame.Rect(w // 2 - 70, panel.bottom - 76, 140, 36)
        btn_salir = pygame.Rect(w // 2 + 80, panel.bottom - 76, 150, 36)

        for rect, label, col_b, key in [
            (btn_cfg, "[O] Configuración", (140, 205, 255), "config"),
            (btn_ctrl, "[C] Volver" if mostrar_controles else "[C] Controles", (180, 240, 200), "controles"),
            (btn_salir, "[ESC] Salir", (255, 140, 140), "salir"),
        ]:
            pygame.draw.rect(ventana, (30, 40, 62), rect, border_radius=8)
            pygame.draw.rect(ventana, col_b, rect, width=1, border_radius=8)
            t = self.font_xs.render(label, True, col_b)
            ventana.blit(t, t.get_rect(center=rect.center))
            self.inicio_btns[key] = rect

    def dibujar_hud(self, ventana, estado, config, inventario, player_rect, camera_x, camera_y, zoom, portal=None, llave_obj=None):
        w, h = ventana.get_size()
        ahora = pygame.time.get_ticks()

        # Panel superior izquierdo
        hud_izq = pygame.Surface((285, 140), pygame.SRCALPHA)
        hud_izq.fill((15, 20, 32, 188))
        ventana.blit(hud_izq, (12, 12))
        pygame.draw.rect(ventana, (65, 115, 185), (12, 12, 285, 140), width=2, border_radius=10)

        pygame.draw.rect(ventana, (150, 35, 40), (24, 22, 195, 18), border_radius=4)
        ancho_hp = int((estado.salud / max(1, estado.salud_max)) * 195)
        pygame.draw.rect(ventana, (45, 200, 80), (24, 22, ancho_hp, 18), border_radius=4)
        pygame.draw.rect(ventana, (20, 20, 20), (24, 22, 195, 18), width=2, border_radius=4)
        ventana.blit(self.font_xs.render(f"Salud: {estado.salud}/{estado.salud_max}", True, (255, 255, 255)), (30, 23))

        corazones = "♥ " * estado.vidas + "♡ " * max(0, estado.vidas_max - estado.vidas)
        ventana.blit(self.font_sm.render(f"Vidas: {corazones.strip()}", True, (255, 110, 120)), (24, 46))
        ventana.blit(self.font_xs.render(f"Muertes: {estado.muertes}", True, (200, 205, 220)), (205, 48))

        t_arma_k = nombre_tecla(config.tecla_de("cambiar_arma"))
        if estado.arma_actual == "metralla":
            txt_arma = f"Metralla [{t_arma_k}]: {estado.municion_metralla}/{estado.municion_metralla_max}"
            col_arma = (110, 255, 140)
        else:
            txt_arma = f"Pistola [{t_arma_k}]: {estado.municion_pistola}/{estado.municion_pistola_max}"
            col_arma = (255, 235, 120)
        ventana.blit(self.font_xs.render(txt_arma, True, col_arma), (24, 70))

        cant_bot = inventario.contar("botiquin")
        cant_lla = inventario.contar("llave")
        t_curar = nombre_tecla(config.tecla_de("curar"))
        t_inv = nombre_tecla(config.tecla_de("inventario"))
        ventana.blit(
            self.font_xs.render(f"Botiquines [{t_curar}]: {cant_bot}  |  Llaves: {cant_lla}  |  Inv [{t_inv}]", True, (220, 240, 255)),
            (24, 92),
        )

        activos = []
        for k, nom in [("furia", "Furia2x"), ("velocidad", "Vel+"), ("escudo", "Escudo")]:
            ms = estado.powerups_restantes_ms.get(k, 0)
            if ms > 0:
                activos.append(f"{nom} {ms // 1000 + 1}s")
        txt_pw = "Power-ups: " + (", ".join(activos) if activos else "Ninguno")
        col_pw = (255, 190, 90) if activos else (150, 165, 185)
        ventana.blit(self.font_xs.render(txt_pw, True, col_pw), (24, 114))

        # Panel superior central: Nivel, Oleada, Tiempo
        panel_c = pygame.Rect(w // 2 - 165, 12, 330, 82)
        s_c = pygame.Surface((panel_c.width, panel_c.height), pygame.SRCALPHA)
        s_c.fill((15, 20, 32, 192))
        ventana.blit(s_c, panel_c.topleft)
        pygame.draw.rect(ventana, (75, 140, 220), panel_c, width=2, border_radius=10)

        t_niv = self.font_sm.render(
            f"Nivel {estado.nivel_actual}/{estado.total_niveles}: {estado.nombre_nivel} ({config.dificultad})",
            True,
            (255, 220, 110),
        )
        ventana.blit(t_niv, t_niv.get_rect(center=(panel_c.centerx, panel_c.y + 18)))

        t_ol = self.font_xs.render(
            f"Oleada {estado.oleada_actual}/{estado.total_oleadas} • Enemigos: {estado.enemigos_restantes} • {estado.formato_tiempo()}",
            True,
            (160, 245, 190) if estado.enemigos_restantes == 0 else (235, 240, 250),
        )
        ventana.blit(t_ol, t_ol.get_rect(center=(panel_c.centerx, panel_c.y + 42)))

        t_int = self.font_xs.render(
            f"Defiende la Trinchera • [{nombre_tecla(config.tecla_de('saltar'))}] Saltar • [{nombre_tecla(config.tecla_de('escudo'))}] Escudo",
            True,
            (175, 205, 235),
        )
        ventana.blit(t_int, t_int.get_rect(center=(panel_c.centerx, panel_c.y + 65)))

        # Panel superior derecho
        panel_d = pygame.Rect(w - 198, 12, 186, 64)
        s_d = pygame.Surface((panel_d.width, panel_d.height), pygame.SRCALPHA)
        s_d.fill((15, 20, 32, 188))
        ventana.blit(s_d, panel_d.topleft)
        pygame.draw.rect(ventana, (65, 115, 185), panel_d, width=2, border_radius=10)

        t_pts = self.font_sm.render(f"Puntaje: {estado.puntaje:,}", True, (255, 230, 120))
        ventana.blit(t_pts, (panel_d.x + 12, panel_d.y + 10))
        t_pausa = self.font_xs.render(f"[{nombre_tecla(config.tecla_de('pausa'))}] Pausa | [O] Config", True, (195, 205, 220))
        ventana.blit(t_pausa, (panel_d.x + 12, panel_d.y + 37))

        # Notificaciones
        estado.limpiar_notificaciones()
        y_notif = h - 28
        for n in reversed(estado.notificaciones):
            txt_n = self.font_xs.render(n["texto"], True, n["color"])
            bg_n = pygame.Surface((txt_n.get_width() + 14, 22), pygame.SRCALPHA)
            bg_n.fill((12, 16, 26, 185))
            ventana.blit(bg_n, (12, y_notif - 2))
            ventana.blit(txt_n, (19, y_notif))
            y_notif -= 25

        # Indicador direccional de Llave o Portal
        objetivo = None
        etiqueta_ind = ""
        col_ind = (255, 220, 70)
        if llave_obj is not None:
            objetivo = llave_obj.rect.center
            etiqueta_ind = "LLAVE"
            col_ind = (255, 220, 70)
        elif portal is not None and portal.activo:
            objetivo = portal.rect.center
            etiqueta_ind = "PORTAL"
            col_ind = (80, 255, 165)

        if objetivo is not None:
            ox = (objetivo[0] - camera_x) * zoom
            oy = (objetivo[1] - camera_y) * zoom
            if not (20 < ox < w - 20 and 20 < oy < h - 20):
                ang = math.atan2(oy - h / 2, ox - w / 2)
                px = w / 2 + math.cos(ang) * (w / 2 - 48)
                py = h / 2 + math.sin(ang) * (h / 2 - 48)
                pygame.draw.circle(ventana, col_ind, (int(px), int(py)), 13)
                txt_i = self.font_xs.render(etiqueta_ind, True, col_ind)
                ventana.blit(txt_i, txt_i.get_rect(center=(int(px), int(py) - 21)))

    def dibujar_inventario(self, ventana, inventario, estado, config):
        """Renderiza el inventario visual interactivo (almacenar, seleccionar, utilizar, descartar)."""
        w, h = ventana.get_size()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        ventana.blit(overlay, (0, 0))

        ancho, alto = 560, 420
        px = (w - ancho) // 2
        py = (h - alto) // 2
        panel = pygame.Rect(px, py, ancho, alto)
        pygame.draw.rect(ventana, (20, 26, 40), panel, border_radius=16)
        pygame.draw.rect(ventana, (90, 175, 240), panel, width=3, border_radius=16)

        tit = self.font_lg.render("INVENTARIO", True, (255, 225, 110))
        ventana.blit(tit, tit.get_rect(center=(panel.centerx, py + 34)))
        sub = self.font_xs.render("Selecciona una ranura con Clic, Flechas o 1-8", True, (185, 205, 230))
        ventana.blit(sub, sub.get_rect(center=(panel.centerx, py + 64)))

        self.inv_slot_rects = []
        slot_tam = 84
        gap = 18
        grid_w = inventario.COLUMNAS * slot_tam + (inventario.COLUMNAS - 1) * gap
        start_x = panel.centerx - grid_w // 2
        start_y = py + 86

        for i in range(inventario.CAPACIDAD):
            fila = i // inventario.COLUMNAS
            col = i % inventario.COLUMNAS
            sx = start_x + col * (slot_tam + gap)
            sy = start_y + fila * (slot_tam + gap)
            r = pygame.Rect(sx, sy, slot_tam, slot_tam)
            self.inv_slot_rects.append(r)

            seleccionado = i == inventario.seleccion_idx
            pygame.draw.rect(ventana, (32, 42, 62) if seleccionado else (24, 30, 46), r, border_radius=10)
            pygame.draw.rect(
                ventana,
                (255, 220, 90) if seleccionado else (70, 100, 145),
                r,
                width=3 if seleccionado else 1,
                border_radius=10,
            )

            # Número de ranura
            t_num = self.font_xs.render(str(i + 1), True, (140, 160, 190))
            ventana.blit(t_num, (r.x + 6, r.y + 4))

            slot = inventario.slots[i]
            if slot:
                icono = obtener_icono_objeto(slot["tipo"])
                img = pygame.transform.smoothscale(icono, (44, 44))
                ventana.blit(img, img.get_rect(center=(r.centerx, r.centery - 2)))
                t_cant = self.font_sm.render(f"x{slot['cantidad']}", True, (130, 255, 165))
                ventana.blit(t_cant, (r.right - t_cant.get_width() - 6, r.bottom - 22))

        # Caja de detalle del objeto seleccionado
        det = pygame.Rect(px + 34, py + 286, ancho - 68, 64)
        pygame.draw.rect(ventana, (14, 18, 28), det, border_radius=10)
        pygame.draw.rect(ventana, (60, 82, 120), det, width=1, border_radius=10)

        slot_sel = inventario.obtener_seleccionado()
        if slot_sel:
            info = INFO_ITEMS[slot_sel["tipo"]]
            ventana.blit(
                self.font_sm.render(f"{info['nombre']} (Cantidad: {slot_sel['cantidad']})", True, (255, 225, 120)),
                (det.x + 14, det.y + 10),
            )
            ventana.blit(self.font_xs.render(info["desc"], True, (220, 230, 245)), (det.x + 14, det.y + 34))
        else:
            ventana.blit(self.font_xs.render("Ranura vacía. Recoge botiquines, munición o cristales del mapa.", True, (160, 175, 195)), (det.x + 14, det.y + 22))

        # Botones de acción
        self.inv_btn_usar = pygame.Rect(px + 38, py + 364, 155, 38)
        self.inv_btn_descartar = pygame.Rect(px + 205, py + 364, 155, 38)
        self.inv_btn_cerrar = pygame.Rect(px + 372, py + 364, 150, 38)

        for rect, txt, bg, bd in [
            (self.inv_btn_usar, "[ENTER] Utilizar", (40, 130, 85), (120, 255, 165)),
            (self.inv_btn_descartar, "[X] Descartar", (135, 55, 55), (255, 135, 125)),
            (self.inv_btn_cerrar, f"[{nombre_tecla(config.tecla_de('inventario'))}] Cerrar", (45, 60, 90), (140, 185, 240)),
        ]:
            pygame.draw.rect(ventana, bg, rect, border_radius=8)
            pygame.draw.rect(ventana, bd, rect, width=2, border_radius=8)
            t = self.font_sm.render(txt, True, (255, 255, 255))
            ventana.blit(t, t.get_rect(center=rect.center))

    def dibujar_menu_configuracion(self, ventana, config, cursor_idx, submodo_controles=False, esperando_tecla=None):
        """Menú de configuración interactivo: volumen, resolución, dificultad, tutorial y controles."""
        w, h = ventana.get_size()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((10, 14, 24, 235))
        ventana.blit(overlay, (0, 0))

        ancho = min(680, w - 40)
        alto = min(580, h - 40)
        px = (w - ancho) // 2
        py = (h - alto) // 2
        panel = pygame.Rect(px, py, ancho, alto)
        pygame.draw.rect(ventana, (20, 26, 40), panel, border_radius=16)
        pygame.draw.rect(ventana, (90, 165, 245), panel, width=3, border_radius=16)

        tit_txt = "CONFIGURACIÓN — CONTROLES" if submodo_controles else "MENÚ DE CONFIGURACIÓN"
        tit = self.font_lg.render(tit_txt, True, (255, 220, 105))
        ventana.blit(tit, tit.get_rect(center=(panel.centerx, py + 34)))

        self.cfg_row_rects = []

        if not submodo_controles:
            res_w, res_h = config.obtener_resolucion()
            opciones = [
                ("Volumen Música", f"{int(round(config.volumen_musica * 100))}%", config.volumen_musica),
                ("Volumen Efectos (SFX)", f"{int(round(config.volumen_sfx * 100))}%", config.volumen_sfx),
                ("Resolución de Pantalla", f"<  {res_w} x {res_h}  >", None),
                ("Pantalla Completa", "Activada" if config.pantalla_completa else "Desactivada", None),
                ("Dificultad", f"<  {config.dificultad}  >", None),
                ("Tutorial Interactivo", "Activado" if config.tutorial_activo else "Desactivado", None),
                ("Configurar Controles", "Remapear teclas →", None),
                ("Restablecer Valores", "Volver a configuración inicial", None),
            ]
            y = py + 76
            row_h = 46
            for idx, (nombre, valor, slider) in enumerate(opciones):
                r = pygame.Rect(px + 28, y, ancho - 56, row_h)
                self.cfg_row_rects.append(r)
                sel = idx == cursor_idx
                pygame.draw.rect(ventana, (32, 44, 68) if sel else (24, 30, 46), r, border_radius=8)
                pygame.draw.rect(ventana, (110, 195, 255) if sel else (55, 75, 110), r, width=2 if sel else 1, border_radius=8)

                ventana.blit(self.font_sm.render(nombre, True, (235, 242, 255)), (r.x + 16, r.y + 13))

                if slider is not None:
                    bar_x = r.right - 220
                    bar_y = r.y + 17
                    bar_w = 135
                    pygame.draw.rect(ventana, (45, 55, 78), (bar_x, bar_y, bar_w, 10), border_radius=5)
                    pygame.draw.rect(ventana, (90, 225, 145), (bar_x, bar_y, int(bar_w * slider), 10), border_radius=5)
                    t_v = self.font_sm.render(valor, True, (255, 230, 120))
                    ventana.blit(t_v, (bar_x + bar_w + 14, r.y + 13))
                else:
                    t_v = self.font_sm.render(valor, True, (130, 240, 180) if sel else (200, 215, 235))
                    ventana.blit(t_v, (r.right - t_v.get_width() - 16, r.y + 13))
                y += row_h + 7

            ayuda = "↑/↓ Elegir   •   ←/→ Ajustar   •   ENTER Seleccionar   •   ESC Guardar y Volver"
        else:
            y = py + 72
            row_h = 30
            for idx, (acc, desc) in enumerate(ACCIONES_ORDEN):
                r = pygame.Rect(px + 28, y, ancho - 56, row_h)
                self.cfg_row_rects.append(r)
                sel = idx == cursor_idx
                esperando = esperando_tecla == acc
                pygame.draw.rect(ventana, (45, 55, 84) if sel else (24, 30, 46), r, border_radius=6)
                pygame.draw.rect(ventana, (255, 215, 90) if esperando else ((110, 195, 255) if sel else (50, 70, 100)), r, width=1, border_radius=6)

                ventana.blit(self.font_xs.render(desc, True, (230, 238, 250)), (r.x + 12, r.y + 6))
                if esperando:
                    val_txt = ">>> PULSA UNA TECLA <<<"
                    col_v = (255, 225, 90)
                else:
                    val_txt = nombre_tecla(config.tecla_de(acc))
                    col_v = (130, 255, 175)
                t_k = self.font_xs.render(val_txt, True, col_v)
                ventana.blit(t_k, (r.right - t_k.get_width() - 14, r.y + 6))
                y += row_h + 3

            # Fila final para restablecer controles
            r_reset = pygame.Rect(px + 28, y + 4, ancho - 56, 32)
            self.cfg_row_rects.append(r_reset)
            sel_res = cursor_idx == len(ACCIONES_ORDEN)
            pygame.draw.rect(ventana, (90, 42, 46) if sel_res else (55, 30, 35), r_reset, border_radius=6)
            t_res = self.font_sm.render("Restablecer controles por defecto", True, (255, 195, 185))
            ventana.blit(t_res, t_res.get_rect(center=r_reset.center))

            ayuda = "↑/↓ Elegir acción   •   ENTER / Clic para asignar tecla   •   ESC Volver"

        self.cfg_btn_volver = pygame.Rect(panel.centerx - 95, panel.bottom - 52, 190, 34)
        pygame.draw.rect(ventana, (45, 65, 100), self.cfg_btn_volver, border_radius=8)
        pygame.draw.rect(ventana, (140, 195, 255), self.cfg_btn_volver, width=1, border_radius=8)
        t_v = self.font_sm.render("[ESC] Guardar y Volver", True, (255, 255, 255))
        ventana.blit(t_v, t_v.get_rect(center=self.cfg_btn_volver.center))

        t_ayu = self.font_xs.render(ayuda, True, (185, 200, 225))
        ventana.blit(t_ayu, t_ayu.get_rect(center=(panel.centerx, panel.bottom - 68)))

    def dibujar_tablero_estadisticas(self, ventana, estado, inventario, config, modo="PAUSA"):
        """Tablero unificado que muestra estadísticas globales en PAUSA, GAME_OVER y VICTORIA."""
        w, h = ventana.get_size()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 210))
        ventana.blit(overlay, (0, 0))

        ancho, alto = min(640, w - 40), min(490, h - 40)
        px = (w - ancho) // 2
        py = (h - alto) // 2
        panel = pygame.Rect(px, py, ancho, alto)

        if modo == "VICTORIA":
            col_borde = (90, 235, 130)
            col_fondo = (18, 34, 24)
            col_tit = (120, 255, 150)
            titulo = "¡VICTORIA!"
            subtitulo = "Has superado los 5 niveles y oleadas desde la trinchera."
        elif modo == "GAME_OVER":
            col_borde = (230, 70, 70)
            col_fondo = (36, 18, 20)
            col_tit = (255, 95, 95)
            titulo = "GAME OVER"
            subtitulo = "Te has quedado sin vidas en combate."
        else:
            col_borde = (85, 150, 235)
            col_fondo = (20, 26, 40)
            col_tit = (255, 220, 95)
            titulo = "JUEGO EN PAUSA"
            subtitulo = f"Tablero de Estadísticas • Dificultad: {config.dificultad}"

        pygame.draw.rect(ventana, col_fondo, panel, border_radius=16)
        pygame.draw.rect(ventana, col_borde, panel, width=3, border_radius=16)

        t_tit = self.font_xl.render(titulo, True, col_tit)
        ventana.blit(t_tit, t_tit.get_rect(center=(w // 2, py + 46)))

        t_sub = self.font_xs.render(subtitulo, True, (220, 230, 245))
        ventana.blit(t_sub, t_sub.get_rect(center=(w // 2, py + 88)))
        pygame.draw.line(ventana, col_borde, (px + 32, py + 110), (px + ancho - 32, py + 110), 2)

        datos = estado.resumen_tablero()
        filas = [
            ("Nivel actual", datos["nivel"], (255, 225, 120)),
            ("Oleada actual", datos["oleada"], (180, 225, 255)),
            ("Vidas restantes", datos["vidas"], (255, 120, 130)),
            ("Muertes", datos["muertes"], (255, 175, 135)),
            ("Enemigos restantes", datos["enemigos_restantes"], (255, 210, 120)),
            ("Enemigos eliminados", datos["enemigos_eliminados"], (120, 255, 155)),
            ("Puntaje total", datos["puntaje"], (255, 240, 100)),
            ("Tiempo de partida", datos["tiempo"], (160, 215, 255)),
            ("Flujo de objetos", datos["objetos"], (200, 245, 215)),
            ("En inventario", f"Botiquines: {inventario.contar('botiquin')} | Llaves: {inventario.contar('llave')}", (175, 220, 255)),
        ]

        caja = pygame.Rect(px + 34, py + 124, ancho - 68, 286)
        pygame.draw.rect(ventana, (14, 18, 28), caja, border_radius=12)
        pygame.draw.rect(ventana, (60, 82, 120), caja, width=1, border_radius=12)

        y_f = caja.y + 12
        for etiqueta, valor, col_val in filas:
            pygame.draw.line(ventana, (30, 38, 56), (caja.x + 14, y_f + 22), (caja.right - 14, y_f + 22), 1)
            ventana.blit(self.font_sm.render(etiqueta + ":", True, (195, 208, 228)), (caja.x + 20, y_f))
            t_val = self.font_sm.render(valor, True, col_val)
            ventana.blit(t_val, (caja.right - t_val.get_width() - 20, y_f))
            y_f += 27

        if modo == "PAUSA":
            txt_pie = f"[{nombre_tecla(config.tecla_de('pausa'))}/ESC] Reanudar  |  [O] Config  |  [R] Reiniciar  |  [Q] Inicio"
        else:
            txt_pie = "[R / ENTER] Jugar de nuevo   |   [M] Menú Inicio   |   [ESC] Salir"

        t_pie = self.font_sm.render(txt_pie, True, (240, 245, 255))
        ventana.blit(t_pie, t_pie.get_rect(center=(w // 2, py + alto - 34)))

    def dibujar_banner_central(self, ventana, titulo, subtitulo, color_borde=(90, 180, 255)):
        w = ventana.get_width()
        panel = pygame.Rect(w // 2 - 265, 116, 530, 84)
        s = pygame.Surface((panel.width, panel.height), pygame.SRCALPHA)
        s.fill((14, 20, 32, 220))
        ventana.blit(s, panel.topleft)
        pygame.draw.rect(ventana, color_borde, panel, width=2, border_radius=12)

        t1 = self.font_lg.render(titulo, True, (255, 230, 120))
        t2 = self.font_sm.render(subtitulo, True, (220, 235, 255))
        ventana.blit(t1, t1.get_rect(center=(panel.centerx, panel.y + 29)))
        ventana.blit(t2, t2.get_rect(center=(panel.centerx, panel.y + 60)))
