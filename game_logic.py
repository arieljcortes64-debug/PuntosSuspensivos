import heapq
import math
import random
import pygame
from pytmx.util_pygame import load_pygame
import os
from sfx import *

import config as st
from additions import mapping

# CAMBIO: Caché global y helpers para cargar una sola vez los frames animados de
# skins (cuerpo + torreta con pivote centrado), balas (bullet_1..4) y explosiones (explosion_1..6).
_SPRITE_CACHE = {}


def _scale_to_width(img, target_w):
    w, h = img.get_size()
    target_h = max(1, int(h * (target_w / max(1, w))))
    return pygame.transform.smoothscale(img, (target_w, target_h))


def _load_skin_frames(skin_name, body_width=54):
    key = ("skin", skin_name, body_width)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]

    cfg = st.TANK_SKINS.get(skin_name, st.TANK_SKINS["default"])
    body_frames = []
    for path in cfg["body"]:
        raw = pygame.image.load(path).convert_alpha()
        crop = raw.subsurface(raw.get_bounding_rect()).copy()
        body_frames.append(_scale_to_width(crop, body_width))

    scale_factor = body_width / 150.0
    turret_w = max(24, int(cfg.get("turret_width", 215) * scale_factor))
    pivot_ratio = cfg.get("turret_pivot_y", 0.23)

    turret_frames = []
    for path in cfg["turret"]:
        raw_t = pygame.image.load(path).convert_alpha()
        scaled_t = _scale_to_width(raw_t, turret_w)
        tw, th = scaled_t.get_size()
        pivot_dy = int(th * pivot_ratio)
        canvas_size = max(tw, th + abs(pivot_dy) * 2) + 4
        canvas = pygame.Surface((canvas_size, canvas_size), pygame.SRCALPHA)
        center = canvas_size // 2
        canvas.blit(scaled_t, scaled_t.get_rect(center=(center, center - pivot_dy)))
        turret_frames.append(canvas)

    result = (body_frames, turret_frames)
    _SPRITE_CACHE[key] = result
    return result


def _load_bullet_frames(target_width=34):
    key = ("bullet", target_width)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]

    frames = []
    for path in st.BULLET_FRAMES:
        if os.path.exists(path):
            raw = pygame.image.load(path).convert_alpha()
            frames.append(_scale_to_width(raw, target_width))
    if not frames:
        fallback = pygame.Surface((14, 14), pygame.SRCALPHA)
        pygame.draw.circle(fallback, (255, 220, 60), (7, 7), 6)
        frames.append(fallback)
    _SPRITE_CACHE[key] = frames
    return frames


def _load_explosion_frames(size=54):
    key = ("explosion", size)
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]

    frames = []
    for path in st.EXPLOSION_FRAMES:
        if os.path.exists(path):
            raw = pygame.image.load(path).convert_alpha()
            frames.append(pygame.transform.smoothscale(raw, (size, size)))
    _SPRITE_CACHE[key] = frames
    return frames


# CAMBIO: Nueva clase Explosion para reproducir la animación de 6 frames al impactar una bala o destruir un tanque.
class Explosion(pygame.sprite.Sprite):
    """Animación de explosión al impactar una bala o destruir un tanque."""

    def __init__(self, pos, size=54, frame_ms=48):
        super().__init__()
        self.size = size
        self.frame_idx = 0
        self.frames = _load_explosion_frames(size)
        if not self.frames:
            self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
            self.rect = self.image.get_rect(center=pos)
            self.kill()
            return
        self.frame_ms = frame_ms
        self.start_time = pygame.time.get_ticks()
        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=pos)

    def update(self):
        idx = (pygame.time.get_ticks() - self.start_time) // self.frame_ms
        if idx >= len(self.frames):
            self.kill()
            return
        self.frame_idx = idx
        center = self.rect.center
        self.image = self.frames[idx]
        self.rect = self.image.get_rect(center=center)


class Movement:
    """Calcula y aplica el movimiento normalizado con colisiones contra muros."""

    def __init__(self, rect, speed=st.SPEED, controls=None, walls=None):
        self.rect = rect
        self.speed = speed
        self.controls = controls or st.DEFAULT_P1_CONTROLS
        self.walls = walls or []
        self.last_move_dir = pygame.math.Vector2(1, 0)

    def move_player(self):
        keys = pygame.key.get_pressed()
        dir_x = 0
        dir_y = 0

        if keys[self.controls["left"]]:
            dir_x -= 1
        if keys[self.controls["right"]]:
            dir_x += 1
        if keys[self.controls["up"]]:
            dir_y -= 1
        if keys[self.controls["down"]]:
            dir_y += 1

        self._apply_movement(dir_x, dir_y)

    def _apply_movement(self, dir_x, dir_y):
        direction = pygame.math.Vector2(dir_x, dir_y)
        if direction.length_squared() > 0:
            self.last_move_dir = direction.normalize()
            direction = self.last_move_dir * self.speed
            dx = round(direction.x)
            dy = round(direction.y)
            if dx == 0 and direction.x != 0:
                dx = 1 if direction.x > 0 else -1
            if dy == 0 and direction.y != 0:
                dy = 1 if direction.y > 0 else -1

            # 1. Mover en X y revisar colisión horizontal con cada muro
            self.rect.x += dx
            for wall in self.walls:
                if self.rect.colliderect(wall):
                    if dx > 0:
                        self.rect.right = wall.left
                    elif dx < 0:
                        self.rect.left = wall.right

            # 2. Mover en Y y revisar colisión vertical con cada muro
            self.rect.y += dy
            for wall in self.walls:
                if self.rect.colliderect(wall):
                    if dy > 0:
                        self.rect.bottom = wall.top
                    elif dy < 0:
                        self.rect.top = wall.bottom


