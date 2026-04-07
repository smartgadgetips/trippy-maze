from settings import *
from colors import *
import pygame

class Node:
    def __init__(self, row, col):
        self.row = row
        self.col = col
        self.state = "empty"
        self.x = col * CELL_SIZE
        self.y = row * CELL_SIZE
        
    def draw(self, screen):
        if self.state == "empty":
            color = WHITE
        elif self.state == "wall":
            color = BLACK
        elif self.state == "start":
            color = ORANGE
        elif self.state == "end":
            color = TURQUOISE
        elif self.state == "open":
            color = GREEN
        elif self.state == "closed":
            color = RED
        elif self.state == "path":
            color = PURPLE
        else:
            color = WHITE
            
        pygame.draw.rect(screen, color, (self.x, self.y, CELL_SIZE, CELL_SIZE))
        pygame.draw.rect(screen, GRAY, (self.x, self.y, CELL_SIZE, CELL_SIZE), 1)