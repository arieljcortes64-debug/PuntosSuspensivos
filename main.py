import sys
import pygame
import config as st
from game_logic import GameSession

# config en general wiwiwi

pygame.init()
screen = pygame.display.set_mode(
    (st.WINDOW_WIDTH, st.WINDOW_HEIGHT), pygame.SCALED | pygame.RESIZABLE
)
pygame.display.set_caption(st.TITLE)

# aqui esta todo lo de sesion inicial y la fuente del marcador

font = pygame.font.SysFont("consolas", 44, bold=True)
session = GameSession(map_name="desert", mode="bot", bot_difficulty="medio")

clock = pygame.time.Clock()

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        # aqui solo estaran las pruebas para el menu, luego podremos hacer call directo al load match

        if event.type == pygame.KEYDOWN:
            # 1 = default, 2 = desert, 3 = factory
            if event.key == pygame.K_1:
                session.load_match("default", session.mode, session.bot_difficulty)
            elif event.key == pygame.K_2:
                session.load_match("desert", session.mode, session.bot_difficulty)
            elif event.key == pygame.K_3:
                session.load_match("factory", session.mode, session.bot_difficulty)

            # aqui los modos f1=bot f2= 1v1 local f3=hordas

            elif event.key == pygame.K_F1:
                session.load_match(session.map_name, "bot", session.bot_difficulty)
            elif event.key == pygame.K_F2:
                session.load_match(
                    session.map_name, "1v1_local", session.bot_difficulty
                )
            elif event.key == pygame.K_F3:
                session.load_match(session.map_name, "hordas", session.bot_difficulty)

            # selector de dificultades: f5=facil f6=medio f7=dificil

            elif event.key == pygame.K_F5:
                session.load_match(session.map_name, session.mode, "facil")
            elif event.key == pygame.K_F6:
                session.load_match(session.map_name, session.mode, "medio")
            elif event.key == pygame.K_F7:
                session.load_match(session.map_name, session.mode, "dificil")
    session.update()
    session.draw(screen, font)

    pygame.display.update()
    clock.tick(st.FPS)
