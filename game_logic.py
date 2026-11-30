from collections import deque
import math
import random
import pygame
import config as st
from pytmx.util_pygame import load_pygame
from additions import mapping

DEFAULT_P1_CONTROLS = {
    "left": pygame.K_a,
    "right": pygame.K_d,
    "up": pygame.K_w,
    "down": pygame.K_s,
    "shoot": pygame.K_SPACE,
    "shoot_mouse": 0,
    "dash": pygame.K_q,
    "special": pygame.K_e,
}

DEFAULT_P2_CONTROLS = {
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
    "shoot": pygame.K_RETURN,
    "shoot_mouse": None,
    "dash": pygame.K_RSHIFT,
    "special": pygame.K_RCTRL,
}

# Valores por defecto (luego los puedes mover a config.py)
MAP_BOUNDS = (125, 1790, 125, 980)  # (left, right, top, bottom)
# Cambio respecto al commit anterior: se redujo PLAYER_SIZE de (100, 100) a
# (80, 80)
# para que el tanque quepa cómodamente en los pasillos y el área de
# spawn del mapa escalado.
PLAYER_SIZE = (80, 80)
PLAYER_HITBOX_SHRINK = (-32, -32)
BOT_DIFFICULTIES = {
    "facil": {
        "speed_mult": 0.45,
        "shoot_cooldown": 1300,
        "aim_spread": 18,
        "keep_distance": 320,
    },
    "medio": {
        "speed_mult": 0.65,
        "shoot_cooldown": 800,
        "aim_spread": 8,
        "keep_distance": 250,
    },
    "dificil": {
        "speed_mult": 0.85,
        "shoot_cooldown": 480,
        "aim_spread": 2,
        "keep_distance": 190,
    },
}

DROP_TYPES = {
    "shield": {"color": (90, 210, 255)},
    "crossbow": {"color": (255, 165, 50)},
}


class Movement:
    """Se encarga únicamente de calcular y aplicar el movimiento a un Rect."""

    # Cambio respecto al commit anterior: se agregó el parámetro 'walls'
    #  para recibir
    # la lista de rectángulos (pygame.Rect) de las paredes generadas desde
    #  el mapa .tmx.
    def __init__(
        self, rect, speed=st.SPEED, controls=None, bounds=MAP_BOUNDS, walls=None
    ):
        self.rect = rect
        self.speed = speed
        self.controls = controls or DEFAULT_P1_CONTROLS
        self.bounds = bounds
        self.walls = walls or []  # Lista de muros con los que
        # colisionará la hitbox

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

    # Cambio respecto al commit anterior: en vez de usar límites fijos
    #  (_check_bounds),
    # se separa el movimiento en eje X y eje Y para detectar colisiones con
    #  cada pared
    # de self.walls y frenar la hitbox justo en el borde del muro.
    def _apply_movement(self, dir_x, dir_y):
        direction = pygame.math.Vector2(dir_x, dir_y)
        if direction.length_squared() > 0:
            direction = direction.normalize() * self.speed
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
                    if dx > 0:  # Iba a la derecha
                        self.rect.right = wall.left
                    elif dx < 0:  # Iba a la izquierda
                        self.rect.left = wall.right

            # 2. Mover en Y y revisar colisión vertical con cada muro
            self.rect.y += dy
            for wall in self.walls:
                if self.rect.colliderect(wall):
                    if dy > 0:  # Iba hacia abajo
                        self.rect.bottom = wall.top
                    elif dy < 0:  # Iba hacia arriba
                        self.rect.top = wall.bottom


class Bullet(pygame.sprite.Sprite):
    def __init__(self, pos, direction, owner, walls=None, speed=15, damage=1):
        super().__init__()
        self.image = pygame.Surface((14, 14), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 220, 60), (7, 7), 6)

        self.pos = pygame.math.Vector2(pos)
        self.direction = direction.normalize()

        self.owner = owner

        self.walls = walls or []
        self.speed = speed
        self.damage = damage

        self.rect = self.image.get_rect(center=self.pos)

    def update(self):
        self.pos += self.direction * self.speed
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        # eta cosa de aka e para las colisiones
        for wall in self.walls:
            if self.rect.colliderect(wall):
                self.kill()  # Destruir la bala al chocar con una pared
                return
        if not (
            0 <= self.pos.x <= st.WINDOW_WIDTH and 0 <= self.pos.y <= st.WINDOW_HEIGHT
        ):
            self.kill()


