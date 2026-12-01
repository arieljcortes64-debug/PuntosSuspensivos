from dataclasses import dataclass
import pygame
import config as st
import os

_FONT_CACHE = {}


def set_display(fullscreen=False):
    os.environ["SDL_VIDEO_CENTERED"] = "1"
    flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
    screen = pygame.display.set_mode((st.WINDOW_WIDTH, st.WINDOW_HEIGHT), flags)
    pygame.display.set_mode((st.WINDOW_WIDTH, st.WINDOW_HEIGHT), flags)
    pygame.display.set_caption(st.TITLE)
    return screen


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
    fullscree: bool = False


class UiButton:
    def __init__(
        self,
        text,
        center,
        size=(380, 105),
        style=("b_blue"),
        font_size=32,
        text_color=(245, 245, 245),
        action=None,
    ):
        self.text = text
        self.center = center
        self.text_color = text_color
        self.action = action
        self.font = get_font(font_size)
        self.hovered = False

        self.img_normal = load_image(st.GUISPRITES[style], size)
        hover_size = (int(size[0] * 1.06), int(size[1] * 1.06))
        self.img_hover = pygame.transform.scale(self.img_normal, hover_size)

        self.rect = self.img_normal.get_rect(center=center)
        self.hover_rect = self.img_hover.get_rect(center=center)

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, surface):
        if self.hovered:
            surface.blit(self.img_hover, self.hover_rect.topleft)
            color = (255, 235, 130)
        else:
            surface.blit(self.img_normal, self.rect.topleft)
            color = self.text_color

        text_shadow(surface, self.text, self.font, color, self.center)


