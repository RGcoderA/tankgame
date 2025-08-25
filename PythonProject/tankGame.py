import pygame
import sys
import math
import random

# Initialize Pygame and modules
pygame.init()
pygame.font.init()

# -------------------------------
# Constants & Configuration
# -------------------------------
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GRID_SIZE = 20
COLS = SCREEN_WIDTH // GRID_SIZE
ROWS = SCREEN_HEIGHT // GRID_SIZE
GRAVITY = 200
TANK_RADIUS = 15
TANK_HEALTH = 100
DEFAULT_ANGLE = 45
MIN_ANGLE = 0
MAX_ANGLE = 90
MIN_POWER = 10
MAX_POWER = 100
PROJECTILE_RADIUS = 5
VELOCITY_FACTOR = 5
EXPLOSION_RADIUS = GRID_SIZE * 2
WIND_MAX_FORCE = 150
WIND_CHANGE_TIME = 40

# Colors
COLOR_SKY = (135, 206, 235)
COLOR_GROUND = (139, 69, 19)
COLOR_DESTRUCTIBLE = (205, 133, 63)
COLOR_TANK1 = (0, 0, 255)
COLOR_TANK2 = (255, 0, 0)
COLOR_PROJECTILE = (0, 0, 0)
COLOR_UI = (255, 255, 255)


# -------------------------------
# Game Classes
# -------------------------------
class Tank:
    def __init__(self, x, y, color, facing=1):
        self.x = x
        self.y = y
        self.color = color
        self.facing = facing
        self.health = TANK_HEALTH
        self.angle = DEFAULT_ANGLE
        self.power = (MIN_POWER + MAX_POWER) // 2

    def draw(self, surface, offset=(0, 0)):
        dx, dy = offset
        pygame.draw.circle(surface, self.color, (int(self.x + dx), int(self.y + dy)), TANK_RADIUS)
        turret_length = 25
        rad = math.radians(self.angle)
        end_x = self.x + dx + self.facing * turret_length * math.cos(rad)
        end_y = self.y + dy - turret_length * math.sin(rad)
        pygame.draw.line(surface, COLOR_UI, (self.x + dx, self.y + dy), (end_x, end_y), 3)


class Projectile:
    def __init__(self, x, y, vx, vy):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.active = True

    def update(self, dt, wind_force):
        self.vy += GRAVITY * dt
        self.vx += wind_force * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface, offset=(0, 0)):
        if self.active:
            dx, dy = offset
            pygame.draw.circle(surface, COLOR_PROJECTILE, (int(self.x + dx), int(self.y + dy)), PROJECTILE_RADIUS)


