import sys
import pygame
import config as st
import os
from game_logic import GameSession
from gui import *

# config en general wiwiwi

pygame.init()
screen = set_display()
clock = pygame.time.Clock()

current_track = None


def play_music(track_key, volume):
    global current_track
    if current_track == track_key:
        return
    path = st.MUSIC.get(track_key)
    if path and os.path.exists(path):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(-1)
            current_track = track_key
        except pygame.error:
            pass


# aqui esta todo lo de sesion inicial y la fuente del marcador

menu_config = MenuConfig()
screens = {
    "main_menu": MainMenu(),
    "mode_select": ModeSelect(menu_config),
    "skin_select": SkinSelector(menu_config),
    "controls": ControlsScreen(),
    "settings": SettingsScreen(menu_config),
}

current_state = "main_menu"
play_music("menu_music", menu_config.music_volume)

game_font = get_font(34)
session = None

while True:
    mouse_pos = pygame.mouse.get_pos()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if current_state == "playing":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                current_state = "main_menu"
                play_music("menu_music", menu_config.music_volume)
        else:
            action = screens[current_state].handle_event(event)
            if action == "quit":
                pygame.quit()
                sys.exit()
            elif action == "start_match":
                if session is None:
                    session = GameSession(
                        map_name=menu_config.map_name,
                        mode=menu_config.mode,
                        bot_difficulty=menu_config.bot_difficulty,
                    )
                else:
                    session.load_match(
                        map_name=menu_config.map_name,
                        mode=menu_config.mode,
                        bot_difficulty=menu_config.bot_difficulty,
                    )
                track = (
                    "infinito_music" if menu_config.mode == "hordas" else "pvp_music"
                )
                play_music(track, menu_config.music_volume)
                current_state = "playing"
            elif action in screens:
                current_state = action

    # --- Bloque 5: Actualizar y dibujar ---
    if current_state == "playing":
        session.update()
        session.draw(screen, game_font)
    else:
        active_screen = screens[current_state]
        active_screen.update(mouse_pos)
        active_screen.draw(screen)

    pygame.display.update()
    clock.tick(st.FPS)
