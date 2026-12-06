# Plan de Implementación – Modo Hordas (`game_logic.py` y `additions.py`)

Este documento detalla los pasos para implementar el **Modo Hordas** completo con el mapa grande `Source/Sprites/Map/MapHordas.tmx`, una **cámara que sigue al jugador**, múltiples puntos de spawn y escalado de dificultad por rondas sincronizado con `HUD_hordas.png`.

---

## 1. Contexto de lo que ya está listo en la UI (`config.py` y `gui.py`)

- En `config.py`:
  - `MAP_PREVIEWS["hordas"] = "Source/Sprites/Map/MapHordas.png"`
  - `MAPS["hordas"] = "Source/Sprites/Map/MapHordas.tmx"`
  - `GUISPRITES["hud_hordas"] = "Source/Sprites/GUI/HUD_hordas.png"`
- En `gui.py`:
  - `ModeSelect`: al seleccionar el modo **Hordas**, el selector de mapa queda bloqueado únicamente a `MapHordas.png` (`map_name = "hordas"`, mostrado como **"Arena Infinita"**).
  - `GameHUD`: cuando `session.mode == "hordas"`, renderiza `HUD_hordas.png` centrado y lee automáticamente:
    - `session.hordas_score` → score progresivo en el panel central sobre `"ARENA INFINITA"`.
    - `len(session.enemies)` → contador en el recuadro de la calavera.
    - `session.wave` → número de ronda actual (`Ronda 1`, `Ronda 2`, …) en el recuadro de las espadas.
    - **Barras de dificultad inferiores** (se iluminan dinámicamente según `session.wave`):
      - **Verde**: rondas `1 – 8`
      - **Amarillo**: rondas `9 – 14`
      - **Rojo**: ronda `15` en adelante

---

## 2. Ajustes necesarios en `additions.py` para `MapHordas.tmx`

`MapHordas.tmx` tiene **128 × 64 tiles de 8×8 px** (`1024 × 512 px` base → **`7168 × 3584 px`** con `SCALED_MAP = 7`) y combina **3 tilesets/biomas** (Fábrica a la izquierda, Clásico al centro y Desierto a la derecha).

Actualmente `additions.py` (`mapping.get_map_data`) tiene dos limitaciones que deben actualizarse:

1. **Múltiples tiles de suelo transitable**:
   - Ahora solo ignora `tile_id == 15` (suelo clásico) y marca el resto como pared.
   - En `MapHordas.tmx`, los suelos transitables son:
     - `15` (y decoraciones `14`) en el bioma central (`tilemap_packed`).
     - `40` (y decoraciones `39`) en el bioma desierto (`tilemap_packed2`).
     - `65` (y decoraciones `64`) en el bioma fábrica (`tilemap_packed3`).
   - **Acción**: definir un conjunto `FLOOR_TILES = {14, 15, 39, 40, 64, 65}` y marcar como muro solo los tiles que no estén en `FLOOR_TILES` ni sean spawns (`16`, `21`).

2. **Múltiples puntos de spawn de enemigos (`tile_id == 21`)**:
   - `MapHordas.tmx` tiene varios grupos de tiles `21` repartidos en los 3 biomas.
   - Actualmente `spawn_j2_rect[0].unionall(spawn_j2_rect[1:]).center` promedia todos los bloques en un solo punto central.
   - **Acción**: agrupar los rects contiguos de `tile_id == 21` (por distancia o flood-fill de tiles adyacentes) y devolver una lista `enemy_spawns` (por ejemplo, en un método `get_hordas_map_data(tmx_data, multiplicator)` o como cuarto valor opcional). Así las oleadas pueden generar enemigos desde varios portales del mapa.

---

## 3. Sistema de Cámara que sigue al Jugador (`Camera` en `game_logic.py`)

Como `MapHordas.tmx` escalado mide `7168 × 3584 px` y el área jugable bajo el HUD mide `1920 × 896 px` (`WINDOW_HEIGHT - 184`), se necesita una cámara que siga al jugador.