class UiSelector:
    def __init__(self, label, options, center, width=560, initial_index=0):
        self.label = label
        self.options = options
        self.index = initial_index % len(options)
        self.center = center
        self.width = width

        self.label_font = get_font(24)
        self.value_font = get_font(28)

        btn_y = center[1] + 20
        self.prev_btn = UiButton(
            "<",
            center=(center[0] - width // 2 + 45, btn_y),
            size=(76, 66),
            style="b_blue",
            font_size=30,
        )
        self.next_btn = UiButton(
            ">",
            center=(center[0] + width // 2 - 45, btn_y),
            size=(76, 66),
            style="b_blue",
            font_size=30,
        )

    @property
    def value(self):
        return self.options[self.index][0]

    @property
    def display_text(self):
        return self.options[self.index][1]

    def set_value(self, taget_value):
        for i, (val, _) in enumerate(self.options):
            if val == taget_value:
                self.index = i
                return

    def update(self, mouse_pos):
        self.prev_btn.update(mouse_pos)
        self.next_btn.update(mouse_pos)

    def handle_event(self, event):
        if self.prev_btn.is_clicked(event):
            self.index = (self.index - 1) % len(self.options)
            return True
        if self.next_btn.is_clicked(event):
            self.index = (self.index + 1) % len(self.options)
            return True
        return False

    def draw(self, surface):
        text_shadow(
            surface,
            self.label,
            self.label_font,
            (180, 200, 200),
            (self.center[0], self.center[1] - 28),
        )

        box_rect = pygame.Rect(0, 0, self.width - 185, 62)
        box_rect.center = (self.center[0], self.center[1] + 20)

        pygame.draw.rect(surface, (24, 34, 48), box_rect, border_radius=8)
        pygame.draw.rect(surface, (98, 120, 160), box_rect, width=2, border_radius=8)

        text_shadow(
            surface,
            self.display_text,
            self.value_font,
            (255, 255, 255),
            box_rect.center,
        )
        self.prev_btn.draw(surface)
        self.next_btn.draw(surface)


class MainMenu:
    def __init__(self):
        cx = st.WINDOW_WIDTH // 2
        self.tittle_img = scale_to_width(load_image(st.GUISPRITES["tittle"]), 700)
        self.tittle_rect = self.tittle_img.get_rect(center=(cx, 210))

        self.bg_img = scale_to_width(load_image(st.GUISPRITES["bg"]), 1920)
        self.bg_rect = self.bg_img.get_rect(st.WINDOW_WIDTH // 2, st.WINDOW_HEIGHT // 2)

        self.buttons = [
            UiButton("Jugar", center=(cx, 490), style="b_gold", action="mode_select"),
            UiButton("Controles", center=(cx, 620), style="b_blue", action="controls"),
            UiButton("Ajustes", center=(cx, 750), style="b_blue", action="settings"),
            UiButton("Salir", center=(cx, 880), style="b_red", action="quit"),
        ]

    def update(self, mouse_pos):
        for btn in self.buttons:
            btn.update(mouse_pos)

    def handle_event(self, event):
        for btn in self.buttons:
            if btn.is_clicked(event):
                return btn.action
        return None

    def draw(self, surface):
        surface.fill((22, 25, 34))
        surface.blit(self.bg_img, self.bg_rect)
        surface.blit(self.tittle_img, self.tittle_rect)
        for btn in self.buttons:
            btn.draw(surface)


class ControlsScreen:
    """Muestra los controles acordados para J1/LAN y J2 (1v1 Local)."""

    def __init__(self):
        self.title_font = get_font(54)
        self.header_font = get_font(34)
        self.line_font = get_font(26)

        self.p1_lines = [
            "W A S D       : MOVERSE",
            "MOUSE         : APUNTAR",
            "ESPACIO/CLICK : DISPARAR",
            "Q             : DASH",
            "E             : BALLESTA TRIPLE",
        ]
        self.p2_lines = [
            "FLECHAS       : MOVERSE",
            "ENTER         : DISPARAR",
            "SHIFT DER     : DASH",
            "CTRL DER      : BALLESTA TRIPLE",
            "ESC           : PAUSA / VOLVER",
        ]

        self.back_btn = UiButton(
            "VOLVER",
            center=(st.WINDOW_WIDTH // 2, 920),
            size=(340, 95),
            style="b_red",
            action="main_menu",
        )

    def update(self, mouse_pos):
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "main_menu"
        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.fill((22, 25, 34))
        text_shadow(surface, "CONTROLES", self.title_font, (255, 225, 110), (cx, 130))

        # Columna izquierda: Jugador 1 / LAN
        left_x = st.WINDOW_WIDTH // 4 + 60
        text_shadow(
            surface, "JUGADOR 1 / LAN", self.header_font, (120, 200, 255), (left_x, 270)
        )
        for i, line in enumerate(self.p1_lines):
            text_shadow(
                surface, line, self.line_font, (235, 235, 235), (left_x, 360 + i * 75)
            )

        # Columna derecha: Jugador 2 (1v1 Local)
        right_x = (st.WINDOW_WIDTH * 3) // 4 - 60
        text_shadow(
            surface,
            "JUGADOR 2 (LOCAL)",
            self.header_font,
            (255, 150, 120),
            (right_x, 270),
        )
        for i, line in enumerate(self.p2_lines):
            text_shadow(
                surface, line, self.line_font, (235, 235, 235), (right_x, 360 + i * 75)
            )

        self.back_btn.draw(surface)


class SettingsScreen:
    """Ajustes básicos: volumen de música y pantalla completa."""

    def __init__(self, menu_config):
        self.config = menu_config
        self.title_font = get_font(54)
        cx = st.WINDOW_WIDTH // 2

        self.volume_selector = UiSelector(
            label="VOLUMEN MUSICA",
            options=[
                (0.0, "0% (MUTE)"),
                (0.25, "25%"),
                (0.5, "50%"),
                (0.75, "75%"),
                (1.0, "100%"),
            ],
            center=(cx, 410),
        )
        self.volume_selector.set_value(self.config.music_volume)

        self.screen_selector = UiSelector(
            label="Modo de Pantalla",
            options=[(False, "Ventana"), (True, "Pantalla Completa")],
            center=(cx, 600),
        )
        self.screen_selector.set_value(self.config.fullscreen)

        self.back_btn = UiButton(
            "VOLVER",
            center=(cx, 860),
            size=(340, 95),
            style="b_red",
            action="main_menu",
        )

    def update(self, mouse_pos):
        self.volume_selector.update(mouse_pos)
        self.screen_selector.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "main_menu"

        if self.volume_selector.handle_event(event):
            self.config.music_volume = self.volume_selector.value
            if pygame.mixer.get_init():
                pygame.mixer.music.set_volume(self.config.music_volume)

        if self.screen_selector.handle_event(event):
            self.config.fullscreen = self.screen_selector.value
            set_display(self.config.fullscreen)

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.fill((22, 25, 34))
        text_shadow(surface, "AJUSTES", self.title_font, (255, 225, 110), (cx, 150))

        self.volume_selector.draw(surface)
        self.screen_selector.draw(surface)
        self.back_btn.draw(surface)


class ModeSelect:
    def __init__(self, menu_config):
        pass
