from dataclasses import dataclass, field
import pygame
import config as st
import os
from sfx import play_sfx, sfx_volume

_FONT_CACHE = {}


_WINDOW = None
_VIEWPORT = pygame.Rect(0, 0, st.WINDOW_WIDTH, st.WINDOW_HEIGHT)


def _update_viewport():
    global _VIEWPORT
    if _WINDOW is None:
        return
    win_w, win_h = _WINDOW.get_size()
    scale = min(win_w / st.WINDOW_WIDTH, win_h / st.WINDOW_HEIGHT)
    vp_w = max(1, int(st.WINDOW_WIDTH * scale))
    vp_h = max(1, int(st.WINDOW_HEIGHT * scale))
    _VIEWPORT = pygame.Rect((win_w - vp_w) // 2, (win_h - vp_h) // 2, vp_w, vp_h)


def set_display(fullscreen=False, window_size=(1280, 720)):
    global _WINDOW
    os.environ["SDL_VIDEO_CENTERED"] = "1"
    if fullscreen:
        _WINDOW = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        _WINDOW = pygame.display.set_mode(window_size, pygame.RESIZABLE)
    pygame.display.set_caption(st.TITLE)
    _update_viewport()
    return pygame.Surface((st.WINDOW_WIDTH, st.WINDOW_HEIGHT))


def handle_window_resize():
    _update_viewport()


def window_to_logical(pos):
    lx = (pos[0] - _VIEWPORT.x) * st.WINDOW_WIDTH / max(1, _VIEWPORT.width)
    ly = (pos[1] - _VIEWPORT.y) * st.WINDOW_HEIGHT / max(1, _VIEWPORT.height)
    return (int(lx), int(ly))


def present(canvas):
    if _WINDOW is None:
        return
    _WINDOW.fill((0, 0, 0))
    scaled = pygame.transform.smoothscale(canvas, _VIEWPORT.size)
    _WINDOW.blit(scaled, _VIEWPORT.topleft)
    pygame.display.flip()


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


_SELECT_BG_CACHE = None


def get_select_bg():
    global _SELECT_BG_CACHE
    if _SELECT_BG_CACHE is not None:
        return _SELECT_BG_CACHE

    bg_path = st.GUISPRITES.get("select_bg")
    if bg_path and os.path.exists(bg_path):
        bg = pygame.image.load(bg_path).convert()
        bg = pygame.transform.scale(bg, (st.WINDOW_WIDTH, st.WINDOW_HEIGHT))
        overlay = pygame.Surface((st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 13, 22, 135))
        bg.blit(overlay, (0, 0))
        _SELECT_BG_CACHE = bg
    else:
        bg = pygame.Surface((st.WINDOW_WIDTH, st.WINDOW_HEIGHT))
        bg.fill((22, 25, 34))
        _SELECT_BG_CACHE = bg
    return _SELECT_BG_CACHE


def detect_local_ip():
    try:
        from server import obtener_ip_lan

        return obtener_ip_lan()
    except Exception:
        return "127.0.0.1"


def rotated_pivot(surface, image, pivot_pos, angle, pivot_dy=0):
    offset = pygame.math.Vector2(0, -pivot_dy).rotate(-angle)
    rotated_img = pygame.transform.rotate(image, angle)
    rect = rotated_img.get_rect(
        center=(pivot_pos[0] + offset.x, pivot_pos[1] + offset.y)
    )
    surface.blit(rotated_img, rect)


@dataclass
class MenuConfig:
    map_name: str = "factory"
    mode: str = "bot"
    bot_difficulty: str = "medio"
    custom_bot_config: dict = field(
        default_factory=lambda: {
            "speed_mult": 0.75,
            "shoot_cooldown": 650,
            "aim_spread": 5,
            "dodge_chance": 0.50,
        }
    )
    return_menu: str = "pvbot_menu"
    music_volume: float = 0.5
    sfx_volume: float = 0.75
    fullscreen: bool = False
    p1_skin: str = "default"
    p2_skin: str = "carmesi"
    lan_role: str = "host"
    lan_ip: str = "127.0.0.1"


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
        click_sound="auto",
    ):
        self.text = text
        self.center = center
        self.text_color = text_color
        self.action = action
        self.font = get_font(font_size)
        self.hovered = False
        if click_sound == "auto":
            self.click_sound = (
                "ui_back"
                if (style == "b_red" or action in ("main_menu", "mode_select", "quit"))
                else "ui_click"
            )
        else:
            self.click_sound = click_sound

        self.img_normal = load_image(st.GUISPRITES[style], size)
        hover_size = (int(size[0] * 1.06), int(size[1] * 1.06))
        self.img_hover = pygame.transform.scale(self.img_normal, hover_size)

        self.rect = self.img_normal.get_rect(center=center)
        self.hover_rect = self.img_hover.get_rect(center=center)

    def update(self, mouse_pos):
        was_hovered = self.hovered
        self.hovered = self.rect.collidepoint(mouse_pos)
        if self.hovered and not was_hovered:
            play_sfx("ui_hover")

    def is_clicked(self, event):
        clicked = (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )
        if clicked and self.click_sound:
            play_sfx(self.click_sound)
        return clicked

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
            click_sound=None,
        )
        self.next_btn = UiButton(
            ">",
            center=(center[0] + width // 2 - 45, btn_y),
            size=(76, 66),
            style="b_blue",
            font_size=30,
            click_sound=None,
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
        if len(self.options) > 1:
            self.prev_btn.update(mouse_pos)
            self.next_btn.update(mouse_pos)

    def handle_event(self, event):
        if len(self.options) <= 1:
            return False
        if self.prev_btn.is_clicked(event):
            self.index = (self.index - 1) % len(self.options)
            play_sfx("ui_switch")
            return True
        if self.next_btn.is_clicked(event):
            self.index = (self.index + 1) % len(self.options)
            play_sfx("ui_switch")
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
        if len(self.options) > 1:
            self.prev_btn.draw(surface)
            self.next_btn.draw(surface)


class MainMenu:
    def __init__(self):
        cx = st.WINDOW_WIDTH // 2
        self.tittle_img = scale_to_width(load_image(st.GUISPRITES["tittle"]), 700)
        self.tittle_rect = self.tittle_img.get_rect(center=(cx, 210))

        self.bg_img = scale_to_width(load_image(st.GUISPRITES["bg"]), 1920)
        self.bg_rect = self.bg_img.get_rect(
            center=(st.WINDOW_WIDTH // 2, st.WINDOW_HEIGHT // 2)
        )
        self.buttons = [
            UiButton("Jugar", center=(cx, 490), style="b_gold", action="play_type"),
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

        self.p1_img = scale_to_width(load_image(st.GUISPRITES["p1_controls"]), 680)
        self.p1_rect = self.p1_img.get_rect(center=(540, 515))

        self.p2_img = scale_to_width(load_image(st.GUISPRITES["p2_controls"]), 680)
        self.p2_rect = self.p2_img.get_rect(center=(1380, 515))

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
            play_sfx("ui_back")
            return "main_menu"
        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(surface, "CONTROLES", self.title_font, (255, 225, 110), (cx, 130))

        surface.blit(self.p1_img, self.p1_rect)
        surface.blit(self.p2_img, self.p2_rect)
        self.back_btn.draw(surface)


class SettingsScreen:
    """Ajustes básicos: volumen de música y pantalla completa."""

    def __init__(self, menu_config):
        self.config = menu_config
        self.title_font = get_font(54)
        cx = st.WINDOW_WIDTH // 2

        self.volume_selector = UiSelector(
            label="Volumen de la Música",
            options=[
                (0.0, "0%"),
                (0.25, "25%"),
                (0.5, "50%"),
                (0.75, "75%"),
                (1.0, "100%"),
            ],
            center=(cx, 340),
        )
        self.volume_selector.set_value(self.config.music_volume)

        self.sfx_selector = UiSelector(
            label="Volumen de Efectos (SFX)",
            options=[
                (0.0, "0%"),
                (0.25, "25%"),
                (0.5, "50%"),
                (0.75, "75%"),
                (1.0, "100%"),
            ],
            center=(cx, 510),
        )
        self.sfx_selector.set_value(self.config.sfx_volume)

        self.screen_selector = UiSelector(
            label="Modo de Pantalla",
            options=[(False, "Ventana"), (True, "Pantalla Completa")],
            center=(cx, 680),
        )
        self.screen_selector.set_value(self.config.fullscreen)

        self.back_btn = UiButton(
            "Volver",
            center=(cx, 880),
            size=(340, 95),
            style="b_red",
            action="main_menu",
        )

    def update(self, mouse_pos):
        self.volume_selector.update(mouse_pos)
        self.sfx_selector.update(mouse_pos)
        self.screen_selector.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "main_menu"

        if self.volume_selector.handle_event(event):
            self.config.music_volume = self.volume_selector.value
            if pygame.mixer.get_init():
                pygame.mixer.music.set_volume(self.config.music_volume)

        if self.sfx_selector.handle_event(event):
            self.config.sfx_volume = self.sfx_selector.value
            sfx_volume(self.config.sfx_volume)
            play_sfx("ui_switch")

        if self.screen_selector.handle_event(event):
            self.config.fullscreen = self.screen_selector.value
            set_display(self.config.fullscreen)

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(surface, "AJUSTES", self.title_font, (255, 225, 110), (cx, 150))

        self.volume_selector.draw(surface)
        self.sfx_selector.draw(surface)
        self.screen_selector.draw(surface)
        self.back_btn.draw(surface)


class UiStepper:
    """Control numérico compacto (- / valor / +) para configuración Custom del Bot."""

    def __init__(
        self,
        label,
        value,
        min_val,
        max_val,
        step,
        center,
        width=820,
        formatter=None,
    ):
        self.label = label
        self.value = value
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        self.center = center
        self.width = width
        self.formatter = formatter or (lambda v: str(v))

        self.label_font = get_font(26)
        self.value_font = get_font(26)

        right_edge = center[0] + width // 2
        self.minus_btn = UiButton(
            "-",
            center=(right_edge - 265, center[1]),
            size=(68, 56),
            style="b_blue",
            font_size=30,
            click_sound=None,
        )
        self.plus_btn = UiButton(
            "+",
            center=(right_edge - 35, center[1]),
            size=(68, 56),
            style="b_blue",
            font_size=30,
            click_sound=None,
        )
        self.value_rect = pygame.Rect(0, 0, 145, 54)
        self.value_rect.center = (right_edge - 150, center[1])

    def update(self, mouse_pos):
        self.minus_btn.update(mouse_pos)
        self.plus_btn.update(mouse_pos)

    def handle_event(self, event):
        if self.minus_btn.is_clicked(event):
            self.value = round(max(self.min_val, self.value - self.step), 4)
            play_sfx("ui_switch")
            return True
        if self.plus_btn.is_clicked(event):
            self.value = round(min(self.max_val, self.value + self.step), 4)
            play_sfx("ui_switch")
            return True
        return False

    def draw(self, surface):
        left_x = self.center[0] - self.width // 2
        panel = pygame.Rect(left_x - 20, self.center[1] - 42, self.width + 40, 84)
        pygame.draw.rect(surface, (20, 28, 42), panel, border_radius=10)
        pygame.draw.rect(surface, (75, 95, 130), panel, width=2, border_radius=10)

        lbl_surf = self.label_font.render(self.label, False, (220, 232, 245))
        lbl_rect = lbl_surf.get_rect(midleft=(left_x + 6, self.center[1]))
        surface.blit(lbl_surf, lbl_rect)

        pygame.draw.rect(surface, (14, 20, 32), self.value_rect, border_radius=8)
        pygame.draw.rect(
            surface, (110, 135, 175), self.value_rect, width=2, border_radius=8
        )
        text_shadow(
            surface,
            self.formatter(self.value),
            self.value_font,
            (255, 235, 130),
            self.value_rect.center,
            offset=(2, 2),
        )
        self.minus_btn.draw(surface)
        self.plus_btn.draw(surface)


class PlayTypeScreen:
    """Pantalla intermedia para elegir entre Jugador vs Jugador (PvP) y Jugador vs Bot."""

    def __init__(self):
        self.title_font = get_font(54)
        self.card_title_font = get_font(34)
        self.sub_font = get_font(22)
        cx = st.WINDOW_WIDTH // 2

        self.pvp_card = pygame.Rect(0, 0, 560, 420)
        self.pvp_card.center = (cx - 330, 510)

        self.pvbot_card = pygame.Rect(0, 0, 560, 420)
        self.pvbot_card.center = (cx + 330, 510)

        self.pvp_btn = UiButton(
            "Entrar a PvP",
            center=(cx - 330, 620),
            size=(380, 96),
            style="b_blue",
            font_size=28,
            action="pvp_menu",
        )
        self.pvbot_btn = UiButton(
            "Entrar a PvBot",
            center=(cx + 330, 620),
            size=(380, 96),
            style="b_gold",
            font_size=28,
            action="pvbot_menu",
        )
        self.back_btn = UiButton(
            "Volver",
            center=(cx, 910),
            size=(340, 95),
            style="b_red",
            action="main_menu",
        )

    def update(self, mouse_pos):
        self.pvp_btn.update(mouse_pos)
        self.pvbot_btn.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "main_menu"
        if self.pvp_btn.is_clicked(event):
            return self.pvp_btn.action
        if self.pvbot_btn.is_clicked(event):
            return self.pvbot_btn.action
        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        return None

    def _draw_card(self, surface, rect, border_color, title, lines):
        pygame.draw.rect(surface, (18, 25, 38), rect, border_radius=14)
        pygame.draw.rect(surface, border_color, rect, width=3, border_radius=14)
        text_shadow(
            surface,
            title,
            self.card_title_font,
            border_color,
            (rect.centerx, rect.top + 80),
        )
        for i, line in enumerate(lines):
            text_shadow(
                surface,
                line,
                self.sub_font,
                (220, 230, 242),
                (rect.centerx, rect.top + 160 + i * 38),
                offset=(2, 2),
            )

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(
            surface, "ELIGE MODALIDAD", self.title_font, (255, 225, 110), (cx, 140)
        )
        self._draw_card(
            surface,
            self.pvp_card,
            (110, 210, 255),
            "JUGADOR VS JUGADOR",
            [
                "1v1 Local",
                "Online LAN",
                "Captura la Bandera",
            ],
        )
        self._draw_card(
            surface,
            self.pvbot_card,
            (255, 215, 95),
            "JUGADOR VS BOT",
            [
                "Duelo vs IA",
                "Hordas Infinitas",
                "Captura la Bandera",
            ],
        )
        self.pvp_btn.draw(surface)
        self.pvbot_btn.draw(surface)
        self.back_btn.draw(surface)


class _BaseMatchMenu:
    """Base compartida para PvPMenu y PvBotMenu (previews de mapa y botones inferiores)."""

    NORMAL_MAP_OPTIONS = [
        ("default", "Clásico"),
        ("desert", "Desierto"),
        ("factory", "Fábrica"),
    ]
    HORDAS_MAP_OPTIONS = [
        ("hordas", "Arena Infinita"),
    ]

    def __init__(self, menu_config, screen_key):
        self.config = menu_config
        self.screen_key = screen_key
        self.tittle_ftt = get_font(54)
        self.info_font = get_font(22)
        self.left_x = 560
        self.right_x = 1380

        self.map_previews = {}
        for key, path in st.MAP_PREVIEWS.items():
            img = load_image(path)
            self.map_previews[key] = scale_to_width(img, 680)

        self.back_btn = UiButton(
            "Volver",
            center=(580, 920),
            size=(320, 95),
            style="b_red",
            action="play_type",
        )
        self.skins_btn = UiButton(
            "Skins",
            center=(960, 920),
            size=(300, 95),
            style="b_blue",
            action="skin_select",
        )
        self.start_btn = UiButton(
            "Iniciar Juego",
            center=(1370, 920),
            size=(420, 105),
            style="b_gold",
            font_size=30,
            action="start_match",
        )

    def _draw_map_preview(self, surface, mode_map):
        preview = self.map_previews.get(mode_map.value)
        if preview is None:
            return
        preview_rect = preview.get_rect(center=(self.right_x, 470))
        border_rect = preview_rect.inflate(16, 16)
        pygame.draw.rect(surface, (20, 24, 34), border_rect, border_radius=10)
        pygame.draw.rect(
            surface, (255, 215, 90), border_rect, width=3, border_radius=10
        )
        surface.blit(preview, preview_rect)
        text_shadow(
            surface,
            f"Mapa: {mode_map.display_text}",
            self.info_font,
            (245, 245, 245),
            (self.right_x, preview_rect.bottom + 42),
        )


class PvPMenu(_BaseMatchMenu):
    """Configuración de partidas Jugador vs Jugador (1v1 Local, 1v1 LAN y CTF 1v1)."""

    def __init__(self, menu_config):
        super().__init__(menu_config, "pvp_menu")
        self.mode_selector = UiSelector(
            label="Modalidad PvP",
            options=[
                ("1v1_local", "1 Vs 1 - Local"),
                ("1v1_lan", "1 Vs 1 - Online"),
                ("ctf", "Captura la Bandera"),
            ],
            center=(self.left_x, 320),
            width=620,
        )
        self.mode_map = UiSelector(
            label="Mapa",
            options=self.NORMAL_MAP_OPTIONS,
            center=(self.left_x, 490),
            width=620,
        )
        if any(opt[0] == self.config.map_name for opt in self.NORMAL_MAP_OPTIONS):
            self.mode_map.set_value(self.config.map_name)

        self.lcontrol_img = scale_to_width(
            load_image(st.GUISPRITES["lan_controls"]), 420
        )
        self.icon_lan = load_image(st.GUISPRITES["icon_Lan"], (60, 60))
        self.local_ip = detect_local_ip()

        blue_flag_path = st.FLAG_SPRITES["P1"]
        red_flag_path = st.FLAG_SPRITES["P2"]
        self.blue_flag = (
            load_image(blue_flag_path, (58, 58))
            if os.path.exists(blue_flag_path)
            else None
        )
        self.red_flag = (
            load_image(red_flag_path, (58, 58))
            if os.path.exists(red_flag_path)
            else None
        )

    def sync_configuration(self):
        self.config.mode = self.mode_selector.value
        self.config.map_name = self.mode_map.value
        self.config.return_menu = self.screen_key

    def update(self, mouse_pos):
        self.mode_selector.update(mouse_pos)
        self.mode_map.update(mouse_pos)
        self.back_btn.update(mouse_pos)
        self.skins_btn.update(mouse_pos)
        self.start_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "play_type"

        if self.mode_selector.handle_event(event):
            self.sync_configuration()
        if self.mode_map.handle_event(event):
            self.sync_configuration()

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        if self.skins_btn.is_clicked(event):
            self.sync_configuration()
            return self.skins_btn.action
        if self.start_btn.is_clicked(event):
            self.sync_configuration()
            if self.config.mode == "1v1_lan":
                return "lan_lobby"
            return self.start_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(
            surface, "Jugador Vs Jugador", self.tittle_ftt, (110, 210, 255), (cx, 120)
        )
        self.mode_selector.draw(surface)
        self.mode_map.draw(surface)

        info_box = pygame.Rect(0, 0, 620, 175)
        info_box.center = (self.left_x, 705)
        pygame.draw.rect(surface, (20, 28, 42), info_box, border_radius=10)
        pygame.draw.rect(surface, (98, 120, 160), info_box, width=2, border_radius=10)

        mode = self.mode_selector.value
        if mode == "1v1_local":
            ctrl_rect = self.lcontrol_img.get_rect(center=info_box.center)
            surface.blit(self.lcontrol_img, ctrl_rect)
        elif mode == "1v1_lan":
            icon_rect = self.icon_lan.get_rect(
                center=(info_box.left + 72, info_box.centery)
            )
            surface.blit(self.icon_lan, icon_rect)
            text_shadow(
                surface,
                f"IP Local: {self.local_ip}",
                self.info_font,
                (120, 220, 255),
                (info_box.centerx + 30, info_box.centery - 20),
            )
            text_shadow(
                surface,
                "Juega en red local (Puerto 5555)",
                self.info_font,
                (205, 218, 235),
                (info_box.centerx + 30, info_box.centery + 22),
            )
        elif mode == "ctf":
            if self.blue_flag:
                surface.blit(
                    self.blue_flag,
                    self.blue_flag.get_rect(
                        center=(info_box.left + 64, info_box.centery)
                    ),
                )
            if self.red_flag:
                surface.blit(
                    self.red_flag,
                    self.red_flag.get_rect(
                        center=(info_box.right - 64, info_box.centery)
                    ),
                )
            text_shadow(
                surface,
                "Modo 1 Vs 1",
                self.info_font,
                (255, 225, 130),
                (info_box.centerx, info_box.centery - 20),
            )
            text_shadow(
                surface,
                "Captura la bandera rival",
                self.info_font,
                (225, 232, 245),
                (info_box.centerx, info_box.centery + 20),
            )

        self._draw_map_preview(surface, self.mode_map)
        self.back_btn.draw(surface)
        self.skins_btn.draw(surface)
        self.start_btn.draw(surface)


class PvBotMenu(_BaseMatchMenu):
    """Configuración de partidas Jugador vs Bot (Duelo, Hordas Infinitas y CTF 1v1)."""

    def __init__(self, menu_config):
        super().__init__(menu_config, "pvbot_menu")
        self.mode_selector = UiSelector(
            label="Modalidad PvBot",
            options=[
                ("bot", "Duelo Vs Bot"),
                ("hordas", "Hordas Infinitas"),
                ("ctf", "Captura la Bandera"),
            ],
            center=(self.left_x, 300),
            width=620,
        )
        self.mode_map = UiSelector(
            label="Mapa",
            options=self.NORMAL_MAP_OPTIONS,
            center=(self.left_x, 460),
            width=620,
        )
        self._sync_map_options()

        self.difficult = UiSelector(
            label="Dificultad del Bot",
            options=[
                ("facil", "Fácil"),
                ("medio", "Medio"),
                ("dificil", "Difícil"),
                ("nightmare", "Nightmare"),
                ("custom", "Custom"),
            ],
            center=(self.left_x, 620),
            width=620,
        )
        self.difficult.set_value(self.config.bot_difficulty)

        self.custom_btn = UiButton(
            "Personalizar Bot",
            center=(self.left_x, 760),
            size=(420, 80),
            style="b_blue",
            font_size=26,
            action="custom_bot",
        )

    def _sync_map_options(self):
        if self.mode_selector.value == "hordas":
            self.mode_map.options = self.HORDAS_MAP_OPTIONS
            self.mode_map.index = 0
        else:
            self.mode_map.options = self.NORMAL_MAP_OPTIONS
            if any(opt[0] == self.config.map_name for opt in self.NORMAL_MAP_OPTIONS):
                self.mode_map.set_value(self.config.map_name)
            else:
                self.mode_map.index = 0

    def sync_configuration(self):
        self.config.mode = self.mode_selector.value
        self.config.map_name = self.mode_map.value
        self.config.bot_difficulty = self.difficult.value
        self.config.return_menu = self.screen_key

    def update(self, mouse_pos):
        self.mode_selector.update(mouse_pos)
        self.mode_map.update(mouse_pos)
        self.difficult.update(mouse_pos)
        if self.difficult.value == "custom":
            self.custom_btn.update(mouse_pos)
        self.back_btn.update(mouse_pos)
        self.skins_btn.update(mouse_pos)
        self.start_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "play_type"

        if self.mode_selector.handle_event(event):
            self._sync_map_options()
            self.sync_configuration()
        if self.mode_map.handle_event(event):
            self.sync_configuration()
        if self.difficult.handle_event(event):
            self.sync_configuration()

        if self.difficult.value == "custom" and self.custom_btn.is_clicked(event):
            self.sync_configuration()
            return self.custom_btn.action

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        if self.skins_btn.is_clicked(event):
            self.sync_configuration()
            return self.skins_btn.action
        if self.start_btn.is_clicked(event):
            self.sync_configuration()
            return self.start_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(
            surface, "Jugador Vs Bot", self.tittle_ftt, (255, 215, 95), (cx, 120)
        )
        self.mode_selector.draw(surface)
        self.mode_map.draw(surface)
        self.difficult.draw(surface)

        if self.difficult.value == "custom":
            self.custom_btn.draw(surface)

        self._draw_map_preview(surface, self.mode_map)
        self.back_btn.draw(surface)
        self.skins_btn.draw(surface)
        self.start_btn.draw(surface)


class CustomBotScreen:
    """Pantalla para ajustar parámetros de dificultad Custom del Bot."""

    DEFAULT_CUSTOM = {
        "speed_mult": 0.75,
        "shoot_cooldown": 650,
        "aim_spread": 5,
        "dodge_chance": 0.50,
    }

    def __init__(self, menu_config):
        self.config = menu_config
        self.title_font = get_font(50)
        cx = st.WINDOW_WIDTH // 2
        cfg = self.config.custom_bot_config

        self.speed_step = UiStepper(
            "Velocidad del Bot",
            cfg.get("speed_mult", 0.75),
            0.30,
            1.20,
            0.05,
            center=(cx, 310),
            formatter=lambda v: f"{int(round(v * 100))}%",
        )
        self.fire_step = UiStepper(
            "Cooldown de Disparo",
            cfg.get("shoot_cooldown", 650),
            250,
            1500,
            50,
            center=(cx, 430),
            formatter=lambda v: f"{int(v)} ms",
        )
        self.spread_step = UiStepper(
            "Dispersión de Puntería",
            cfg.get("aim_spread", 5),
            0,
            20,
            1,
            center=(cx, 550),
            formatter=lambda v: f"{int(v)}°",
        )
        self.dodge_step = UiStepper(
            "Probabilidad de Esquive",
            cfg.get("dodge_chance", 0.50),
            0.0,
            1.0,
            0.05,
            center=(cx, 670),
            formatter=lambda v: f"{int(round(v * 100))}%",
        )
        self.steppers = [
            self.speed_step,
            self.fire_step,
            self.spread_step,
            self.dodge_step,
        ]

        self.reset_btn = UiButton(
            "Restablecer",
            center=(cx - 220, 860),
            size=(340, 92),
            style="b_blue",
            font_size=26,
            action="reset",
        )
        self.back_btn = UiButton(
            "Listo",
            center=(cx + 220, 860),
            size=(340, 92),
            style="b_gold",
            font_size=28,
            action="pvbot_menu",
        )

    def _sync_to_config(self):
        self.config.custom_bot_config = {
            "speed_mult": self.speed_step.value,
            "shoot_cooldown": int(self.fire_step.value),
            "aim_spread": int(self.spread_step.value),
            "dodge_chance": self.dodge_step.value,
        }

    def _reset_defaults(self):
        self.speed_step.value = self.DEFAULT_CUSTOM["speed_mult"]
        self.fire_step.value = self.DEFAULT_CUSTOM["shoot_cooldown"]
        self.spread_step.value = self.DEFAULT_CUSTOM["aim_spread"]
        self.dodge_step.value = self.DEFAULT_CUSTOM["dodge_chance"]
        self._sync_to_config()

    def update(self, mouse_pos):
        for s in self.steppers:
            s.update(mouse_pos)
        self.reset_btn.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            self._sync_to_config()
            return "pvbot_menu"

        for s in self.steppers:
            if s.handle_event(event):
                self._sync_to_config()

        if self.reset_btn.is_clicked(event):
            self._reset_defaults()
            return None
        if self.back_btn.is_clicked(event):
            self._sync_to_config()
            return self.back_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(
            surface, "BOT PERSONALIZADO", self.title_font, (255, 225, 110), (cx, 140)
        )
        for s in self.steppers:
            s.draw(surface)
        self.reset_btn.draw(surface)
        self.back_btn.draw(surface)


class SkinSelector:
    SKIN_OPTIONS = [
        ("default", "Clásico"),
        ("desert", "Desierto"),
        ("future", "Futuro"),
        ("jungle", "Jungla"),
        ("carmesi", "Carmesí"),
    ]

    def __init__(self, menu_config):
        self.config = menu_config
        self.tittle_font = get_font(54)
        self.header_font = get_font(32)
        self.preview_angre = 0.0

        self.left_x = 540
        self.right_x = 1380

        self.skin_previews = {}
        for k, paths in st.TANK_SKINS.items():
            raw_body = load_image(paths["body"][0])
            body_crop = raw_body.subsurface(raw_body.get_bounding_rect()).copy()
            body = scale_to_width(body_crop, 150)

            turrew_w = paths.get("turret_width", 215)

            turret = scale_to_width(load_image(paths["turret"][0]), turrew_w)
            pivot_dy = int(turret.get_height() * paths.get("turret_pivot_y", 0.23))

            tank_surf = pygame.Surface((320, 320), pygame.SRCALPHA)
            tank_center = (160, 160)
            tank_surf.blit(body, body.get_rect(center=tank_center))
            tank_surf.blit(
                turret,
                turret.get_rect(center=(tank_center[0], tank_center[1] - pivot_dy)),
            )
            self.skin_previews[k] = tank_surf

        self.p1_selector = UiSelector(
            label="Skin Jugador 1",
            options=self.SKIN_OPTIONS,
            center=(self.left_x, 730),
            width=560,
        )
        self.p1_selector.set_value(self.config.p1_skin)

        self.p2_selector = UiSelector(
            label="Skin Jugador 2 / Bot",
            options=self._p2_options_for(self.config.p1_skin),
            center=(self.right_x, 730),
            width=560,
        )
        self._sync_p2_options()

        self.back_btn = UiButton(
            "Volver",
            center=(st.WINDOW_WIDTH // 2, 920),
            size=(340, 95),
            style="b_red",
            action="mode_select",
        )

    def _p2_options_for(self, p1_skin):
        return [opt for opt in self.SKIN_OPTIONS if opt[0] != p1_skin]

    def _sync_p2_options(self):
        current_p2 = self.config.p2_skin
        available = self._p2_options_for(self.config.p1_skin)
        self.p2_selector.options = available
        if current_p2 == self.config.p1_skin or not any(
            opt[0] == current_p2 for opt in available
        ):
            self.p2_selector.index = 0
            self.config.p2_skin = self.p2_selector.value
        else:
            self.p2_selector.set_value(current_p2)

    def draw_tank_preview(self, surface, skin_key, center):
        pygame.draw.circle(surface, (20, 26, 38), center, 135)
        pygame.draw.circle(surface, (255, 215, 90), center, 135, width=3)

        tank_surf = self.skin_previews[skin_key]
        rotated = pygame.transform.rotate(tank_surf, self.preview_angre)
        surface.blit(rotated, rotated.get_rect(center=center))

    def update(self, mouse_pos):
        self.preview_angre = (self.preview_angre + 1.0) % 360
        self.p1_selector.update(mouse_pos)
        self.p2_selector.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return self.config.return_menu
        if self.p1_selector.handle_event(event):
            self.config.p1_skin = self.p1_selector.value
            self._sync_p2_options()
        if self.p2_selector.handle_event(event):
            self.config.p2_skin = self.p2_selector.value

        if self.back_btn.is_clicked(event):
            return self.config.return_menu
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(
            surface, "Selección de Skins", self.tittle_font, (255, 225, 110), (cx, 120)
        )
        text_shadow(
            surface, "Jugador 1", self.header_font, (120, 200, 255), (self.left_x, 260)
        )

        self.draw_tank_preview(surface, self.p1_selector.value, (self.left_x, 470))
        self.p1_selector.draw(surface)

        text_shadow(
            surface,
            "Jugador 2 / Bot",
            self.header_font,
            (255, 150, 120),
            (self.right_x, 260),
        )

        self.draw_tank_preview(surface, self.p2_selector.value, (self.right_x, 470))
        self.p2_selector.draw(surface)

        self.back_btn.draw(surface)


class LanLobbyScreen:
    def __init__(self, menu_config):
        self.config = menu_config
        self.tittle_font = get_font(54)
        self.label_font = get_font(28)
        self.ip_font = get_font(34)
        self.status_font = get_font(24)

        cx = st.WINDOW_WIDTH // 2
        self.local_ip = detect_local_ip()
        self.status_text = "Listo para conectar (Puerto: 5555)"
        self.status_color = (180, 210, 255)
        self.ip_active = False
        self.is_waiting = False

        self.role_select = UiSelector(
            label="Rol en la Red LAN",
            options=[("host", "Crear Sala"), ("client", "Unirse")],
            center=(cx, 300),
            width=640,
        )

        self.role_select.set_value(self.config.lan_role)
        self.ip_box = pygame.Rect(0, 0, 520, 74)
        self.ip_box.center = (cx, 530)

        self.connect_btn = UiButton(
            "Crear Sala",
            center=(cx + 220, 820),
            size=(380, 100),
            style="b_gold",
            font_size=28,
            action="lan_connect",
        )
        self.back_btn = UiButton(
            "Volver",
            center=(cx - 220, 820),
            size=(340, 95),
            style="b_red",
            action="mode_select",
        )

    def set_status(self, text, color=(180, 210, 255)):
        self.status_text = text
        self.status_color = color

    def set_waiting(self, waiting, text=None, color=(255, 225, 110)):
        self.is_waiting = bool(waiting)
        if text is not None:
            self.set_status(text, color)
        elif not self.is_waiting:
            self.set_status("Listo para conectar (Puerto: 5555)", (180, 210, 255))

    def update(self, mouse_pos):
        self.role_select.update(mouse_pos)
        if self.is_waiting:
            self.connect_btn.text = "Cancelar"
        else:
            self.connect_btn.text = (
                "Crear Sala" if self.role_select.value == "host" else "Conectar"
            )
        self.connect_btn.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return self.config.return_menu
        if not self.is_waiting and self.role_select.handle_event(event):
            self.config.lan_role = self.role_select.value
            self.ip_active = False
            self.set_status("Listo para conectar (Puerto: 5555)")

        if not self.is_waiting and self.role_select.value == "client":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.ip_active = self.ip_box.collidepoint(event.pos)
            elif event.type == pygame.KEYDOWN and self.ip_active:
                if event.key == pygame.K_BACKSPACE:
                    self.config.lan_ip = self.config.lan_ip[:-1]
                elif event.key == pygame.K_RETURN:
                    return "lan_connect"
                elif event.unicode in "0123456789." and len(self.config.lan_ip) < 15:
                    self.config.lan_ip += event.unicode

        if self.back_btn.is_clicked(event):
            return self.config.return_menu
        if self.connect_btn.is_clicked(event):
            if self.is_waiting:
                return "lan_cancel"
            self.config.lan_role = self.role_select.value
            return self.connect_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(
            surface, "Multijugador LAN", self.tittle_font, (255, 225, 110), (cx, 120)
        )

        self.role_select.draw(surface)

        if self.role_select.value == "host":
            text_shadow(
                surface,
                f"IP actual: {self.local_ip}",
                self.ip_font,
                (120, 230, 255),
                (cx, 500),
            )
            text_shadow(
                surface,
                "El Jugador 2 debe ingresar esta IP",
                self.ip_font,
                (210, 200, 220),
                (cx, 560),
            )
        else:
            text_shadow(
                surface,
                "IP del Servidor: ",
                self.label_font,
                (180, 200, 220),
                (cx, 460),
            )
            boder_color = (255, 255, 110) if self.ip_active else (98, 120, 160)
            pygame.draw.rect(surface, (24, 34, 48), self.ip_box, border_radius=8)
            pygame.draw.rect(
                surface, boder_color, self.ip_box, width=3, border_radius=8
            )
            display_ip = self.config.lan_ip + ("_" if self.ip_active else "")
            text_shadow(
                surface, display_ip, self.ip_font, (255, 255, 255), self.ip_box.center
            )

        text_shadow(
            surface, self.status_text, self.status_font, self.status_color, (cx, 675)
        )
        self.back_btn.draw(surface)
        self.connect_btn.draw(surface)


class PauseOverlay:
    def __init__(self):
        cx = st.WINDOW_WIDTH // 2
        self.overlay = pygame.Surface(
            (st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SRCALPHA
        )
        self.overlay.fill((10, 14, 22, 150))

        self.pausa_img = scale_to_width(load_image(st.GUISPRITES["pausa"]), 640)
        self.pausa_rect = self.pausa_img.get_rect(center=(cx, 255))

        self.buttons = [
            UiButton(
                "Resumir",
                center=(cx, 540),
                style="b_gold",
                action="resume",
                click_sound="ui_pause",
            ),
            UiButton("Reintentar", center=(cx, 675), style="b_blue", action="restart"),
            UiButton("Volver", center=(cx, 810), style="b_red", action="main_menu"),
        ]

    def update(self, mouse_pos):
        for btn in self.buttons:
            btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_pause")
            return "resume"
        for btn in self.buttons:
            if btn.is_clicked(event):
                return btn.action
        return None

    def draw(self, surface):
        surface.blit(self.overlay, (0, 0))
        surface.blit(self.pausa_img, self.pausa_rect)
        for btn in self.buttons:
            btn.draw(surface)


class ConnectionErrorOverlay:
    """Overlay modal mostrado al perder la conexión LAN sin cerrar la partida."""

    def __init__(self):
        cx = st.WINDOW_WIDTH // 2
        cy = st.WINDOW_HEIGHT // 2
        self.overlay = pygame.Surface(
            (st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SRCALPHA
        )
        self.overlay.fill((10, 14, 22, 185))

        self.card_rect = pygame.Rect(0, 0, 1180, 560)
        self.card_rect.center = (cx, cy)

        self.title_font = get_font(48)
        self.msg_font = get_font(26)
        self.hint_font = get_font(22)
        self.status_font = get_font(24)

        self.error_msg = "Se perdió la conexión con el otro jugador."
        self.status_text = ""
        self.status_color = (255, 225, 110)

        self.reconnect_btn = UiButton(
            "Reintentar",
            center=(cx - 240, cy + 165),
            size=(400, 96),
            style="b_gold",
            font_size=28,
            action="reconnect",
        )
        self.menu_btn = UiButton(
            "Volver al Menú",
            center=(cx + 240, cy + 165),
            size=(400, 96),
            style="b_red",
            font_size=26,
            action="main_menu",
        )

    def set_error(self, error_msg, status_text="", status_color=(255, 225, 110)):
        self.error_msg = error_msg or "Se perdió la conexión con el otro jugador."
        self.status_text = status_text
        self.status_color = status_color

    def update(self, mouse_pos):
        self.reconnect_btn.update(mouse_pos)
        self.menu_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "main_menu"
        if self.reconnect_btn.is_clicked(event):
            return self.reconnect_btn.action
        if self.menu_btn.is_clicked(event):
            return self.menu_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        cy = st.WINDOW_HEIGHT // 2
        surface.blit(self.overlay, (0, 0))

        pygame.draw.rect(surface, (20, 26, 40), self.card_rect, border_radius=16)
        pygame.draw.rect(
            surface, (235, 95, 95), self.card_rect, width=3, border_radius=16
        )

        text_shadow(
            surface, "ERROR DE CONEXIÓN", self.title_font, (255, 110, 110), (cx, cy - 175)
        )
        text_shadow(
            surface, self.error_msg, self.msg_font, (245, 248, 255), (cx, cy - 75)
        )
        text_shadow(
            surface,
            "Por favor, verifica o reconecta el cable Ethernet / red LAN.",
            self.hint_font,
            (185, 205, 230),
            (cx, cy - 15),
        )
        if self.status_text:
            text_shadow(
                surface,
                self.status_text,
                self.status_font,
                self.status_color,
                (cx, cy + 55),
            )

        self.reconnect_btn.draw(surface)
        self.menu_btn.draw(surface)


class ResultScreen:
    def __init__(self):
        cx = st.WINDOW_WIDTH // 2
        self.overlay = pygame.Surface(
            (st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SRCALPHA
        )
        self.overlay.fill((10, 14, 22, 175))

        self.victory_img = scale_to_width(load_image(st.GUISPRITES["victory"]), 680)
        self.defeat_img = scale_to_width(load_image(st.GUISPRITES["defeat"]), 680)
        self.banner_rect = self.victory_img.get_rect(center=(cx, 280))

        self.subtitle_font = get_font(38)
        self.score_font = get_font(30)

        self.is_victory = True
        self.subtitle = ""
        self.score_text = ""

        self.replay_btn = UiButton(
            "Volver a Jugar",
            center=(cx - 240, 820),
            size=(420, 105),
            style="b_gold",
            font_size=28,
            action="start_match",
        )
        self.exit_btn = UiButton(
            "Salir",
            center=(cx + 240, 820),
            size=(360, 105),
            style="b_red",
            font_size=28,
            action="main_menu",
        )

    def set_result(self, is_victory, subtitle="", score_text=""):
        self.is_victory = is_victory
        self.subtitle = subtitle
        self.score_text = score_text

    def update(self, mouse_pos):
        self.replay_btn.update(mouse_pos)
        self.exit_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                play_sfx("ui_back")
                return "main_menu"
            if event.key == pygame.K_RETURN:
                play_sfx("ui_click")
                return "start_match"
        if self.replay_btn.is_clicked(event):
            return self.replay_btn.action
        if self.exit_btn.is_clicked(event):
            return self.exit_btn.action
        return None

    def draw(self, surface):
        cx = st.WINDOW_WIDTH // 2
        surface.blit(self.overlay, (0, 0))

        banner = self.victory_img if self.is_victory else self.defeat_img
        surface.blit(banner, self.banner_rect)

        if self.subtitle:
            color = (255, 255, 110) if self.is_victory else (255, 120, 120)
            text_shadow(surface, self.subtitle, self.subtitle_font, color, (cx, 540))
        if self.score_text:
            text_shadow(
                surface, self.score_text, self.score_font, (220, 232, 248), (cx, 610)
            )

        self.replay_btn.draw(surface)
        self.exit_btn.draw(surface)


class GameHUD:
    """HUD superior en partida (1920x184 px) basado en HUD.png y HUD_hordas.png."""

    MAP_DISPLAY_NAMES = {
        "default": "Clásico",
        "desert": "Desierto",
        "factory": "Fábrica",
        "hordas": "Arena Infinita",
    }

    def __init__(self):
        self.hud_height = 184
        self.hud_bg = load_image(
            st.GUISPRITES["hud"], (st.WINDOW_WIDTH, self.hud_height)
        )
        self.hud_hordas_bg = load_image(
            st.GUISPRITES["hud_hordas"], (st.WINDOW_WIDTH, self.hud_height)
        )
        self.hud_flag_bg = load_image(
            st.GUISPRITES["hud_flag"], (st.WINDOW_WIDTH, self.hud_height)
        )

        self.title_font = get_font(22)
        self.badge_font = get_font(20)
        self.score_font = get_font(46)
        self.hordas_num_font = get_font(34)
        self.hordas_round_font = get_font(22)
        self.small_font = get_font(24)
        self.hordas_map_font = get_font(20)
        self.dash_font = get_font(18)

        self.icon_trophy = load_image(st.GUISPRITES["icon_trophy"], (44, 38))

        # Coordenadas exactas de las barras de vida y los 4 recuadros de perks integrados en HUD.png (1920x184)
        self.left_hp_rect = pygame.Rect(59, 51, 255, 44)
        self.right_hp_rect = pygame.Rect(1605, 51, 255, 44)

        self.left_power_rects = [
            pygame.Rect(365, 50, 84, 46),  # Crossbow (azul)
            pygame.Rect(460, 50, 83, 46),  # Instakill (rojo)
            pygame.Rect(553, 50, 78, 46),  # Shoot Speed (naranja)
            pygame.Rect(643, 50, 78, 46),  # Move Speed (verde)
        ]
        self.right_power_rects = [
            pygame.Rect(1201, 50, 84, 46),
            pygame.Rect(1296, 50, 83, 46),
            pygame.Rect(1389, 50, 78, 46),
            pygame.Rect(1479, 50, 78, 46),
        ]
        self.power_glow_colors = [
            (110, 235, 255),  # Crossbow
            (255, 110, 125),  # Instakill
            (255, 210, 95),  # Shoot Speed
            (115, 255, 165),  # Move Speed
        ]
        self._power_dim_overlays = []
        self._power_lit_overlays = []
        for r in self.left_power_rects:
            dim = pygame.Surface(r.size, pygame.SRCALPHA)
            dim.fill((10, 14, 24, 185))
            self._power_dim_overlays.append(dim)
            lit = pygame.Surface(r.size, pygame.SRCALPHA)
            lit.fill((255, 255, 255, 28))
            self._power_lit_overlays.append(lit)

        self.left_dash_rect = pygame.Rect(64, 124, 659, 25)
        self.right_dash_rect = pygame.Rect(1198, 124, 658, 25)

        self.ctf_p1_score_center = (905, 65)
        self.ctf_p2_score_center = (1012, 65)

        # Desplazamiento horizontal para centrar HUD_hordas.png en 1920 px
        self.hordas_dx = 35

        # Coordenadas exactas del lado derecho en HUD_hordas.png (centrado con hordas_dx)
        self.hordas_enemies_center = (1364 + self.hordas_dx, 72)
        self.hordas_wave_center = (1680 + self.hordas_dx, 72)
        self.hordas_diff_rects = [
            pygame.Rect(1193 + self.hordas_dx, 121, 185, 29),  # Verde: rondas 1 - 8
            pygame.Rect(1382 + self.hordas_dx, 121, 191, 29),  # Amarillo: rondas 9 - 14
            pygame.Rect(
                1577 + self.hordas_dx, 121, 184, 29
            ),  # Rojo: ronda 15 en adelante
        ]
        self._dim_overlays = [
            pygame.Surface((r.width, r.height), pygame.SRCALPHA)
            for r in self.hordas_diff_rects
        ]
        for ov in self._dim_overlays:
            ov.fill((10, 14, 24, 185))

    def _draw_power_slot(self, surface, idx, rect, active, label=None):
        if active:
            surface.blit(self._power_lit_overlays[idx], rect.topleft)
            pygame.draw.rect(
                surface,
                self.power_glow_colors[idx],
                rect,
                width=2,
                border_radius=4,
            )
            if label:
                text_shadow(
                    surface,
                    label,
                    self.badge_font,
                    (255, 245, 140),
                    (rect.right - 18, rect.bottom - 13),
                    offset=(2, 2),
                )
        else:
            surface.blit(self._power_dim_overlays[idx], rect.topleft)

    def _draw_player_block(
        self,
        surface,
        player,
        hp_rect,
        power_rects,
        dash_rect,
        bar_ready_color,
        bar_charging_color,
        align_right=False,
    ):
        now = pygame.time.get_ticks()

        # 1. Barra de vida (verde por defecto; azul cuando tiene escudo que absorbe 1 disparo)
        recently_hit = (now - getattr(player, "last_damage_time", -1000)) < 220
        has_shield = getattr(player, "has_shield", False)
        max_hp = max(1, getattr(player, "max_hearts", 3))
        hp_ratio = max(0.0, min(1.0, player.hearts / max_hp))

        pygame.draw.rect(surface, (20, 26, 36), hp_rect, border_radius=6)
        fill_w = int(hp_rect.width * hp_ratio)
        if fill_w > 0:
            fill_x = (hp_rect.right - fill_w) if align_right else hp_rect.left
            fill_rect = pygame.Rect(fill_x, hp_rect.top, fill_w, hp_rect.height)
            if has_shield:
                bar_color = (50, 180, 255)
                hi_color = (125, 220, 255)
            else:
                bar_color = (55, 205, 95)
                hi_color = (115, 240, 145)
            pygame.draw.rect(surface, bar_color, fill_rect, border_radius=6)
            hi_rect = pygame.Rect(fill_x + 2, hp_rect.top + 2, max(0, fill_w - 4), 10)
            if hi_rect.width > 0:
                pygame.draw.rect(surface, hi_color, hi_rect, border_radius=4)

        if recently_hit:
            flash = pygame.Surface(hp_rect.size, pygame.SRCALPHA)
            flash.fill((255, 70, 70, 115))
            surface.blit(flash, hp_rect.topleft)

        # Divisiones sutiles de los 3 disparos
        if max_hp > 1:
            for i in range(1, max_hp):
                div_x = hp_rect.left + int(hp_rect.width * i / max_hp)
                pygame.draw.line(
                    surface,
                    (16, 20, 30),
                    (div_x, hp_rect.top + 3),
                    (div_x, hp_rect.bottom - 3),
                    2,
                )

        # 2. Iluminar los 4 recuadros de perks integrados en el HUD
        crossbow_ammo = getattr(player, "special_ammo", 0)
        instakill_charges = getattr(player, "instakill_charges", 0)
        instakill_until = getattr(player, "instakill_until", 0)
        rapid_fire_until = getattr(player, "rapid_fire_until", 0)
        speed_boost_until = getattr(player, "speed_boost_until", 0)

        instakill_active = instakill_charges > 0 or instakill_until > now
        if instakill_charges > 0:
            instakill_label = f"x{instakill_charges}"
        elif instakill_until > now:
            instakill_label = f"{(instakill_until - now + 999) // 1000}s"
        else:
            instakill_label = None

        rapid_active = rapid_fire_until > now
        rapid_label = (
            f"{(rapid_fire_until - now + 999) // 1000}s" if rapid_active else None
        )

        speed_active = speed_boost_until > now
        speed_label = (
            f"{(speed_boost_until - now + 999) // 1000}s" if speed_active else None
        )

        powers = [
            (crossbow_ammo > 0, f"x{crossbow_ammo}" if crossbow_ammo > 0 else None),
            (instakill_active, instakill_label),
            (rapid_active, rapid_label),
            (speed_active, speed_label),
        ]

        for idx, ((active, label), rect) in enumerate(zip(powers, power_rects)):
            self._draw_power_slot(surface, idx, rect, active, label)

        # 3. Barra de carga del dash en la ranura inferior
        dash_cd = max(1, getattr(player, "dash_cooldown", 2000))
        elapsed = now - getattr(player, "last_dash_time", -dash_cd)
        ratio = min(1.0, max(0.0, elapsed / dash_cd))

        fill_w = int(dash_rect.width * ratio)
        bar_color = bar_ready_color if ratio >= 1.0 else bar_charging_color
        if fill_w > 0:
            fill_x = (dash_rect.right - fill_w) if align_right else dash_rect.left
            pygame.draw.rect(
                surface,
                bar_color,
                (fill_x, dash_rect.top, fill_w, dash_rect.height),
                border_radius=6,
            )

        dash_label = (
            "Dash [Q]"
            if (ratio >= 1.0 and not align_right)
            else ("Dash [Q]" if ratio >= 1.0 else "Dash...")
        )
        text_shadow(
            surface,
            dash_label,
            self.dash_font,
            (245, 250, 255),
            dash_rect.center,
            offset=(1, 1),
        )

    def draw(self, surface, session):
        is_hordas = session.mode == "hordas"
        is_ctf = session.mode == "ctf"
        dx = self.hordas_dx if is_hordas else 0
        cx = st.WINDOW_WIDTH // 2 + dx

        # Marco del HUD según modalidad (estándar, hordas o captura la bandera)
        if is_hordas:
            hud_bg = self.hud_hordas_bg
        elif is_ctf:
            hud_bg = self.hud_flag_bg
        else:
            hud_bg = self.hud_bg
        surface.blit(hud_bg, (dx, 0))

        # Lado Izquierdo: Jugador 1
        left_powers = [r.move(dx, 0) for r in self.left_power_rects]
        self._draw_player_block(
            surface,
            session.player1,
            self.left_hp_rect.move(dx, 0),
            left_powers,
            self.left_dash_rect.move(dx, 0),
            bar_ready_color=(65, 220, 255),
            bar_charging_color=(55, 130, 185),
            align_right=False,
        )

        # Centro: CTF usa las banderas integradas en HUD_flag.png; Hordas usa score progresivo; PvP/Bot marcador
        map_label = self.MAP_DISPLAY_NAMES.get(
            session.map_name, session.map_name.capitalize()
        )
        if is_ctf:
            p2_score = session.player2.score if session.player2 else 0
            text_shadow(
                surface,
                str(session.player1.score),
                self.hordas_num_font,
                (140, 225, 255),
                self.ctf_p1_score_center,
            )
            text_shadow(
                surface,
                str(p2_score),
                self.hordas_num_font,
                (255, 175, 120),
                self.ctf_p2_score_center,
            )
            text_shadow(
                surface,
                map_label,
                self.small_font,
                (200, 215, 235),
                (cx, 132),
            )
        elif is_hordas:
            surface.blit(self.icon_trophy, self.icon_trophy.get_rect(center=(cx, 46)))
            score_val = getattr(session, "hordas_score", 0)
            text_shadow(
                surface,
                f"Score: {score_val}",
                self.hordas_num_font,
                (255, 225, 110),
                (cx, 96),
            )
            text_shadow(
                surface,
                map_label,
                self.hordas_map_font,
                (200, 215, 235),
                (cx, 140),
            )
        else:
            surface.blit(self.icon_trophy, self.icon_trophy.get_rect(center=(cx, 46)))
            p2_score = session.player2.score if session.player2 else 0
            text_shadow(
                surface,
                f"{session.player1.score} - {p2_score}",
                self.score_font,
                (255, 255, 255),
                (cx, 96),
            )
            text_shadow(
                surface,
                map_label,
                self.small_font,
                (200, 215, 235),
                (cx, 140),
            )

        # Lado Derecho: Jugador 2 / Bot o Enemigos en Hordas
        if session.player2 is not None:
            self._draw_player_block(
                surface,
                session.player2,
                self.right_hp_rect,
                self.right_power_rects,
                self.right_dash_rect,
                bar_ready_color=(255, 175, 70),
                bar_charging_color=(180, 110, 50),
                align_right=True,
            )
        elif is_hordas:
            # Contador de enemigos restantes (recuadro de la calavera)
            text_shadow(
                surface,
                str(len(session.enemies)),
                self.hordas_num_font,
                (255, 130, 110),
                self.hordas_enemies_center,
            )
            # Número de ronda actual (recuadro de las espadas)
            text_shadow(
                surface,
                f"Ronda {session.wave}",
                self.hordas_round_font,
                (255, 225, 110),
                self.hordas_wave_center,
            )

            # Barras de dificultad dinámicas:
            # 1..8 -> verde | 9..14 -> amarillo | 15+ -> rojo
            if session.wave <= 8:
                active_idx = 0
                glow_color = (120, 255, 160)
            elif session.wave < 15:
                active_idx = 1
                glow_color = (255, 240, 120)
            else:
                active_idx = 2
                glow_color = (255, 120, 120)

            for idx, rect in enumerate(self.hordas_diff_rects):
                if idx != active_idx:
                    surface.blit(self._dim_overlays[idx], rect.topleft)
                else:
                    pygame.draw.rect(
                        surface, glow_color, rect, width=2, border_radius=4
                    )