class DropOrb(pygame.sprite.Sprite):
    def __init__(self, pos, drop_type=None):
        super().__init__()
        self.drop_type = drop_type or random.choice(list(DROP_TYPES.keys()))
        color = DROP_TYPES[self.drop_type]["color"]

        self.image = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (14, 14), 12)
        pygame.draw.circle(self.image, (255, 255, 255), (14, 14), 12, width=2)
        self.rect = self.image.get_rect(center=pos)

    def apply_to(self, player):
        if self.drop_type == "shield":
            player.has_shield = True
        elif self.drop_type == "crossbow":
            player.special_ammo += 2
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
    """Representa un jugador (humano o bot) con su sprite, hitbox y
    movimiento."""

    # Cambio respecto al commit anterior: se añadió el parámetro 'walls'
    # al jugador para conectarlo con las colisiones de las paredes del mapa.
    def __init__(
        self,
        sprite_path,
        pos,
        size=PLAYER_SIZE,
        speed=st.SPEED,
        controls=None,
        control_mode="local",
        walls=None,
        max_hearts=st.HEARTHS,
        bot_difficulty="dificil",  # >>>> aca para manejar la dificultad del bot
    ):
        super().__init__()
        raw_image = pygame.image.load(sprite_path).convert_alpha()
        self.original_image = pygame.transform.scale(raw_image, size)
        self.image = self.original_image.copy()

        # rect = posición visual para dibujar | hitbox = área real de colisión
        # Cambio respecto al commit anterior: se cambió midbottom=pos por
        # center=pos
        # para que el jugador aparezca centrado exactamente en la casilla de
        # spawn del mapa.
        self.rect = self.image.get_rect(center=pos)
        self.hitbox = self.rect.inflate(*PLAYER_HITBOX_SHRINK)

        self.control_mode = control_mode
        self.movement = Movement(
            self.hitbox, speed=speed, controls=controls, walls=walls
        )

        self.aim_direction = pygame.math.Vector2(1, 0)
        self.shoot_cooldown = 400
        self.last_shot_time = 0
        self.max_hearts = max_hearts
        self.hearts = max_hearts
        self.spawn_pos = pos
        self.score = 0
        self.respawn_delay = 2000
        self.death_time = None
        self.base_speed = speed
        self.dash_speed = speed * 2.5
        self.dash_duration = 150
        self.dash_cooldown = 2000
        self.dash_until = 0
        self.last_dash_time = -2000
        self.dash_direction = pygame.math.Vector2(1, 0)
        self.has_shield = False
        self.special_ammo = 1
        self.special_cooldown = 600
        self.last_special_time = 0

        self.bot_config = BOT_DIFFICULTIES.get(
            bot_difficulty, BOT_DIFFICULTIES["medio"]
        )
        if self.control_mode == "bot":
            self.movement.speed = speed * self.bot_config["speed_mult"]
            self.shoot_cooldown = self.bot_config["shoot_cooldown"]
            self.path = []
            self.last_path_time = 0

    def aim_at(self, target_pos):
        player_pos = pygame.math.Vector2(self.hitbox.center)
        direction = pygame.math.Vector2(target_pos) - player_pos
        if direction.length_squared() > 0:
            self.aim_direction = direction.normalize()
            angle = math.degrees(math.atan2(-direction.y, direction.x))
            self.image = pygame.transform.rotate(self.original_image, angle)
            self.rect = self.image.get_rect(center=self.hitbox.center)

    def apply_remote_input(self, data, bullets_group=None):
        self.movement._apply_movement(data.get("dx", 0), data.get("dy", 0))
        if "aim" in data and data["aim"] is not None:
            self.aim_at(data["aim"])
        else:
            self.rect.center = self.hitbox.center

        if data.get("shoot") and bullets_group is not None:
            self.shoot(bullets_group)

    def shoot(self, bullets_group, spread_deg=0):
        now = pygame.time.get_ticks()
        if now - self.last_shot_time < self.shoot_cooldown:
            return
        self.last_shot_time = now

        direction = self.aim_direction
        if spread_deg > 0:
            direction = direction.rotate(random.uniform(-spread_deg, spread_deg))

        spawn_pos = pygame.math.Vector2(self.hitbox.center) + direction * 45
        bullet = Bullet(
            pos=spawn_pos,
            direction=direction,
            owner=self,
            walls=self.movement.walls,
        )
        bullets_group.add(bullet)

    def take_damage(self, amount=1, attacker=None):
        if self.has_shield:
            self.has_shield = False
            return

        self.hearts = max(0, self.hearts - amount)
        if self.hearts == 0:
            if attacker is not None:
                attacker.score += 1

            self.death_time = pygame.time.get_ticks()
            self.kill()

    def respawn(self, players_group):
        self.hearts = self.max_hearts
        self.hitbox.center = self.spawn_pos
        self.rect.center = self.spawn_pos
        self.death_time = None
        self.has_shield = False
        self.dash_until = 0
        players_group.add(self)

    def check_respawn(self, players_group):
        if self.death_time is not None:
            now = pygame.time.get_ticks()
            if now - self.death_time >= self.respawn_delay:
                self.respawn(players_group)

    def draw_hearts(self, surface, pos=None):
        size = 14
        spacing = 6
        total_width = self.max_hearts * size + (self.max_hearts - 1) * spacing

        if pos is None:
            start_x = self.hitbox.centerx - total_width // 2
            start_y = self.hitbox.top - 22
        else:
            start_x, start_y = pos

        for i in range(self.max_hearts):
            x = start_x + i * (size + spacing)
            color = (230, 50, 70) if i < self.hearts else (60, 60, 60)
            # Temporalmente son cuadritos/círculos;
            # luego aquí solo cambias por surface.blit(heart_img, (x, start_y))
            pygame.draw.rect(surface, color, (x, start_y, size, size), border_radius=4)

    def start_dash(self):
        now = pygame.time.get_ticks()
        if now - self.last_dash_time < self.dash_cooldown:
            return
        self.last_dash_time = now
        self.dash_until = now + self.dash_duration
        self.dash_direction = self.aim_direction.copy()

    def shoot_special(self, bullets_group):
        now = pygame.time.get_ticks()
        if self.special_ammo <= 0 or now - self.last_special_time < self.special_cooldown:
            return

        self.last_special_time = now
        self.special_ammo -= 1

        for angle in (-12, 0, 12):
            direction = self.aim_direction.rotate(angle)
            spawn_pos = pygame.math.Vector2(self.hitbox.center) + direction * 45
            bullet = Bullet(
                pos=spawn_pos,
                direction=direction,
                owner=self,
                walls=self.movement.walls,
                speed=20,
                damage=1
            )
            bullets_group.add(bullet)

    def draw_shield(self, surface):
        if self.has_shield:
            pygame.draw.circle(surface, (90, 210, 255), self.hitbox.center, 44, width=3)

    def has_line_of_sight(self, target):
        start = self.hitbox.center
        end = target.hitbox.center
        return not any(wall.clipline(start, end) for wall in self.movement.walls)

    def update_bot(self, target, bullets_group):
        if target is None or not target.alive():
            return

        now = pygame.time.get_ticks()
        to_target = pygame.math.Vector2(target.hitbox.center) - pygame.math.Vector2(
            self.hitbox.center
        )
        distance = to_target.length()
        can_see_target = self.has_line_of_sight(target)

        if now - self.last_path_time >= 250:
            self.last_path_time = now
            self.path = Pathfinder.find_path(
                self.hitbox.center, target.hitbox.center, self.movement.walls
            )

        if (
            distance > self.bot_config["keep_distance"] or not can_see_target
        ) and self.path:
            next_point = pygame.math.Vector2(self.path[0])
            step = next_point - pygame.math.Vector2(self.hitbox.center)

            if step.length() <= max(self.movement.speed, 6):
                self.hitbox.center = (round(next_point.x), round(next_point.y))
                self.path.pop(0)
            else:
                self.movement._apply_movement(step.x, step.y)

        self.aim_at(target.hitbox.center)
        if bullets_group is not None and can_see_target:
            self.shoot(
                bullets_group,
                spread_deg=self.bot_config["aim_spread"],
            )

    def update(
        self, bullets_group=None, target=None, game_offset=(0, 0), remote_data=None
    ):
        if self.control_mode == "bot":  # >>>>>> esta es conexion del bot
            if target is not None:
                self.update_bot(target, bullets_group)

        elif self.control_mode == "remote":  # >>>>> esta es conexion LAN
            if remote_data is not None:
                self.apply_remote_input(remote_data, bullets_group)

        else:  # >>>> este es el modo local
            now = pygame.time.get_ticks()
            if now < self.dash_until:
                self.movement.speed = self.dash_speed
                self.movement._apply_movement(
                    self.dash_direction.x, self.dash_direction.y
                )
                self.movement.speed = self.base_speed
            else:
                self.movement.move_player()

            shoot_mouse = self.movement.controls.get("shoot_mouse")
            if shoot_mouse is not None:
                mouse_pos = pygame.math.Vector2(
                    pygame.mouse.get_pos()
                ) - pygame.math.Vector2(game_offset)
                self.aim_at(mouse_pos)
            else:
                self.rect.center = self.hitbox.center

            if bullets_group is not None:
                keys = pygame.key.get_pressed()
                mouse = pygame.mouse.get_pressed()
                shoot_key = self.movement.controls.get("shoot")
                dash_key = self.movement.controls.get("dash")
                if dash_key is not None and keys[dash_key]:
                    self.start_dash()
                special_key = self.movement.controls.get("special")
                if special_key is not None and keys[special_key]:
                    self.shoot_special(bullets_group)
                wants_to_shoot = (shoot_key is not None and keys[shoot_key]) or (
                    shoot_mouse is not None and mouse[shoot_mouse]
                )
                if wants_to_shoot:
                    self.shoot(bullets_group)


