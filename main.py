import pygame
import sys
from collections import deque
import heapq
import random
import json
import os
from settings import *
from colors import*
from node import *


class Button:
    def __init__(self, x, y, width, height, text, color=BUTTON_GRAY, hover_color=BUTTON_HOVER):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
        
    def draw(self, screen, font):
        mouse_pos = pygame.mouse.get_pos()
        if self.rect.collidepoint(mouse_pos):
            self.current_color = self.hover_color
        else:
            self.current_color = self.color
            
        pygame.draw.rect(screen, self.current_color, self.rect)
        pygame.draw.rect(screen, WHITE, self.rect, 2)
        
        text_surface = font.render(self.text, True, WHITE)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False

class Slider:
    def __init__(self, x, y, width, min_val, max_val, initial_val):
        self.rect = pygame.Rect(x, y, width, 10)
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial_val
        self.dragging = False
        self.handle_radius = 8
        
    def draw(self, screen):
        pygame.draw.rect(screen, SLIDER_BG, self.rect)
        
        if self.max_val > self.min_val:
            handle_x = self.rect.x + (self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width
        else:
            handle_x = self.rect.x + self.rect.width // 2
        handle_x = max(self.rect.x, min(self.rect.x + self.rect.width, handle_x))
        
        pygame.draw.circle(screen, SLIDER_HANDLE, (int(handle_x), self.rect.centery), self.handle_radius)
        pygame.draw.circle(screen, WHITE, (int(handle_x), self.rect.centery), self.handle_radius, 2)
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.max_val > self.min_val:
                handle_x = self.rect.x + (self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width
            else:
                handle_x = self.rect.x + self.rect.width // 2
            handle_rect = pygame.Rect(handle_x - self.handle_radius, self.rect.centery - self.handle_radius, 
                                     self.handle_radius * 2, self.handle_radius * 2)
            if handle_rect.collidepoint(event.pos):
                self.dragging = True
                return True
            elif self.rect.collidepoint(event.pos):
                self.update_from_pos(event.pos[0])
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.update_from_pos(event.pos[0])
            return True
        return False
    
    def update_from_pos(self, x):
        if self.max_val <= self.min_val:
            return
        x = max(self.rect.x, min(self.rect.x + self.rect.width, x))
        self.value = self.min_val + (x - self.rect.x) / self.rect.width * (self.max_val - self.min_val)
        self.value = int(self.value)
        
    def get_value(self):
        return self.value



class TunnelMazeGame:
    def __init__(self, screen):
        self.screen = screen
        self.grid = [[Node(row, col) for col in range(GRID_SIZE)] for row in range(GRID_SIZE)]
        self.player_pos = None
        self.goal_pos = None
        self.game_won = False
        self.moving = False
        self.move_direction = None
        self.move_timer = 0
        self.move_delay = 2
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 20)
        self.back_button = Button(WIDTH + 15, SCREEN_HEIGHT - 50, 110, 35, "BACK TO MENU", BUTTON_GRAY, BUTTON_HOVER)
        
    def generate_tunnel_maze(self):
        for row in self.grid:
            for node in row:
                node.state = "wall"
        
        for row in range(0, GRID_SIZE, 4):
            for col in range(GRID_SIZE):
                if row < GRID_SIZE:
                    self.grid[row][col].state = "empty"
                    if col % 6 == 0 and row + 2 < GRID_SIZE:
                        for i in range(1, 4):
                            if row + i < GRID_SIZE:
                                self.grid[row + i][col].state = "empty"
        
        for col in range(0, GRID_SIZE, 4):
            for row in range(GRID_SIZE):
                if col < GRID_SIZE:
                    self.grid[row][col].state = "empty"
                    if row % 6 == 0 and col + 2 < GRID_SIZE:
                        for i in range(1, 4):
                            if col + i < GRID_SIZE:
                                self.grid[row][col + i].state = "empty"
        
        for _ in range(60):
            row = random.randint(1, GRID_SIZE - 2)
            col = random.randint(1, GRID_SIZE - 2)
            direction = random.choice(['h', 'v'])
            length = random.randint(2, 6)
            
            if direction == 'h':
                for i in range(length):
                    if col + i < GRID_SIZE:
                        self.grid[row][col + i].state = "empty"
            else:
                for i in range(length):
                    if row + i < GRID_SIZE:
                        self.grid[row + i][col].state = "empty"
        
        for _ in range(15):
            room_width = random.randint(3, 6)
            room_height = random.randint(3, 6)
            start_row = random.randint(2, GRID_SIZE - room_height - 2)
            start_col = random.randint(2, GRID_SIZE - room_width - 2)
            
            for r in range(room_height):
                for c in range(room_width):
                    self.grid[start_row + r][start_col + c].state = "empty"
        
        for i in range(GRID_SIZE):
            self.grid[0][i].state = "wall"
            self.grid[GRID_SIZE-1][i].state = "wall"
            self.grid[i][0].state = "wall"
            self.grid[i][GRID_SIZE-1].state = "wall"
        
        empty_cells = []
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                if self.grid[row][col].state == "empty":
                    empty_cells.append((row, col))
        
        if len(empty_cells) < 2:
            for i in range(GRID_SIZE):
                self.grid[i][i].state = "empty"
            empty_cells = [(i, i) for i in range(GRID_SIZE)]
        
        start_idx = random.randint(0, len(empty_cells) - 1)
        end_idx = random.randint(0, len(empty_cells) - 1)
        while end_idx == start_idx and len(empty_cells) > 1:
            end_idx = random.randint(0, len(empty_cells) - 1)
        
        self.player_pos = empty_cells[start_idx]
        self.goal_pos = empty_cells[end_idx]
        
        while abs(self.player_pos[0] - self.goal_pos[0]) + abs(self.player_pos[1] - self.goal_pos[1]) < 10:
            end_idx = random.randint(0, len(empty_cells) - 1)
            self.goal_pos = empty_cells[end_idx]
        
        self.game_won = False
        self.moving = False
        self.move_direction = None
        self.move_timer = 0
        
    def start_glide(self, dx, dy):
        if not self.game_won:
            self.move_direction = (dx, dy)
            self.moving = True
        
    def update_glide(self):
        if self.moving and not self.game_won and self.move_direction:
            self.move_timer += 1
            if self.move_timer < self.move_delay:
                return
            self.move_timer = 0
            
            dx, dy = self.move_direction
            current_row, current_col = self.player_pos
            new_row = current_row + dx
            new_col = current_col + dy
            
            if 0 <= new_row < GRID_SIZE and 0 <= new_col < GRID_SIZE:
                if self.grid[new_row][new_col].state == "empty":
                    self.player_pos = (new_row, new_col)
                    
                    if self.player_pos == self.goal_pos:
                        self.game_won = True
                        self.moving = False
                    return
                else:
                    self.moving = False
            else:
                self.moving = False
        
    def draw(self):
        for row in self.grid:
            for node in row:
                if (node.row, node.col) == self.player_pos:
                    color = PLAYER_COLOR
                    pygame.draw.rect(self.screen, color, (node.x, node.y, CELL_SIZE, CELL_SIZE))
                    pygame.draw.rect(self.screen, GRAY, (node.x, node.y, CELL_SIZE, CELL_SIZE), 1)
                elif (node.row, node.col) == self.goal_pos:
                    color = GOAL_COLOR
                    pygame.draw.rect(self.screen, color, (node.x, node.y, CELL_SIZE, CELL_SIZE))
                    pygame.draw.rect(self.screen, GRAY, (node.x, node.y, CELL_SIZE, CELL_SIZE), 1)
                else:
                    node.draw(self.screen)
        
        pygame.draw.rect(self.screen, DARK_GRAY, (WIDTH, 0, PANEL_WIDTH, SCREEN_HEIGHT))
        
        title = self.font.render("TUNNEL MAZE", True, WHITE)
        title_rect = title.get_rect(center=(WIDTH + PANEL_WIDTH // 2, 50))
        self.screen.blit(title, title_rect)
        
        instructions = [
            "CONTROLS:",
            "",
            "Arrow Keys: Glide",
            "Change direction ANYTIME!",
            "",
            f"Position: ({self.player_pos[0]}, {self.player_pos[1]})",
            f"Goal: ({self.goal_pos[0]}, {self.goal_pos[1]})",
            "",
            "Glide until you hit a wall!",
            "Press any arrow to change",
            "direction while moving",
            "",
            "N: New Maze"
        ]
        
        y = 120
        for line in instructions:
            text = self.small_font.render(line, True, LIGHT_GRAY)
            self.screen.blit(text, (WIDTH + 15, y))
            y += 22
        
        self.back_button.draw(self.screen, self.small_font)
        
        if self.game_won:
            win_text = self.font.render("YOU WIN!", True, GREEN)
            win_rect = win_text.get_rect(center=(WIDTH + PANEL_WIDTH // 2, SCREEN_HEIGHT - 100))
            self.screen.blit(win_text, win_rect)
        
        if self.moving and self.move_direction:
            dx, dy = self.move_direction
            direction_text = ""
            if dx == -1:
                direction_text = "↑ GLIDING UP ↑"
            elif dx == 1:
                direction_text = "↓ GLIDING DOWN ↓"
            elif dy == -1:
                direction_text = "← GLIDING LEFT ←"
            elif dy == 1:
                direction_text = "→ GLIDING RIGHT →"
            
            indicator_text = self.small_font.render(direction_text, True, ORANGE)
            self.screen.blit(indicator_text, (WIDTH + 15, SCREEN_HEIGHT - 30))
    
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.start_glide(-1, 0)
            elif event.key == pygame.K_DOWN:
                self.start_glide(1, 0)
            elif event.key == pygame.K_LEFT:
                self.start_glide(0, -1)
            elif event.key == pygame.K_RIGHT:
                self.start_glide(0, 1)
            elif event.key == pygame.K_n:
                self.generate_tunnel_maze()
        
        if self.back_button.handle_event(event):
            return "exit"
        return None

class Menu:
    def __init__(self, screen):
        self.screen = screen
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        button_width = 300
        button_height = 60
        center_x = SCREEN_WIDTH // 2 - button_width // 2
        
        self.start_button = Button(center_x, 200, button_width, button_height, "PATHFINDING MODE", MENU_BUTTON, MENU_BUTTON_HOVER)
        self.game_button = Button(center_x, 290, button_width, button_height, "TUNNEL MAZE GAME", MENU_BUTTON, MENU_BUTTON_HOVER)
        self.import_button = Button(center_x, 380, button_width, button_height, "IMPORT MAZE", MENU_BUTTON, MENU_BUTTON_HOVER)
        self.load_button = Button(center_x, 470, button_width, button_height, "LOAD SAVED MAZE", MENU_BUTTON, MENU_BUTTON_HOVER)
        
    def draw(self):
        self.screen.fill(MENU_BG)
        
        title = self.font.render("PATHFINDING VISUALIZER", True, BLUE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        subtitle = self.small_font.render("Select an option to begin", True, DARK_GRAY)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(subtitle, subtitle_rect)
        
        self.start_button.draw(self.screen, self.font)
        self.game_button.draw(self.screen, self.font)
        self.import_button.draw(self.screen, self.font)
        self.load_button.draw(self.screen, self.font)
        
        pygame.display.flip()
        
    def handle_event(self, event):
        if self.start_button.handle_event(event):
            return "start"
        elif self.game_button.handle_event(event):
            return "game"
        elif self.import_button.handle_event(event):
            return "import"
        elif self.load_button.handle_event(event):
            return "load"
        return None

class PathfindingVisualizer:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Pathfinding Visualizer")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 20)
        self.title_font = pygame.font.Font(None, 28)
        self.button_font = pygame.font.Font(None, 18)
        
        self.grid = [[Node(row, col) for col in range(GRID_SIZE)] for row in range(GRID_SIZE)]
        self.start = None
        self.end = None
        self.current_algorithm = "BFS"
        self.running_algorithm = False
        self.algorithm_generator = None
        self.counter = 0
        
        self.drawing_walls = False
        self.last_drawn_cell = None
        
        self.button_width = 110
        button_height = 35
        start_x = WIDTH + 15
        current_y = 80
        
        self.algorithm_buttons = {}
        algorithms = [
            ("BFS", 1),
            ("DFS", 2),
            ("Dijkstra", 3),
            ("A*", 4),
            ("Greedy", 5)
        ]
        
        for algo_name, key in algorithms:
            button = Button(start_x, current_y, self.button_width, button_height, algo_name)
            self.algorithm_buttons[algo_name] = button
            current_y += 45
            
        current_y += 20
        self.run_button = Button(start_x, current_y, self.button_width, button_height, "RUN (SPACE)", BUTTON_GRAY)
        current_y += 50
        self.erase_path_button = Button(start_x, current_y, self.button_width, button_height, "ERASE PATH", BUTTON_GRAY)
        current_y += 50
        self.reset_button = Button(start_x, current_y, self.button_width, button_height, "RESET ALL", BUTTON_GRAY)
        current_y += 50
        self.maze_button = Button(start_x, current_y, self.button_width, button_height, "RANDOM MAZE", BUTTON_GRAY)
        current_y += 50
        self.back_button = Button(start_x, current_y, self.button_width, button_height, "BACK TO MENU", BUTTON_GRAY)
        
        current_y += 70
        self.speed_slider = Slider(start_x, current_y, self.button_width, 1, 100, 30)
        self.steps_per_frame = 30
        
        if not os.path.exists("saved_mazes"):
            os.makedirs("saved_mazes")
        
        self.menu = Menu(self.screen)
        self.current_mode = "menu"  # menu, pathfinding, game
        
    def draw_grid(self):
        for row in self.grid:
            for node in row:
                node.draw(self.screen)
                
    def draw_panel(self):
        pygame.draw.rect(self.screen, DARK_GRAY, (WIDTH, 0, PANEL_WIDTH, SCREEN_HEIGHT))
        
        title = self.title_font.render("PATHFINDING", True, WHITE)
        title_rect = title.get_rect(center=(WIDTH + PANEL_WIDTH // 2, 30))
        self.screen.blit(title, title_rect)
        
        algo_title = self.font.render("ALGORITHMS", True, WHITE)
        self.screen.blit(algo_title, (WIDTH + 15, 60))
        
        for algo_name, button in self.algorithm_buttons.items():
            if self.current_algorithm == algo_name:
                button.color = BLUE
                button.hover_color = (0, 0, 200)
            else:
                button.color = BUTTON_GRAY
                button.hover_color = BUTTON_HOVER
            button.draw(self.screen, self.button_font)
            
        self.run_button.draw(self.screen, self.button_font)
        self.erase_path_button.draw(self.screen, self.button_font)
        self.reset_button.draw(self.screen, self.button_font)
        self.maze_button.draw(self.screen, self.button_font)
        self.back_button.draw(self.screen, self.button_font)
        
        speed_text = self.font.render(f"SPEED: {self.steps_per_frame} steps/frame", True, WHITE)
        self.screen.blit(speed_text, (WIDTH + 15, self.speed_slider.rect.y - 25))
        self.speed_slider.draw(self.screen)
        
        slower_text = self.font.render("<< Slower", True, LIGHT_GRAY)
        faster_text = self.font.render("Faster >>", True, LIGHT_GRAY)
        self.screen.blit(slower_text, (WIDTH + 15, self.speed_slider.rect.y + 15))
        self.screen.blit(faster_text, (WIDTH + self.button_width - 70, self.speed_slider.rect.y + 15))
        
        inst_y = SCREEN_HEIGHT - 160
        instructions = [
            "INSTRUCTIONS:",
            "",
            "Left Click:",
            "  1st: Start",
            "  2nd: End",
            "  Drag: Draw walls",
            "Right Click:",
            "  Reset cell",
            "",
            "SPACE: Run algorithm",
            "UP/DOWN: Speed",
            "S: Save maze"
        ]
        
        for line in instructions:
            text = self.font.render(line, True, LIGHT_GRAY)
            self.screen.blit(text, (WIDTH + 15, inst_y))
            inst_y += 18
            
    def reset_path(self):
        for row in self.grid:
            for node in row:
                if node.state in ["open", "closed", "path"]:
                    node.state = "empty"
        self.running_algorithm = False
        self.algorithm_generator = None
        
    def reset_all(self):
        self.start = None
        self.end = None
        for row in self.grid:
            for node in row:
                node.state = "empty"
        self.running_algorithm = False
        self.algorithm_generator = None
        
    def random_maze(self):
        if self.running_algorithm:
            return
        self.reset_all()
        for row in self.grid:
            for node in row:
                if random.random() < 0.3 and node != self.start and node != self.end:
                    node.state = "wall"
    
    def save_maze(self, filename="saved_mazes/maze.json"):
        maze_data = []
        for row in self.grid:
            maze_row = []
            for node in row:
                if node.state == "wall":
                    maze_row.append(1)
                elif node.state == "start":
                    maze_row.append(2)
                elif node.state == "end":
                    maze_row.append(3)
                else:
                    maze_row.append(0)
            maze_data.append(maze_row)
        
        with open(filename, 'w') as f:
            json.dump(maze_data, f)
    
    def load_maze(self, filename="saved_mazes/maze.json"):
        try:
            with open(filename, 'r') as f:
                maze_data = json.load(f)
            
            self.reset_all()
            for row in range(GRID_SIZE):
                for col in range(GRID_SIZE):
                    if maze_data[row][col] == 1:
                        self.grid[row][col].state = "wall"
                    elif maze_data[row][col] == 2:
                        self.grid[row][col].state = "start"
                        self.start = self.grid[row][col]
                    elif maze_data[row][col] == 3:
                        self.grid[row][col].state = "end"
                        self.end = self.grid[row][col]
            return True
        except FileNotFoundError:
            return False
    
    def import_maze_from_text(self, filepath):
        try:
            with open(filepath, 'r') as f:
                lines = f.readlines()
            
            self.reset_all()
            for row in range(min(GRID_SIZE, len(lines))):
                line = lines[row].strip()
                for col in range(min(GRID_SIZE, len(line))):
                    char = line[col]
                    if char == '#':
                        self.grid[row][col].state = "wall"
                    elif char == 'S':
                        self.grid[row][col].state = "start"
                        self.start = self.grid[row][col]
                    elif char == 'E':
                        self.grid[row][col].state = "end"
                        self.end = self.grid[row][col]
            return True
        except Exception as e:
            return False
    
    def get_neighbors(self, node):
        neighbors = []
        for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            new_row, new_col = node.row + dr, node.col + dc
            if 0 <= new_row < GRID_SIZE and 0 <= new_col < GRID_SIZE:
                neighbor = self.grid[new_row][new_col]
                if neighbor.state != "wall":
                    neighbors.append(neighbor)
        return neighbors
    
    def heuristic(self, node):
        if not self.end:
            return 0
        return abs(node.row - self.end.row) + abs(node.col - self.end.col)
    
    def bfs(self):
        if not self.start or not self.end:
            return
            
        queue = deque()
        visited = set()
        parent = {}
        
        queue.append(self.start)
        visited.add(self.start)
        
        while queue:
            if not self.running_algorithm:
                return
                
            current = queue.popleft()
            
            if current == self.end:
                self.reconstruct_path(parent)
                return
                
            if current != self.start and current != self.end:
                current.state = "closed"
                
            yield
            
            for neighbor in self.get_neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    parent[neighbor] = current
                    if neighbor != self.end:
                        neighbor.state = "open"
                    queue.append(neighbor)
                    yield
                    
    def dfs(self):
        if not self.start or not self.end:
            return
            
        stack = [(self.start, [])]
        visited = set()
        
        while stack:
            if not self.running_algorithm:
                return
                
            current, path = stack.pop()
            
            if current in visited:
                continue
                
            visited.add(current)
            path = path + [current]
            
            if current == self.end:
                self.reconstruct_path_from_list(path)
                return
                
            if current != self.start and current != self.end:
                current.state = "closed"
                
            yield
            
            for neighbor in self.get_neighbors(current):
                if neighbor not in visited:
                    if neighbor != self.end:
                        neighbor.state = "open"
                    stack.append((neighbor, path))
                    yield
                    
    def dijkstra(self):
        if not self.start or not self.end:
            return
            
        pq = []
        self.counter += 1
        heapq.heappush(pq, (0, self.counter, self.start))
        distances = {self.start: 0}
        parent = {}
        visited = set()
        
        while pq:
            if not self.running_algorithm:
                return
                
            dist, _, current = heapq.heappop(pq)
            
            if current in visited:
                continue
                
            visited.add(current)
            
            if current == self.end:
                self.reconstruct_path(parent)
                return
                
            if current != self.start and current != self.end:
                current.state = "closed"
                
            yield
            
            for neighbor in self.get_neighbors(current):
                new_dist = dist + 1
                if neighbor not in distances or new_dist < distances[neighbor]:
                    distances[neighbor] = new_dist
                    parent[neighbor] = current
                    self.counter += 1
                    heapq.heappush(pq, (new_dist, self.counter, neighbor))
                    if neighbor != self.end:
                        neighbor.state = "open"
                        yield
                        
    def a_star(self):
        if not self.start or not self.end:
            return
            
        pq = []
        self.counter += 1
        start_f = self.heuristic(self.start)
        heapq.heappush(pq, (start_f, self.counter, self.start))
        g_score = {self.start: 0}
        parent = {}
        visited = set()
        
        while pq:
            if not self.running_algorithm:
                return
                
            _, _, current = heapq.heappop(pq)
            
            if current in visited:
                continue
                
            visited.add(current)
            
            if current == self.end:
                self.reconstruct_path(parent)
                return
                
            if current != self.start and current != self.end:
                current.state = "closed"
                
            yield
            
            for neighbor in self.get_neighbors(current):
                tentative_g = g_score[current] + 1
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    g_score[neighbor] = tentative_g
                    f_score = tentative_g + self.heuristic(neighbor)
                    parent[neighbor] = current
                    self.counter += 1
                    heapq.heappush(pq, (f_score, self.counter, neighbor))
                    if neighbor != self.end:
                        neighbor.state = "open"
                        yield
                        
    def greedy(self):
        if not self.start or not self.end:
            return
            
        pq = []
        self.counter += 1
        heapq.heappush(pq, (self.heuristic(self.start), self.counter, self.start))
        parent = {}
        visited = set()
        
        while pq:
            if not self.running_algorithm:
                return
                
            _, _, current = heapq.heappop(pq)
            
            if current in visited:
                continue
                
            visited.add(current)
            
            if current == self.end:
                self.reconstruct_path(parent)
                return
                
            if current != self.start and current != self.end:
                current.state = "closed"
                
            yield
            
            for neighbor in self.get_neighbors(current):
                if neighbor not in visited:
                    parent[neighbor] = current
                    self.counter += 1
                    heapq.heappush(pq, (self.heuristic(neighbor), self.counter, neighbor))
                    if neighbor != self.end:
                        neighbor.state = "open"
                        yield
                        
    def reconstruct_path(self, parent):
        if self.end not in parent:
            return
            
        current = self.end
        path = []
        while current in parent:
            path.append(current)
            current = parent[current]
        
        self.reconstruct_path_from_list(path[::-1])
        
    def reconstruct_path_from_list(self, path):
        for node in path:
            if node != self.start and node != self.end:
                node.state = "path"
                yield
                
    def run_algorithm(self):
        if not self.start or not self.end or self.running_algorithm:
            return
            
        self.reset_path()
        self.running_algorithm = True
        
        if self.current_algorithm == "BFS":
            self.algorithm_generator = self.bfs()
        elif self.current_algorithm == "DFS":
            self.algorithm_generator = self.dfs()
        elif self.current_algorithm == "Dijkstra":
            self.algorithm_generator = self.dijkstra()
        elif self.current_algorithm == "A*":
            self.algorithm_generator = self.a_star()
        elif self.current_algorithm == "Greedy":
            self.algorithm_generator = self.greedy()
            
    def update_algorithm(self):
        if self.algorithm_generator and self.running_algorithm:
            try:
                for _ in range(self.steps_per_frame):
                    next(self.algorithm_generator)
            except StopIteration:
                self.running_algorithm = False
                self.algorithm_generator = None
                
    def handle_click(self, pos, right_click=False):
        if pos[0] < WIDTH:
            x, y = pos
            col = x // CELL_SIZE
            row = y // CELL_SIZE
            if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
                node = self.grid[row][col]
                
                if right_click:
                    if node.state == "start":
                        self.start = None
                    elif node.state == "end":
                        self.end = None
                    node.state = "empty"
                else:
                    if not self.start:
                        node.state = "start"
                        self.start = node
                    elif not self.end and node != self.start:
                        node.state = "end"
                        self.end = node
                    elif node != self.start and node != self.end:
                        node.state = "wall"
    
    def run_pathfinding(self):
        running = True
        while running:
            current_mouse_pos = pygame.mouse.get_pos()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE and not self.running_algorithm:
                        self.run_algorithm()
                    elif event.key == pygame.K_UP:
                        new_speed = min(100, self.steps_per_frame + 10)
                        self.steps_per_frame = new_speed
                        self.speed_slider.value = new_speed
                    elif event.key == pygame.K_DOWN:
                        new_speed = max(1, self.steps_per_frame - 10)
                        self.steps_per_frame = new_speed
                        self.speed_slider.value = new_speed
                    elif event.key == pygame.K_s:
                        self.save_maze()
                    elif event.key == pygame.K_ESCAPE:
                        return
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = pygame.mouse.get_pos()
                    
                    if self.run_button.handle_event(event):
                        self.run_algorithm()
                    elif self.erase_path_button.handle_event(event):
                        self.reset_path()
                    elif self.reset_button.handle_event(event):
                        self.reset_all()
                    elif self.maze_button.handle_event(event):
                        self.random_maze()
                    elif self.back_button.handle_event(event):
                        return
                    elif self.speed_slider.handle_event(event):
                        self.steps_per_frame = self.speed_slider.get_value()
                    else:
                        algo_clicked = False
                        for algo_name, button in self.algorithm_buttons.items():
                            if button.handle_event(event):
                                self.current_algorithm = algo_name
                                self.reset_path()
                                algo_clicked = True
                                break
                        
                        if not algo_clicked:
                            if event.button == 1:
                                self.handle_click(mouse_pos, False)
                                self.drawing_walls = True
                                self.last_drawn_cell = None
                            elif event.button == 3:
                                self.handle_click(mouse_pos, True)
                                
                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button == 1:
                        self.drawing_walls = False
                        self.last_drawn_cell = None
                        
            if self.drawing_walls and self.start and self.end and not self.running_algorithm:
                if current_mouse_pos[0] < WIDTH:
                    x, y = current_mouse_pos
                    col = x // CELL_SIZE
                    row = y // CELL_SIZE
                    if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
                        current_cell = (row, col)
                        if current_cell != self.last_drawn_cell:
                            node = self.grid[row][col]
                            if node != self.start and node != self.end and node.state != "wall":
                                node.state = "wall"
                            self.last_drawn_cell = current_cell
                                            
            new_steps = self.speed_slider.get_value()
            if new_steps != self.steps_per_frame:
                self.steps_per_frame = new_steps
            self.update_algorithm()
            
            self.screen.fill(WHITE)
            self.draw_grid()
            self.draw_panel()
            
            pygame.display.flip()
            self.clock.tick(FPS)
    
    def run_game(self):
        game = TunnelMazeGame(self.screen)
        game.generate_tunnel_maze()
        
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                result = game.handle_event(event)
                if result == "exit":
                    return
            
            game.update_glide()
            game.draw()
            pygame.display.flip()
            self.clock.tick(FPS)
    
    def run_menu(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                result = self.menu.handle_event(event)
                if result == "start":
                    self.reset_all()
                    self.run_pathfinding()
                elif result == "game":
                    self.run_game()
                elif result == "import":
                    import_file = "saved_mazes/imported_maze.txt"
                    if not self.import_maze_from_text(import_file):
                        sample_maze = [
                            "########################################",
                            "#S                                     #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                      #",
                            "#                                     E#",
                            "########################################"
                        ]
                        with open(import_file, 'w') as f:
                            for line in sample_maze:
                                f.write(line + '\n')
                        self.import_maze_from_text(import_file)
                    self.run_pathfinding()
                elif result == "load":
                    if not self.load_maze("saved_mazes/maze.json"):
                        self.random_maze()
                        self.save_maze()
                        self.load_maze()
                    self.run_pathfinding()
            
            self.menu.draw()
            self.clock.tick(FPS)
                        
    def run(self):
        self.run_menu()

if __name__ == "__main__":
    visualizer = PathfindingVisualizer()
    visualizer.run()