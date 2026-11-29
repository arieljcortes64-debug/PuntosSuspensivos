import pygame
import sys
import config as st
from pytmx.util_pygame import load_pygame
from additions import mapping
from game_logic import Player, DEFAULT_P1_CONTROLS, DEFAULT_P2_CONTROLS

controlesPapita = DEFAULT_P2_CONTROLS
pygame.init()

screen = pygame.display.set_mode((st.WINDOW_WIDTH, st.WINDOW_HEIGHT))
pygame.display.set_caption(st.TITLE)

current_map = load_pygame(st.CURRENT_MAP)

map_mannager = mapping()
map_surface = map_mannager.render_map(current_map, st.SCALED_MAP)
walls, spawnp1, spawnp2 = map_mannager.get_map_data(current_map, st.SCALED_MAP)

# Jugador 1
player1 = Player(
    "Source/Sprites/Player/Asset 1player1_1.png",
    pos=spawnp1,
    controls=DEFAULT_P1_CONTROLS,
    walls=walls,
)
players = pygame.sprite.Group(player1)


clock = pygame.time.Clock()

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    player1.update()

    screen.blit(map_surface, (0, 0))
    players.draw(screen)

    pygame.display.update()
    clock.tick(st.FPS)
