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

tmx_data_default = load_pygame("Source/Sprites/Map/MapDefault.tmx")
tmx_data_desert = load_pygame("Source/Sprites/Map/MapDesert.tmx")
tmx_data_factory = load_pygame("Source/Sprites/Map/MapFactory.tmx")

# Jugador 1
player1 = Player(
    "Source/Sprites/Player/Asset 1player1_1.png",
    pos=(800, 800),
    controls=DEFAULT_P1_CONTROLS,
)
players = pygame.sprite.Group(player1)

map_mannager = mapping()
map_surface = map_mannager.render_map(tmx_data_default, st.SCALED_MAP)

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
