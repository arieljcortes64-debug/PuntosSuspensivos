import pygame
import sys
import config as st
from pytmx.util_pygame import load_pygame
from additions import mapping
from game_logic import (
    Player,
    DEFAULT_P1_CONTROLS,
    DEFAULT_P2_CONTROLS,
    handle_bullet_hits,
    reset_round,
)
from game_logic import GameSession

# Configuración básica
pygame.init()
screen = pygame.display.set_mode(
    (st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SCALED | pygame.RESIZABLE
)
pygame.display.set_caption(st.TITLE)

# Mapa
current_map = load_pygame(st.CURRENT_MAP)
map_mannager = mapping()
map_surface = map_mannager.render_map(current_map, st.SCALED_MAP)
walls, spawnp1, spawnp2 = map_mannager.get_map_data(current_map, st.SCALED_MAP)

# Game surface
game_surface = pygame.Surface(map_surface.get_size())
game_rect = game_surface.get_rect(midbottom=(st.WINDOW_WIDTH // 2, st.WINDOW_HEIGHT))

# Jugador 1
player1 = Player(
    st.PLAYERSPRITE1,
    pos=spawnp1,
    controls=DEFAULT_P1_CONTROLS,
    walls=walls,
)
# Jugador 2
player2 = Player(
    st.PLAYERSPRITE2,
    pos=spawnp2,
    controls=DEFAULT_P2_CONTROLS,
    walls=walls,
    max_hearts=3,
    control_mode="bot",
    bot_difficulty="medio",
)
players = pygame.sprite.Group(player1, player2)
bullets = pygame.sprite.Group()
font = pygame.font.SysFont("consolas", 64, bold=True)

clock = pygame.time.Clock()


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    if player1.alive() and player2.alive():
        player1.update(bullets, game_offset=game_rect.topleft)
        player2.update(bullets, target=player1, game_offset=game_rect.topleft)
        bullets.update()
        handle_bullet_hits(bullets, players)
    else:
        dead_player = player1 if not player1.alive() else player2
        if (
            pygame.time.get_ticks() - dead_player.death_time
            >= dead_player.respawn_delay
        ):
            reset_round([player1, player2], players, bullets)

    game_surface.blit(map_surface, (0, 0))
    bullets.draw(game_surface)

    players.draw(game_surface)
    for player in players:
        player.draw_hearts(game_surface)

    screen.fill((30, 30, 30))
    screen.blit(game_surface, game_rect)

    # Adicion del menu contador para puntajes
    score_text = font.render(
        f"P1: {player1.score}   -   P2: {player2.score}", True, (240, 240, 240)
    )
    score_rect = score_text.get_rect(center=(st.WINDOW_WIDTH // 2, game_rect.top // 2))
    screen.blit(score_text, score_rect)

    pygame.display.update()
    clock.tick(st.FPS)
