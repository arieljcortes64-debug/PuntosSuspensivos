from dataclasses import dataclass
import pygame
import config as st

_FONT_CACHE = {}


def get_font(size):
    if size not in _FONT_CACHE:
        _FONT_CACHE[size] = pygame.font.Font(st.FONT, size)
    return _FONT_CACHE[size]


def load_image(path, size=None):
    img = pygame.image.load(path).convert_alpha()
    if size is not None:
        img = pygame.transform.scale(img, size)
    return img


def scale_to_width(surface, Twidht):
    origW, origH = surface.get_size()
    ratio = Twidht / origW
    Theight = max(1, int(origH * ratio))
    return pygame.transform.scale(surface, (Twidht, Theight))


def text_shadow(surface, text, font, color, center, offset=(3, 3)):
    shadow_surf = font.render(text, False, (15, 15, 20))
    shadow_rect = shadow_surf.get_rect(
        center=(center[0] + offset[0], center[1] + offset[1])
    )
    text_surface = font.render(text, False, color)
    text_rect = text_surface.get_rect(center=center)

    surface.blit(shadow_surf, shadow_rect)
    surface.blit(text_surface, text_rect)


@dataclass
class MenuConfig:
    map_name: str = "factory"
    mode: str = "bot"
    bot_difficulty: str = "medio"
    music_volume: float = 0.5


class UiButton:
    def __int__(
            self, text, center, size=(380,105), style=("b_blue"), font_size =32, text_color=(245,245,245), action = None
            ):
        self.text = text
        self.center = center
        self.text_color = text_color
        self.action = action
        self.font = get_font(font_size)
        self.hovered = False

        self.img_normal = load_image(st.GUISPRITES[style], size)
        hover_size = (int(size[0]*1.06), int(size[1] * 1.06))
        self.img_hover = pygame.transform.scale(self.img_normal, hover_size)
        
        self.rect = self.img_normal.get_rect(center=center)
        self.hover_rect = self.img_hover.get_rect(center=center)

        def update (self, mouse_pos):
            self.hovered = self.rect.collidepoint(mouse_pos)

        def is_clicked (self, event):
            return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)) 

        def draw (self, surface):
            if self.hovered:
                surface.blit(self.img_hover, self.hover_rect.topleft)
                color = (255,235,130)
            else:
                surface.blit(self.img_normal, self.rect.topleft)
                color = self.text_color

            text_shadow(surface, self.text, self.font, color, self.center)

class UiSelector:
    def __init__(self, label, options, center, width=560, initial_index = 0):
        self.label = label
        self.options = options
        self.index = initial_index % len(options)
        self.center = center
        self.width = width

        self.label_font = get_font(24)
        self.value_font = get_font(28)

        btn_y = center[1] + 20
        self.prev_btn = UiButton("<", center = (center[0] - width // 2 + 45, btn_y), size = (76, 66), style = "b_blue", font_size = 30)
        self.next_btn = UiButton("<", center = (center[0] - width // 2 - 45, btn_y), size = (76, 66), style = "b_blue", font_size = 30)

@property
def value (self):
    return self.options[self.index][0]

@property
def display_text(self):
    for i (val, _) in enumerate (self.options):
        if val == target_value:
            self.index = i
            return
        
