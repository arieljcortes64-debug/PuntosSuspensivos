import inspect
import os
import sys
import time
import pygame
import config as st
from client import LANClient
from game_logic import GameSession
from gui import *
from server import LANServer, PORT as LAN_PORT
from sfx import *

# config en general wiwiwi
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    os.chdir(sys._MEIPASS)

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


def start_or_reload_match(
    session, menu_config, rounds_to_win=None, ctf_p2_mode=None
):
    is_custom = menu_config.bot_difficulty == "custom"
    kwargs = {
        "map_name": menu_config.map_name,
        "mode": menu_config.mode,
        "bot_difficulty": "medio" if is_custom else menu_config.bot_difficulty,
        "p1_skin": menu_config.p1_skin,
        "p2_skin": menu_config.p2_skin,
    }
    supported = inspect.signature(GameSession.load_match).parameters
    if rounds_to_win is not None and "rounds_to_win" in supported:
        kwargs["rounds_to_win"] = rounds_to_win
    if "custom_bot_config" in supported:
        kwargs["custom_bot_config"] = (
            dict(menu_config.custom_bot_config) if is_custom else None
        )
    if ctf_p2_mode is not None and "ctf_p2_mode" in supported:
        kwargs["ctf_p2_mode"] = ctf_p2_mode

    if session is None:
        return GameSession(**kwargs)
    session.load_match(**kwargs)
    return session


last_ctf_p2_mode = "bot"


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
conn_error_overlay = ConnectionErrorOverlay()

# Estado de red LAN
lan_role = None  # None | "host" | "client"
lan_server = None
lan_client = None
lan_reconnecting = False
last_ping_time = 0.0


def cleanup_lan():
    global lan_role, lan_server, lan_client, lan_reconnecting
    enable_sfx_capture(False)
    if lan_server is not None:
        lan_server.close()
        lan_server = None
    if lan_client is not None:
        lan_client.close()
        lan_client = None
    lan_role = None
    lan_reconnecting = False
    screens["lan_lobby"].set_waiting(False)


def enter_lan_error(error_msg):
    global current_state, lan_reconnecting
    lan_reconnecting = False
    if session is not None:
        session.set_paused(True)
    conn_error_overlay.set_error(error_msg)
    current_state = "lan_error"


def send_lan_keepalive():
    global last_ping_time
    now = time.monotonic()
    if now - last_ping_time < 0.5:
        return
    last_ping_time = now
    if lan_role == "host" and lan_server is not None and lan_server.connected:
        lan_server.send_control("ping")
    elif lan_role == "client" and lan_client is not None and lan_client.connected:
        lan_client.send_control("ping")


def build_match_config_packet(active_session):
    return {
        "map_name": active_session.map_name,
        "mode": active_session.mode,
        "rounds_to_win": active_session.rounds_to_win,
        "p1_skin": active_session.p1_skin,
        "p2_skin": active_session.p2_skin,
    }


def open_result_screen(active_session):
    global current_state
    if active_session.mode == "hordas":
        result_screen.set_result(
            False,
            f"LLEGASTE A LA RONDA {active_session.wave}",
            f"Score: {getattr(active_session, 'hordas_score', 0)}  |  Bajas: {active_session.player1.score}",
        )
        play_sfx("defeat")
    else:
        if lan_role == "client":
            is_win = active_session.winner == "Jugador 2"
        else:
            is_win = (active_session.winner == "Jugador 1") or (
                active_session.mode == "1v1_local"
            )
        result_screen.set_result(
            is_win,
            f"Ganador: {active_session.winner}",
            f"Rondas: {active_session.player1.score} - {active_session.player2.score}",
        )
        play_sfx("victory" if is_win else "defeat")
    current_state = "result"
    play_music("menu_music", menu_config.music_volume)


