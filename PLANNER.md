# Planner de Desarrollo — Puntos Suspensivos

Documento de coordinación del equipo para evitar conflictos de código y dejar claros los puntos de integración entre **Lógica del Juego**, **Menús/UI** y **Conexión LAN**.

---

## 1. División de archivos (para evitar conflictos en Git)

| Área | Archivos principales | Encargado | Responsabilidad |
| :--- | :--- | :--- | :--- |
| **Lógica del juego** | `game_logic.py`, `config.py` | **Propietario de este planner** | Movimiento, colisiones, disparos, habilidades, IA/Bot, orbes (drops), `GameSession` y hooks para LAN/Menú. |
| **Mapas y render** | `additions.py`, `Source/Sprites/Map/` | **Equipo** | Carga y escalado de mapas `.tmx` (`render_map`, `get_map_data`). |
| **Menús / GUI** | *(módulo de menú)*, `main.py`, `Source/Sprites/GUI/` | **Colaborador Menús** | Menú de inicio, selector de mapas/modalidades/dificultad, HUD visual. |
| **Conexión LAN** | `server.py`, `client.py` | **Colaborador LAN** | Descubrimiento/unión de Jugador 2 en red local y envío/recepción de inputs. |

> **Regla importante:** Por favor **no modificar las clases internas de `game_logic.py`** (`Movement`, `Bullet`, `DropOrb`, `Player`, `Pathfinder`) mientras se terminan `GameSession` y las animaciones de sprites. Toda integración desde Menús y LAN se hará a través de los contratos definidos en la Sección 4.

---

## 2. Estado actual — Qué ya está implementado

### `config.py`
- Constantes base de ventana, FPS, velocidad (`SPEED`), escala de mapa (`SCALED_MAP`) y corazones (`HEARTHS`).
- Diccionario `MAPS` con los 3 mapas (`"default"`, `"desert"`, `"factory"`).
- Listas de frames preparadas para animación: `TANKBODY_FRAMES`, `TANKTURRET_FRAMES`, `BULLET_FRAMES`, `EXPLOSION_FRAMES`.

### `game_logic.py`
- **`Movement`**: movimiento normalizado con `Vector2`, colisión por eje X/Y contra `walls` del `.tmx` y anti-atasco en esquinas.
- **`Bullet`**: proyectil con dirección, daño (`damage=1`), dueño (`owner`) y destrucción al chocar con muros o salir de pantalla.
- **`DropOrb` + `DROP_TYPES`**: orbes que aparecen en casillas libres del mapa (nunca dentro de muros) y otorgan:
  - `"shield"`: escudo (absorbe 1 impacto).
  - `"crossbow"`: +2 cargas de disparo especial en ballesta triple.
- **`Player`**:
  - Corazones (`max_hearts`, `hearts`), `take_damage()`, `draw_hearts()`, `draw_shield()`.
  - Apuntado preciso `aim_at(target_pos)` compensando `game_offset`.
  - Disparo normal (Espacio / Click izquierdo) con cooldown.
  - **Dash (`Q`)** con duración (`150 ms`) y cooldown (`2 s`), respetando colisiones con paredes.
  - **Disparo especial — Ballesta triple (`E`)**: 3 proyectiles rápidos en abanico (`-12°`, `0°`, `+12°`).
  - **Modos de control (`control_mode`)**: `"local"`, `"remote"` (LAN) y `"bot"`.
  - **IA del Bot (`BOT_DIFFICULTIES`)**: 3 dificultades (`"facil"`, `"medio"`, `"dificil"`), pathfinding BFS (`Pathfinder.find_path`) verificado con **0 atascos en los 3 mapas**, y línea de visión (`has_line_of_sight`) para no disparar a paredes.
  - Sistema de puntuación (`score`) y reinicio de ronda (`respawn`) devolviendo a ambos jugadores a sus spawns (anti spawn-camping).

---

## 3. Próximos pasos (en orden)

1. **`GameSession` en `game_logic.py`** *(en curso)*
   - Encapsular el ciclo completo de partida (`load_match`, `update`, `draw`, `_spawn_wave`, `_handle_drops`, `_handle_bullet_hits`, `_reset_round`).
   - Soportar las modalidades acordadas:
     - **`"bot"`**: 1 jugador vs. Bot (`facil` / `medio` / `dificil`).
     - **`"1v1_local"`**: Jugador 1 vs. Jugador 2 en la misma computadora.
     - **`"1v1_lan"`**: Jugador 1 vs. Jugador 2 en red local.
     - **`"hordas"`**: oleadas crecientes de bots (preparada para mapa grande).
2. **Conectar `GameSession` en `main.py`**
   - Dejar `main.py` reducido a `session.update()` y `session.draw(screen, font)`, con atajos de prueba hasta que se conecte el menú real.
3. **Soporte para integración LAN *(conexión a cargo del colaborador de LAN en `server.py` / `client.py`)***
   - En `game_logic.py` solo se extenderá `apply_remote_input` para aceptar también `dash` y `special` dentro de `remote_data`.
   - El selector de partida LAN, la unión de Jugador 2 y el envío/recepción por sockets quedan a cargo del colaborador de LAN.
4. **Sprites, animaciones y pulido visual**
   - Separar cuerpo del tanque (`TANKBODY_FRAMES`, gira con el movimiento) y torreta (`TANKTURRET_FRAMES`, gira con el mouse).
   - Usar `BULLET_FRAMES` en `Bullet` y crear clase `Explosion` con `EXPLOSION_FRAMES`.
   - Reemplazar corazones temporales y orbes por sprites finales.
   - Completar skins en `config.py` (`SKINDESERT`, `SKINFACTORY`, `SKINENEMY`).
5. **Expansión de Drops**
   - Añadir nuevos tipos a `DROP_TYPES` (ej. curación, velocidad, etc.).

---

## 4. Contratos de integración para el equipo

### Para el colaborador de Menús / UI
Cuando el usuario elija mapa, modalidad y dificultad en el menú, solo necesitas llamar:

```python
from game_logic import GameSession

session = GameSession(
    map_name="desert",       # Claves válidas en config.MAPS: "default", "desert", "factory"
    mode="bot",              # "bot" | "1v1_local" | "1v1_lan" | "hordas"
    bot_difficulty="medio",  # "facil" | "medio" | "dificil"
)
```

Para cambiar de partida desde el menú sin recrear la instancia:
```python
session.load_match(map_name="factory", mode="hordas", bot_difficulty="dificil")
```

Y en el bucle principal de juego:
```python
session.update(remote_data=datos_lan)  # None si no es modo LAN
session.draw(screen, font)
```

### Para el colaborador de Conexión LAN (`server.py` / `client.py`)
En modo `"1v1_lan"`, el jugador remoto (`control_mode="remote"`) recibe un diccionario por frame con este formato:

```python
remote_data = {
    "dx": 0,          # -1, 0 o 1
    "dy": 0,          # -1, 0 o 1
    "aim": (500, 300),# Coordenada (x, y) relativa a game_surface
    "shoot": False,   # True si disparó
    "dash": False,    # True si activó Q (próximo ajuste en apply_remote_input)
    "special": False, # True si activó E (próximo ajuste en apply_remote_input)
}
```

### Controles acordados
- **Jugador 1 (y cada jugador en su PC por LAN):** `WASD` moverse · `Mouse` apuntar · `Espacio` o `Click Izq` disparar · `Q` dash · `E` ballesta triple.
- **Jugador 2 (solo en `1v1_local` en la misma PC):** `Flechas` moverse · `Enter` disparar · `Shift Der` dash · `Ctrl Der` ballesta triple.
