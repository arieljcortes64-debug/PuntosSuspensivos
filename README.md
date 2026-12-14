# Puntos Suspensivos

Proyecto integrador de primer nivel · Lógica de Programación · UIDE · Paralelo [B]

Juego de batalla de tanques para dos jugadores con modo local (1v1, contra Bot/Hordas y Capturar la Bandera) y modo multijugador cliente-servidor en red LAN mediante sockets TCP.

## Integrantes

- Ariel Cortés
- Gregory Trávez
- Victor Carabajo

## Cómo ejecutarlo

Requiere Python 3. Desde la carpeta del repositorio, instala las dependencias y ejecuta el juego:

```bash
pip install -r requirements.txt
python juego.py
```

## Estructura del repositorio

| Archivo / Carpeta | Qué hace | Estado |
|---|---|---|
| `juego.py` | Punto de entrada, máquina de estados (menús, partida, LAN y pantalla de victoria/derrota) y gestión de música | Terminado |
| `gui.py` | Componentes de interfaz (`UiButton`, `UiSelector`), `MainMenu`, `ModeSelect`, `ControlsScreen`, `SettingsScreen` y `VictoryScreen` | Terminado |
| `game_logic.py` | Lógica completa de combate (`Movement`, `Bullet`, `DropOrb`, `Player`, `GameSession`, `Pathfinder` A* para bots) | Terminado |
| `config.py` | Configuración centralizada: resolución, controles, dificultades, skins, mapas, sprites GUI y pistas de audio | Terminado |
| `additions.py` | Carga y renderizado de mapas `.tmx` (`mapping`) y carga de frames (`render_frames`) | Terminado |
| `server.py` | Servidor TCP autoritativo en red LAN (Jugador 1 / Host) con manejo de timeouts y reconexión | Terminado |
| `client.py` | Cliente TCP en red LAN (Jugador 2) con sincronización en tiempo real y manejo de desconexión | Terminado |
| `Source/` | Sprites (tanques, mapas, GUI, objetos), tipografía (`VCR_OSD_MONO.ttf`) y música de fondo | Subido |
| `Diseño/` | Diagramas de flujo de la Fase 2 | Subido |

## Del diseño al código

| Diagrama de la Fase 2 | Archivo y líneas | Qué cambió al traducirlo |
|---|---|---|
| DF1 Partida completa (solo el menú y bucle del juego) | `juego.py`, líneas: 0 - 78 | Se modificaron varios problemas lógicos que se tenían en el diagrama original. Se invirtieron los condicionales del Loop en Raptor que determinaba si la partida empezaba o terminaba, se cambio el "or" por un "and". Se agrego la validación de la entrada del jugador al decidir si el disparo impacto o no, de esta forma, el programa solo continua si se eligue por un "Si" o un "No", caso contrario, se le pedirá al jugador elegir de nuevo. Se añadió un mensaje de cuantas vidas tiene cada jugador despues de cada turno. |
| DF2 Validación de la jugada | `game_logic.py`, líneas: 0 - 100 | Se modifico el orden de la validación de la jugada, primero se validó la entrada del jugador, luego la posición que se le asignaba a este y finalmente la cantidad de vidas. Se Separo la validación de la entrada de cada jugador, así se revisaba que el input del jugador 1 este dentro de las opción y lo mismo con el 2do jugador. Así, el juego no continuará hasta que ambos tengan entradas válidas. Lo mismo ocurre con la posición y las vidas de cada jugador. Finalmente se añade un bucle al juego para poder salir o volver a jugar luego de cada partida.|
| DF3 Fin de la partida | `game_logic.py`, líneas: 100 - 149 | Se válido la entrada de la asignación de vidas de cada jugador mediante la función "isdigit()" para verificar que sea una entrada válida. Finalmente se añade un bucle al juego para poder salir o volver a jugar luego de cada partida. |

## Video explicativo

Fase 3 - https://youtu.be/cdKMOh7wlWk
Fase 4 - https://youtu.be/-1-aN82FgBQ
Fase 5 - https://youtu.be/TuNMtW0HA3s

## Licencia

Este proyecto se distribuye bajo la licencia **MIT**. El texto completo está en el archivo `LICENSE`.

## Declaración de autoría

Declaramos que el código de este repositorio fue escrito por los integrantes del equipo, salvo los recursos
citados en la sección «Créditos».

## Créditos

| Recurso (código, librería, imagen…) | Autor o fuente | Dónde se usa | Licencia |
|---|---|---|---|
| **Minimap Pack (1.0)** (tilesets de mapas) | Kenney ([www.kenney.nl](https://www.kenney.nl)) | Mapas `.tmx` y tilesets en `Source/Sprites/Map/` | Creative Commons Zero ([CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)) |
| **Canción original *"Puntos Suspensivos"*** | Robe (Roberto Iniesta) | Inspiración y melodía base de los bucles instrumentales de piano en `Source/SFX/` (`piano_menu_loop.wav`, `piano_pvp_loop.wav`, `piano_infinito_loop.wav`) | Derechos de autor del artista original (uso estrictamente académico sin fines de lucro) |
| Sprites de tanques, skins, proyectiles, explosiones y GUI | Generados con **Gemini Flow** y editados por el equipo | `Source/Sprites/Player/`, `Source/Sprites/Objects/`, `Source/Sprites/GUI/` | Generados para el proyecto |
| Tipografía `VCR_OSD_MONO.ttf` | Riciery Leal | Textos y botones en `Source/Fonts/VCR_OSD_MONO.ttf` | Freeware / uso libre |
| `pygame-ce` y `PyTMX` | Comunidad Pygame-CE / PyTMX | Motor gráfico, audio y carga de mapas `.tmx` | LGPL |

### Uso de IA

<!-- Si no usaron IA, escriban: «No se usaron herramientas de IA». -->

| Herramienta | Para qué la usamos | Qué revisamos o cambiamos nosotros |
|---|---|---|
| **Antigravity** (agente de programación) | Actuó como guía y profesor de programación paso a paso: nos ayudó a entender GitHub y la licencia MIT, planificar la arquitectura de la interfaz por bloques, revisar commits del equipo, detectar y explicar errores de sintaxis y lógica en `game_logic.py`, `gui.py` y `main.py`. | El equipo intentó escribir el código a mano siguiendo las explicaciones bloque por bloque para entender realmente cómo funcionaba cada clase (`UiButton`, `UiSelector`, `MainMenu`, `ModeSelect`, `SettingsScreen`, `VictoryScreen`), probando cada cambio en local y ajustando posiciones, sprites y textos a nuestro diseño. |
| **Gemini Flow** | Generación de los sprites visuales del juego (cuerpos y torretas de tanques con distintas skins, botones, corazones, iconos, pantallas de controles y fondos de menú). | Revisamos, seleccionamos, recortamos, renombramos e integramos manualmente los archivos generados dentro de `Source/Sprites/` y `config.py`. |
