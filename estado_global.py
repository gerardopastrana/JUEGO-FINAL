import pygame


class EstadoGlobal:
    """Clase de estado global para estadísticas, vidas, progreso e inventario."""

    def __init__(self, total_niveles=5):
        self.total_niveles = total_niveles
        self.reiniciar()

    def reiniciar(self, vidas_iniciales=3, puntaje_mult=1.0, dificultad="Normal"):
        # Vidas y salud del jugador
        self.vidas_max = vidas_iniciales
        self.vidas = vidas_iniciales
        self.puntaje_mult = puntaje_mult
        self.dificultad = dificultad
        self.salud_max = 100
        self.salud = 100
        self.muertes = 0

        # Progreso de nivel y oleadas
        self.nivel_actual = 1
        self.nombre_nivel = ""
        self.oleada_actual = 1
        self.total_oleadas = 1

        # Enemigos y puntaje
        self.enemigos_restantes = 0
        self.enemigos_eliminados_nivel = 0
        self.enemigos_eliminados_total = 0
        self.puntaje = 0

        # Tiempos (en milisegundos)
        self.tiempo_transcurrido_ms = 0
        self.tiempo_nivel_ms = 0

        # Inventario y flujo de objetos (recolección, acumulación, pérdida)
        self.municion_pistola = 40
        self.municion_pistola_max = 80
        self.municion_metralla = 0
        self.municion_metralla_max = 120
        self.arma_actual = "normal"  # "normal" o "metralla"
        self.metralla_obtenida = False

        self.botiquines = 1
        self.botiquines_max = 5
        self.llaves = 0

        # Power-ups temporales (guardan timestamp de expiración en ms o duración restante en ms)
        self.powerups_restantes_ms = {
            "furia": 0,      # Daño x2
            "velocidad": 0,  # +40% velocidad
            "escudo": 0,     # Reduce daño recibido en 65%
        }

        self.objetos_recolectados = 0
        self.objetos_perdidos = 0

        # Notificaciones flotantes en pantalla: lista de dicts {texto, color, expira_ms}
        self.notificaciones = []

    def agregar_notificacion(self, texto, color=(255, 255, 255), duracion_ms=2600):
        ahora = pygame.time.get_ticks()
        self.notificaciones.append({
            "texto": texto,
            "color": color,
            "expira": ahora + duracion_ms,
        })
        if len(self.notificaciones) > 5:
            self.notificaciones.pop(0)

    def limpiar_notificaciones(self):
        ahora = pygame.time.get_ticks()
        self.notificaciones = [n for n in self.notificaciones if n["expira"] > ahora]

    def actualizar_tiempo(self, dt_ms):
        self.tiempo_transcurrido_ms += dt_ms
        self.tiempo_nivel_ms += dt_ms

        for clave in list(self.powerups_restantes_ms.keys()):
            if self.powerups_restantes_ms[clave] > 0:
                self.powerups_restantes_ms[clave] = max(0, self.powerups_restantes_ms[clave] - dt_ms)
                if self.powerups_restantes_ms[clave] == 0:
                    self.objetos_perdidos += 1
                    nombre = {"furia": "Furia x2", "velocidad": "Velocidad", "escudo": "Escudo Mágico"}[clave]
                    self.agregar_notificacion(f"Power-up expirado: {nombre}", (255, 170, 90))

    def tiene_powerup(self, nombre):
        return self.powerups_restantes_ms.get(nombre, 0) > 0

    def activar_powerup(self, nombre, duracion_ms=12000):
        self.powerups_restantes_ms[nombre] = duracion_ms
        self.objetos_recolectados += 1
        self.puntaje += 75

    def registrar_enemigo_eliminado(self, puntos=100):
        self.enemigos_eliminados_nivel += 1
        self.enemigos_eliminados_total += 1
        self.enemigos_restantes = max(0, self.enemigos_restantes - 1)
        self.puntaje += int(puntos * getattr(self, "puntaje_mult", 1.0))

    def registrar_dano_jugador(self, cantidad):
        if self.tiene_powerup("escudo"):
            cantidad = max(1, int(cantidad * 0.35))
        self.salud = max(0, self.salud - cantidad)
        return cantidad

    def registrar_muerte_jugador(self):
        """Reduce vidas, incrementa muertes y aplica pérdida parcial de objetos al morir."""
        self.muertes += 1
        self.vidas = max(0, self.vidas - 1)
        self.puntaje = max(0, self.puntaje - 150)

        # Pérdida de objetos al morir: pierde power-ups activos, 1 botiquín (si tiene) y parte de munición
        for k in self.powerups_restantes_ms:
            if self.powerups_restantes_ms[k] > 0:
                self.powerups_restantes_ms[k] = 0
                self.objetos_perdidos += 1

        if self.botiquines > 0:
            self.botiquines -= 1
            self.objetos_perdidos += 1

        if self.municion_pistola > 15:
            perdida = min(10, self.municion_pistola - 15)
            self.municion_pistola -= perdida
            self.objetos_perdidos += 1

        if self.vidas > 0:
            self.salud = self.salud_max
            self.agregar_notificacion(
                f"¡Caíste! Reapareciendo... Vidas: {self.vidas} (objetos perdidos)",
                (255, 130, 100),
                3200,
            )
            return True  # Reaparece
        return False  # Game Over

    def usar_botiquin(self):
        if self.botiquines > 0 and self.salud < self.salud_max:
            self.botiquines -= 1
            self.salud = min(self.salud_max, self.salud + 40)
            self.agregar_notificacion("Botiquín usado (+40 Salud)", (120, 255, 150))
            return True
        return False

    def obtener_municion_actual(self):
        return self.municion_metralla if self.arma_actual == "metralla" else self.municion_pistola

    def gastar_municion(self):
        if self.arma_actual == "metralla":
            if self.municion_metralla > 0:
                self.municion_metralla -= 1
                return True
        else:
            if self.municion_pistola > 0:
                self.municion_pistola -= 1
                return True
        return False

    def formato_tiempo(self, ms=None):
        valor = self.tiempo_transcurrido_ms if ms is None else ms
        seg = int(valor // 1000)
        return f"{seg // 60:02d}:{seg % 60:02d}"

    def resumen_tablero(self):
        return {
            "nivel": f"{self.nivel_actual} / {self.total_niveles} ({self.nombre_nivel})",
            "oleada": f"{self.oleada_actual} / {self.total_oleadas}",
            "vidas": f"{self.vidas} / {self.vidas_max}",
            "muertes": str(self.muertes),
            "enemigos_restantes": str(self.enemigos_restantes),
            "enemigos_eliminados": str(self.enemigos_eliminados_total),
            "puntaje": f"{self.puntaje:,}",
            "tiempo": self.formato_tiempo(),
            "objetos": f"Recogidos: {self.objetos_recolectados} | Perdidos: {self.objetos_perdidos}",
        }
