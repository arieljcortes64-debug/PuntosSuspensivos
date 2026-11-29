import pygame
from pytmx.util_pygame import load_pygame


class mapping:
    def render_map(self, tmx_data, target_width, target_height):
        map_w = tmx_data.width * tmx_data.tilewidth
        map_h = tmx_data.height * tmx_data.tileheight
        temp_surface = pygame.Surface((map_w, map_h))

        for layer in tmx_data.visible_layers:  # 1. Sacamos cada capa del mapa
            if hasattr(layer, "data"):  # 2. Verificamos que tenga cuadrícula
                for (
                    x,
                    y,
                    surf,
                ) in layer.tiles():  # 3. Recorremos cada cuadrito de esa capa
                    pos_x = x * tmx_data.tilewidth
                    pos_y = y * tmx_data.tileheight
                    temp_surface.blit(surf, (pos_x, pos_y))

        scaled_surface = pygame.transform.scale(
            temp_surface, (target_width, target_height)
        )
        return scaled_surface
