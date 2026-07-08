import pygame
import time

pygame.init()
screen = pygame.display.set_mode((600, 600))
pygame.display.set_caption("Test")

screen.fill((255, 0, 0))  # red screen
pygame.display.update()

time.sleep(3)
pygame.quit()
