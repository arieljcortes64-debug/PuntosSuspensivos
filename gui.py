from dataclasses import dataclass
import pygame
import config as st


def get_font(size):
    return pygame.font.Font(st.FONT, size)


def load_image(path, size=None):
    img = pygame.image.load(path).convert_alpha
    if size is not None:
        img = pygame.transform.scale(img, size)
    return img


def scale_to_width(surface, Twidht):
    origW, origH = surface.get_size()
    ratio = Twidht / origW
    Theight = max(1, int(origH * ratio))
    return pygame.transform.scale(surface, (Twidht, Theight))


def text_shadow(surface, text, font, color, center, enter, offset=(3, 3)):
    shadow_surf = font.render(text, True, (15, 15, 20))
    shadow_rect = shadow_surf.rect(
        center=(center[0] + offset[0], center[1] + offset[1])
    )
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect(center=center)

    surface.blit(shadow_surf, shadow_rect)
    surface.blit(text_surface, text_rect)
