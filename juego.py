import inspect
import sys
import pygame
import config as st
import os
from game_logic import GameSession
from gui import *
from sfx import *

# config en general wiwiwi

pygame.init()
init_audio()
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


def start_or_reload_match(session, menu_config):
    is_custom = menu_config.bot_difficulty == "custom"
    kwargs = {
        "map_name": menu_config.map_name,
        "mode": menu_config.mode,
        "bot_difficulty": "medio" if is_custom else menu_config.bot_difficulty,
        "p1_skin": menu_config.p1_skin,
        "p2_skin": menu_config.p2_skin,
    }
    supported = inspect.signature(GameSession.load_match).parameters
    if "custom_bot_config" in supported:
        kwargs["custom_bot_config"] = (
            dict(menu_config.custom_bot_config) if is_custom else None
        )

    if session is None:
        return GameSession(**kwargs)
    session.load_match(**kwargs)
    return session


menu_config = MenuConfig()
sfx_volume(menu_config.sfx_volume)
screens = {
    "main_menu": MainMenu(),
    "play_type": PlayTypeScreen(),
    "pvp_menu": PvPMenu(menu_config),
    "pvbot_menu": PvBotMenu(menu_config),
    "custom_bot": CustomBotScreen(menu_config),
    "skin_select": SkinSelector(menu_config),
    "lan_lobby": LanLobbyScreen(menu_config),
    "controls": ControlsScreen(),
    "settings": SettingsScreen(menu_config),
}

current_state = "main_menu"
play_music("menu_music", menu_config.music_volume)

game_font = get_font(34)
session = None
hud = GameHUD()
pause_menu = PauseOverlay()
result_screen = ResultScreen()

while True:
    mouse_pos = window_to_logical(pygame.mouse.get_pos())
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.VIDEORESIZE:
            handle_window_resize()
            continue
        if event.type in (
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
            pygame.MOUSEMOTION,
        ):
            event = pygame.event.Event(
                event.type, {**event.dict, "pos": window_to_logical(event.pos)}
            )
        if current_state == "playing":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                play_sfx("ui_pause")
                current_state = "paused"

        elif current_state == "paused":
            action = pause_menu.handle_event(event)
            if action == "resume":
                current_state = "playing"
            elif action == "restart":
                session = start_or_reload_match(session, menu_config)
                current_state = "playing"
            elif action == "main_menu":
                current_state = "main_menu"
                play_music("menu_music", menu_config.music_volume)

        elif current_state == "result":
            action = result_screen.handle_event(event)
            if action == "start_match":
                session = start_or_reload_match(session, menu_config)
                track = (
                    "infinito_music" if menu_config.mode == "hordas" else "pvp_music"
                )
                play_music(track, menu_config.music_volume)
                current_state = "playing"
            elif action == "main_menu":
                current_state = "main_menu"
                play_music("menu_music", menu_config.music_volume)

        else:
            action = screens[current_state].handle_event(event)
            if action == "quit":
                pygame.quit()
                sys.exit()
            elif action == "start_match":
                session = start_or_reload_match(session, menu_config)
                track = (
                    "infinito_music" if menu_config.mode == "hordas" else "pvp_music"
                )
                play_music(track, menu_config.music_volume)
                current_state = "playing"
            elif action in screens:
                current_state = action

    # Actualizar y dibujar según el estado actual
    if current_state == "playing":
        session.update(mouse_pos=mouse_pos)
        session.draw(screen, game_font)
        hud.draw(screen, session)

        if getattr(session, "match_over", False):
            if session.mode == "hordas":
                result_screen.set_result(
                    False,
                    f"LLEGASTE A LA RONDA {session.wave}",
                    f"Score: {getattr(session, 'hordas_score', 0)}  |  Bajas: {session.player1.score}",
                )
                play_sfx("defeat")
            else:
                is_win = (session.winner == "Jugador 1") or (
                    session.mode == "1v1_local"
                )
                result_screen.set_result(
                    is_win,
                    f"Ganador: {session.winner}",
                    f"Rondas: {session.player1.score} - {session.player2.score}",
                )
                play_sfx("victory" if is_win else "defeat")
            current_state = "result"
            play_music("menu_music", menu_config.music_volume)

    elif current_state == "paused":
        session.draw(screen, game_font)
        hud.draw(screen, session)
        pause_menu.update(mouse_pos)
        pause_menu.draw(screen)

    elif current_state == "result":
        session.draw(screen, game_font)
        hud.draw(screen, session)
        result_screen.update(mouse_pos)
        result_screen.draw(screen)

    else:
        active_screen = screens[current_state]
        active_screen.update(mouse_pos)
        active_screen.draw(screen)
    present(screen)
    clock.tick(st.FPS)
