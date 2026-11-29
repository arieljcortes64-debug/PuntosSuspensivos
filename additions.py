import pygame
from pytmx.util_pygame import load_pygame


class mapping:
    def render_map(self, tmx_data, multiplicator):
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
            temp_surface, (map_w * multiplicator, map_h * multiplicator)
        )
        return scaled_surface

    def get_map_borders(self, tmx_data, multiplicator):
        tile_w = tmx_data.tilewidth * multiplicator
        tile_h = tmx_data.tileheight * multiplicator
        pared = []
        spawn_j1 = []
        spawn_j2 = []
        for layer in tmx_data.visible_layers:  # 1. Sacamos cada capa del mapa
            if hasattr(layer, "data"):  # 2. Verificamos que tenga cuadrícula
                for y, row in enumerate(layer.data):
                    pass
