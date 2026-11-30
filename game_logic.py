import math
import pygame
import config as st

DEFAULT_P1_CONTROLS = {
    "left": pygame.K_a,
    "right": pygame.K_d,
    "up": pygame.K_w,
    "down": pygame.K_s,
    "shoot": pygame.K_SPACE,
    "shoot_mouse": 0,
}

DEFAULT_P2_CONTROLS = {
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
    "shoot": pygame.K_SPACE,
    "shoot_mouse": 0,
}

# Valores por defecto (luego los puedes mover a config.py)
MAP_BOUNDS = (125, 1790, 125, 980)  # (left, right, top, bottom)
# Cambio respecto al commit anterior: se redujo PLAYER_SIZE de (100, 100) a
# (80, 80)
# para que el tanque quepa cómodamente en los pasillos y el área de
# spawn del mapa escalado.
PLAYER_SIZE = (80, 80)
PLAYER_HITBOX_SHRINK = (-20, -20)


class Movement:
    """Se encarga únicamente de calcular y aplicar el movimiento a un Rect."""

    # Cambio respecto al commit anterior: se agregó el parámetro 'walls'
    #  para recibir
    # la lista de rectángulos (pygame.Rect) de las paredes generadas desde
    #  el mapa .tmx.
    def __init__(
        self, rect, speed=st.SPEED, controls=None, bounds=MAP_BOUNDS,
        walls=None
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

    def move_bot(self, target_rect):
        """Desplaza el rect automáticamente hacia un objetivo."""
        dir_x = 0
        dir_y = 0

        if self.rect.centerx < target_rect.centerx:
            dir_x = 1
        elif self.rect.centerx > target_rect.centerx:
            dir_x = -1

        if self.rect.centery < target_rect.centery:
            dir_y = 1
        elif self.rect.centery > target_rect.centery:
            dir_y = -1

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

    def _check_bounds(self):
        left, right, top, bottom = self.bounds
        self.rect.left = max(self.rect.left, left)
        self.rect.right = min(self.rect.right, right)
        self.rect.top = max(self.rect.top, top)
        self.rect.bottom = min(self.rect.bottom, bottom)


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
        if not (0 <= self.pos.x <= st.WINDOW_WIDTH and 0 <= self.pos.y <=
                st.WINDOW_HEIGHT):
            self.kill()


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
        is_bot=False,
        walls=None,
        max_hearts=3,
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

        self.is_bot = is_bot
        # Cambio respecto al commit anterior: se pasa 'walls=walls' a la
        # instancia de Movement.
        self.movement = Movement(
            self.hitbox, speed=speed, controls=controls, walls=walls
        )

        self.aim_direction = pygame.math.Vector2(1, 0)
        self.shoot_cooldown = 400
        self.last_shot_time = 0
        self.max_hearts = max_hearts
        self.hearts = max_hearts

    def aim_at_mouse(self, game_offset=(0, 0)):
        mouse_pos = pygame.math.Vector2(pygame.mouse.get_pos()) - pygame.math.Vector2(game_offset)
        player_pos = pygame.math.Vector2(self.hitbox.center)
        direction = mouse_pos - player_pos

        if direction.length_squared() > 0:
            self.aim_direction = direction.normalize()
            angle = math.degrees(math.atan2(-direction.y, direction.x))
            self.image = pygame.transform.rotate(self.original_image, angle)
            self.rect = self.image.get_rect(center=self.hitbox.center)

    def shoot(self, bullets_group):
        now = pygame.time.get_ticks()
        if now - self.last_shot_time < self.shoot_cooldown:
            return
        self.last_shot_time = now
        spawn_pos = pygame.math.Vector2(self.hitbox.center) + self.aim_direction * 45
        bullet = Bullet(
            pos=spawn_pos,
            direction=self.aim_direction,
            owner=self,
            walls=self.movement.walls,
        )
        bullets_group.add(bullet)

    def take_damage(self, amount=1):
        self.hearts = max(0, self.hearts - amount)
        if self.hearts == 0:
            self.kill()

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

    def update(self, bullets_group=None, target=None,
               game_offset=(0, 0)):
        if self.is_bot:
            if target is not None:
                self.movement.move_bot(target.hitbox)
            self.rect.center = self.hitbox.center
        else:
            self.movement.move_player()
            self.aim_at_mouse(game_offset)

            if bullets_group is not None:
                keys = pygame.key.get_pressed()
                mouse = pygame.mouse.get_pressed()
                if (
                    keys[self.movement.controls["shoot"]]
                    or
                    mouse[self.movement.controls["shoot_mouse"]]
                ):
                    self.shoot(bullets_group)


def handle_bullet_hits(bullets_group, players_group):
    for bullet in list(bullets_group):
        for player in list(players_group):
            if bullet.owner is player:
                continue
            if bullet.rect.colliderect(player.hitbox):
                player.take_damage(bullet.damage)
                bullet.kill()
                break
