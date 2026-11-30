WINDOW_WIDTH = 1800
WINDOW_HEIGHT = 1080
FPS = 60
TITLE = "Puntos Suspensivos"

SPEED = 8
HEARTHS = 3

# Sprites

SCALED_MAP = 7

SKINDEFAULT = "Source/Sprites/Player/tank_body_1.png"
SKINDESERT = 0
SKINFACTORY = 0
SKINENEMY = 0

PLAYERSPRITE1 = SKINDEFAULT
PLAYERSPRITE2 = SKINDEFAULT

TANKBODY_FRAMES = [f"Source/Sprites/Player/tank_body_{i}.png" for i in range(1, 5)]
TANKTURRET_FRAMES = [f"Source/Sprites/Player/tank_turret_{i}.png" for i in range(1, 5)]
BULLET_FRAMES = [f"Source/Sprites/Objects/bullet_{i}.png" for i in range(1, 5)]
EXPLOSION_FRAMES = [f"Source/Sprites/Objects/explosion_{i}.png" for i in range(1, 7)]


MAP_DEFAULT = "Source/Sprites/Map/MapDefault.tmx"
MAP_DESERT = "Source/Sprites/Map/MapDesert.tmx"
MAP_FACTORY = "Source/Sprites/Map/MapFactory.tmx"

MAPS = {
    "default": "Source/Sprites/Map/MapDefault.tmx",
    "desert": "Source/Sprites/Map/MapDesert.tmx",
    "factory": "Source/Sprites/Map/MapFactory.tmx",
}
CURRENT_MAP = MAP_FACTORY


GUISPRITES = {
    "b_blue": "Source/Sprites/GUI/btn_blue.png",
    "b_gold": "Source/Sprites/GUI/btn_gold.png",
    "b_red": "Source/Sprites/GUI/btn_red.png",
    "heart_gold": "Source/Sprites/GUI/heart_gold.png",
    "heart_empty": "Source/Sprites/GUI/heart_empty.png",
    "heart_broken": "Source/Sprites/GUI/heart_broken.png",
    "icon_trophy": "Source/Sprites/GUI/icon_trophy.png",
    "icon_guns": "Source/Sprites/GUI/icon_guns.png",
    "icon_Lan": "Source/Sprites/GUI/icon_bars.png",
    "tittle": "Source/Sprites/GUI/Tittle.png",
}

FONT = "Source/Fonts/VCR_OSD_MONO.ttf"
