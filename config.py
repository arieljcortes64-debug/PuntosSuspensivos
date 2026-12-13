import os
import sys
import pygame

BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def resource_path(rel_path):
    return os.path.join(BASE_DIR, *rel_path.split("/"))

WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080
FPS = 60
TITLE = "Puntos Suspensivos"

SPEED = 8
HEARTHS = 3
ROUNDS_TO_WIN = 3
CTF_POINTS_TO_WIN = 3 # > eto de aca e para el captura la bandera :sparkles:
# Sprites

SCALED_MAP = 7

SKINDEFAULT = "Source/Sprites/Player/tank_body_1.png"
SKINDESERT = "Source/Sprites/Player/tank_body_desert_1.png"
SKINFACTORY = "Source/Sprites/Player/tank_body_future_1.png"
SKINJUNGLE = "Source/Sprites/Player/tank_body_jungle_1.png"
SKINENEMY = "Source/Sprites/Player/tank_body_carmesi_1.png"

PLAYERSPRITE1 = SKINDEFAULT
PLAYERSPRITE2 = SKINENEMY

TANKBODY_FRAMES = [f"Source/Sprites/Player/tank_body_{i}.png" for i in range(1, 5)]
TANKTURRET_FRAMES = [f"Source/Sprites/Player/tank_turret_{i}.png" for i in range(1, 5)]
BULLET_FRAMES = [f"Source/Sprites/Objects/bullet_{i}.png" for i in range(1, 5)]
EXPLOSION_FRAMES = [f"Source/Sprites/Objects/explosion_{i}.png" for i in range(1, 7)]

TANK_SKINS = {
    "default": {
        "body": [f"Source/Sprites/Player/tank_body_{i}.png" for i in range(1, 5)],
        "turret": [f"Source/Sprites/Player/tank_turret_{i}.png" for i in range(1, 5)],
        "turret_pivot_y": 0.035,
        "turret_width": 265,
    },
    "desert": {
        "body": [
            f"Source/Sprites/Player/tank_body_desert_{i}.png" for i in range(1, 5)
        ],
        "turret": [
            f"Source/Sprites/Player/tank_turret_desert_{i}.png" for i in range(1, 5)
        ],
        "turret_pivot_y": 0.236,
    },
    "future": {
        "body": [
            f"Source/Sprites/Player/tank_body_future_{i}.png" for i in range(1, 5)
        ],
        "turret": [
            f"Source/Sprites/Player/tank_turret_future_{i}.png" for i in range(1, 5)
        ],
        "turret_pivot_y": 0.232,
    },
    "jungle": {
        "body": [
            f"Source/Sprites/Player/tank_body_jungle_{i}.png" for i in range(1, 5)
        ],
        "turret": [
            f"Source/Sprites/Player/tank_turret_jungle_{i}.png" for i in range(1, 5)
        ],
        "turret_pivot_y": 0.217,
    },
    "carmesi": {
        "body": [
            f"Source/Sprites/Player/tank_body_carmesi_{i}.png" for i in range(1, 5)
        ],
        "turret": [
            f"Source/Sprites/Player/tank_turret_carmesi_{i}.png" for i in range(1, 5)
        ],
        "turret_pivot_y": 0.235,
    },
}

DROP_TYPES = {
    "shield": {
        "color": (90, 210, 255),
        "sprite": "Source/Sprites/Objects/orb_shield.png",
        "weight": 22 * 0.4,
    },
    "crossbow": {
        "color": (255, 165, 50),
        "sprite": "Source/Sprites/Objects/orb_crossbow.png",
        "weight": 22 * 0.4,
    },
    "heal": {
        "color": (80, 230, 110),
        "sprite": "Source/Sprites/Objects/orb_heal.png",
        "weight": 18 * 0.4,
    },
    "rapid_fire": {
        "color": (255, 220, 70),
        "sprite": "Source/Sprites/Objects/orb_shootSpeed.png",
        "weight": 16 * 0.4,
    },
    "speed": {
        "color": (255, 240, 80),
        "sprite": "Source/Sprites/Objects/orb_movementSpeed.png",
        "weight": 12 * 0.4,
    },
    "instakill": {
        "color": (235, 65, 85),
        "sprite": "Source/Sprites/Objects/orb_instakill.png",
        "weight": 10,
    },
}

