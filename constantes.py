WIDTH_WINDOW = 900
HIGH_WINDOW = 700
COLOR_FOUND = (0, 0, 0)
FPS = 60
VELOCIDAD = 5
DELTA = 5

GUN_PATH = "assets/sprites/gun.png"
BULLET_PATH = "assets/sprites/bullet.png"
VELOCIDAD_BULLET = 14

# Sprite principal del jugador (player67)
PLAYER67_PATH = "assets/sprites/player67.png"

# Sprites de objetos
METRALLA_PATH = "assets/sprites/metralla.png"
MUNICION_PATH = "assets/sprites/municion.png"
CRISTAL_PATH = "assets/tiles/CristalMagico_32x32_PNG_PI3.png"
POSIONES_PATH = "assets/tiles/posiones.png"

# Configuración de los 5 niveles de supervivencia en trinchera (MAPA1, MAPA2, MAPA3, MAPA4, Z)
NIVELES_CONFIG = [
    {
        "numero": 1,
        "nombre": "Campo en Ruinas",
        "mapa": "assets/tiles/MAPA1.tmx",
        "musica": "assets/sounds/fondo.mp3",
        "trinchera": (24, 30, 300, 580),  # (x, y, w, h) zona de trinchera del jugador
        "oleadas": [
            {"cantidad": 5, "tipos": ["zombi_putrefacto", "esqueleto_acechador"]},
            {"cantidad": 6, "tipos": ["zombi_putrefacto", "esqueleto_acechador", "caballero_oscuro"]},
        ],
    },
    {
        "numero": 2,
        "nombre": "Cementerio Bélico",
        "mapa": "assets/tiles/MAPA2.tmx",
        "musica": "assets/sounds/nivel2_bgm.wav",
        "trinchera": (24, 30, 310, 580),
        "oleadas": [
            {"cantidad": 6, "tipos": ["zombi_putrefacto", "esqueleto_acechador", "caballero_oscuro"]},
            {"cantidad": 7, "tipos": ["esqueleto_acechador", "caballero_oscuro", "minotauro_guerrero"]},
        ],
    },
    {
        "numero": 3,
        "nombre": "Playa Devastada",
        "mapa": "assets/tiles/MAPA3.tmx",
        "musica": "assets/sounds/nivel3_bgm.wav",
        "trinchera": (24, 30, 290, 580),
        "oleadas": [
            {"cantidad": 6, "tipos": ["zombi_putrefacto", "caballero_oscuro", "minotauro_guerrero"]},
            {"cantidad": 7, "tipos": ["esqueleto_acechador", "caballero_oscuro", "minotauro_guerrero"]},
            {"cantidad": 7, "tipos": ["caballero_oscuro", "minotauro_guerrero", "dragon_ancestral"]},
        ],
    },
    {
        "numero": 4,
        "nombre": "Trinchera Tóxica",
        "mapa": "assets/tiles/MAPA4.tmx",
        "musica": "assets/sounds/nivel4_bgm.wav",
        "trinchera": (24, 150, 290, 460),
        "oleadas": [
            {"cantidad": 7, "tipos": ["esqueleto_acechador", "caballero_oscuro", "minotauro_guerrero"]},
            {"cantidad": 8, "tipos": ["caballero_oscuro", "minotauro_guerrero", "dragon_ancestral"]},
            {"cantidad": 8, "tipos": ["minotauro_guerrero", "dragon_ancestral", "caballero_oscuro"]},
        ],
    },
    {
        "numero": 5,
        "nombre": "Zona Cero (Mapa Z)",
        "mapa": "assets/tiles/Z.tmx",
        "musica": "assets/sounds/nivel5_bgm.wav",
        "trinchera": (36, 300, 320, 610),
        "oleadas": [
            {"cantidad": 7, "tipos": ["caballero_oscuro", "minotauro_guerrero", "esqueleto_acechador"]},
            {"cantidad": 8, "tipos": ["minotauro_guerrero", "dragon_ancestral", "caballero_oscuro"]},
            {"cantidad": 9, "tipos": ["minotauro_guerrero", "dragon_ancestral", "zombi_putrefacto"]},
            {"cantidad": 7, "tipos": ["dragon_ancestral", "minotauro_guerrero"]},
        ],
    },
        {
        "numero": 6,
        "nombre": "Nombre del nivel",
        "mapa": "assets/maps/tu_mapa.tmx",
        "trinchera": (110, 290, 220, 210),   # (x, y, ancho, alto)
        "musica": "...",                      # igual que en tus otros niveles
        "oleadas": [
            {"cantidad": 5, "tipos": ["zombi_putrefacto"]},
            {"cantidad": 6, "tipos": ["zombi_putrefacto", "dragon_ancestral"]},
        ],
    },
]
