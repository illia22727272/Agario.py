import pygame as pg 

SCREEN_WIDTH = 400
SCREEN_HEIGHT = 400

pg.init()
window = pg.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pg.time.Clock()

running = True

while running:
    for event in pg.event.get():
        if event.type == pg.QUIT:
            running = False

    window.fill('red')
    pg.display.flip()
    clock.tick(60)

pg.quit()