def handle_bullet_hits(bullets_group, players_group):
    for bullet in list(bullets_group):
        for player in list(players_group):
            if bullet.owner is player:
                continue
            if bullet.rect.colliderect(player.hitbox):
                player.take_damage(bullet.damage, attacker=bullet.owner)
                bullet.kill()
                break


def reset_round(all_players, players_group, bullets_group):
    bullets_group.empty()
    for player in all_players:
        player.respawn(players_group)


class GameSession:

    def __init__(self, map_name="desert", mode="bot", bot_difficulty="medio"):
        self.map_manager = mapping()
        self.load_match(map_name, mode, bot_difficulty)

    def load_match(self, map_name="desert", mode="bot", bot_difficulty="medio"):
        self.map_name = map_name.lower()
        self.mode = mode.lower()
        self.bot_difficulty = bot_difficulty.lower()

        map_path = st.MAPS.get(self.map_name, st.MAP_DEFAULT)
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
        self.drops = pygame.sprite.Group()
        self.drop_interval = 6000
        self.last_drop_time = pygame.time.get_ticks()

        self.player1 = Player(
            st.PLAYERSPRITE1,
            pos=self.spawnp1,
            controls=DEFAULT_P1_CONTROLS,
            walls=self.walls,
        )
        self.player2 = None
        self.enemies = pygame.sprite.Group()
        self.players = pygame.sprite.Group(self.player1)
        self.wave = 1

        if self.mode == "1v1_local":
            self.player2 = Player(
                st.PLAYERSPRITE2,
                pos=self.spawnp2,
                controls=DEFAULT_P2_CONTROLS,
                walls=self.walls,
                control_mode="local",
            )
            self.players.add(self.player2)

        elif self.mode == "1v1_lan":
            self.player2 = Player(
                st.PLAYERSPRITE2,
                pos=self.spawnp2,
                controls=DEFAULT_P1_CONTROLS,
                walls=self.walls,
                control_mode="remote",
            )
            self.players.add(self.player2)

        elif self.mode == "bot":
            self.player2 = Player(
                st.PLAYERSPRITE2,
                pos=self.spawnp2,
                controls=DEFAULT_P2_CONTROLS,
                walls=self.walls,
                control_mode="bot",
                bot_difficulty=self.bot_difficulty,
            )
            self.players.add(self.player2)

        elif self.mode == "hordas":
            self._spawn_wave()

    def _spawn_wave(self):

        self.enemies.empty()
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
                st.PLAYERSPRITE2,
                pos=spawn,
                walls=self.walls,
                max_hearts=2,
                control_mode="bot",
                bot_difficulty=self.bot_difficulty,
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
                if bullet.rect.colliderect(player.hitbox):
                    player.take_damage(bullet.damage, attacker=bullet.owner)
                    bullet.kill()
                    break

    def _reset_round(self):

        self.bullets.empty()
        self.drops.empty()
        for player in (self.player1, self.player2):
            if player is not None:
                player.respawn(self.players)

    def update(self, remote_data=None):
        offset = self.game_rect.topleft
        if self.mode in ("1v1_local", "1v1_lan", "bot"):
            if self.player1.alive() and self.player2.alive():
                self.player1.update(self.bullets, game_offset=offset)
                self.player2.update(self.bullets, target=self.player1, game_offset=offset, remote_data=remote_data,)
                self.bullets.update()
                self._handle_bullet_hits()
                self._handle_drops()

            else:
                dead = self.player1 if not self.player1.alive() else self.player2
                if pygame.time.get_ticks() - dead.death_time >= dead.respawn_delay:
                    self._reset_round()
        elif self.mode == "hordas":
            if self.player1.alive():
                self.player1.update(self.bullets, game_offset=offset)
                for bot in list(self.enemies):
                    bot.update(self.bullets, target=self.player1, game_offset=offset)
                self.bullets.update()
                self._handle_bullet_hits()
                self._handle_drops()
                if len(self.enemies) == 0:
                    self.wave += 1
                    self.player1.hearts = self.player1.max_hearts
                    self._spawn_wave()
            else:
                if (
                    pygame.time.get_ticks() - self.player1.death_time >= self.player1.respawn_delay
                ):
                    self.load_match(self.map_name, "hordas", self.bot_difficulty)

    def draw(self, screen, font):
        self.game_surface.blit(self.map_surface, (0, 0))
        self.drops.draw(self.game_surface)
        self.bullets.draw(self.game_surface)
        self.players.draw(self.game_surface)

        for player in self.players:
            player.draw_hearts(self.game_surface)
            player.draw_shield(self.game_surface)
        screen.fill((30, 30, 30))
        screen.blit(self.game_surface, self.game_rect)

        if self.mode == "hordas":
            label = f"OLEADA {self.wave} | Bajas: {self.player1.score} | Ballesta[E]: {self.player1.special_ammo}"
        elif self.mode == "bot":
            label = f"P1: {self.player1.score} - BOT ({self.bot_difficulty.upper()}): {self.player2.score} | [E]: {self.player1.special_ammo}"
        else:
            label = f"P1: {self.player1.score} - P2: {self.player2.score} | [E]: {self.player1.special_ammo}"

        score_text = font.render(label, True, (240, 240, 240))
        score_rect = score_text.get_rect(
            center=(st.WINDOW_WIDTH // 2, self.game_rect.top // 2)
        )
        screen.blit(score_text, score_rect)


class Pathfinder:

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

        queue = deque([start])
        came_from = {start: None}

        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == goal:
                break

            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = cx + dx, cy + dy
                if (
                    0 <= nx < cols
                    and 0 <= ny < rows
                    and (nx, ny) not in blocked
                    and (nx, ny) not in came_from
                ):
                    came_from[(nx, ny)] = (cx, cy)
                    queue.append((nx, ny))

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