FLAG_SPRITES = {
    "P1": "Source/Sprites/Objects/BlueFlag.png",
    "P2": "Source/Sprites/Objects/RedFlag.png",
}

MUSIC = {
    "menu_music": "Source/SFX/piano_menu_loop.wav",
    "pvp_music": "Source/SFX/piano_pvp_loop.wav",
    "infinito_music": "Source/SFX/piano_infinito_loop.wav",
}

MAP_PREVIEWS = {
    "default": "Source/Sprites/Map/MapDefault.png",
    "desert": "Source/Sprites/Map/MapDesert.png",
    "factory": "Source/Sprites/Map/MapFactory.png",
    "hordas": "Source/Sprites/Map/MapHordas.png",
}
MAPS = {
    "default": "Source/Sprites/Map/MapDefault.tmx",
    "desert": "Source/Sprites/Map/MapDesert.tmx",
    "factory": "Source/Sprites/Map/MapFactory.tmx",
    "hordas": "Source/Sprites/Map/MapHordas.tmx",
}

GUISPRITES = {
    "b_blue": "Source/Sprites/GUI/btn_blue.png",
    "b_gold": "Source/Sprites/GUI/btn_gold.png",
    "b_red": "Source/Sprites/GUI/btn_red.png",
    "heart_gold": "Source/Sprites/GUI/heart_gold.png",
    "heart_empty": "Source/Sprites/GUI/heart_empty.png",
    "heart_broken": "Source/Sprites/GUI/heart_broken.png",
    "heart_red": "Source/Sprites/GUI/heart_red.png",
    "icon_trophy": "Source/Sprites/GUI/icon_trophy.png",
    "icon_guns": "Source/Sprites/GUI/icon_guns.png",
    "icon_Lan": "Source/Sprites/GUI/icon_bars.png",
    "tittle": "Source/Sprites/GUI/Tittle.png",
    "bg": "Source/Sprites/GUI/BG_MainMenu.jpg",
    "p1_controls": "Source/Sprites/GUI/player1_controls.png",
    "p2_controls": "Source/Sprites/GUI/player2_controls.png",
    "lan_controls": "Source/Sprites/GUI/lan_controls.png",
    "select_bg": "Source/Sprites/GUI/select_menu_bg.jpg",
    "pausa": "Source/Sprites/GUI/pausa.png",
    "victory": "Source/Sprites/GUI/victory.png",
    "defeat": "Source/Sprites/GUI/defeat.png",
    "hud": "Source/Sprites/GUI/HUD.png",
    "hud_hordas": "Source/Sprites/GUI/HUD_hordas.png",
    "hud_flag": "Source/Sprites/GUI/HUD_flag.png",
    "icon_crossbow": "Source/Sprites/GUI/icon_crossbow.png",
    "icon_instakill": "Source/Sprites/GUI/icon_instakill.png",
    "icon_shoot_speed": "Source/Sprites/GUI/icon_shootspeed.png",
    "icon_speed": "Source/Sprites/GUI/icon_speed.png",
}

FONT = "Source/Fonts/VCR_OSD_MONO.ttf"

# Jugador, Bots y Drops
PLAYER_SIZE = (80, 80)
PLAYER_HITBOX_SHRINK = (-32, -32)

BOT_DIFFICULTIES = {
    "facil": {
        "speed_mult": 0.45,
        "shoot_cooldown": 1300,
        "aim_spread": 18,
        "keep_distance": 320,
        "dodge_chance": 0.15,
        "orb_seek_range": 120,
        "lead_factor": 0.0,
    },
    "medio": {
        "speed_mult": 0.65,
        "shoot_cooldown": 800,
        "aim_spread": 8,
        "keep_distance": 250,
        "dodge_chance": 0.45,
        "orb_seek_range": 220,
        "lead_factor": 0.45,
    },
    "dificil": {
        "speed_mult": 0.85,
        "shoot_cooldown": 480,
        "aim_spread": 2,
        "keep_distance": 190,
        "dodge_chance": 0.80,
        "orb_seek_range": 280,
        "lead_factor": 0.80,
    },
    "nightmare": {
        "speed_mult": 1.0,
        "shoot_cooldown": 280,
        "aim_spread": 0,
        "keep_distance": 170,
        "dodge_chance": 0.95,
        "orb_seek_range": 350,
        "lead_factor": 1.2,
    },
}

