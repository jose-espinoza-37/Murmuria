"""Paso 0.1: abre una ventana con 'Hola plaza'. Requiere:  pip install pygame-ce"""
import pygame

pygame.init()
pantalla = pygame.display.set_mode((640, 360))
pygame.display.set_caption("Murmuria · hola plaza")
fuente = pygame.font.Font(None, 48)
reloj = pygame.time.Clock()
corriendo = True
while corriendo:
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            corriendo = False
    pantalla.fill((20, 20, 20))
    pantalla.blit(fuente.render("Hola plaza", True, (240, 230, 200)), (210, 150))
    pygame.display.flip()
    reloj.tick(60)
pygame.quit()
