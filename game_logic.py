import pygame
import config as st

DEFAULT_P1_CONTROLS = {
    "left": pygame.K_a,
    "right": pygame.K_d,
    "up": pygame.K_w,
    "down": pygame.K_s,
}

DEFAULT_P2_CONTROLS = {
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
}

# Valores por defecto (luego los puedes mover a config.py)
MAP_BOUNDS = (125, 1790, 125, 980)  # (left, right, top, bottom)
PLAYER_SIZE = (100, 100)
PLAYER_HITBOX_SHRINK = (-20, -20)


class Movement:
    """Se encarga únicamente de calcular y aplicar el movimiento a un Rect."""

    def __init__(self, rect, speed=st.SPEED, controls=None, bounds=MAP_BOUNDS):
        self.rect = rect
        self.speed = speed
        self.controls = controls or DEFAULT_P1_CONTROLS
        self.bounds = bounds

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

    def _apply_movement(self, dir_x, dir_y):
        direction = pygame.math.Vector2(dir_x, dir_y)
        if direction.length_squared() > 0:
            direction = direction.normalize() * self.speed
            self.rect.x += round(direction.x)
            self.rect.y += round(direction.y)
            self._check_bounds()

    def _check_bounds(self):
        left, right, top, bottom = self.bounds
        self.rect.left = max(self.rect.left, left)
        self.rect.right = min(self.rect.right, right)
        self.rect.top = max(self.rect.top, top)
        self.rect.bottom = min(self.rect.bottom, bottom)


class Player(pygame.sprite.Sprite):
    """Representa un jugador (humano o bot) con su sprite, hitbox y movimiento."""

    def __init__(
        self,
        sprite_path,
        pos,
        size=PLAYER_SIZE,
        speed=st.SPEED,
        controls=None,
        is_bot=False,
    ):
        super().__init__()
        raw_image = pygame.image.load(sprite_path).convert_alpha()
        self.original_image = pygame.transform.scale(raw_image, size)
        self.image = self.original_image.copy()

        # rect = posición visual para dibujar | hitbox = área real de colisión
        self.rect = self.image.get_rect(midbottom=pos)
        self.hitbox = self.rect.inflate(*PLAYER_HITBOX_SHRINK)

        self.is_bot = is_bot
        self.movement = Movement(self.hitbox, speed=speed, controls=controls)

    def update(self, target=None):
        """Actualiza la posición del jugador o bot y sincroniza el sprite con la hitbox."""
        if self.is_bot:
            if target is not None:
                self.movement.move_bot(target.hitbox)
        else:
            self.movement.move_player()

        self.rect.center = self.hitbox.center