### 3.1. Clase `Camera`
Crear una clase ligera `Camera`:
- **Atributos**:
  - `viewport = pygame.Rect(0, 184, st.WINDOW_WIDTH, st.WINDOW_HEIGHT - 184)` (o `1920 × 896`).
  - `world_width, world_height = self.map_surface.get_size()`.
  - `offset = pygame.math.Vector2(0, 0)` (esquina superior izquierda visible del mundo).
- **Seguimiento suave (`update(target_pos)`)**:
  - Calcular el objetivo centrado en el jugador:
    - `target_x = target_pos[0] - viewport.width / 2`
    - `target_y = target_pos[1] - viewport.height / 2`
  - Interpolación suave (lerp): `offset.x += (target_x - offset.x) * 0.12` (y lo mismo en `y`).
  - **Clamp a los bordes del mapa** para nunca mostrar espacio negro fuera del mapa:
    - `offset.x = max(0, min(offset.x, world_width - viewport.width))`
    - `offset.y = max(0, min(offset.y, world_height - viewport.height))`
- **Conversiones de coordenadas**:
  - `world_to_screen(pos)` → `(pos[0] - offset.x, pos[1] - offset.y)` (dentro del `game_surface` del tamaño del viewport).
  - `screen_to_world(mouse_pos)` → `(mouse_pos[0] - game_rect.left + offset.x, mouse_pos[1] - game_rect.top + offset.y)`.

### 3.2. Integración de la cámara con el apuntado y el dibujado
- **Apuntado del mouse (`Player.update`)**:
  - En modo Hordas con cámara, el `game_offset` que recibe `player1.update(...)` debe incluir el desplazamiento de la cámara:
    - `effective_offset = (self.game_rect.left - self.camera.offset.x, self.game_rect.top - self.camera.offset.y)`
  - Así `pygame.mouse.get_pos() - effective_offset` devuelve exactamente la posición del cursor en coordenadas del mundo, y el cañón apunta perfecto hacia el mouse sin cambiar la lógica interna de `Player`.
- **Límites de balas (`Bullet.update`)**:
  - Cambiar el chequeo de salida de pantalla de `st.WINDOW_WIDTH / st.WINDOW_HEIGHT` a `world_width / world_height` (pasando `world_size` a `Bullet` o leyendo el tamaño del mapa) para que las balas no desaparezcan al pasar de `x = 1920` o `y = 1080` en `MapHordas.tmx`.
- **Dibujado optimizado (`GameSession.draw`)**:
  - En modo Hordas, `self.game_surface` tiene el tamaño del viewport (`1920 × 896`), **no** el tamaño total del mapa (`7168 × 3584`).
  - Dibujar solo el recorte visible del mapa:
    - `view_rect = pygame.Rect(int(cam.x), int(cam.y), viewport.width, viewport.height)`
    - `self.game_surface.blit(self.map_surface, (0, 0), area=view_rect)`
  - Dibujar `drops`, `players` (cuerpo + `draw_turret` + corazones + escudo), `bullets` y `explosions` restando `(int(cam.x), int(cam.y))` a su `rect` y haciendo culling (`if view_rect.colliderect(sprite.rect)`).

---

## 4. Lógica de Oleadas, Score Progresivo y Escalado de Dificultad (Rondas 1–8, 9–14, 15+)

Para alinear el gameplay con las 3 barras de colores de `HUD_hordas.png`:

| Rondas (`self.wave`) | Color HUD | Dificultad IA (`bot_difficulty`) | Puntos por baja (`points_per_kill`) | Enemigos por oleada | Notas sugeridas |
|---|---|---|---|---|---|
| **1 – 8** | Verde | `"facil"` → `"medio"` | `5` pts (R1) → `16` pts (R8) | `2 + self.wave` (ej. 3 a 10) | Spawns progresivos cerca del jugador (evitando aparecer encima) |
| **9 – 14** | Amarillo | `"medio"` → `"dificil"` | `18` pts (R9) → `20` pts (R10) → `26` pts (R14) | `6 + self.wave` (ej. 15 a 20) | Mayor frecuencia de drops/orbes, bots más precisos |
| **15+** | Rojo | `"dificil"` → `"nightmare"` | `28` pts (R15) en adelante | `10 + self.wave` (con tope simultáneo) | Máxima velocidad y cadencia, enemigos con más vida opcional |