while True:
    mouse_pos = window_to_logical(pygame.mouse.get_pos())
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            cleanup_lan()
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
                session.set_paused(True)
                if lan_role == "host" and lan_server is not None:
                    lan_server.send_control("pause", value=True)
                elif lan_role == "client" and lan_client is not None:
                    lan_client.send_control("pause", value=True)
                current_state = "paused"

        elif current_state == "paused":
            action = pause_menu.handle_event(event)
            if action == "resume":
                session.set_paused(False)
                if lan_role == "host" and lan_server is not None:
                    lan_server.send_control("pause", value=False)
                elif lan_role == "client" and lan_client is not None:
                    lan_client.send_control("pause", value=False)
                current_state = "playing"
            elif action == "restart":
                if lan_role == "host" and lan_server is not None:
                    session.retry()
                    lan_server.send_control("retry")
                    lan_server.send_state(session.get_network_state())
                elif lan_role == "client" and lan_client is not None:
                    lan_client.clear_latest_state()
                    lan_client.send_control("retry")
                    session.set_paused(False)
                else:
                    session = start_or_reload_match(
                        session, menu_config, ctf_p2_mode=last_ctf_p2_mode
                    )
                current_state = "playing"
            elif action == "main_menu":
                cleanup_lan()
                current_state = "main_menu"
                play_music("menu_music", menu_config.music_volume)

        elif current_state == "result":
            action = result_screen.handle_event(event)
            if action == "start_match":
                if lan_role == "host" and lan_server is not None:
                    session.retry()
                    lan_server.send_control("retry")
                    lan_server.send_state(session.get_network_state())
                elif lan_role == "client" and lan_client is not None:
                    lan_client.clear_latest_state()
                    lan_client.send_control("retry")
                    session.retry()
                else:
                    session = start_or_reload_match(
                        session, menu_config, ctf_p2_mode=last_ctf_p2_mode
                    )
                track = (
                    "infinito_music" if menu_config.mode == "hordas" else "pvp_music"
                )
                play_music(track, menu_config.music_volume)
                current_state = "playing"
            elif action == "main_menu":
                cleanup_lan()
                current_state = "main_menu"
                play_music("menu_music", menu_config.music_volume)

        elif current_state == "lan_error":
            action = conn_error_overlay.handle_event(event)
            if action == "reconnect":
                if lan_role == "host" and lan_server is not None:
                    ok, err = lan_server.wait_for_reconnect()
                    if ok:
                        lan_reconnecting = True
                        conn_error_overlay.set_error(
                            conn_error_overlay.error_msg,
                            f"Esperando reconexión del Jugador 2 en {lan_server.ip_lan}:{lan_server.port}...",
                            (255, 225, 110),
                        )
                    else:
                        conn_error_overlay.set_error(
                            err, "No se pudo reabrir la sala.", (255, 110, 110)
                        )
                elif lan_role == "client" and lan_client is not None:
                    lan_reconnecting = True
                    lan_client.connect_async(
                        lan_client.last_ip, lan_client.last_port, timeout=5.0
                    )
                    conn_error_overlay.set_error(
                        conn_error_overlay.error_msg,
                        f"Reconectando a {lan_client.last_ip}:{lan_client.last_port}...",
                        (255, 225, 110),
                    )
            elif action == "main_menu":
                cleanup_lan()
                current_state = "main_menu"
                play_music("menu_music", menu_config.music_volume)

        else:
            action = screens[current_state].handle_event(event)
            if action == "quit":
                cleanup_lan()
                pygame.quit()
                sys.exit()
            elif action == "lan_connect":
                lobby = screens["lan_lobby"]
                cleanup_lan()
                if menu_config.lan_role == "host":
                    lan_server = LANServer()
                    ok, err = lan_server.start(LAN_PORT)
                    if ok:
                        lan_role = "host"
                        lobby.local_ip = lan_server.ip_lan
                        lobby.set_waiting(
                            True,
                            f"Esperando al Jugador 2 en {lan_server.ip_lan}:{LAN_PORT}...",
                            (255, 225, 110),
                        )
                    else:
                        lan_server = None
                        lobby.set_waiting(False, err, (255, 110, 110))
                else:
                    lan_client = LANClient()
                    lan_role = "client"
                    target_ip = (menu_config.lan_ip or "127.0.0.1").strip()
                    menu_config.lan_ip = target_ip
                    lan_client.connect_async(target_ip, LAN_PORT, timeout=5.0)
                    lobby.set_waiting(
                        True,
                        f"Conectando a {target_ip}:{LAN_PORT}...",
                        (255, 225, 110),
                    )
            elif action == "lan_cancel":
                cleanup_lan()
            elif action == "start_match":
                cleanup_lan()
                if current_state == "pvp_menu":
                    last_ctf_p2_mode = "local"
                elif current_state == "pvbot_menu":
                    last_ctf_p2_mode = "bot"
                session = start_or_reload_match(
                    session, menu_config, ctf_p2_mode=last_ctf_p2_mode
                )
                track = (
                    "infinito_music" if menu_config.mode == "hordas" else "pvp_music"
                )
                play_music(track, menu_config.music_volume)
                current_state = "playing"
            elif action in screens:
                if current_state == "lan_lobby" and action != "lan_lobby":
                    cleanup_lan()
                current_state = action

    # --- Lógica de red en Lobby LAN ---
    if current_state == "lan_lobby":
        lobby = screens["lan_lobby"]
        if lan_role == "host" and lan_server is not None:
            if lan_server.connected:
                menu_config.mode = "1v1_lan"
                session = start_or_reload_match(session, menu_config)
                lan_server.send_match_config(build_match_config_packet(session))
                enable_sfx_capture(True)
                lobby.set_waiting(False)
                play_music("pvp_music", menu_config.music_volume)
                current_state = "playing"
            elif not lan_server.waiting and lan_server.error_msg:
                err_msg = lan_server.error_msg
                cleanup_lan()
                lobby.set_waiting(False, err_msg, (255, 110, 110))
        elif lan_role == "client" and lan_client is not None:
            if lan_client.connected:
                cfg = lan_client.get_match_config()
                if cfg is not None:
                    menu_config.map_name = cfg.get("map_name", menu_config.map_name)
                    menu_config.mode = cfg.get("mode", "1v1_lan")
                    menu_config.p1_skin = cfg.get("p1_skin", menu_config.p1_skin)
                    menu_config.p2_skin = cfg.get("p2_skin", menu_config.p2_skin)
                    session = start_or_reload_match(
                        session,
                        menu_config,
                        rounds_to_win=cfg.get("rounds_to_win", st.ROUNDS_TO_WIN),
                    )
                    lobby.set_waiting(False)
                    play_music("pvp_music", menu_config.music_volume)
                    current_state = "playing"
                else:
                    lobby.set_status(
                        "Conectado. Esperando configuración del Host...",
                        (120, 235, 160),
                    )
            elif not lan_client.connecting:
                err_msg = lan_client.error_msg or "No se pudo conectar al Host."
                cleanup_lan()
                lobby.set_waiting(False, err_msg, (255, 110, 110))

    # --- Lógica de reconexión en Error de Conexión ---
    if current_state == "lan_error" and lan_reconnecting:
        if lan_role == "host" and lan_server is not None:
            if lan_server.connected:
                lan_reconnecting = False
                lan_server.send_match_config(build_match_config_packet(session))
                session.set_paused(False)
                lan_server.send_control("pause", value=False)
                lan_server.send_state(session.get_network_state())
                current_state = "playing"
        elif lan_role == "client" and lan_client is not None:
            if lan_client.connected:
                lan_reconnecting = False
                session.set_paused(False)
                current_state = "playing"
            elif not lan_client.connecting:
                lan_reconnecting = False
                conn_error_overlay.set_error(
                    lan_client.error_msg or "No se pudo reconectar al servidor.",
                    "Reintento fallido. Verifica el cable e inténtalo nuevamente.",
                    (255, 110, 110),
                )

    # --- Actualizar y dibujar según el estado actual ---
    if current_state == "playing":
        if lan_role == "host" and lan_server is not None:
            for ctrl in lan_server.pop_control_events():
                if ctrl.get("tipo") == "pause":
                    paused_val = bool(ctrl.get("value", True))
                    session.set_paused(paused_val)
                    if paused_val:
                        current_state = "paused"
                elif ctrl.get("tipo") == "retry":
                    session.retry()
                    lan_server.send_control("retry")

            if current_state == "playing":
                if not lan_server.check_timeout():
                    enter_lan_error(lan_server.error_msg)
                else:
                    remote_data = lan_server.get_latest_input()
                    session.update(remote_data=remote_data, mouse_pos=mouse_pos)
                    sfx_events = pop_captured_sfx()
                    lan_server.send_state(session.get_network_state(sfx_events))

        elif lan_role == "client" and lan_client is not None:
            for ctrl in lan_client.pop_control_events():
                if ctrl.get("tipo") == "pause":
                    paused_val = bool(ctrl.get("value", True))
                    session.set_paused(paused_val)
                    if paused_val:
                        current_state = "paused"
                elif ctrl.get("tipo") == "retry":
                    lan_client.clear_latest_state()
                    session.retry()

            if current_state == "playing":
                if not lan_client.check_timeout():
                    enter_lan_error(lan_client.error_msg)
                else:
                    inp = session.capture_local_input(mouse_pos=mouse_pos)
                    lan_client.send_input(**inp)
                    net_state = lan_client.get_latest_state()
                    if net_state is not None:
                        session.apply_network_state(net_state, play_sfx_events=False)
                    for sfx_key in lan_client.pop_sfx_events():
                        play_sfx(sfx_key)

        else:
            session.update(mouse_pos=mouse_pos)

        session.draw(screen, game_font)
        hud.draw(screen, session)

        if current_state == "playing" and getattr(session, "match_over", False):
            open_result_screen(session)

    elif current_state == "paused":
        if lan_role is not None:
            send_lan_keepalive()
            net = lan_server if lan_role == "host" else lan_client
            if net is not None:
                for ctrl in net.pop_control_events():
                    if ctrl.get("tipo") == "pause" and not ctrl.get("value", True):
                        session.set_paused(False)
                        current_state = "playing"
                    elif ctrl.get("tipo") == "retry":
                        if lan_role == "client" and lan_client is not None:
                            lan_client.clear_latest_state()
                        session.retry()
                        if lan_role == "host":
                            lan_server.send_state(session.get_network_state())
                        current_state = "playing"
                if current_state == "paused" and not net.check_timeout():
                    enter_lan_error(net.error_msg)

        session.draw(screen, game_font)
        hud.draw(screen, session)
        if current_state == "paused":
            pause_menu.update(mouse_pos)
            pause_menu.draw(screen)

    elif current_state == "result":
        if lan_role is not None:
            send_lan_keepalive()
            net = lan_server if lan_role == "host" else lan_client
            if net is not None:
                for ctrl in net.pop_control_events():
                    if ctrl.get("tipo") == "retry":
                        if lan_role == "client" and lan_client is not None:
                            lan_client.clear_latest_state()
                        session.retry()
                        if lan_role == "host":
                            lan_server.send_state(session.get_network_state())
                        play_music("pvp_music", menu_config.music_volume)
                        current_state = "playing"
                if current_state == "result" and not net.check_timeout():
                    enter_lan_error(net.error_msg)

        session.draw(screen, game_font)
        hud.draw(screen, session)
        if current_state == "result":
            result_screen.update(mouse_pos)
            result_screen.draw(screen)

    elif current_state == "lan_error":
        if session is not None:
            session.draw(screen, game_font)
            hud.draw(screen, session)
        conn_error_overlay.update(mouse_pos)
        conn_error_overlay.draw(screen)

    else:
        active_screen = screens[current_state]
        active_screen.update(mouse_pos)
        active_screen.draw(screen)

    present(screen)
    clock.tick(st.FPS)
