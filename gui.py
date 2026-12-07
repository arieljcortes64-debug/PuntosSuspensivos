from dataclasses import dataclass
import pygame
import config as st
import os
from sfx import play_sfx, sfx_volume

_FONT_CACHE = {}


def set_display(fullscreen=False):
    os.environ["SDL_VIDEO_CENTERED"] = "1"
    flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
    screen = pygame.display.set_mode((st.WINDOW_WIDTH, st.WINDOW_HEIGHT), flags)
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


class ModeSelect:
    def __init__(self, menu_config):
        self.config = menu_config
        self.tittle_ftt = get_font(54)
        self.info_tittle_ftt = get_font(28)
        self.info_font = get_font(22)

        self.left_x = 560
        self.right_x = 1380

        self.mode_selector = UiSelector(
            label="Modalidad",
            options=[
                ("bot", "Player Vs Bot"),
                ("1v1_local", "1 Vs 1 - Local"),
                ("hordas", "Hordas"),
                ("1v1_lan", "1 Vs 1 - Online"),
            ],
            center=(self.left_x, 320),
            width=620,
        )

        self.mode_selector.set_value(self.config.mode)

        self.normal_map_options = [
            ("default", "Clásico"),
            ("desert", "Desierto"),
            ("factory", "Fábrica"),
        ]
        self.hordas_map_options = [
            ("hordas", "Arena Infinita"),
        ]

        self.mode_map = UiSelector(
            label="Mapa",
            options=(
                self.hordas_map_options
                if self.config.mode == "hordas"
                else self.normal_map_options
            ),
            center=(self.left_x, 490),
            width=620,
        )
        self._sync_map_options()

        self.difficult = UiSelector(
            label="Dificultad",
            options=[
                ("facil", "Fácil"),
                ("medio", "Medio"),
                ("dificil", "Díficil"),
            ],
            center=(self.left_x, 660),
            width=620,
        )
        self.difficult.set_value(self.config.bot_difficulty)

        self.map_previews = {}
        for key, path in st.MAP_PREVIEWS.items():
            img = load_image(path)
            self.map_previews[key] = scale_to_width(img, 680)

        self.lcontrol_img = scale_to_width(
            load_image(st.GUISPRITES["lan_controls"]), 460
        )

        self.icon_lan = load_image(st.GUISPRITES["icon_Lan"], (64, 64))
        self.local_ip = self.detect_localIP()

        self.back_btn = UiButton(
            "Volver",
            center=(580, 920),
            size=(320, 95),
            style="b_red",
            action="main_menu",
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

    @staticmethod
    def detect_localIP():
        try:
            from server import obtener_ip_lan

            return obtener_ip_lan()
        except Exception:
            # Red reservada para loopback, si existe un error, esta apunta a la propia computadora
            return "127.0.0.1"

    def _sync_map_options(self):
        if self.mode_selector.value == "hordas":
            self.mode_map.options = self.hordas_map_options
            self.mode_map.index = 0
        else:
            self.mode_map.options = self.normal_map_options
            if any(opt[0] == self.config.map_name for opt in self.normal_map_options):
                self.mode_map.set_value(self.config.map_name)
            else:
                self.mode_map.index = 0

    def sync_configuration(self):
        self.config.mode = self.mode_selector.value
        self.config.map_name = self.mode_map.value
        self.config.bot_difficulty = self.difficult.value

    def update(self, mouse_pos):
        self.mode_selector.update(mouse_pos)
        self.mode_map.update(mouse_pos)

        if self.mode_selector.value in ("bot", "hordas"):
            self.difficult.update(mouse_pos)
        self.back_btn.update(mouse_pos)
        self.skins_btn.update(mouse_pos)
        self.start_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "main_menu"

        if self.mode_selector.handle_event(event):
            self._sync_map_options()
            self.sync_configuration()
        if self.mode_map.handle_event(event):
            self.sync_configuration()
        if self.mode_selector.value in ("bot", "hordas"):
            if self.difficult.handle_event(event):
                self.sync_configuration()

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        if self.skins_btn.is_clicked(event):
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
            surface,
            "Seleccion el modo",
            self.tittle_ftt,
            (225, 225, 110),
            (cx, 120),
        )
        self.mode_selector.draw(surface)
        self.mode_map.draw(surface)

        mode = self.mode_selector.value

        if mode in ("bot", "hordas"):
            self.difficult.draw(surface)
        elif mode == "1v1_local":
            ctrl_rect = self.lcontrol_img.get_rect(center=(self.left_x, 710))
            surface.blit(self.lcontrol_img, ctrl_rect)
        elif mode == "1v1_lan":
            icon_rect = self.icon_lan.get_rect(center=(self.left_x - 210, 665))
            surface.blit(self.icon_lan, icon_rect)
            text_shadow(
                surface,
                f"IP Local: {self.local_ip}",
                self.info_font,
                (120, 220, 255),
                (self.left_x + 40, 645),
            )

        preview = self.map_previews.get(self.mode_map.value)
        if preview is not None:
            preview_rect = preview.get_rect(center=(self.right_x, 470))
            border_rect = preview_rect.inflate(16, 16)
            pygame.draw.rect(surface, (20, 24, 34), border_rect, border_radius=10)
            pygame.draw.rect(
                surface, (255, 215, 90), border_rect, width=3, border_radius=10
            )
            surface.blit(preview, preview_rect)

            text_shadow(
                surface,
                f"Mapa: {self.mode_map.display_text}",
                self.info_font,
                (245, 245, 245),
                (self.right_x, preview_rect.bottom + 42),
            )

        self.back_btn.draw(surface)
        self.skins_btn.draw(surface)
        self.start_btn.draw(surface)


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
            return "mode_select"
        if self.p1_selector.handle_event(event):
            self.config.p1_skin = self.p1_selector.value
            self._sync_p2_options()
        if self.p2_selector.handle_event(event):
            self.config.p2_skin = self.p2_selector.value

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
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
        self.local_ip = ModeSelect.detect_localIP()
        self.status_text = "Listo para conectar (Port: 5000)"
        self.status_color = (180, 210, 255)
        self.ip_active = False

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

    def update(self, mouse_pos):
        self.role_select.update(mouse_pos)
        self.connect_btn.text = (
            "Crear Sala" if self.role_select.value == "host" else "Conectar"
        )
        self.connect_btn.update(mouse_pos)
        self.back_btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            play_sfx("ui_back")
            return "mode_select"
        if self.role_select.handle_event(event):
            self.config.lan_role = self.role_select.value
            self.ip_active = False
            self.set_status("Listo para conectar (Port: 5000)")

        if self.role_select.value == "client":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.ip_active = self.ip_box.collidepoint(event.pos)
            elif event.type == pygame.KEYDOWN and self.ip_active:
                if event.key == pygame.K_BACKSPACE:
                    self.config.lan_ip = self.config.lan_ip[:-1]
                if event.key == pygame.K_RETURN:
                    return "lan_connect"
                elif event.unicode in "0123456789." and len(self.config.lan_ip) < 15:
                    self.config.lan_ip += event.unicode

        if self.back_btn.is_clicked(event):
            return self.back_btn.action
        if self.connect_btn.is_clicked(event):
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

        self.title_font = get_font(22)
        self.badge_font = get_font(20)
        self.score_font = get_font(46)
        self.hordas_num_font = get_font(34)
        self.hordas_round_font = get_font(22)
        self.small_font = get_font(24)
        self.hordas_map_font = get_font(20)
        self.dash_font = get_font(18)

        # Corazones ajustados a los 3 recuadros (57x74) del HUD
        self.heart_red = load_image(st.GUISPRITES["heart_red"], (48, 48))
        self.heart_gold = load_image(st.GUISPRITES["heart_gold"], (48, 48))
        self.heart_empty = load_image(st.GUISPRITES["heart_empty"], (48, 48))
        self.heart_broken = load_image(st.GUISPRITES["heart_broken"], (48, 48))
        self.icon_trophy = load_image(st.GUISPRITES["icon_trophy"], (44, 38))

        # Iconos de poderes (ballesta, instakill, velocidad de disparo) llenando toda la barra
        icon_size = (116, 46)
        self.power_icons = {}
        self.power_icons_dim = {}
        for key, sprite_key in (
            ("crossbow", "icon_crossbow"),
            ("instakill", "icon_instakill"),
            ("shoot_speed", "icon_shoot_speed"),
        ):
            img = load_image(st.GUISPRITES[sprite_key], icon_size)
            self.power_icons[key] = img
            dim = img.copy()
            dim.set_alpha(85)
            self.power_icons_dim[key] = dim

        # Coordenadas exactas del interior de cada ranura en HUD.png escalado a 1920x184
        self.left_heart_centers = [(85, 72), (166, 72), (246, 72)]
        self.right_heart_centers = [(1834, 72), (1753, 72), (1673, 72)]

        self.left_icons_rect = pygame.Rect(367, 49, 354, 46)
        self.right_icons_rect = pygame.Rect(1199, 49, 354, 46)

        self.left_dash_rect = pygame.Rect(64, 124, 659, 25)
        self.right_dash_rect = pygame.Rect(1198, 124, 658, 25)

        # Desplazamiento horizontal para centrar HUD_hordas.png en 1920 px
        self.hordas_dx = 35

        # Coordenadas exactas del lado derecho en HUD_hordas.png (centrado con hordas_dx)
        self.hordas_enemies_center = (1364 + self.hordas_dx, 72)
        self.hordas_wave_center = (1680 + self.hordas_dx, 72)
        self.hordas_diff_rects = [
            pygame.Rect(1193 + self.hordas_dx, 121, 185, 29),  # Verde: rondas 1 - 8
            pygame.Rect(1382 + self.hordas_dx, 121, 191, 29),  # Amarillo: rondas 9 - 14
            pygame.Rect(1577 + self.hordas_dx, 121, 184, 29),  # Rojo: ronda 15 en adelante
        ]
        self._dim_overlays = [
            pygame.Surface((r.width, r.height), pygame.SRCALPHA)
            for r in self.hordas_diff_rects
        ]
        for ov in self._dim_overlays:
            ov.fill((10, 14, 24, 185))

    def _draw_power_slot(self, surface, icon_key, center, active, label=None):
        img = self.power_icons[icon_key] if active else self.power_icons_dim[icon_key]
        rect = img.get_rect(center=center)
        surface.blit(img, rect)
        if active and label:
            text_shadow(
                surface,
                label,
                self.badge_font,
                (255, 240, 120),
                (rect.right - 22, rect.bottom - 14),
                offset=(2, 2),
            )

    def _draw_player_block(
        self,
        surface,
        player,
        heart_centers,
        icons_rect,
        dash_rect,
        bar_ready_color,
        bar_charging_color,
        align_right=False,
    ):
        now = pygame.time.get_ticks()

        # 1. Corazones de vida (rojos por defecto; con escudo, el último lleno o el primer vacío se vuelve dorado)
        recently_hit = (now - getattr(player, "last_damage_time", -1000)) < 300
        has_shield = getattr(player, "has_shield", False)
        gold_idx = min(player.hearts, player.max_hearts - 1) if has_shield else -1
        for i, center in enumerate(heart_centers):
            if i >= player.max_hearts:
                break
            if i == gold_idx:
                img = self.heart_gold
            elif i < player.hearts:
                img = self.heart_red
            elif i == player.hearts and recently_hit:
                img = self.heart_broken
            else:
                img = self.heart_empty
            surface.blit(img, img.get_rect(center=center))

        # 2. Iconos de ballesta, instakill y velocidad de disparo en el recuadro superior
        slot_w = icons_rect.width / 3
        cy = icons_rect.centery

        crossbow_ammo = getattr(player, "special_ammo", 0)
        instakill_charges = getattr(player, "instakill_charges", 0)
        instakill_until = getattr(player, "instakill_until", 0)
        rapid_fire_until = getattr(player, "rapid_fire_until", 0)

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

        powers = [
            (
                "crossbow",
                crossbow_ammo > 0,
                f"x{crossbow_ammo}" if crossbow_ammo > 0 else None,
            ),
            ("instakill", instakill_active, instakill_label),
            ("shoot_speed", rapid_active, rapid_label),
        ]

        for idx, (key, active, label) in enumerate(powers):
            cx = int(icons_rect.left + slot_w * (idx + 0.5))
            self._draw_power_slot(surface, key, (cx, cy), active, label)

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
        dx = self.hordas_dx if is_hordas else 0
        cx = st.WINDOW_WIDTH // 2 + dx

        # Marco del nuevo HUD sobre el fondo de pantalla (select_menu_bg.jpg)
        surface.blit(
            self.hud_hordas_bg if is_hordas else self.hud_bg, (dx, 0)
        )

        # Lado Izquierdo: Jugador 1
        left_hearts = [(x + dx, y) for (x, y) in self.left_heart_centers]
        self._draw_player_block(
            surface,
            session.player1,
            left_hearts,
            self.left_icons_rect.move(dx, 0),
            self.left_dash_rect.move(dx, 0),
            bar_ready_color=(65, 220, 255),
            bar_charging_color=(55, 130, 185),
            align_right=False,
        )

        # Centro: en Hordas muestra score progresivo + nombre del mapa; en PvP/Bot mantiene marcador
        surface.blit(self.icon_trophy, self.icon_trophy.get_rect(center=(cx, 46)))
        map_label = self.MAP_DISPLAY_NAMES.get(
            session.map_name, session.map_name.capitalize()
        )
        if is_hordas:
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
                self.right_heart_centers,
                self.right_icons_rect,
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
                    pygame.draw.rect(surface, glow_color, rect, width=2, border_radius=4)
