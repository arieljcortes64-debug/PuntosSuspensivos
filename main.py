import pygame
import sys
import config as st
from pytmx.util_pygame import load_pygame
from additions import mapping

pygame.init()

screen = pygame.display.set_mode((st.WINDOW_WIDTH, st.WINDOW_HEIGHT))
pygame.display.set_caption(st.TITLE)

tmx_data_default = load_pygame("Source/Sprites/Map/MapDefault.tmx")
tmx_data_desert = load_pygame("Source/Sprites/Map/MapDesert.tmx")
tmx_data_factory = load_pygame("Source/Sprites/Map/MapFactory.tmx")

# Surface player 1
player_surface = pygame.image.load(
    "Source/Sprites/Player/Asset 1player1_1.png"
).convert_alpha()
player_surface = pygame.transform.scale(player_surface, (100, 100))
player_rect = player_surface.get_rect(midbottom=(800, 800))

map_mannager = mapping()
map_surface = map_mannager.render_map(tmx_data_default, st.SCALED_MAP)


clock = pygame.time.Clock()
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    screen.blit(map_surface, (0, 0))
    screen.blit(player_surface, player_rect)

    pygame.display.update()
    clock.tick(st.FPS)
