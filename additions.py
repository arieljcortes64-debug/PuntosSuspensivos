import pygame
from pytmx.util_pygame import load_pygame


class mapping:
    def render_map(self, tmx_data, target_width, target_height):
        map_w = tmx_data.width * tmx_data.tilewidth
        map_h = tmx_data.height * tmx_data.tileheight

        temp_surface = pygame.Surface((map_w, map_h))
