from dataclasses import dataclass
import pygame
import config as st
import os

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
    fullscreen: bool = False
    p1_skin: str = "default"
    p2_skin: str = "carmesi"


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
            "Volver",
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
        surface.blit(get_select_bg(), (0, 0))
        text_shadow(surface, "AJUSTES", self.title_font, (255, 225, 110), (cx, 150))

        self.volume_selector.draw(surface)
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

        self.mode_map = UiSelector(
            label="Mapa",
            options=[
                ("default", "Clásico"),
                ("desert", "Desierto"),
                ("factory", "Fábrica"),
            ],
            center=(self.left_x, 490),
            width=620,
        )
        self.mode_map.set_value(self.config.map_name)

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
            return "main_menu"

        if self.mode_selector.handle_event(event):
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
            options=self.SKIN_OPTIONS,
            center=(self.right_x, 730),
            width=560,
        )
        self.p2_selector.set_value(self.config.p2_skin)

        self.back_btn = UiButton(
            "Volver",
            center=(st.WINDOW_WIDTH // 2, 920),
            size=(340, 95),
            style="b_red",
            action="mode_select",
        )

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
            return "mode select"
        if self.p1_selector.handle_event(event):
            self.config.p1_skin = self.p1_selector.value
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

        self.connect_btn = UiButton("Crear Sala", center=(cx + 220, 820), size=(380))
