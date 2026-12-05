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
            UiButton("Resumir", center=(cx, 540), style="b_gold", action="resume"),
            UiButton("Reintentar", center=(cx, 675), style="b_blue", action="restart"),
            UiButton("Volver", center=(cx, 810), style="b_red", action="main_menu"),
        ]

    def update(self, mouse_pos):
        for btn in self.buttons:
            btn.update(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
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
                return "main_menu"
            if event.key == pygame.K_RETURN:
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
            text_shadow(surface, self.subtitle, self.subtitle_font, color, (cx, 620))

        self.replay_btn.draw(surface)
        self.exit_btn.draw(surface)


class GameHUD:
    """HUD superior en partida (1920x184 px) aprovechando todo el ancho en 3 tarjetas."""

    def __init__(self):
        self.hud_height = 184
        self.title_font = get_font(26)
        self.ammo_font = get_font(30)
        self.score_font = get_font(54)
        self.small_font = get_font(18)

        # Sprites más grandes y legibles para aprovechar los 184 px de altura
        self.heart_red = load_image(st.GUISPRITES["heart_red"], (56, 56))
        self.heart_gold = load_image(st.GUISPRITES["heart_gold"], (56, 56))
        self.heart_empty = load_image(st.GUISPRITES["heart_empty"], (56, 56))
        self.heart_broken = load_image(st.GUISPRITES["heart_broken"], (56, 56))
        self.icon_guns = load_image(st.GUISPRITES["icon_guns"], (46, 46))
        self.icon_trophy = load_image(st.GUISPRITES["icon_trophy"], (50, 44))

        # Miniaturas de buffs de los 5 orbes
        self.orb_icons = {}
        for key, path in (
            ("shield", "Source/Sprites/Objects/orb_shield.png"),
            ("speed", "Source/Sprites/Objects/orb_speed.png"),
            ("instakill", "Source/Sprites/Objects/orb_instakill.png"),
        ):
            if os.path.exists(path):
                self.orb_icons[key] = load_image(path, (42, 42))

    def _draw_card(self, surface, rect, border_color):
        pygame.draw.rect(surface, (24, 30, 44), rect, border_radius=12)
        pygame.draw.rect(surface, border_color, rect, width=2, border_radius=12)

    def _draw_player_block(
        self,
        surface,
        player,
        title,
        heart_img,
        card_rect,
        accent_color,
        align_right=False,
    ):
        now = pygame.time.get_ticks()
        self._draw_card(surface, card_rect, accent_color)

        pad = 24
        left = card_rect.left + pad
        right = card_rect.right - pad
        top = card_rect.top

        # 1. Nombre del jugador en la parte superior de la tarjeta
        title_cx = (right - 130) if align_right else (left + 110)
        text_shadow(surface, title, self.title_font, accent_color, (title_cx, top + 28))

        # 2. Corazones grandes (56x56) en la fila principal
        hearts_y = top + 52
        recently_hit = (now - getattr(player, "last_damage_time", -1000)) < 300
        for i in range(player.max_hearts):
            hx = (right - 56 - i * 64) if align_right else (left + i * 64)
            if i < player.hearts:
                img = heart_img
            elif i == player.hearts and recently_hit:
                img = self.heart_broken
            else:
                img = self.heart_empty
            surface.blit(img, (hx, hearts_y))

        # 3. Caja compacta de Disparos Especiales [E] en el lado interior de la tarjeta
        ammo_box = pygame.Rect(0, top + 46, 155, 62)
        ammo_box.left = left if align_right else (right - 155)
        pygame.draw.rect(surface, (16, 20, 32), ammo_box, border_radius=8)
        pygame.draw.rect(surface, (90, 110, 145), ammo_box, width=2, border_radius=8)
        surface.blit(self.icon_guns, (ammo_box.left + 14, ammo_box.top + 8))
        text_shadow(
            surface,
            f"x{player.special_ammo}",
            self.ammo_font,
            (255, 220, 95),
            (ammo_box.left + 108, ammo_box.centery),
        )
        text_shadow(
            surface,
            "[E] Ballesta" if not align_right else "Especial",
            self.small_font,
            (175, 190, 215),
            (ammo_box.centerx, ammo_box.top - 16),
        )

        # 4. Barra de recarga de Dash más ancha y clara abajo
        dash_cd = max(1, getattr(player, "dash_cooldown", 2000))
        elapsed = now - getattr(player, "last_dash_time", -dash_cd)
        ratio = min(1.0, max(0.0, elapsed / dash_cd))

        bar_w, bar_h = 260, 20
        bar_x = (right - bar_w) if align_right else left
        bar_y = top + 122
        pygame.draw.rect(
            surface, (14, 18, 28), (bar_x, bar_y, bar_w, bar_h), border_radius=6
        )
        bar_color = (90, 225, 255) if ratio >= 1.0 else (110, 130, 165)
        if ratio > 0:
            pygame.draw.rect(
                surface,
                bar_color,
                (bar_x, bar_y, int(bar_w * ratio), bar_h),
                border_radius=6,
            )
        pygame.draw.rect(
            surface,
            (80, 100, 135),
            (bar_x, bar_y, bar_w, bar_h),
            width=2,
            border_radius=6,
        )
        dash_label = (
            "DASH [Q]"
            if (ratio >= 1.0 and not align_right)
            else ("DASH" if ratio >= 1.0 else "DASH...")
        )
        text_shadow(
            surface,
            dash_label,
            self.small_font,
            (240, 245, 255),
            (bar_x + bar_w // 2, bar_y + bar_h // 2),
            offset=(1, 1),
        )

        # 5. Buffs activos (Escudo, Velocidad, Instakill) junto a la barra de Dash
        active_buffs = []
        if getattr(player, "has_shield", False):
            active_buffs.append("shield")
        if getattr(player, "speed_boost_until", 0) > now:
            active_buffs.append("speed")
        if getattr(player, "instakill_charges", 0) > 0:
            active_buffs.append("instakill")

        buff_y = top + 112
        for idx, buff in enumerate(active_buffs):
            icon = self.orb_icons.get(buff)
            if icon is not None:
                bx = (
                    (left + idx * 48)
                    if align_right
                    else (bar_x + bar_w + 18 + idx * 48)
                )
                surface.blit(icon, (bx, buff_y))

    def draw(self, surface, session):
        cx = st.WINDOW_WIDTH // 2

        # Fondo general de la barra superior + línea separadora
        pygame.draw.rect(
            surface, (14, 18, 28), (0, 0, st.WINDOW_WIDTH, self.hud_height)
        )
        pygame.draw.line(
            surface,
            (85, 110, 150),
            (0, self.hud_height - 2),
            (st.WINDOW_WIDTH, self.hud_height - 2),
            3,
        )

        # 3 tarjetas ocupando todo el ancho de 1920 px
        left_card = pygame.Rect(24, 14, 656, 154)
        center_card = pygame.Rect(704, 14, 512, 154)
        right_card = pygame.Rect(1240, 14, 656, 154)

        # Tarjeta Izquierda: Jugador 1
        self._draw_player_block(
            surface,
            session.player1,
            "JUGADOR 1",
            self.heart_red,
            left_card,
            accent_color=(110, 195, 255),
            align_right=False,
        )

        # Tarjeta Central: Trofeo + Marcador / Oleada + Mapa
        self._draw_card(surface, center_card, (255, 210, 90))
        surface.blit(self.icon_trophy, self.icon_trophy.get_rect(center=(cx, 44)))
        if session.mode == "hordas":
            text_shadow(
                surface,
                f"OLEADA {session.wave}",
                self.score_font,
                (255, 225, 110),
                (cx, 100),
            )
            text_shadow(
                surface,
                f"Bajas: {session.player1.score}   |   [ESC] Pausa",
                self.small_font,
                (200, 215, 235),
                (cx, 148),
            )
        else:
            p2_score = session.player2.score if session.player2 else 0
            text_shadow(
                surface,
                f"{session.player1.score}  -  {p2_score}",
                self.score_font,
                (255, 255, 255),
                (cx, 100),
            )
            text_shadow(
                surface,
                f"Mejor de 3  |  {session.map_name.upper()}  |  [ESC] Pausa",
                self.small_font,
                (200, 215, 235),
                (cx, 148),
            )

        # Tarjeta Derecha: Jugador 2 / Bot o Enemigos en Hordas
        if session.player2 is not None:
            rival_name = (
                f"Bot ({session.bot_difficulty.upper()})"
                if session.mode == "bot"
                else "Jugador 2"
            )
            self._draw_player_block(
                surface,
                session.player2,
                rival_name,
                self.heart_gold,
                right_card,
                accent_color=(255, 165, 110),
                align_right=True,
            )
        elif session.mode == "hordas":
            self._draw_card(surface, right_card, (255, 130, 110))
            text_shadow(
                surface,
                "Enemigos restantes",
                self.title_font,
                (255, 155, 125),
                (right_card.centerx, 58),
            )
            text_shadow(
                surface,
                str(len(session.enemies)),
                self.score_font,
                (255, 225, 110),
                (right_card.centerx, 120),
            )
