"""Paso 0.1: abre una ventana con 'Hola plaza'. Se cierra con ESC o con la X."""
import pygame

pygame.init()
pantalla = pygame.display.set_mode((640, 360))
pygame.display.set_caption("Lo que dice la plaza – prueba")
fuente = pygame.font.SysFont(None, 56)
reloj = pygame.time.Clock()

corriendo = True
while corriendo:
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
            corriendo = False
    pantalla.fill((20, 20, 28))
    texto = fuente.render("Hola plaza", True, (240, 220, 140))
    pantalla.blit(texto, texto.get_rect(center=(320, 180)))
    pygame.display.flip()
    reloj.tick(60)
pygame.quit()