# Controles
DEFAULT_P1_CONTROLS = {
    "left": pygame.K_a,
    "right": pygame.K_d,
    "up": pygame.K_w,
    "down": pygame.K_s,
    "shoot": pygame.K_SPACE,
    "shoot_mouse": 0,
    "dash": pygame.K_q,
    "special": pygame.K_e,
}

DEFAULT_P2_CONTROLS = {
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
    "shoot": pygame.K_RETURN,
    "shoot_mouse": None,
    "dash": pygame.K_RSHIFT,
    "special": pygame.K_RCTRL,
}

SFX = {
    "shoot": "Source/SFX/shoot.wav",
    "shoot_special": "Source/SFX/shoot_special.wav",
    "shoot_instakill": "Source/SFX/shoot_instakill.wav",
    "bullet_wall_hit": "Source/SFX/bullet_wall_hit.wav",
    "tank_hit": "Source/SFX/tank_hit.wav",
    "shield_break": "Source/SFX/shield_break.wav",
    "tank_explosion": "Source/SFX/tank_explosion.wav",
    "dash": "Source/SFX/dash.wav",
    "pickup_heal": "Source/SFX/pickup_heal.wav",
    "pickup_shield": "Source/SFX/pickup_shield.wav",
    "pickup_powerup": "Source/SFX/pickup_powerup.wav",
    "pickup_instakill": "Source/SFX/pickup_instakill.wav",
    "new_wave": "Source/SFX/new_wave.wav",
    "victory": "Source/SFX/victory.wav",
    "defeat": "Source/SFX/defeat.wav",
    "ui_hover": "Source/SFX/ui_hover.wav",
    "ui_click": "Source/SFX/ui_click.wav",
    "ui_switch": "Source/SFX/ui_switch.wav",
    "ui_back": "Source/SFX/ui_back.wav",
    "ui_pause": "Source/SFX/ui_pause.wav",
}

SFX_VOLUME = {
    "bullet_wall_hit": 0.32,
    "ui_hover": 0.35,
    "shoot": 0.75,
}

SFX_DELAY = {
    "bullet_wall_hit": 85,
    "shoot": 45,
    "ui_hover": 40,
}

BOT_COMMENTS = {
    "on_kill": [
        "¡Un chimpancé sin ojos dispararía mejor!",
        "¡Demasiado lento!",
        "¿Estabas apuntando a la pared?",
        "Mi abuela esquiva mejor que eso...",
        "¡Directo al respawn!",
        "¿Eso fue todo?",
    ],
    "on_death": [
        "¡Suerte de principiante!",
        "¡Eso fue lag!",
        "Ya verás en la siguiente...",
        "¡Me diste de pura casualidad!",
        "¡Noooo!",
    ],
    "on_flag_steal": [
        "¡Me llevo esto!",
        "¡Atrápame si puedes!",
        "¡Bandera mía!",
    ],
    "on_instakill": [
        "¡Corre ahora!",
        "¡Un tiro y adiós!",
        "¡Ahora sí despídete!",
    ],
    "on_hit": [
        "¡Oye, eso duele!",
        "¡Apenas un rasguño!",
        "¿Eso es todo lo que tienes?",
    ],
}


def _resolve_assets(value):
    if isinstance(value, str) and value.startswith("Source/"):
        return resource_path(value)
    if isinstance(value, list):
        return [_resolve_assets(v) for v in value]
    if isinstance(value, dict):
        return {k: _resolve_assets(v) for k, v in value.items()}
    return value


for _name, _val in list(globals().items()):
    if _name.isupper():
        globals()[_name] = _resolve_assets(_val)

