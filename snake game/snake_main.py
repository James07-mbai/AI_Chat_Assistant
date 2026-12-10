## Snake game


import pygame
import sys
import random
from pathlib import Path
from pygame.locals import (
    QUIT, KEYDOWN, K_UP, K_DOWN, K_LEFT, K_RIGHT, K_RETURN,
    K_ESCAPE, K_q, K_r,
)

# ---------- Configuration ----------
WINDOW_SIZE = (640, 480)   # Width, Height
GRID_SIZE   = 20           # Each cell is 20x20 pixels
FPS         = 6            # Lower values make the snake move more slowly.
HIGH_SCORE_FILE = Path(__file__).with_name("snake_high_score.txt")

# Movement directions are grid offsets; Pygame's K_* names are keyboard keys.
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# Colors (R, G, B)
WHITE   = (255, 255, 255)
BLACK   = (   0,   0,   0)
GREEN   = (  0, 255,   0)
RED     = (255,   0,   0)
DARKGRAY= ( 40,  40,  40)
# ---------------------------------

class SnakeGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("Snake")
        self.clock = pygame.time.Clock()
        self.font  = pygame.font.SysFont("arial", 24)
        self.small_font = pygame.font.SysFont("arial", 16)
        self.high_score = self.load_high_score()

        self.reset_game()

    @staticmethod
    def load_high_score():
        try:
            return int(HIGH_SCORE_FILE.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return 0

    def save_high_score(self):
        HIGH_SCORE_FILE.write_text(str(self.high_score), encoding="utf-8")

    def reset_game(self):
        self.snake = [(WINDOW_SIZE[0] // 2,
                       WINDOW_SIZE[1] // 2)]  # list of (x, y) tuples
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.score = 0
        self.won = False
        self.game_over = False
        self.place_food()

    def place_food(self):
        occupied = set(self.snake)
        empty_cells = [
            (x, y)
            for x in range(0, WINDOW_SIZE[0], GRID_SIZE)
            for y in range(0, WINDOW_SIZE[1], GRID_SIZE)
            if (x, y) not in occupied
        ]
        if not empty_cells:
            self.won = True
            self.game_over = True
            return
        self.food = random.choice(empty_cells)

    def run(self):
        while True:
            self.clock.tick(FPS)
            self.handle_events()
            if not self.game_over:
                self.update()
                self.draw()
            else:
                self.draw_game_over()

    # --------- Event handling ----------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit(); sys.exit()
            elif event.type == KEYDOWN:
                if event.key in (K_ESCAPE, K_q):
                    pygame.quit()
                    sys.exit()
                elif event.key == K_r or (event.key == K_RETURN and self.game_over):
                    self.reset_game()
                elif event.key == K_UP and self.direction != DOWN and not self.game_over:
                    self.next_direction = UP
                elif event.key == K_DOWN and self.direction != UP and not self.game_over:
                    self.next_direction = DOWN
                elif event.key == K_LEFT and self.direction != RIGHT and not self.game_over:
                    self.next_direction = LEFT
                elif event.key == K_RIGHT and self.direction != LEFT and not self.game_over:
                    self.next_direction = RIGHT

    # --------- Game logic --------------
    def update(self):
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        delta_x, delta_y = self.direction
        head_x += delta_x * GRID_SIZE
        head_y += delta_y * GRID_SIZE

        # Hitting the edge ends the game instead of wrapping around.
        if not (0 <= head_x < WINDOW_SIZE[0] and 0 <= head_y < WINDOW_SIZE[1]):
            self.game_over = True
            return

        new_head = (head_x, head_y)
        # Check whether the snake hit itself.
        eating = new_head == self.food
        body = self.snake if eating else self.snake[:-1]
        if new_head in body:
            self.game_over = True
            return

        # Add new head
        self.snake.insert(0, new_head)

        # Check food
        if eating:
            self.score += 1
            if self.score > self.high_score:
                self.high_score = self.score
                self.save_high_score()
            self.place_food()
        else:
            # Remove tail if no food eaten
            self.snake.pop()

    # --------- Drawing ---------------
    def draw(self):
        self.screen.fill(BLACK)

        # Draw grid (optional, for visual reference)
        for x in range(0, WINDOW_SIZE[0], GRID_SIZE):
            pygame.draw.line(self.screen, DARKGRAY, (x, 0), (x, WINDOW_SIZE[1]))
        for y in range(0, WINDOW_SIZE[1], GRID_SIZE):
            pygame.draw.line(self.screen, DARKGRAY, (0, y), (WINDOW_SIZE[0], y))

        pygame.draw.rect(self.screen, WHITE, (0, 0, WINDOW_SIZE[0], WINDOW_SIZE[1]), 2)

        # Draw food
        pygame.draw.rect(self.screen, RED,
                         (*self.food, GRID_SIZE, GRID_SIZE))

        # Draw snake
        for segment in self.snake:
            pygame.draw.rect(self.screen, GREEN,
                             (*segment, GRID_SIZE, GRID_SIZE))

        # Draw score and controls
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (10, 10))
        best_surf = self.font.render(f"Best: {self.high_score}", True, WHITE)
        self.screen.blit(best_surf, (10, 38))
        controls_surf = self.small_font.render(
            "Arrows: move   R: restart   Esc or Q: exit", True, WHITE
        )
        controls_rect = controls_surf.get_rect(
            midbottom=(WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] - 6)
        )
        self.screen.blit(controls_surf, controls_rect)

        pygame.display.flip()

    def draw_game_over(self):
        self.screen.fill(BLACK)
        message = "You win! Press R to restart" if self.won else "Game Over! Press R to restart"
        over_surf = self.font.render(message, True, WHITE)
        over_rect = over_surf.get_rect(center=(WINDOW_SIZE[0] // 2,
                                               WINDOW_SIZE[1] // 2))
        self.screen.blit(over_surf, over_rect)
        best_surf = self.font.render(f"Best score: {self.high_score}", True, WHITE)
        best_rect = best_surf.get_rect(center=(WINDOW_SIZE[0] // 2,
                                               WINDOW_SIZE[1] // 2 + 40))
        self.screen.blit(best_surf, best_rect)
        pygame.display.flip()


if __name__ == "__main__":
    game = SnakeGame()
    game.run()


