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

    def get_map_data(self, tmx_data, multiplicator):
        tile_w = tmx_data.tilewidth * multiplicator
        tile_h = tmx_data.tileheight * multiplicator
        pared = []
        spawn_j1_rect = []
        spawn_j2_rect = []
        for layer in tmx_data.visible_layers:  # 1. Sacamos cada capa del mapa
            if hasattr(layer, "data"):  # 2. Verificamos que tenga cuadrícula
                for y, row in enumerate(layer.data):
                    for x, gid in enumerate(row):
                        if gid == 0:
                            continue
                        tile_id = tmx_data.tiledgidmap[gid]
                        rect = pygame.Rect(x * tile_w, y * tile_h, tile_w, tile_h)
                        if tile_id == 16:  # spawn j1
                            spawn_j1_rect.append(rect)
                        elif tile_id == 21:  # spawn j2
                            spawn_j2_rect.append(rect)
                        elif tile_id not in (15, 40, 65):  # pared (pisos: 15 clásico, 40 desierto, 65 fábrica)
                            pared.append(rect)
        spawn_j1 = spawn_j1_rect[0].unionall(spawn_j1_rect[1:]).center
        spawn_j2 = spawn_j2_rect[0].unionall(spawn_j2_rect[1:]).center

        return pared, spawn_j1, spawn_j2


class render_frames:
    def load_frames(self, paths, size):
        return [
            pygame.transform.scale(pygame.image.load(path).convert_alpha(), size)
            for path in paths
        ]
