import math
import os
import struct
import wave
import pygame


def _escribir_wav_mono(ruta, muestras, sample_rate=22050):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with wave.open(ruta, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for m in muestras:
            val = max(-32767, min(32767, int(m * 32767)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def _generar_tono_barrido(f_ini, f_fin, duracion, volumen=0.35, forma="square", sample_rate=22050):
    n = int(duracion * sample_rate)
    out = []
    fase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        freq = f_ini + (f_fin - f_ini) * t
        fase += 2 * math.pi * freq / sample_rate
        env = (1.0 - t) * min(1.0, i / 120.0)
        if forma == "square":
            s = 1.0 if math.sin(fase) >= 0 else -1.0
        elif forma == "saw":
            s = 2.0 * ((fase / (2 * math.pi)) % 1.0) - 1.0
        else:
            s = math.sin(fase)
        out.append(s * volumen * env)
    return out


def _generar_arpegio(notas, dur_nota, volumen=0.32, forma="triangle", sample_rate=22050):
    out = []
    for freq in notas:
        n = int(dur_nota * sample_rate)
        for i in range(n):
            t = i / max(1, n - 1)
            env = (1.0 - t * 0.85) * min(1.0, i / 80.0)
            fase = 2 * math.pi * freq * (i / sample_rate)
            if forma == "square":
                s = 1.0 if math.sin(fase) >= 0 else -1.0
            elif forma == "triangle":
                s = 2.0 * abs(2.0 * ((fase / (2 * math.pi)) % 1.0) - 1.0) - 1.0
            else:
                s = math.sin(fase)
            out.append(s * volumen * env)
    return out


def _generar_bgm_loop(progresion, tempo_bpm=128, energia=1.0, sample_rate=22050):
    beat = 60.0 / tempo_bpm
    step = beat / 2.0
    n_step = int(step * sample_rate)
    out = []
    for idx, (bajo, lead) in enumerate(progresion):
        for i in range(n_step):
            t = i / n_step
            tiempo = (idx * step) + (i / sample_rate)
            env_b = max(0.25, 1.0 - t * 0.65)
            env_l = max(0.15, 1.0 - t * 0.85)
            s_bajo = math.sin(2 * math.pi * bajo * tiempo) * 0.25 * env_b
            s_lead = (1.0 if math.sin(2 * math.pi * lead * tiempo) >= 0 else -1.0) * 0.08 * energia * env_l
            out.append((s_bajo + s_lead) * 0.75)
    return out


def asegurar_assets_audio():
    """Genera efectos y pistas BGM faltantes en assets/sounds/ para los 5 niveles."""
    base = "assets/sounds"
    efectos = {
        "salto.wav": lambda: _generar_tono_barrido(220, 560, 0.16, 0.28, "square"),
        "recoleccion.wav": lambda: _generar_arpegio([523.25, 659.25, 783.99], 0.07, 0.30, "triangle"),
        "llave.wav": lambda: _generar_arpegio([587.33, 739.99, 880.0, 1174.66], 0.09, 0.34, "triangle"),
        "nivel_up.wav": lambda: _generar_arpegio([392.0, 493.88, 587.33, 783.99], 0.11, 0.35, "square"),
        "game_over.wav": lambda: _generar_arpegio([349.23, 311.13, 277.18, 220.0], 0.22, 0.36, "saw"),
        "fuego.wav": lambda: _generar_tono_barrido(480, 130, 0.22, 0.26, "saw"),
    }
    for archivo, fn in efectos.items():
        ruta = os.path.join(base, archivo)
        if not os.path.exists(ruta):
            _escribir_wav_mono(ruta, fn())

    # Pistas de música para niveles 2, 3, 4 y 5 (nivel 1 usa fondo.mp3)
    bgms = {
        "nivel2_bgm.wav": (
            [(130.81, 523.25), (130.81, 587.33), (110, 493.88), (110, 440),
             (98, 392), (110, 440), (123.47, 493.88), (130.81, 523.25)] * 2,
            124, 0.85
        ),
        "nivel3_bgm.wav": (
            [(110, 440), (110, 523.25), (130.81, 493.88), (146.83, 587.33),
             (110, 440), (98, 392), (130.81, 523.25), (123.47, 493.88)] * 2,
            132, 0.9
        ),
        "nivel4_bgm.wav": (
            [(98, 392), (98, 466.16), (116.54, 440), (130.81, 523.25),
             (98, 392), (87.31, 349.23), (116.54, 466.16), (110, 440)] * 2,
            140, 1.0
        ),
        "nivel5_bgm.wav": (
            [(82.41, 329.63), (82.41, 440), (98, 493.88), (110, 523.25),
             (123.47, 587.33), (110, 523.25), (98, 440), (87.31, 392)] * 2,
            152, 1.15
        ),
    }
    for archivo, (prog, tempo, energia) in bgms.items():
        ruta = os.path.join(base, archivo)
        if not os.path.exists(ruta):
            _escribir_wav_mono(ruta, _generar_bgm_loop(prog, tempo, energia))


class AudioManager:
    """Centraliza música por nivel y efectos de sonido para todas las animaciones."""

    def __init__(self):
        self.habilitado = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            asegurar_assets_audio()
        except Exception as e:
            print("Audio deshabilitado:", e)
            self.habilitado = False

        self.sonidos = {}
        self.musica_actual = None
        self.vol_musica = 0.45
        self.vol_sfx = 0.85
        self._cargar_efectos()

    def aplicar_configuracion(self, config):
        self.vol_musica = max(0.0, min(1.0, config.volumen_musica))
        self.vol_sfx = max(0.0, min(1.0, config.volumen_sfx))
        if not self.habilitado:
            return
        try:
            pygame.mixer.music.set_volume(self.vol_musica)
        except Exception:
            pass
        for clave, s in self.sonidos.items():
            base = 0.55 if clave == "pasos" else 0.85
            try:
                s.set_volume(base * self.vol_sfx)
            except Exception:
                pass

    def _cargar_sonido(self, clave, ruta, volumen=0.85):
        if not self.habilitado or not os.path.exists(ruta):
            return
        try:
            s = pygame.mixer.Sound(ruta)
            s.set_volume(volumen)
            self.sonidos[clave] = s
        except Exception:
            pass

    def _cargar_efectos(self):
        self._cargar_sonido("disparo", "assets/sounds/disparo.mp3", 0.75)
        self._cargar_sonido("escudo", "assets/sounds/escudo.mp3", 0.85)
        self._cargar_sonido("espada", "assets/sounds/sonidoespada.mp3", 0.85)
        self._cargar_sonido("hacha", "assets/sounds/giroespada.mp3", 0.85)
        self._cargar_sonido("golpe", "assets/sounds/golpefuerte.mp3", 0.85)
        self._cargar_sonido("muerte", "assets/sounds/gritodemuerte.mp3", 0.95)
        self._cargar_sonido("monstruo", "assets/sounds/sonidomounstros.mp3", 0.80)
        self._cargar_sonido("victoria", "assets/sounds/victoria.mp3", 0.95)
        self._cargar_sonido("pasos", "assets/sounds/pasos.mp3", 0.55)
        self._cargar_sonido("curar", "assets/sounds/drink.mp3", 0.85)
        self._cargar_sonido("salto", "assets/sounds/salto.wav", 0.70)
        self._cargar_sonido("recoleccion", "assets/sounds/recoleccion.wav", 0.75)
        self._cargar_sonido("llave", "assets/sounds/llave.wav", 0.85)
        self._cargar_sonido("nivel_up", "assets/sounds/nivel_up.wav", 0.85)
        self._cargar_sonido("game_over", "assets/sounds/game_over.wav", 0.90)
        self._cargar_sonido("fuego", "assets/sounds/fuego.wav", 0.65)

    def reproducir(self, clave):
        if not self.habilitado:
            return
        s = self.sonidos.get(clave)
        if s:
            try:
                s.play()
            except Exception:
                pass

    def detener(self, clave):
        if not self.habilitado:
            return
        s = self.sonidos.get(clave)
        if s:
            try:
                s.stop()
            except Exception:
                pass

    def reproducir_musica_nivel(self, ruta_musica):
        if not self.habilitado:
            return
        if not ruta_musica or not os.path.exists(ruta_musica):
            ruta_musica = "assets/sounds/fondo.mp3"
        if self.musica_actual == ruta_musica and pygame.mixer.music.get_busy():
            return
        try:
            pygame.mixer.music.load(ruta_musica)
            pygame.mixer.music.set_volume(self.vol_musica)
            pygame.mixer.music.play(-1)
            self.musica_actual = ruta_musica
        except Exception as e:
            print("No se pudo reproducir música:", ruta_musica, e)
            if ruta_musica != "assets/sounds/fondo.mp3" and os.path.exists("assets/sounds/fondo.mp3"):
                try:
                    pygame.mixer.music.load("assets/sounds/fondo.mp3")
                    pygame.mixer.music.set_volume(self.vol_musica)
                    pygame.mixer.music.play(-1)
                    self.musica_actual = "assets/sounds/fondo.mp3"
                except Exception:
                    pass

    def pausar_musica(self):
        if not self.habilitado:
            return
        try:
            pygame.mixer.music.pause()
        except Exception:
            pass

    def reanudar_musica(self):
        if not self.habilitado:
            return
        try:
            pygame.mixer.music.unpause()
        except Exception:
            pass

    def detener_musica(self):
        if not self.habilitado:
            return
        try:
            pygame.mixer.music.stop()
            self.musica_actual = None
        except Exception:
            pass