# CAMBIO: Bullet ahora usa los 4 sprites animados (bullet_1..4.png) rotados hacia la dirección de disparo,
# separa su colisión en self.hitbox (14x14) y genera una Explosion al chocar con un muro.
class Bullet(pygame.sprite.Sprite):
    """Proyectil animado disparado por un jugador o bot."""

    def __init__(
        self,
        pos,
        direction,
        owner,
        walls=None,
        speed=15,
        damage=1,
        explosions_group=None,
    ):
        super().__init__()
        self.pos = pygame.math.Vector2(pos)
        self.direction = direction.normalize()
        self.owner = owner
        self.walls = walls or []
        self.speed = speed
        self.damage = damage
        self.explosions_group = explosions_group

        angle = math.degrees(math.atan2(-self.direction.y, self.direction.x))
        self.angle = angle
        self.frame_idx = 0
        base_frames = _load_bullet_frames(34)
        self.frames = [pygame.transform.rotate(f, angle) for f in base_frames]
        self.frame_ms = 55
        self.spawn_time = pygame.time.get_ticks()

        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=self.pos)
        self.hitbox = pygame.Rect(0, 0, 14, 14)
        self.hitbox.center = (round(self.pos.x), round(self.pos.y))

    def update(self):
        self.pos += self.direction * self.speed
        center = (round(self.pos.x), round(self.pos.y))

        frame_idx = (
            (pygame.time.get_ticks() - self.spawn_time) // self.frame_ms
        ) % len(self.frames)
        self.frame_idx = frame_idx
        self.image = self.frames[frame_idx]
        self.rect = self.image.get_rect(center=center)
        self.hitbox.center = center

        for wall in self.walls:
            if self.hitbox.colliderect(wall):
                if self.explosions_group is not None:
                    self.explosions_group.add(Explosion(center, size=48))
                play_sfx("bullet_wall_hit")
                self.kill()
                return

        if not (
            0 <= self.pos.x <= st.WINDOW_WIDTH and 0 <= self.pos.y <= st.WINDOW_HEIGHT
        ):
            self.kill()