class Terrain:
    def __init__(self):
        self.grid = [[0 for _ in range(COLS)] for _ in range(ROWS)]
        self.generate_terrain()

    def generate_terrain(self):
        for row in range(ROWS - 3, ROWS):
            for col in range(COLS):
                self.grid[row][col] = 1
        for row in range(ROWS - 5, ROWS - 3):
            for col in range(COLS):
                if random.random() < 0.5:
                    self.grid[row][col] = 2

    def draw(self, surface, offset=(0, 0)):
        dx, dy = offset
        for row in range(ROWS):
            for col in range(COLS):
                if self.grid[row][col] == 1:
                    color = COLOR_GROUND
                elif self.grid[row][col] == 2:
                    color = COLOR_DESTRUCTIBLE
                else:
                    continue
                rect = pygame.Rect(col * GRID_SIZE + dx, row * GRID_SIZE + dy, GRID_SIZE, GRID_SIZE)
                pygame.draw.rect(surface, color, rect)

    def destroy_terrain(self, center_x, center_y, radius):
        for row in range(ROWS):
            for col in range(COLS):
                cell_x = col * GRID_SIZE + GRID_SIZE / 2
                cell_y = row * GRID_SIZE + GRID_SIZE / 2
                if math.hypot(center_x - cell_x, center_y - cell_y) < radius:
                    if self.grid[row][col] == 2:
                        self.grid[row][col] = 0

    def is_solid_at(self, x, y):
        col = int(x // GRID_SIZE)
        row = int(y // GRID_SIZE)
        if 0 <= row < ROWS and 0 <= col < COLS:
            return self.grid[row][col] != 0
        return False


# -------------------------------
# Game Functions
# -------------------------------
def get_tank_start_position(terrain, x):
    col = int(x // GRID_SIZE)
    for row in range(ROWS - 1, -1, -1):
        if terrain.grid[row][col] != 0:
            return (x, row * GRID_SIZE - TANK_RADIUS)
    return (x, SCREEN_HEIGHT - TANK_RADIUS)


def draw_health_bar(surface, x, y, health, offset=(0, 0)):
    dx, dy = offset
    width = 100
    height = 10
    fill = (health / TANK_HEALTH) * width
    pygame.draw.rect(surface, (255, 0, 0), (x + dx, y + dy, width, height))
    pygame.draw.rect(surface, (0, 255, 0), (x + dx, y + dy, fill, height))


# -------------------------------
# Main Game
# -------------------------------
def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Tank Duel 2.0")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 20)

    terrain = Terrain()
    tank1_start = get_tank_start_position(terrain, 100)
    tank2_start = get_tank_start_position(terrain, SCREEN_WIDTH - 100)
    tank1 = Tank(*tank1_start, COLOR_TANK1, 1)
    tank2 = Tank(*tank2_start, COLOR_TANK2, -1)
    tanks = [tank1, tank2]

    active_tank_index = 0
    projectile = None
    game_over = False
    winner = None
    wind_force = 0
    wind_timer = 0
    turn_count = 0
    shake_duration = 0
    current_shake_offset = (0, 0)

    while True:
        dt = clock.tick(FPS) / 1000
        wind_timer -= dt
        if wind_timer <= 0:
            wind_force = random.uniform(-WIND_MAX_FORCE, WIND_MAX_FORCE)
            wind_timer = WIND_CHANGE_TIME

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and not game_over and not projectile:
                if event.key == pygame.K_SPACE:
                    active_tank = tanks[active_tank_index]
                    rad = math.radians(active_tank.angle)
                    vx = active_tank.facing * active_tank.power * VELOCITY_FACTOR * math.cos(rad)
                    vy = -active_tank.power * VELOCITY_FACTOR * math.sin(rad)
                    start_x = active_tank.x + active_tank.facing * 25 * math.cos(rad)
                    start_y = active_tank.y - 25 * math.sin(rad)
                    projectile = Projectile(start_x, start_y, vx, vy)

        # Game logic
        if not game_over and not projectile:
            keys = pygame.key.get_pressed()
            active_tank = tanks[active_tank_index]
            if keys[pygame.K_UP]: active_tank.angle += 90 * dt
            if keys[pygame.K_DOWN]: active_tank.angle -= 90 * dt
            if keys[pygame.K_RIGHT]: active_tank.power += 60 * dt
            if keys[pygame.K_LEFT]: active_tank.power -= 60 * dt
            active_tank.angle = max(MIN_ANGLE, min(MAX_ANGLE, active_tank.angle))
            active_tank.power = max(MIN_POWER, min(MAX_POWER, active_tank.power))

        if projectile:
            projectile.update(dt, wind_force)
            if projectile.x < 0 or projectile.x > SCREEN_WIDTH or projectile.y > SCREEN_HEIGHT:
                projectile = None
                active_tank_index = (active_tank_index + 1) % 2
                turn_count += 1
            else:
                hit_terrain = terrain.is_solid_at(projectile.x, projectile.y)
                hit_tank = None
                for tank in tanks:
                    if math.hypot(projectile.x - tank.x, projectile.y - tank.y) < TANK_RADIUS:
                        hit_tank = tank
                        break

                if hit_terrain or hit_tank:
                    terrain.destroy_terrain(projectile.x, projectile.y, EXPLOSION_RADIUS)
                    shake_duration = 5  # Shake for 5 frames
                    if hit_tank:
                        distance = math.hypot(projectile.x - hit_tank.x, projectile.y - hit_tank.y)
                        damage = 50 * (1 - distance / (EXPLOSION_RADIUS * 2))
                        hit_tank.health -= max(10, int(damage))
                    projectile = None
                    active_tank_index = (active_tank_index + 1) % 2
                    turn_count += 1
                    if turn_count % 5 == 0:
                        terrain.generate_terrain()

        # Update screen shake
        if shake_duration > 0:
            current_shake_offset = (
                random.randint(-5, 5),
                random.randint(-5, 5)
            )
            shake_duration -= 1
        else:
            current_shake_offset = (0, 0)

        # Check game over
        for tank in tanks:
            if tank.health <= 0:
                game_over = True
                winner = tanks[0] if tanks[1].health <= 0 else tanks[1]

        # Drawing
        screen.fill(COLOR_SKY)
        terrain.draw(screen, current_shake_offset)
        for tank in tanks:
            tank.draw(screen, current_shake_offset)
        if projectile:
            projectile.draw(screen, current_shake_offset)

        # Draw trajectory prediction
        if not projectile and not game_over:
            active_tank = tanks[active_tank_index]
            rad = math.radians(active_tank.angle)
            vx = active_tank.facing * active_tank.power * VELOCITY_FACTOR * math.cos(rad)
            vy = -active_tank.power * VELOCITY_FACTOR * math.sin(rad)
            x, y = active_tank.x + active_tank.facing * 25 * math.cos(rad), active_tank.y - 25 * math.sin(rad)
            for _ in range(50):
                x += vx * 0.1
                y += vy * 0.1
                vy += GRAVITY * 0.1
                vx += wind_force * 0.1
                pygame.draw.circle(screen, (100, 100, 100),
                                   (int(x + current_shake_offset[0]),
                                    int(y + current_shake_offset[1])), 2)

        # UI Elements
        draw_health_bar(screen, 10, 10, tanks[0].health, current_shake_offset)
        draw_health_bar(screen, SCREEN_WIDTH - 110, 10, tanks[1].health, current_shake_offset)
        wind_text = font.render(f"Wind: {wind_force:.1f}", True, COLOR_UI)
        screen.blit(wind_text, (SCREEN_WIDTH // 2 - 40 + current_shake_offset[0],
                                70 + current_shake_offset[1]))

        if game_over:
            over_text = font.render("GAME OVER", True, (255, 0, 0))
            winner_text = font.render(f"Winner: {'Tank 1' if winner == tanks[0] else 'Tank 2'}", True, (255, 0, 0))
            screen.blit(over_text, (SCREEN_WIDTH // 2 - 60 + current_shake_offset[0],
                                    SCREEN_HEIGHT // 2 - 20 + current_shake_offset[1]))
            screen.blit(winner_text, (SCREEN_WIDTH // 2 - 80 + current_shake_offset[0],
                                      SCREEN_HEIGHT // 2 + 10 + current_shake_offset[1]))

        pygame.display.flip()


if __name__ == "__main__":
    main()