import heapq
import math
import random
import pygame
from pytmx.util_pygame import load_pygame
import os
from sfx import *

import config as st
from additions import mapping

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

class Explosion(pygame.sprite.Sprite):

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

            self.rect.x += dx
            for wall in self.walls:
                if self.rect.colliderect(wall):
                    if dx > 0:
                        self.rect.right = wall.left
                    elif dx < 0:
                        self.rect.left = wall.right

            self.rect.y += dy
            for wall in self.walls:
                if self.rect.colliderect(wall):
                    if dy > 0:
                        self.rect.bottom = wall.top
                    elif dy < 0:
                        self.rect.top = wall.bottom


class Bullet(pygame.sprite.Sprite):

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
        self.owner_is_bot = getattr(owner, "control_mode", None) == "bot"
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
        if self.walls:
            tile_size, cols, rows, _ = Pathfinder._get_grid(self.walls)
            self.max_x = max(st.WINDOW_WIDTH, cols * tile_size)
            self.max_y = max(st.WINDOW_HEIGHT, rows * tile_size)
        else:
            self.max_x = st.WINDOW_WIDTH
            self.max_y = st.WINDOW_HEIGHT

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

        if not (0 <= self.pos.x <= self.max_x and 0 <= self.pos.y <= self.max_y):
            self.kill()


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
            player.say("on_instakill")
        self.kill()

    @staticmethod
    def spawn_random(
        walls,
        drops_group,
        max_drops=3,
        near_pos=None,
        near_radius=950,
        players_group=None,
    ):
        if not walls or len(drops_group) >= max_drops:
            return

        tile_size, cols, rows, blocked = Pathfinder._get_grid(walls)
        occupied = {
            (d.rect.centerx // tile_size, d.rect.centery // tile_size)
            for d in drops_group
        }
        if players_group is not None:
            for p in players_group:
                if p.alive():
                    occupied.add(
                        (p.hitbox.centerx // tile_size, p.hitbox.centery // tile_size)
                    )

        if near_pos is not None:
            rad_tiles = max(2, int(near_radius // tile_size))
            cx = int(near_pos[0]) // tile_size
            cy = int(near_pos[1]) // tile_size
            x_min = max(1, cx - rad_tiles)
            x_max = min(cols - 1, cx + rad_tiles + 1)
            y_min = max(1, cy - rad_tiles)
            y_max = min(rows - 1, cy + rad_tiles + 1)
        else:
            x_min, x_max = 1, cols - 1
            y_min, y_max = 1, rows - 1

        free_tiles = [
            (x, y)
            for x in range(x_min, x_max)
            for y in range(y_min, y_max)
            if (x, y) not in blocked and (x, y) not in occupied
        ]
        if not free_tiles and near_pos is not None:
            free_tiles = [
                (x, y)
                for x in range(1, cols - 1)
                for y in range(1, rows - 1)
                if (x, y) not in blocked and (x, y) not in occupied
            ]
        if not free_tiles:
            return

        gx, gy = random.choice(free_tiles)
        pos = (gx * tile_size + tile_size // 2, gy * tile_size + tile_size // 2)
        drops_group.add(DropOrb(pos))


class Flag(pygame.sprite.Sprite):
    def __init__(self, team, home_pos, size=(35, 44)):
        super().__init__()
        self.team = team
        self.home_pos = home_pos
        self.carrier = None
        self.is_home = True

        sprite_path = st.FLAG_SPRITES.get(team)
        if sprite_path and os.path.exists(sprite_path):
            raw = pygame.image.load(sprite_path).convert_alpha()
            self.image = pygame.transform.smoothscale(raw, size)
        else:
            self.image = pygame.Surface(size, pygame.SRCALPHA)
            color = (70, 180, 255) if team == "P1" else (240, 75, 75)
            pygame.draw.rect(self.image, (230, 230, 230), (6, 4, 4, size[1] - 8))
            pygame.draw.polygon(
                self.image, color, [(10, 6), (size[0] - 4, 14), (10, 24)]
            )
        self.rect = self.image.get_rect(center=home_pos)

    def return_home(self):
        self.carrier = None
        self.is_home = True
        self.rect.center = self.home_pos

    def drop(self, pos):
        self.carrier = None
        self.is_home = False
        self.rect.center = pos

    def update(self):
        if self.carrier is not None:
            if self.carrier.alive():
                self.rect.center = (
                    self.carrier.hitbox.centerx,
                    self.carrier.hitbox.top - 14,
                )
            else:
                self.drop(self.carrier.hitbox.center)


class Player(pygame.sprite.Sprite):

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
        custom_bot_config=None,
    ):
        super().__init__()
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

        self.aim_direction = pygame.math.Vector2(1, 0)
        self.velocity = pygame.math.Vector2(0, 0)
        self.shoot_cooldown = 400
        self.last_shot_time = 0
        self.max_hearts = max_hearts
        self.hearts = max_hearts
        self.spawn_pos = pos
        self.score = 0
        self.respawn_delay = 2000
        self.death_time = None
        self.last_damage_time = -1000
        self.comment_text = ""
        self.comment_until = 0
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

        preset = st.BOT_DIFFICULTIES.get(
            bot_difficulty, st.BOT_DIFFICULTIES["medio"]
        ).copy()
        if custom_bot_config:
            preset.update(custom_bot_config)
        self.bot_config = preset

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

    def take_damage(self, amount=1, attacker=None, award_score=True):
        if self.has_shield:
            self.has_shield = False
            play_sfx("shield_break")
            return

        self.hearts = max(0, self.hearts - amount)
        self.last_damage_time = pygame.time.get_ticks()
        if self.hearts == 0:
            play_sfx("tank_explosion")
            if award_score and attacker is not None:
                attacker.score += 1
            if attacker is not None:
                attacker.say("on_kill")
            self.say("on_death")
            self.death_time = pygame.time.get_ticks()
            self.kill()
        else:
            play_sfx("tank_hit")
            if random.random() < 0.35:
                self.say("on_hit")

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

    def say(self, event_key, duration_ms=2500):
        if self.control_mode != "bot":
            return
        phrases = st.BOT_COMMENTS.get(event_key)
        if phrases:
            self.comment_text = random.choice(phrases)
            self.comment_until = pygame.time.get_ticks() + duration_ms

    def draw_comment(self, surface):
        if not self.comment_text or pygame.time.get_ticks() >= self.comment_until:
            return
        if "comment_font" not in _SPRITE_CACHE:
            if os.path.exists(st.FONT):
                _SPRITE_CACHE["comment_font"] = pygame.font.Font(st.FONT, 16)
            else:
                _SPRITE_CACHE["comment_font"] = pygame.font.SysFont("consolas", 16, bold=True)
        font = _SPRITE_CACHE["comment_font"]
        text_surf = font.render(self.comment_text, True, (245, 245, 245))
        pad_x, pad_y = 10, 6
        box_rect = pygame.Rect(
            0, 0, text_surf.get_width() + pad_x * 2, text_surf.get_height() + pad_y * 2
        )
        box_rect.midbottom = (self.hitbox.centerx, self.hitbox.top - 30)
        box_rect.clamp_ip(surface.get_rect().inflate(-8, -8))

        bubble = pygame.Surface(box_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(bubble, (18, 22, 34, 210), bubble.get_rect(), border_radius=8)
        pygame.draw.rect(bubble, (220, 225, 240, 220), bubble.get_rect(), width=2, border_radius=8)
        bubble.blit(text_surf, (pad_x, pad_y))
        surface.blit(bubble, box_rect)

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

    def _get_evade_direction(self, bullets_group):
        if not bullets_group:
            return None

        bot_pos = pygame.math.Vector2(self.hitbox.center)
        now = pygame.time.get_ticks()

        for bullet in bullets_group:
            if bullet.owner is self:
                continue

            to_bot = bot_pos - bullet.pos
            dist = to_bot.length()
            if 0 < dist < 260 and bullet.direction.dot(to_bot.normalize()) > 0.75:
                side_a = bullet.direction.rotate(90)
                side_b = bullet.direction.rotate(-90)
                evade_dir = side_a if to_bot.dot(side_a) >= 0 else side_b


                test_rect = self.hitbox.move(
                    round(evade_dir.x * 32), round(evade_dir.y * 32)
                )
                if any(test_rect.colliderect(w) for w in self.movement.walls):
                    evade_dir = side_b if evade_dir == side_a else side_a

                if dist < 120 and now - self.last_dash_time >= self.dash_cooldown:
                    if random.random() < self.bot_config.get("dodge_chance", 0.4):
                        self.movement.last_move_dir = evade_dir
                        self.start_dash()
                        return None

                return evade_dir

        return None

    def _predict_target_pos(self, target, bullet_speed=15):
        target_pos = pygame.math.Vector2(target.hitbox.center)
        lead_factor = self.bot_config.get("lead_factor", 0.5)
        if lead_factor <= 0 or target.velocity.length_squared() == 0:
            return target_pos

        dist = pygame.math.Vector2(self.hitbox.center).distance_to(target_pos)
        frames_to_hit = min(dist / max(bullet_speed, 1), 45)
        predicted = target_pos + target.velocity * (frames_to_hit * lead_factor)

        if any(w.clipline(self.hitbox.center, predicted) for w in self.movement.walls):
            return target_pos
        return predicted

    def _can_walk_straight_to(self, point):
        dx = point[0] - self.hitbox.centerx
        dy = point[1] - self.hitbox.centery
        for cx, cy in (
            self.hitbox.topleft,
            self.hitbox.topright,
            self.hitbox.bottomleft,
            self.hitbox.bottomright,
        ):
            if any(
                wall.clipline((cx, cy), (cx + dx, cy + dy)) for wall in self.movement.walls
            ):
                return False
        return True

    def _find_nearest_orb(self, drops_group):
        if not drops_group:
            return None
        max_range = self.bot_config.get("orb_seek_range", 200)
        bot_pos = pygame.math.Vector2(self.hitbox.center)
        best_orb = None
        best_dist = max_range
        for orb in drops_group:
            dist = bot_pos.distance_to(orb.rect.center)
            if dist < best_dist and not any(
                w.clipline(self.hitbox.center, orb.rect.center) for w in self.movement.walls
            ):
                best_dist = dist
                best_orb = orb
        return best_orb
    def update_bot(
        self,
        target,
        bullets_group,
        explosions_group=None,
        drops_group=None,
        objective_pos=None,
    ):
        target_alive = target is not None and target.alive()
        if not target_alive and objective_pos is None:
            return

        now = pygame.time.get_ticks()
        prev_pos = self.hitbox.center
        self.movement.speed = self.current_speed()

        if self._step_dash():
            self.velocity = pygame.math.Vector2(
                self.hitbox.centerx - prev_pos[0],
                self.hitbox.centery - prev_pos[1],
            )
            self._update_body_visual(self.hitbox.center != prev_pos)
            if target_alive:
                self.aim_at(target.hitbox.center)
            elif objective_pos is not None:
                self.aim_at(objective_pos)
            return

        evade_dir = self._get_evade_direction(bullets_group)

        if target_alive:
            to_target = pygame.math.Vector2(target.hitbox.center) - pygame.math.Vector2(
                self.hitbox.center
            )
            distance = to_target.length()
            can_see_target = self.has_line_of_sight(target)
        else:
            to_target = pygame.math.Vector2(0, 0)
            distance = float("inf")
            can_see_target = False

        near_orb = (
            None if objective_pos is not None else self._find_nearest_orb(drops_group)
        )
        goal_point = (
            objective_pos
            if objective_pos is not None
            else (
                near_orb.rect.center if near_orb is not None else target.hitbox.center
            )
        )

        if evade_dir is not None:
            # Esquive manual sin gastar dash
            self.movement._apply_movement(evade_dir.x, evade_dir.y)
        elif (
            objective_pos is None
            and near_orb is None
            and can_see_target
            and distance <= self.bot_config["keep_distance"]
        ):
            if distance > 0:
                if now - self.last_strafe_change > 1100:
                    self.last_strafe_change = now
                    self.strafe_dir *= -1
                strafe = to_target.normalize().rotate(90 * self.strafe_dir)
                self.movement._apply_movement(strafe.x, strafe.y)
        elif self._can_walk_straight_to(goal_point):
            step = pygame.math.Vector2(goal_point) - pygame.math.Vector2(
                self.hitbox.center
            )
            if step.length_squared() > 0:
                self.movement._apply_movement(step.x, step.y)
        else:
            if now - self.last_path_time >= 200 or not self.path:
                self.last_path_time = now
                self.path = Pathfinder.find_path(
                    self.hitbox.center, goal_point, self.movement.walls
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
                chosen = self.path[0]
                for candidate in self.path[1:5]:
                    if self._can_walk_straight_to(candidate):
                        chosen = candidate
                    else:
                        break
                step = pygame.math.Vector2(chosen) - pygame.math.Vector2(
                    self.hitbox.center
                )
                self.movement._apply_movement(step.x, step.y)

        self.velocity = pygame.math.Vector2(
            self.hitbox.centerx - prev_pos[0],
            self.hitbox.centery - prev_pos[1],
        )
        self._update_body_visual(self.hitbox.center != prev_pos)
        if target_alive:
            bullet_speed = 20 if self.special_ammo > 0 else 15
            aim_point = self._predict_target_pos(target, bullet_speed=bullet_speed)
            self.aim_at(aim_point)
            if bullets_group is not None and can_see_target:
                if self.special_ammo > 0:
                    self.shoot_special(bullets_group, explosions_group=explosions_group)
                else:
                    self.shoot(
                        bullets_group,
                        spread_deg=self.bot_config["aim_spread"],
                        explosions_group=explosions_group,
                    )
        elif objective_pos is not None:
            self.aim_at(objective_pos)

    def update(
        self,
        bullets_group=None,
        target=None,
        game_offset=(0, 0),
        remote_data=None,
        explosions_group=None,
        mouse_pos=None,
        drops_group=None,
        objective_pos=None,
    ):
        if self.control_mode == "bot":
            if target is not None:
                self.update_bot(
                    target,
                    bullets_group,
                    explosions_group=explosions_group,
                    drops_group=drops_group,
                    objective_pos=objective_pos,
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

            self.velocity = pygame.math.Vector2(
                self.hitbox.centerx - prev_pos[0],
                self.hitbox.centery - prev_pos[1],
            )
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
    def __init__(
        self,
        map_name="desert",
        mode="bot",
        bot_difficulty="medio",
        max_waves=None,
        rounds_to_win=st.ROUNDS_TO_WIN,
        p1_skin="default",
        p2_skin="carmesi",
        custom_bot_config=None,
        ctf_p2_mode="bot",
    ):
        self.map_manager = mapping()
        self.bg_surface = self._load_bg_surface()
        self.match_seq = 0
        self._pause_start = None
        self.load_match(
            map_name,
            mode,
            bot_difficulty,
            max_waves,
            rounds_to_win,
            p1_skin=p1_skin,
            p2_skin=p2_skin,
            custom_bot_config=custom_bot_config,
            ctf_p2_mode=ctf_p2_mode,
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
        custom_bot_config=None,
        ctf_p2_mode="bot",
    ):
        self.map_name = map_name.lower()
        self.mode = mode.lower()
        self.bot_difficulty = bot_difficulty.lower()
        self.max_waves = max_waves
        self.rounds_to_win = rounds_to_win
        self.p1_skin = p1_skin
        self.p2_skin = p2_skin
        self.custom_bot_config = custom_bot_config
        self.ctf_p2_mode = ctf_p2_mode.lower()
        self.match_seq = getattr(self, "match_seq", 0) + 1
        self._pause_start = None
        self.paused = False
        self.match_over = False
        self.winner = None
        self.hordas_score = 0

        map_path = st.MAPS.get(self.map_name, st.MAPS[map_name])
        tmx_data = load_pygame(map_path)
        self.map_surface = self.map_manager.render_map(tmx_data, st.SCALED_MAP)
        self.walls, self.spawnp1, self.spawnp2 = self.map_manager.get_map_data(
            tmx_data, st.SCALED_MAP
        )

        self.game_surface = pygame.Surface(self.map_surface.get_size())
        self.hud_height = 184
        self.viewport_rect = pygame.Rect(
            0,
            self.hud_height,
            st.WINDOW_WIDTH,
            st.WINDOW_HEIGHT - self.hud_height,
        )
        map_w, map_h = self.map_surface.get_size()
        self.use_camera = (
            map_w > self.viewport_rect.width or map_h > self.viewport_rect.height
        )
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.game_rect = self.game_surface.get_rect(
            midbottom=(st.WINDOW_WIDTH // 2, st.WINDOW_HEIGHT)
        )
        self.enemy_spawns = self._extract_spawn_zones(tmx_data, 21, st.SCALED_MAP)
        if not self.enemy_spawns:
            self.enemy_spawns = [self.spawnp2]
        self.minimap_size = (256, 128)
        self.minimap_base = (
            pygame.transform.smoothscale(self.map_surface, self.minimap_size)
            if self.use_camera
            else None
        )

        self.bullets = pygame.sprite.Group()
        self.explosions = pygame.sprite.Group()
        self.drops = pygame.sprite.Group()
        self.flags = pygame.sprite.Group()
        self.flag_p1 = None
        self.flag_p2 = None
        self.drop_interval = 6000
        self.last_drop_time = pygame.time.get_ticks()
        self.max_drops = 8 if self.use_camera else 3
        for _ in range(self.max_drops):
            DropOrb.spawn_random(
                self.walls,
                self.drops,
                max_drops=self.max_drops,
                near_pos=self.spawnp1 if self.use_camera else None,
                near_radius=950,
            )

        local_two_players = self.mode == "1v1_local" or (
            self.mode == "ctf" and self.ctf_p2_mode == "local"
        )
        p1_controls = (
            {**st.DEFAULT_P1_CONTROLS, "shoot_mouse": None}
            if local_two_players
            else st.DEFAULT_P1_CONTROLS
        )
        self.player1 = Player(
            pos=self.spawnp1,
            controls=p1_controls,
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
                custom_bot_config=self.custom_bot_config,
            )
            self.players.add(self.player2)

        elif self.mode == "ctf":
            p2_controls = (
                st.DEFAULT_P1_CONTROLS
                if self.ctf_p2_mode == "remote"
                else st.DEFAULT_P2_CONTROLS
            )
            self.player2 = Player(
                pos=self.spawnp2,
                controls=p2_controls,
                walls=self.walls,
                control_mode=self.ctf_p2_mode,
                bot_difficulty=self.bot_difficulty,
                skin=self.p2_skin,
                custom_bot_config=self.custom_bot_config,
            )
            self.players.add(self.player2)
            self.flag_p1 = Flag("P1", self.spawnp1)
            self.flag_p2 = Flag("P2", self.spawnp2)
            self.flags.add(self.flag_p1, self.flag_p2)

        elif self.mode == "hordas":
            self._spawn_wave()

        self._update_camera()

    @staticmethod
    def _extract_spawn_zones(tmx_data, target_tile_id, scale):
        tile_w = tmx_data.tilewidth * scale
        tile_h = tmx_data.tileheight * scale
        coords = set()
        for layer in tmx_data.visible_layers:
            if hasattr(layer, "data"):
                for y, row in enumerate(layer.data):
                    for x, gid in enumerate(row):
                        if gid != 0 and tmx_data.tiledgidmap[gid] == target_tile_id:
                            coords.add((x, y))

        zones = []
        visited = set()
        for cell in sorted(coords):
            if cell in visited:
                continue
            stack = [cell]
            cluster = []
            visited.add(cell)
            while stack:
                cx, cy = stack.pop()
                cluster.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = (cx + dx, cy + dy)
                    if nb in coords and nb not in visited:
                        visited.add(nb)
                        stack.append(nb)
            rects = [
                pygame.Rect(gx * tile_w, gy * tile_h, tile_w, tile_h)
                for gx, gy in cluster
            ]
            zones.append(rects[0].unionall(rects[1:]).center)
        return zones

    def _update_camera(self):
        if not self.use_camera or self.player1 is None:
            return
        map_w, map_h = self.map_surface.get_size()
        view_w, view_h = self.viewport_rect.size
        target_x = self.player1.hitbox.centerx - view_w / 2
        target_y = self.player1.hitbox.centery - view_h / 2
        self.camera_x = max(0.0, min(float(map_w - view_w), target_x))
        self.camera_y = max(0.0, min(float(map_h - view_h), target_y))
        self.game_rect.topleft = (
            self.viewport_rect.x - int(self.camera_x),
            self.viewport_rect.y - int(self.camera_y),
        )

    def set_paused(self, value):
        new_paused = bool(value)
        if new_paused == self.paused:
            return
        now = pygame.time.get_ticks()
        if new_paused:
            self._pause_start = now
        elif self._pause_start is not None:
            paused_ms = max(0, now - self._pause_start)
            self._pause_start = None
            self._shift_timers(paused_ms)
        self.paused = new_paused

    def _shift_timers(self, delta_ms):
        if delta_ms <= 0:
            return
        self.last_drop_time += delta_ms
        all_players = set(self.players)
        if self.player1 is not None:
            all_players.add(self.player1)
        if self.player2 is not None:
            all_players.add(self.player2)
        for p in all_players:
            if p.rapid_fire_until > 0:
                p.rapid_fire_until += delta_ms
            if p.speed_boost_until > 0:
                p.speed_boost_until += delta_ms
            if p.dash_until > 0:
                p.dash_until += delta_ms
            if p.last_dash_time >= 0:
                p.last_dash_time += delta_ms
            if p.last_shot_time > 0:
                p.last_shot_time += delta_ms
            if p.last_special_time > 0:
                p.last_special_time += delta_ms
            if p.death_time is not None and not p.alive():
                p.death_time += delta_ms
            if p.comment_until > 0:
                p.comment_until += delta_ms

    def toggle_pause(self):
        self.set_paused(not self.paused)

    def retry(self):
        self.load_match(
            self.map_name,
            self.mode,
            self.bot_difficulty,
            self.max_waves,
            self.rounds_to_win,
            p1_skin=self.p1_skin,
            p2_skin=self.p2_skin,
            custom_bot_config=self.custom_bot_config,
            ctf_p2_mode=self.ctf_p2_mode,
        )

    def _spawn_wave(self):
        for old in list(self.enemies):
            old.kill()
        self.enemies.empty()
        play_sfx("new_wave")

        p1_pos = pygame.math.Vector2(self.player1.hitbox.center)
        zones = list(self.enemy_spawns) if self.enemy_spawns else [self.spawnp2]
        far_zones = [z for z in zones if p1_pos.distance_to(z) >= 350]
        active_zones = far_zones if far_zones else zones
        random.shuffle(active_zones)

        tile_size, cols, rows, blocked = (
            Pathfinder._get_grid(self.walls) if self.walls else (56, 32, 16, set())
        )
        p1_tile = (
            self.player1.hitbox.centerx // tile_size,
            self.player1.hitbox.centery // tile_size,
        )
        used_tiles = {p1_tile}
        fallback_free = None
        fallback_idx = 0

        search_offsets = [(0, 0)]
        for r in range(1, 6):
            for ox in range(-r, r + 1):
                for oy in range(-r, r + 1):
                    if max(abs(ox), abs(oy)) == r:
                        search_offsets.append((ox, oy))

        for i in range(self.wave):
            base = active_zones[i % len(active_zones)]
            bgx = int(base[0]) // tile_size
            bgy = int(base[1]) // tile_size
            spawn = None

            for ox, oy in search_offsets:
                gx, gy = bgx + ox, bgy + oy
                if not (1 <= gx < cols - 1 and 1 <= gy < rows - 1):
                    continue
                if (gx, gy) in blocked or (gx, gy) in used_tiles:
                    continue
                candidate = (
                    gx * tile_size + tile_size // 2,
                    gy * tile_size + tile_size // 2,
                )
                test_rect = pygame.Rect(0, 0, 48, 48)
                test_rect.center = candidate
                if test_rect.colliderect(self.player1.hitbox):
                    continue
                used_tiles.add((gx, gy))
                spawn = candidate
                break

            if spawn is None:
                if fallback_free is None:
                    fallback_free = [
                        (x, y)
                        for x in range(1, cols - 1)
                        for y in range(1, rows - 1)
                        if (x, y) not in blocked and (x, y) not in used_tiles
                    ]
                    random.shuffle(fallback_free)
                while fallback_idx < len(fallback_free):
                    gx, gy = fallback_free[fallback_idx]
                    fallback_idx += 1
                    if (gx, gy) in used_tiles:
                        continue
                    candidate = (
                        gx * tile_size + tile_size // 2,
                        gy * tile_size + tile_size // 2,
                    )
                    test_rect = pygame.Rect(0, 0, 48, 48)
                    test_rect.center = candidate
                    if test_rect.colliderect(self.player1.hitbox):
                        continue
                    used_tiles.add((gx, gy))
                    spawn = candidate
                    break

            if spawn is None:
                break

            bot = Player(
                pos=spawn,
                walls=self.walls,
                max_hearts=st.HEARTHS,
                control_mode="bot",
                bot_difficulty=self.bot_difficulty,
                skin=self.p2_skin,
                custom_bot_config=self.custom_bot_config,
            )
            bot.last_path_time = pygame.time.get_ticks() - random.randint(0, 200)
            self.enemies.add(bot)
            self.players.add(bot)

    def _handle_drops(self):
        now = pygame.time.get_ticks()
        if now - self.last_drop_time >= self.drop_interval:
            self.last_drop_time = now
            DropOrb.spawn_random(
                self.walls,
                self.drops,
                max_drops=self.max_drops,
                near_pos=self.player1.hitbox.center if self.use_camera else None,
                near_radius=950,
                players_group=self.players,
            )

        for drop in list(self.drops):
            for player in list(self.players):
                if player.hitbox.colliderect(drop.rect):
                    drop.apply_to(player)
                    break

    def _handle_bullet_hits(self, award_score=True):
        for bullet in list(self.bullets):
            for player in list(self.players):
                if bullet.owner is player:
                    continue
                if (
                    self.mode == "hordas"
                    and (bullet.owner in self.enemies or getattr(bullet, "owner_is_bot", False))
                    and player in self.enemies
                ):
                    continue
                if bullet.hitbox.colliderect(player.hitbox):
                    hit_pos = bullet.hitbox.center
                    was_enemy = self.mode == "hordas" and player in self.enemies
                    player.take_damage(bullet.damage, attacker=bullet.owner, award_score=award_score)
                    self.explosions.add(Explosion(hit_pos, size=54))
                    if not player.alive():
                        self.explosions.add(Explosion(player.hitbox.center, size=96))
                        if was_enemy:
                            self.hordas_score += self.points_per_kill()
                    bullet.kill()
                    break

    def points_per_kill(self):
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

    def _handle_ctf_flags(self):
        self.flags.update()
        pairs = (
            (self.player1, self.flag_p1, self.flag_p2, "Jugador 1"),
            (
                self.player2,
                self.flag_p2,
                self.flag_p1,
                "Bot" if self.player2.control_mode == "bot" else "Jugador 2",
            ),
        )
        for player, own_flag, enemy_flag, tag in pairs:
            if not player.alive():
                continue

            if enemy_flag.carrier is None and player.hitbox.colliderect(enemy_flag.rect):
                enemy_flag.carrier = player
                enemy_flag.is_home = False
                player.say("on_flag_steal")

            if (
                own_flag.carrier is None and not own_flag.is_home and player.hitbox.colliderect(own_flag.rect)
            ):
                own_flag.return_home()
            if enemy_flag.carrier is player and own_flag.is_home:
                if (
                    pygame.math.Vector2(player.hitbox.center).distance_to(own_flag.home_pos) < 52
                ):
                    player.score += 1
                    enemy_flag.return_home()
                    if player.score >= st.CTF_POINTS_TO_WIN:
                        self.match_over = True
                        self.winner = tag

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
                    drops_group=self.drops,
                )
                self.bullets.update()
                self._handle_bullet_hits()
                self._handle_drops()

                self._check_round_winner()

            else:
                if not self._check_round_winner():
                    dead = self.player1 if not self.player1.alive() else self.player2
                    if pygame.time.get_ticks() - dead.death_time >= dead.respawn_delay:
                        self._reset_round()

        elif self.mode == "ctf":
            if self.player1.alive():
                self.player1.update(
                    self.bullets,
                    game_offset=offset,
                    explosions_group=self.explosions,
                    mouse_pos=mouse_pos,
                )
            elif (
                pygame.time.get_ticks() - self.player1.death_time
                >= self.player1.respawn_delay
            ):
                self.player1.respawn(self.players)

            if self.player2.alive():
                if self.flag_p1.carrier is self.player2:
                    if self.flag_p2.is_home:
                        bot_obj = self.flag_p2.home_pos
                    elif self.flag_p2.carrier is None:
                        bot_obj = self.flag_p2.rect.center
                    else:
                        bot_obj = self.player1.hitbox.center
                elif not self.flag_p2.is_home and self.flag_p2.carrier is None:
                    bot_obj = self.flag_p2.rect.center
                else:
                    bot_obj = self.flag_p1.rect.center
                self.player2.update(
                    self.bullets,
                    target=self.player1,
                    game_offset=offset,
                    remote_data=remote_data,
                    explosions_group=self.explosions,
                    drops_group=self.drops,
                    objective_pos=bot_obj,
                )
            elif (
                pygame.time.get_ticks() - self.player2.death_time
                >= self.player2.respawn_delay
            ):
                self.player2.respawn(self.players)

            self.bullets.update()
            self._handle_bullet_hits(award_score=False)
            self._handle_drops()
            self._handle_ctf_flags()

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
                        drops_group=self.drops,
                    )
                self.bullets.update()
                self._handle_bullet_hits()
                self._handle_drops()
                self._update_camera()
                if not self.player1.alive():
                    self.match_over = True
                    self.winner = "Derrota"
                elif len(self.enemies) == 0:
                    if self.max_waves is not None and self.wave >= self.max_waves:
                        self.match_over = True
                        self.winner = "P1"
                    else:
                        for b in list(self.bullets):
                            if b.owner is not self.player1:
                                b.kill()
                        self.wave += 1
                        self.player1.hearts = self.player1.max_hearts
                        self._spawn_wave()
            else:
                self.match_over = True
                self.winner = "Derrota"

    def _check_round_winner(self):
        p1_reached = self.player1.score >= self.rounds_to_win
        p2_reached = self.player2.score >= self.rounds_to_win
        if p1_reached and p2_reached and self.player1.score == self.player2.score:
            # Empate por doble baja decisiva: se juega ronda de desempate
            return False
        if p1_reached and self.player1.score > self.player2.score:
            self.match_over = True
            self.winner = "Jugador 1"
            return True
        if p2_reached and self.player2.score > self.player1.score:
            self.match_over = True
            self.winner = "Bot" if self.mode == "bot" else "Jugador 2"
            return True
        return False

    def draw(self, screen, font=None):
        if self.use_camera:
            self._update_camera()
            cam_rect = pygame.Rect(
                int(self.camera_x),
                int(self.camera_y),
                self.viewport_rect.width,
                self.viewport_rect.height,
            )
            self.game_surface.blit(self.map_surface, cam_rect.topleft, area=cam_rect)
        else:
            self.game_surface.blit(self.map_surface, (0, 0))
            cam_rect = None

        self.drops.draw(self.game_surface)
        self.flags.draw(self.game_surface)
        self.players.draw(self.game_surface)
        for player in self.players:
            player.draw_turret(self.game_surface)
        self.bullets.draw(self.game_surface)
        self.explosions.draw(self.game_surface)

        for player in self.players:
            if self.mode == "hordas" and player in self.enemies:
                player.draw_hearts(self.game_surface)
            player.draw_shield(self.game_surface)
            player.draw_comment(self.game_surface)
        if self.player2 is not None and not self.player2.alive():
            self.player2.draw_comment(self.game_surface)

        if self.bg_surface is not None:
            screen.blit(self.bg_surface, (0, 0))
        else:
            screen.fill((30, 30, 30))

        if self.use_camera:
            screen.blit(self.game_surface, self.viewport_rect.topleft, area=cam_rect)
            self._draw_minimap(screen, cam_rect)
        else:
            screen.blit(self.game_surface, self.game_rect)

    def _draw_minimap(self, screen, cam_rect):
        if self.minimap_base is None:
            return
        mm_w, mm_h = self.minimap_size
        margin = 20
        mm_x = st.WINDOW_WIDTH - mm_w - margin
        mm_y = st.WINDOW_HEIGHT - mm_h - margin
        mm_rect = pygame.Rect(mm_x, mm_y, mm_w, mm_h)

        map_w, map_h = self.map_surface.get_size()
        sx = mm_w / max(1, map_w)
        sy = mm_h / max(1, map_h)

        panel = pygame.Surface((mm_w + 8, mm_h + 8), pygame.SRCALPHA)
        panel.fill((12, 16, 24, 210))
        screen.blit(panel, (mm_x - 4, mm_y - 4))
        mm_img = self.minimap_base.copy()
        mm_img.set_alpha(220)
        screen.blit(mm_img, mm_rect.topleft)

        view_box = pygame.Rect(
            mm_x + int(cam_rect.x * sx),
            mm_y + int(cam_rect.y * sy),
            max(4, int(cam_rect.width * sx)),
            max(4, int(cam_rect.height * sy)),
        )
        pygame.draw.rect(screen, (220, 235, 255), view_box, 1)

        for drop in self.drops:
            dx = mm_x + int(drop.rect.centerx * sx)
            dy = mm_y + int(drop.rect.centery * sy)
            pygame.draw.circle(screen, (255, 225, 90), (dx, dy), 2)

        for enemy in self.enemies:
            ex = mm_x + int(enemy.hitbox.centerx * sx)
            ey = mm_y + int(enemy.hitbox.centery * sy)
            pygame.draw.circle(screen, (255, 70, 70), (ex, ey), 4)

        if self.player1 is not None and self.player1.alive():
            px = mm_x + int(self.player1.hitbox.centerx * sx)
            py = mm_y + int(self.player1.hitbox.centery * sy)
            pygame.draw.circle(screen, (255, 255, 255), (px, py), 5)
            pygame.draw.circle(screen, (80, 235, 255), (px, py), 4)

        pygame.draw.rect(screen, (180, 200, 230), mm_rect, 2)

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
            "match_seq": self.match_seq,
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

    def apply_network_state(self, state, play_sfx_events=True):
        if not state:
            return

        remote_seq = state.get("match_seq")
        if remote_seq is not None:
            if remote_seq < self.match_seq:
                return
            if remote_seq > self.match_seq:
                self.match_seq = remote_seq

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

        self.drops.empty()
        for ddata in state.get("drops", []):
            dtype = ddata.get("type")
            if dtype in st.DROP_TYPES:
                self.drops.add(
                    DropOrb((int(ddata.get("x", 0)), int(ddata.get("y", 0))), drop_type=dtype)
                )

        flags_by_team = {getattr(f, "team", ""): f for f in self.flags}
        for fdata in state.get("flags", []):
            team = fdata.get("team", "")
            pos = (int(fdata.get("x", 0)), int(fdata.get("y", 0)))
            flag = flags_by_team.get(team)
            if flag is None:
                flag = Flag(team, pos)
                self.flags.add(flag)
                flags_by_team[team] = flag
            flag.rect.center = pos
            flag.is_home = bool(fdata.get("is_home", True))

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

        if play_sfx_events:
            for sfx_key in state.get("sfx", []):
                play_sfx(sfx_key)

    def capture_local_input(self, mouse_pos=None, controls=None):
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
    _grid_cache = {}

    @classmethod
    def _get_grid(cls, walls):
        key = (id(walls), len(walls))
        cached = cls._grid_cache.get(key)
        if cached is not None:
            return cached
        tile_size = walls[0].width
        blocked = {(w.x // tile_size, w.y // tile_size) for w in walls}
        cols = max(w.right for w in walls) // tile_size
        rows = max(w.bottom for w in walls) // tile_size
        data = (tile_size, cols, rows, blocked)
        if len(cls._grid_cache) > 8:
            cls._grid_cache.clear()
        cls._grid_cache[key] = data
        return data

    @staticmethod
    def find_path(start_pos, goal_pos, walls):
        if not walls:
            return [goal_pos]

        tile_size, cols, rows, blocked = Pathfinder._get_grid(walls)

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