### Sistema de Score Progresivo (`self.hordas_score`)
Ya está base-implementado en `GameSession`:
- Fórmula actual: `points_per_kill() = 5 + ((self.wave - 1) * 5) // 3` (da exactamente **5 puntos** por enemigo en Ronda 1 y **20 puntos** en Ronda 10, escalando continuamente).
- Al eliminar un enemigo en `_handle_bullet_hits()`, se suma `self.hordas_score += self.points_per_kill()` y el panel central del HUD lo muestra en tiempo real sobre `"ARENA INFINITA"`.
- **Opcional al ampliar el modo**: agregar un bono extra al completar cada ronda (por ejemplo `+25 * self.wave`) o multiplicador de racha sin recibir daño.

### Detalles recomendados en `GameSession`:
1. **Límite de enemigos simultáneos en pantalla** (ej. máximo 6–8 vivos al mismo tiempo + una cola `self.pending_enemies` que va spawneando conforme mueren):
   - Mantiene el rendimiento fluido y evita que 20 bots se atasquen en un pasillo.
   - El HUD puede mostrar `len(self.enemies) + self.pending_enemies` (o exponer una propiedad `remaining_enemies` que también lea `GameHUD`).
2. **Spawn inteligente por distancia**:
   - Elegir un portal de `self.enemy_spawns` que esté a una distancia razonable del jugador (por ejemplo entre `500 px` y `1600 px`) para que los enemigos no aparezcan justo encima ni en el extremo opuesto del mapa.
3. **Orbes (`DropOrb.spawn_random`)**:
   - En un mapa de `7168 × 3584`, aumentar `max_drops` (ej. `8–10`) y/o generar orbes en casillas libres cercanas a la zona del jugador para que sean fáciles de encontrar.
4. **Pausa breve entre rondas (opcional)**:
   - Al quedar `0` enemigos, esperar ~1.5–2 segundos (mostrando aviso `"OLEADA X"` o curando +1 corazón al jugador) antes de lanzar la siguiente ronda.

---

## 5. Optimización de Rendimiento para el Mapa Grande (`128 × 64`)

Con `128 × 64` tiles (~8,192 casillas), hay 2 puntos clave para mantener **60 FPS**:

1. **Colisiones con muros (`Movement` y `Bullet`)**:
   - En lugar de recorrer los miles de `pygame.Rect` de `self.walls` en cada frame, indexar los muros en una cuadrícula espacial `wall_grid[(gx, gy)] = rect` (o filtrar solo los muros dentro de un radio alrededor del tanque/bala).
2. **Pathfinding A\* (`Pathfinder.find_path`)**:
   - Precomputar el set `blocked`, `cols`, `rows` y `tile_size` **una sola vez** al cargar el mapa en `GameSession` (en vez de reconstruirlo en cada llamada de cada bot).
   - Limitar las iteraciones de A* (ej. `max_steps = 400`) y aumentar el intervalo de recálculo de ruta de los bots en Hordas (`350–500 ms` escalonado por bot) para evitar picos de CPU cuando haya varios bots activos.

---

## 6. Checklist de Pruebas al Terminar

- [ ] Entrar a **Modo Hordas** desde `ModeSelect` → verifica que solo aparece `MapHordas.png` y se carga `MapHordas.tmx`.
- [ ] Mover el tanque por los 3 biomas (Fábrica, Clásico, Desierto) → la cámara sigue al jugador suavemente y no muestra bordes negros fuera del mapa.
- [ ] Apuntar con el mouse en distintos puntos del mapa (incluso en `x > 2500`) → la torreta apunta exactamente al cursor y las balas viajan sin desaparecer prematuramente.
- [ ] Verificar que `HUD_hordas.png` actualiza el contador de enemigos (calavera), la ronda (`R1`, `R2`…) y cambia el segmento iluminado: **verde (1–8)**, **amarillo (9–14)** y **rojo (15+)**.
- [ ] Morir en Hordas → muestra la pantalla de derrota con la oleada alcanzada y bajas totales, y "Volver a Jugar" reinicia cámara, oleada y spawns limpiamente.