# CAMBIO: DropOrb ahora usa los sprites reales de Source/Sprites/Objects/ cacheados en _SPRITE_CACHE
# (todos normalizados al mismo tamaño de 56x56) y soporta el orbe instakill para integrarse con el HUD.
class DropOrb(pygame.sprite.Sprite):
    def __init__(self, pos, drop_type=None, size=(56, 56)):
        super().__init__()
        if drop_type is None:
            names = list(st.DROP_TYPES.keys())
            weights = [st.DROP_TYPES[k].get("weight", 1) for k in names]
            self.drop_type = random.choices(names, weights=weights, k=1)[0]
        else:
            self.drop_type = drop_type

        cfg = st.DROP_TYPES[self.drop_type]
        sprite_path = cfg.get("sprite")
        cache_key = ("drop", sprite_path, size)
        if sprite_path and os.path.exists(sprite_path):
            if cache_key not in _SPRITE_CACHE:
                raw = pygame.image.load(sprite_path).convert_alpha()
                _SPRITE_CACHE[cache_key] = pygame.transform.smoothscale(raw, size)
            self.image = _SPRITE_CACHE[cache_key]
        else:
            self.image = pygame.Surface(size, pygame.SRCALPHA)
            r = size[0] // 2
            pygame.draw.circle(self.image, cfg["color"], (r, r), r)
            pygame.draw.circle(self.image, (255, 255, 255), (r, r), r, width=2)
        self.rect = self.image.get_rect(center=pos)

    def apply_to(self, player):
        now = pygame.time.get_ticks()
        if self.drop_type == "shield":
            player.has_shield = True
            play_sfx("pickup_shield")
        elif self.drop_type == "crossbow":
            player.special_ammo += 1
            play_sfx("pickup_powerup")
        elif self.drop_type == "heal":
            player.hearts = min(player.max_hearts, player.hearts + 1)
            play_sfx("pickup_heal")
        elif self.drop_type == "rapid_fire":
            player.rapid_fire_until = now + 6000
            play_sfx("pickup_powerup")
        elif self.drop_type == "speed":
            player.speed_boost_until = now + 5000
            play_sfx("pickup_powerup")
        elif self.drop_type == "instakill":
            player.instakill_charges = getattr(player, "instakill_charges", 0) + 1
            play_sfx("pickup_instakill")
        self.kill()

    @staticmethod
    def spawn_random(walls, drops_group, max_drops=3):
        if not walls or len(drops_group) >= max_drops:
            return

        tile_size = walls[0].width
        blocked = {(w.x // tile_size, w.y // tile_size) for w in walls}
        cols = max(w.right for w in walls) // tile_size
        rows = max(w.bottom for w in walls) // tile_size

        free_tiles = [
            (x, y)
            for x in range(1, cols - 1)
            for y in range(1, rows - 1)
            if (x, y) not in blocked
        ]
        if not free_tiles:
            return

        gx, gy = random.choice(free_tiles)
        pos = (gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)
        drops_group.add(DropOrb(pos))


class Player(pygame.sprite.Sprite):
    """Representa un tanque (local, remoto LAN o bot) con habilidades, vida y movimiento."""

    def __init__(
        self,
        sprite_path=None,
        pos=(0, 0),
        size=st.PLAYER_SIZE,
        speed=st.SPEED,
        controls=None,
        control_mode="local",
        walls=None,
        max_hearts=st.HEARTHS,
        bot_difficulty="medio",
        skin="default",
    ):
        super().__init__()
        # CAMBIO: En lugar de cargar una sola imagen estática (sprite_path), ahora Player recibe `skin`,
        # carga los 4 frames animados del cuerpo y los 4 de la torreta desde config.TANK_SKINS,
        # y mantiene ángulos independientes para el cuerpo (movimiento) y la torreta (apuntado/mouse).
        self.skin = skin if skin in st.TANK_SKINS else "default"
        self.body_frames, self.turret_frames = _load_skin_frames(
            self.skin, body_width=54
        )
        self.body_frame_index = 0
        self.last_body_anim_time = 0
        self.body_anim_ms = 85
        self.body_angle = -90.0

        self.turret_angle = -90.0
        self.turret_anim_start = -1000
        self.turret_anim_ms = 55

        self.original_image = self.body_frames[0]
        self.image = pygame.transform.rotate(self.original_image, self.body_angle)

        self.rect = self.image.get_rect(center=pos)
        base_hitbox_rect = pygame.Rect(0, 0, size[0], size[1])
        base_hitbox_rect.center = pos
        self.hitbox = base_hitbox_rect.inflate(*st.PLAYER_HITBOX_SHRINK)

        self.control_mode = control_mode
        self.movement = Movement(
            self.hitbox, speed=speed, controls=controls, walls=walls
        )

        # Combate, vida y respawn
        self.aim_direction = pygame.math.Vector2(1, 0)
        self.shoot_cooldown = 400
        self.last_shot_time = 0
        self.max_hearts = max_hearts
        self.hearts = max_hearts
        self.spawn_pos = pos
        self.score = 0
        self.respawn_delay = 2000
        self.death_time = None
        self.last_damage_time = -1000

        # Habilidades: Dash (Q), Escudo (orbe), Ballesta triple (E / orbe)
        self.base_speed = speed
        self.dash_speed = speed * 2.5
        self.dash_duration = 150
        self.dash_cooldown = 2000
        self.dash_until = 0
        self.last_dash_time = -2000
        self.dash_direction = pygame.math.Vector2(1, 0)
        self.has_shield = False
        self.special_ammo = 0
        self.special_cooldown = 600
        self.last_special_time = 0
        self.base_shoot_cooldown = self.shoot_cooldown
        self.rapid_fire_until = 0
        self.speed_boost_until = 0
        self.instakill_charges = 0

        # Configuración de IA si es bot
        self.bot_config = st.BOT_DIFFICULTIES.get(
            bot_difficulty, st.BOT_DIFFICULTIES["medio"]
        )
        self.path = []
        self.last_path_time = 0
        self.strafe_dir = random.choice((-1, 1))
        self.last_strafe_change = 0

        if self.control_mode == "bot":
            self.base_speed = speed * self.bot_config["speed_mult"]
            self.base_shoot_cooldown = self.bot_config["shoot_cooldown"]

    def aim_at(self, target_pos):
        player_pos = pygame.math.Vector2(self.hitbox.center)
        direction = pygame.math.Vector2(target_pos) - player_pos
        if direction.length_squared() > 0:
            self._set_aim_direction(direction.normalize())

    # CAMBIO: _set_aim_direction ahora rota únicamente la torreta (turret_angle) hacia el mouse/objetivo.
    # _update_body_visual rota el cuerpo hacia la dirección de movimiento y anima los 4 frames de orugas al moverse.
    # draw_turret dibuja la torreta encima del cuerpo y reproduce la animación de disparo (frames 1..3).
    def _set_aim_direction(self, direction):
        self.aim_direction = direction
        self.turret_angle = math.degrees(math.atan2(-direction.y, direction.x)) - 90
        self.rect = self.image.get_rect(center=self.hitbox.center)

    def _update_body_visual(self, moved):
        now = pygame.time.get_ticks()
        if moved:
            move_dir = self.movement.last_move_dir
            if move_dir.length_squared() > 0:
                self.body_angle = math.degrees(math.atan2(-move_dir.y, move_dir.x)) - 90
            if now - self.last_body_anim_time >= self.body_anim_ms:
                self.last_body_anim_time = now
                self.body_frame_index = (self.body_frame_index + 1) % len(
                    self.body_frames
                )

        frame = self.body_frames[self.body_frame_index]
        self.image = pygame.transform.rotate(frame, self.body_angle)
        self.rect = self.image.get_rect(center=self.hitbox.center)

    def draw_turret(self, surface):
        now = pygame.time.get_ticks()
        elapsed = now - self.turret_anim_start
        if 0 <= elapsed < self.turret_anim_ms * (len(self.turret_frames) - 1):
            frame_idx = 1 + (elapsed // self.turret_anim_ms)
        else:
            frame_idx = 0

        turret_frame = self.turret_frames[frame_idx]
        rotated_turret = pygame.transform.rotate(turret_frame, self.turret_angle)
        surface.blit(rotated_turret, rotated_turret.get_rect(center=self.hitbox.center))

    def _step_dash(self):
        """Si el tanque está en medio de un dash, aplica el impulso y devuelve True."""
        if pygame.time.get_ticks() >= self.dash_until:
            return False

        normal_speed = self.movement.speed
        self.movement.speed = self.dash_speed
        self.movement._apply_movement(self.dash_direction.x, self.dash_direction.y)
        self.movement.speed = normal_speed
        return True

    def start_dash(self):
        now = pygame.time.get_ticks()
        if now - self.last_dash_time < self.dash_cooldown:
            return
        self.last_dash_time = now
        self.dash_until = now + self.dash_duration
        self.dash_direction = self.movement.last_move_dir.copy()
        play_sfx("dash", volume_mult=0.5 if self.control_mode == "bot" else 1.0)

    # CAMBIO: shoot y shoot_special activan la animación de disparo de la torreta (turret_anim_start)
    # y pasan explosions_group a Bullet para que genere explosiones al impactar.
    def shoot(self, bullets_group, spread_deg=0, explosions_group=None):
        now = pygame.time.get_ticks()
        if now - self.last_shot_time < self._current_shoot_cooldown():
            return
        self.last_shot_time = now
        self.turret_anim_start = now

        direction = self.aim_direction
        if spread_deg > 0:
            direction = direction.rotate(random.uniform(-spread_deg, spread_deg))

        damage = 1
        if self.instakill_charges > 0:
            self.instakill_charges -= 1
            damage = 99

        play_sfx(
            "shoot_instakill" if damage == 99 else "shoot",
            volume_mult=0.6 if self.control_mode == "bot" else 1.0,
        )

        spawn_pos = pygame.math.Vector2(self.hitbox.center) + direction * 42
        bullet = Bullet(
            pos=spawn_pos,
            direction=direction,
            owner=self,
            walls=self.movement.walls,
            damage=damage,
            explosions_group=explosions_group,
        )
        bullets_group.add(bullet)

    def shoot_special(self, bullets_group, explosions_group=None):
        now = pygame.time.get_ticks()
        if (
            self.special_ammo <= 0
            or now - self.last_special_time < self.special_cooldown
        ):
            return

        self.last_special_time = now
        self.turret_anim_start = now
        self.special_ammo -= 1
        play_sfx(
            "shoot_special",
            volume_mult=0.7 if self.control_mode == "bot" else 1.0,
        )

        for angle in (-12, 0, 12):
            direction = self.aim_direction.rotate(angle)
            spawn_pos = pygame.math.Vector2(self.hitbox.center) + direction * 42
            bullet = Bullet(
                pos=spawn_pos,
                direction=direction,
                owner=self,
                walls=self.movement.walls,
                speed=20,
                damage=1,
                explosions_group=explosions_group,
            )
            bullets_group.add(bullet)

    def take_damage(self, amount=1, attacker=None):
        if self.has_shield:
            self.has_shield = False
            play_sfx("shield_break")
            return

        self.hearts = max(0, self.hearts - amount)
        self.last_damage_time = pygame.time.get_ticks()
        if self.hearts == 0:
            play_sfx("tank_explosion")
            if attacker is not None:
                attacker.score += 1
            self.death_time = pygame.time.get_ticks()
            self.kill()
        else:
            play_sfx("tank_hit")

    def respawn(self, players_group):
        self.hearts = self.max_hearts
        self.hitbox.center = self.spawn_pos
        self.rect.center = self.spawn_pos
        self.death_time = None
        self.has_shield = False
        self.special_ammo = 0
        self.dash_until = 0
        self.rapid_fire_until = 0
        self.speed_boost_until = 0
        self.instakill_charges = 0
        self.movement.speed = self.base_speed
        players_group.add(self)

    def draw_hearts(self, surface, pos=None):
        bar_w = 56
        bar_h = 9

        if pos is None:
            start_x = self.hitbox.centerx - bar_w // 2
            start_y = self.hitbox.top - 18
        else:
            start_x, start_y = pos

        bg_rect = pygame.Rect(start_x, start_y, bar_w, bar_h)
        pygame.draw.rect(surface, (25, 30, 40), bg_rect, border_radius=4)

        ratio = max(0.0, min(1.0, self.hearts / max(1, self.max_hearts)))
        fill_w = int((bar_w - 2) * ratio)
        if fill_w > 0:
            fill_color = (60, 190, 255) if self.has_shield else (65, 215, 100)
            fill_rect = pygame.Rect(start_x + 1, start_y + 1, fill_w, bar_h - 2)
            pygame.draw.rect(surface, fill_color, fill_rect, border_radius=3)

        # Divisiones sutiles por cada disparo que aguanta
        if self.max_hearts > 1:
            for i in range(1, self.max_hearts):
                div_x = start_x + int(bar_w * i / self.max_hearts)
                pygame.draw.line(
                    surface,
                    (18, 22, 30),
                    (div_x, start_y + 1),
                    (div_x, start_y + bar_h - 2),
                    1,
                )

        border_color = (120, 225, 255) if self.has_shield else (200, 215, 230)
        pygame.draw.rect(surface, border_color, bg_rect, width=1, border_radius=4)

    def draw_shield(self, surface):
        if self.has_shield:
            pygame.draw.circle(surface, (90, 210, 255), self.hitbox.center, 44, width=3)

    def apply_remote_input(self, data, bullets_group=None, explosions_group=None):
        """Aplica controles recibidos por LAN: {dx, dy, aim, shoot, dash, special}."""
        prev_pos = self.hitbox.center
        self.movement.speed = self.current_speed()
        if data.get("dash"):
            self.start_dash()

        if not self._step_dash():
            self.movement._apply_movement(data.get("dx", 0), data.get("dy", 0))

        self._update_body_visual(self.hitbox.center != prev_pos)

        if "aim" in data and data["aim"] is not None:
            self.aim_at(data["aim"])
        else:
            self.rect.center = self.hitbox.center

        if bullets_group is not None:
            if data.get("shoot"):
                self.shoot(bullets_group, explosions_group=explosions_group)
            if data.get("special"):
                self.shoot_special(bullets_group, explosions_group=explosions_group)

    def has_line_of_sight(self, target):
        start = self.hitbox.center
        end = target.hitbox.center
        return not any(wall.clipline(start, end) for wall in self.movement.walls)

    def _try_dodge_bullet(self, bullets_group):
        if bullets_group is None:
            return
        now = pygame.time.get_ticks()
        if now - self.last_dash_time < self.dash_cooldown:
            return

        bot_pos = pygame.math.Vector2(self.hitbox.center)
        for bullet in bullets_group:
            if bullet.owner is self:
                continue
            to_bot = bot_pos - bullet.pos
            if (
                0 < to_bot.length() < 170
                and bullet.direction.dot(to_bot.normalize()) > 0.6
            ):
                if random.random() < self.bot_config.get("dodge_chance", 0.4):
                    dodge_dir = bullet.direction.rotate(random.choice((-90, 90)))
                    self.movement.last_move_dir = dodge_dir
                    self.start_dash()
                return

    def update_bot(self, target, bullets_group, explosions_group=None):
        if target is None or not target.alive():
            return

        now = pygame.time.get_ticks()
        prev_pos = self.hitbox.center
        self.movement.speed = self.current_speed()

        if self._step_dash():
            self._update_body_visual(self.hitbox.center != prev_pos)
            self.aim_at(target.hitbox.center)
            return

        self._try_dodge_bullet(bullets_group)

        to_target = pygame.math.Vector2(target.hitbox.center) - pygame.math.Vector2(
            self.hitbox.center
        )
        distance = to_target.length()
        can_see_target = self.has_line_of_sight(target)

        if can_see_target and distance <= self.bot_config["keep_distance"]:
            if distance > 0:
                if now - self.last_strafe_change > 1100:
                    self.last_strafe_change = now
                    self.strafe_dir *= -1
                strafe = to_target.normalize().rotate(90 * self.strafe_dir)
                self.movement._apply_movement(strafe.x, strafe.y)
        else:
            if now - self.last_path_time >= 200 or not self.path:
                self.last_path_time = now
                self.path = Pathfinder.find_path(
                    self.hitbox.center, target.hitbox.center, self.movement.walls
                )

            while self.path:
                next_point = pygame.math.Vector2(self.path[0])
                if (
                    next_point - pygame.math.Vector2(self.hitbox.center)
                ).length() <= max(self.movement.speed, 6):
                    self.path.pop(0)
                else:
                    break

            if self.path:
                next_point = pygame.math.Vector2(self.path[0])
                step = next_point - pygame.math.Vector2(self.hitbox.center)
                self.movement._apply_movement(step.x, step.y)

        self._update_body_visual(self.hitbox.center != prev_pos)
        self.aim_at(target.hitbox.center)
        if bullets_group is not None and can_see_target:
            if self.special_ammo > 0:
                self.shoot_special(bullets_group, explosions_group=explosions_group)
            else:
                self.shoot(
                    bullets_group,
                    spread_deg=self.bot_config["aim_spread"],
                    explosions_group=explosions_group,
                )

    def update(
        self,
        bullets_group=None,
        target=None,
        game_offset=(0, 0),
        remote_data=None,
        explosions_group=None,
        mouse_pos=None,
    ):
        if self.control_mode == "bot":
            if target is not None:
                self.update_bot(
                    target, bullets_group, explosions_group=explosions_group
                )

        elif self.control_mode == "remote":
            if remote_data is not None:
                self.apply_remote_input(
                    remote_data, bullets_group, explosions_group=explosions_group
                )
            else:
                prev_pos = self.hitbox.center
                if self._step_dash():
                    self._update_body_visual(self.hitbox.center != prev_pos)

        else:  # Modo local
            prev_pos = self.hitbox.center
            self.movement.speed = self.current_speed()
            if not self._step_dash():
                self.movement.move_player()

            self._update_body_visual(self.hitbox.center != prev_pos)

            shoot_mouse = self.movement.controls.get("shoot_mouse")
            if shoot_mouse is not None:
                raw_mouse = mouse_pos if mouse_pos is not None else pygame.mouse.get_pos()
                aim_pos = pygame.math.Vector2(raw_mouse) - pygame.math.Vector2(
                    game_offset
                )
                self.aim_at(aim_pos)
            else:
                self._set_aim_direction(self.movement.last_move_dir)

            if bullets_group is not None:
                keys = pygame.key.get_pressed()
                mouse = pygame.mouse.get_pressed()

                dash_key = self.movement.controls.get("dash")
                if dash_key is not None and keys[dash_key]:
                    self.start_dash()

                special_key = self.movement.controls.get("special")
                if special_key is not None and keys[special_key]:
                    self.shoot_special(bullets_group, explosions_group=explosions_group)

                shoot_key = self.movement.controls.get("shoot")
                wants_to_shoot = (shoot_key is not None and keys[shoot_key]) or (
                    shoot_mouse is not None and mouse[shoot_mouse]
                )
                if wants_to_shoot:
                    self.shoot(bullets_group, explosions_group=explosions_group)

    def current_speed(self):
        mult = 1.35 if pygame.time.get_ticks() < self.speed_boost_until else 1.0
        return self.base_speed * mult

    def _current_shoot_cooldown(self):
        mult = 0.5 if pygame.time.get_ticks() < self.rapid_fire_until else 1.0
        return self.base_shoot_cooldown * mult


class GameSession:

    # CAMBIO: GameSession ahora acepta p1_skin y p2_skin (desde MenuConfig/SkinSelector) y carga
    # select_menu_bg.jpg como fondo para rellenar el espacio vacío fuera del mapa y detrás del HUD.
    def __init__(
        self,
        map_name="desert",
        mode="bot",
        bot_difficulty="medio",
        max_waves=None,
        rounds_to_win=st.ROUNDS_TO_WIN,
        p1_skin="default",
        p2_skin="carmesi",
    ):
        self.map_manager = mapping()
        self.bg_surface = self._load_bg_surface()
        self.load_match(
            map_name,
            mode,
            bot_difficulty,
            max_waves,
            rounds_to_win,
            p1_skin=p1_skin,
            p2_skin=p2_skin,
        )

    def _load_bg_surface(self):
        bg_path = st.GUISPRITES.get("select_bg")
        if bg_path and os.path.exists(bg_path):
            bg = pygame.image.load(bg_path).convert()
            bg = pygame.transform.scale(bg, (st.WINDOW_WIDTH, st.WINDOW_HEIGHT))
            overlay = pygame.Surface(
                (st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SRCALPHA
            )
            overlay.fill((10, 13, 22, 135))
            bg.blit(overlay, (0, 0))
            return bg
        return None

    def load_match(
        self,
        map_name="desert",
        mode="bot",
        bot_difficulty="medio",
        max_waves=None,
        rounds_to_win=st.ROUNDS_TO_WIN,
        p1_skin="default",
        p2_skin="carmesi",
    ):
        self.map_name = map_name.lower()
        self.mode = mode.lower()
        self.bot_difficulty = bot_difficulty.lower()
        self.max_waves = max_waves
        self.rounds_to_win = rounds_to_win
        self.p1_skin = p1_skin
        self.p2_skin = p2_skin
        self.paused = False
        self.match_over = False
        self.winner = None
        # CAMBIO: Puntuación progresiva del modo Hordas (da más puntos por baja en rondas más altas).
        self.hordas_score = 0

        # CAMBIO: Se reemplazo la variable CURRENT_MAP por la MAPS la cual es un diccionario que contiene todos los
        # mapas y que recive "default", "desert", "factory"

        map_path = st.MAPS.get(self.map_name, st.MAPS[map_name])
        tmx_data = load_pygame(map_path)
        self.map_surface = self.map_manager.render_map(tmx_data, st.SCALED_MAP)
        self.walls, self.spawnp1, self.spawnp2 = self.map_manager.get_map_data(
            tmx_data, st.SCALED_MAP
        )

        self.game_surface = pygame.Surface(self.map_surface.get_size())
        self.game_rect = self.game_surface.get_rect(
            midbottom=(st.WINDOW_WIDTH // 2, st.WINDOW_HEIGHT)
        )

        self.bullets = pygame.sprite.Group()
        # CAMBIO: Grupo de sprites para animar las explosiones de impactos y muertes de tanques.
        self.explosions = pygame.sprite.Group()
        self.drops = pygame.sprite.Group()
        self.drop_interval = 6000
        self.last_drop_time = pygame.time.get_ticks()
        for _ in range(3):
            DropOrb.spawn_random(self.walls, self.drops, max_drops=3)

        self.player1 = Player(
            pos=self.spawnp1,
            controls=st.DEFAULT_P1_CONTROLS,
            walls=self.walls,
            skin=self.p1_skin,
        )
        self.player2 = None
        self.enemies = pygame.sprite.Group()
        self.players = pygame.sprite.Group(self.player1)
        self.wave = 1

        if self.mode == "1v1_local":
            self.player2 = Player(
                pos=self.spawnp2,
                controls=st.DEFAULT_P2_CONTROLS,
                walls=self.walls,
                control_mode="local",
                skin=self.p2_skin,
            )
            self.players.add(self.player2)

        elif self.mode == "1v1_lan":
            self.player2 = Player(
                pos=self.spawnp2,
                controls=st.DEFAULT_P1_CONTROLS,
                walls=self.walls,
                control_mode="remote",
                skin=self.p2_skin,
            )
            self.players.add(self.player2)

        elif self.mode == "bot":
            self.player2 = Player(
                pos=self.spawnp2,
                controls=st.DEFAULT_P2_CONTROLS,
                walls=self.walls,
                control_mode="bot",
                bot_difficulty=self.bot_difficulty,
                skin=self.p2_skin,
            )
            self.players.add(self.player2)

        elif self.mode == "hordas":
            self._spawn_wave()

    def set_paused(self, value):
        self.paused = bool(value)

    def toggle_pause(self):
        self.paused = not self.paused

    def retry(self):
        self.load_match(
            self.map_name,
            self.mode,
            self.bot_difficulty,
            self.max_waves,
            self.rounds_to_win,
            p1_skin=self.p1_skin,
            p2_skin=self.p2_skin,
        )

    def _spawn_wave(self):
        self.enemies.empty()
        play_sfx("new_wave")
        for i in range(self.wave):
            offset_y = (i % 3 - 1) * 40
            candidate = (self.spawnp2[0], self.spawnp2[1] + offset_y)
            test_rect = pygame.Rect(0, 0, 48, 48)
            test_rect.center = candidate
            spawn = (
                self.spawnp2
                if any(test_rect.colliderect(w) for w in self.walls)
                else candidate
            )
            bot = Player(
                pos=spawn,
                walls=self.walls,
                max_hearts=st.HEARTHS,
                control_mode="bot",
                bot_difficulty=self.bot_difficulty,
                skin=self.p2_skin,
            )
            self.enemies.add(bot)
            self.players.add(bot)

    def _handle_drops(self):
        now = pygame.time.get_ticks()
        if now - self.last_drop_time >= self.drop_interval:
            self.last_drop_time = now
            DropOrb.spawn_random(self.walls, self.drops, max_drops=3)

        for drop in list(self.drops):
            for player in list(self.players):
                if player.hitbox.colliderect(drop.rect):
                    drop.apply_to(player)
                    break

    def _handle_bullet_hits(self):
        for bullet in list(self.bullets):
            for player in list(self.players):
                if bullet.owner is player:
                    continue
                if (
                    self.mode == "hordas"
                    and bullet.owner in self.enemies
                    and player in self.enemies
                ):
                    continue
                # CAMBIO: Se usa bullet.hitbox para la colisión, se instancia Explosion al impactar
                # (y una explosión más grande de 96px si el tanque muere) y en Hordas suma score progresivo.
                if bullet.hitbox.colliderect(player.hitbox):
                    hit_pos = bullet.hitbox.center
                    was_enemy = self.mode == "hordas" and player in self.enemies
                    player.take_damage(bullet.damage, attacker=bullet.owner)
                    self.explosions.add(Explosion(hit_pos, size=54))
                    if not player.alive():
                        self.explosions.add(Explosion(player.hitbox.center, size=96))
                        if was_enemy:
                            self.hordas_score += self.points_per_kill()
                    bullet.kill()
                    break

    def points_per_kill(self):
        """Puntos por enemigo eliminado en Hordas (Ronda 1 = 5 pts, Ronda 10 = 20 pts)."""
        return 5 + ((self.wave - 1) * 5) // 3

    def _reset_round(self):
        self.bullets.empty()
        self.explosions.empty()
        self.drops.empty()
        for _ in range(3):
            DropOrb.spawn_random(self.walls, self.drops, max_drops=3)
        for player in (self.player1, self.player2):
            if player is not None:
                player.respawn(self.players)

    def update(self, remote_data=None, mouse_pos=None):
        if self.paused or self.match_over:
            return
        offset = self.game_rect.topleft
        self.explosions.update()

        if self.mode in ("1v1_local", "1v1_lan", "bot"):
            if self.player1.alive() and self.player2.alive():
                self.player1.update(
                    self.bullets,
                    game_offset=offset,
                    explosions_group=self.explosions,
                    mouse_pos=mouse_pos,
                )
                self.player2.update(
                    self.bullets,
                    target=self.player1,
                    game_offset=offset,
                    remote_data=remote_data,
                    explosions_group=self.explosions,
                )
                self.bullets.update()
                self._handle_bullet_hits()
                self._handle_drops()

                if self.player1.score >= self.rounds_to_win:
                    self.match_over = True
                    self.winner = "Jugador 1"
                elif self.player2.score >= self.rounds_to_win:
                    self.match_over = True
                    self.winner = "Bot" if self.mode == "bot" else "Jugador 2"

            else:
                if self.player1.score >= self.rounds_to_win:
                    self.match_over = True
                    self.winner = "Jugador 1"
                elif self.player2.score >= self.rounds_to_win:
                    self.match_over = True
                    self.winner = "Bot" if self.mode == "bot" else "Jugador 2"
                else:
                    dead = self.player1 if not self.player1.alive() else self.player2
                    if pygame.time.get_ticks() - dead.death_time >= dead.respawn_delay:
                        self._reset_round()

        elif self.mode == "hordas":
            if self.player1.alive():
                self.player1.update(
                    self.bullets,
                    game_offset=offset,
                    explosions_group=self.explosions,
                    mouse_pos=mouse_pos,
                )
                for bot in list(self.enemies):
                    bot.update(
                        self.bullets,
                        target=self.player1,
                        game_offset=offset,
                        explosions_group=self.explosions,
                    )
                self.bullets.update()
                self._handle_bullet_hits()
                self._handle_drops()
                if len(self.enemies) == 0:
                    if self.max_waves is not None and self.wave >= self.max_waves:
                        self.match_over = True
                        self.winner = "P1"
                    else:
                        self.wave += 1
                        self.player1.hearts = self.player1.max_hearts
                        self._spawn_wave()
            else:
                self.match_over = True
                self.winner = "Derrota"

    def draw(self, screen, font=None):
        self.game_surface.blit(self.map_surface, (0, 0))
        self.drops.draw(self.game_surface)
        # CAMBIO: Se dibujan primero los cuerpos (players), encima las torretas independientes (draw_turret),
        # luego las balas animadas y las explosiones; además se usa bg_surface (select_menu_bg.jpg) de fondo.
        self.players.draw(self.game_surface)
        for player in self.players:
            player.draw_turret(self.game_surface)
        self.bullets.draw(self.game_surface)
        self.explosions.draw(self.game_surface)

        for player in self.players:
            player.draw_hearts(self.game_surface)
            player.draw_shield(self.game_surface)

        if self.bg_surface is not None:
            screen.blit(self.bg_surface, (0, 0))
        else:
            screen.fill((30, 30, 30))
        screen.blit(self.game_surface, self.game_rect)

    @staticmethod
    def _serialize_player(player_id, player):
        if player is None:
            return None
        now = pygame.time.get_ticks()
        turret_elapsed = now - player.turret_anim_start
        turret_total = player.turret_anim_ms * max(1, len(player.turret_frames) - 1)
        return {
            "id": player_id,
            "x": player.hitbox.centerx,
            "y": player.hitbox.centery,
            "body_angle": round(player.body_angle, 1),
            "turret_angle": round(player.turret_angle, 1),
            "body_frame": player.body_frame_index,
            "turret_shooting": 0 <= turret_elapsed < turret_total,
            "hearts": player.hearts,
            "max_hearts": player.max_hearts,
            "score": player.score,
            "alive": player.alive(),
            "has_shield": player.has_shield,
            "special_ammo": player.special_ammo,
            "instakill_charges": player.instakill_charges,
            "rapid_fire_rem": max(0, player.rapid_fire_until - now),
            "speed_boost_rem": max(0, player.speed_boost_until - now),
            "dash_elapsed": min(player.dash_cooldown, max(0, now - player.last_dash_time)),
            "recently_hit": (now - player.last_damage_time) < 220,
        }

    def get_network_state(self, sfx_events=None):
        """Exporta el snapshot completo de la partida en un dict serializable a JSON."""
        players_data = []
        for pid, player in (("p1", self.player1), ("p2", self.player2)):
            serialized = self._serialize_player(pid, player)
            if serialized is not None:
                players_data.append(serialized)

        bullets_data = [
            {
                "x": round(b.pos.x),
                "y": round(b.pos.y),
                "angle": round(getattr(b, "angle", 0.0), 1),
                "frame": getattr(b, "frame_idx", 0),
            }
            for b in self.bullets
        ]

        drops_data = [
            {"x": d.rect.centerx, "y": d.rect.centery, "type": d.drop_type}
            for d in self.drops
        ]

        flags_data = []
        for flag in getattr(self, "flags", []):
            flags_data.append(
                {
                    "team": getattr(flag, "team", ""),
                    "x": flag.rect.centerx,
                    "y": flag.rect.centery,
                    "is_home": getattr(flag, "is_home", True),
                }
            )

        explosions_data = [
            {
                "x": e.rect.centerx,
                "y": e.rect.centery,
                "frame": getattr(e, "frame_idx", 0),
                "size": getattr(e, "size", 54),
            }
            for e in self.explosions
        ]

        return {
            "tipo": "state",
            "map_name": self.map_name,
            "paused": self.paused,
            "match_over": self.match_over,
            "winner": self.winner,
            "players": players_data,
            "bullets": bullets_data,
            "drops": drops_data,
            "flags": flags_data,
            "explosions": explosions_data,
            "sfx": list(sfx_events) if sfx_events else [],
        }

    def apply_network_state(self, state):
        """Aplica en el Cliente el snapshot recibido del Host para renderizar con draw() y GameHUD."""
        if not state:
            return

        remote_map = state.get("map_name")
        if remote_map and remote_map != self.map_name:
            self.load_match(
                remote_map,
                self.mode,
                self.bot_difficulty,
                self.max_waves,
                self.rounds_to_win,
                p1_skin=self.p1_skin,
                p2_skin=self.p2_skin,
            )

        self.paused = bool(state.get("paused", False))
        self.match_over = bool(state.get("match_over", False))
        self.winner = state.get("winner")

        now = pygame.time.get_ticks()
        player_map = {"p1": self.player1, "p2": self.player2}
        for pdata in state.get("players", []):
            player = player_map.get(pdata.get("id"))
            if player is None:
                continue

            pos = (pdata.get("x", 0), pdata.get("y", 0))
            player.hitbox.center = pos
            player.body_angle = float(pdata.get("body_angle", player.body_angle))
            player.turret_angle = float(pdata.get("turret_angle", player.turret_angle))
            frame_idx = int(pdata.get("body_frame", 0)) % max(1, len(player.body_frames))
            player.body_frame_index = frame_idx
            player.image = pygame.transform.rotate(
                player.body_frames[frame_idx], player.body_angle
            )
            player.rect = player.image.get_rect(center=pos)

            if pdata.get("turret_shooting"):
                if now - player.turret_anim_start >= player.turret_anim_ms * max(
                    1, len(player.turret_frames) - 1
                ):
                    player.turret_anim_start = now

            player.hearts = int(pdata.get("hearts", player.max_hearts))
            player.max_hearts = int(pdata.get("max_hearts", player.max_hearts))
            player.score = int(pdata.get("score", 0))
            player.has_shield = bool(pdata.get("has_shield", False))
            player.special_ammo = int(pdata.get("special_ammo", 0))
            player.instakill_charges = int(pdata.get("instakill_charges", 0))

            rapid_rem = int(pdata.get("rapid_fire_rem", 0))
            player.rapid_fire_until = (now + rapid_rem) if rapid_rem > 0 else 0
            speed_rem = int(pdata.get("speed_boost_rem", 0))
            player.speed_boost_until = (now + speed_rem) if speed_rem > 0 else 0
            dash_elapsed = int(pdata.get("dash_elapsed", player.dash_cooldown))
            player.last_dash_time = now - dash_elapsed
            if pdata.get("recently_hit"):
                player.last_damage_time = now

            if pdata.get("alive", True):
                if not player.alive():
                    self.players.add(player)
            else:
                if player.alive():
                    player.kill()

        # Reconstrucción ligera de balas para renderizado en el Cliente
        self.bullets.empty()
        base_bullet_frames = _load_bullet_frames(34)
        for bdata in state.get("bullets", []):
            spr = pygame.sprite.Sprite()
            f_idx = int(bdata.get("frame", 0)) % len(base_bullet_frames)
            spr.image = pygame.transform.rotate(
                base_bullet_frames[f_idx], float(bdata.get("angle", 0.0))
            )
            spr.rect = spr.image.get_rect(
                center=(int(bdata.get("x", 0)), int(bdata.get("y", 0)))
            )
            self.bullets.add(spr)

        # Reconstrucción de orbes
        self.drops.empty()
        for ddata in state.get("drops", []):
            dtype = ddata.get("type")
            if dtype in st.DROP_TYPES:
                self.drops.add(
                    DropOrb((int(ddata.get("x", 0)), int(ddata.get("y", 0))), drop_type=dtype)
                )

        # Reconstrucción de explosiones
        self.explosions.empty()
        for edata in state.get("explosions", []):
            esize = int(edata.get("size", 54))
            eframes = _load_explosion_frames(esize)
            if eframes:
                spr = pygame.sprite.Sprite()
                f_idx = min(int(edata.get("frame", 0)), len(eframes) - 1)
                spr.image = eframes[f_idx]
                spr.rect = spr.image.get_rect(
                    center=(int(edata.get("x", 0)), int(edata.get("y", 0)))
                )
                self.explosions.add(spr)

        # Reproducir SFX sincronizados desde el Host
        for sfx_key in state.get("sfx", []):
            play_sfx(sfx_key)

    def capture_local_input(self, mouse_pos=None, controls=None):
        """Captura teclado y mouse local en el formato remote_data para enviar por LAN."""
        controls = controls or st.DEFAULT_P1_CONTROLS
        keys = pygame.key.get_pressed()
        mouse = pygame.mouse.get_pressed()

        dx = int(keys[controls["right"]]) - int(keys[controls["left"]])
        dy = int(keys[controls["down"]]) - int(keys[controls["up"]])

        raw_mouse = mouse_pos if mouse_pos is not None else pygame.mouse.get_pos()
        aim_pos = pygame.math.Vector2(raw_mouse) - pygame.math.Vector2(
            self.game_rect.topleft
        )

        shoot_key = controls.get("shoot")
        shoot_mouse = controls.get("shoot_mouse")
        dash_key = controls.get("dash")
        special_key = controls.get("special")

        wants_shoot = (shoot_key is not None and keys[shoot_key]) or (
            shoot_mouse is not None and mouse[shoot_mouse]
        )

        return {
            "dx": dx,
            "dy": dy,
            "aim": [round(aim_pos.x, 1), round(aim_pos.y, 1)],
            "shoot": bool(wants_shoot),
            "dash": bool(dash_key is not None and keys[dash_key]),
            "special": bool(special_key is not None and keys[special_key]),
        }


class Pathfinder:
    """Búsqueda de rutas A* en 8 direcciones (con diagonales sin cortar esquinas)."""

    @staticmethod
    def find_path(start_pos, goal_pos, walls):
        if not walls:
            return [goal_pos]

        tile_size = walls[0].width
        blocked = {(w.x // tile_size, w.y // tile_size) for w in walls}
        cols = max(w.right for w in walls) // tile_size
        rows = max(w.bottom for w in walls) // tile_size

        start = (int(start_pos[0]) // tile_size, int(start_pos[1]) // tile_size)
        goal = (int(goal_pos[0]) // tile_size, int(goal_pos[1]) // tile_size)
        if start == goal:
            return [goal_pos]

        open_heap = [(0.0, start)]
        came_from = {start: None}
        g_score = {start: 0.0}

        directions = (
            (1, 0, 1.0),
            (-1, 0, 1.0),
            (0, 1, 1.0),
            (0, -1, 1.0),
            (1, 1, 1.414),
            (1, -1, 1.414),
            (-1, 1, 1.414),
            (-1, -1, 1.414),
        )

        while open_heap:
            _, current = heapq.heappop(open_heap)
            if current == goal:
                break

            cx, cy = current
            for dx, dy, cost in directions:
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < cols and 0 <= ny < rows):
                    continue
                if (nx, ny) in blocked:
                    continue
                if dx != 0 and dy != 0:
                    if (cx + dx, cy) in blocked or (cx, cy + dy) in blocked:
                        continue

                new_g = g_score[current] + cost
                if new_g < g_score.get((nx, ny), float("inf")):
                    g_score[(nx, ny)] = new_g
                    h = math.hypot(goal[0] - nx, goal[1] - ny)
                    heapq.heappush(open_heap, (new_g + h, (nx, ny)))
                    came_from[(nx, ny)] = current

        if goal not in came_from:
            return []

        path = []
        node = goal
        while node != start:
            px = node[0] * tile_size + tile_size // 2
            py = node[1] * tile_size + tile_size // 2
            path.append((px, py))
            node = came_from[node]

        path.reverse()
        return path
