import pygame
from pytmx.util_pygame import load_pygame


def render_map(tmx_data, target_width, target_height):
    map_w = tmx_data.width * tmx_data.tilewidth
    map_h = tmx_data.height * tmx_data.tileheight

    temp_surface = pygame.Surface((map_w, map_h))
