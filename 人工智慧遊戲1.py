import pygame
import math

pygame.init()

WIDTH, HEIGHT = 1000, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snow Tower Defense")
clock = pygame.time.Clock()

WHITE = (240, 240, 240)
BLACK = (20, 20, 20)
DARK = (30, 30, 40)
SNOW = (215, 228, 238)
ROAD = (90, 95, 100)

RED = (220, 60, 60)
GREEN = (70, 200, 90)
BLUE = (70, 130, 230)
YELLOW = (240, 210, 60)
CYAN = (0, 220, 255)
PURPLE = (170, 90, 220)
ICE = (120, 220, 255)

font = pygame.font.SysFont("arial", 24, bold=True)
small_font = pygame.font.SysFont("arial", 16, bold=True)
big_font = pygame.font.SysFont("arial", 56, bold=True)

start_button = pygame.Rect(390, 500, 220, 60)
restart_button = pygame.Rect(390, 500, 220, 60)
pause_button = pygame.Rect(850, 20, 120, 45)

path_points = [
    (0, 280), (180, 280), (180, 120), (420, 120),
    (420, 420), (700, 420), (700, 200), (1000, 200)
]

TOWER_COST = {"normal": 100, "ice": 180}


class Enemy:
    def __init__(self, wave):
        self.x, self.y = path_points[0]
        self.radius = 18
        self.base_speed = 1.4 + wave * 0.5
        self.speed = self.base_speed
        self.max_hp = 50 + wave * 10
        self.hp = self.max_hp
        self.path_index = 0
        self.reward = 30 + wave * 2
        self.slow_timer = 0

    def update(self):
        self.speed = self.base_speed * 0.5 if self.slow_timer > 0 else self.base_speed
        self.slow_timer = max(0, self.slow_timer - 1)

        if self.path_index >= len(path_points) - 1:
            return

        tx, ty = path_points[self.path_index + 1]
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)

        if dist < self.speed:
            self.path_index += 1
        else:
            self.x += dx / dist * self.speed
            self.y += dy / dist * self.speed

    def reached_end(self):
        return self.path_index >= len(path_points) - 1

    def draw(self):
        color = ICE if self.slow_timer > 0 else PURPLE
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, BLACK, (int(self.x), int(self.y)), self.radius, 2)

        hp_ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(screen, BLACK, (self.x - 22, self.y - 30, 44, 6))
        pygame.draw.rect(screen, GREEN, (self.x - 22, self.y - 30, 44 * hp_ratio, 6))


class Tower:
    def __init__(self, x, y, tower_type="normal"):
        self.x = x
        self.y = y
        self.tower_type = tower_type
        self.angle = 180
        self.last_shot = 0

        if tower_type == "normal":
            self.range = 200
            self.damage = 32
            self.fire_rate = 420
            self.color = BLUE
            self.bullet_speed = 9
        else:
            self.range = 180
            self.damage = 18
            self.fire_rate = 620
            self.color = ICE
            self.bullet_speed = 8

    def rect(self):
        return pygame.Rect(self.x - 26, self.y - 26, 52, 52)

    def rotate_left(self):
        self.angle += 15

    def rotate_right(self):
        self.angle -= 15

    def update(self, bullets):
        now = pygame.time.get_ticks()
        if now - self.last_shot >= self.fire_rate:
            self.last_shot = now
            bullets.append(
                Bullet(
                    self.x, self.y, self.angle, self.damage,
                    self.tower_type, self.bullet_speed, self.range
                )
            )

    def draw(self, selected=False):
        pygame.draw.circle(screen, self.color, (self.x, self.y), 24)
        pygame.draw.circle(screen, WHITE, (self.x, self.y), 24, 3)

        rad = math.radians(self.angle)
        end_x = self.x + math.cos(rad) * 40
        end_y = self.y - math.sin(rad) * 40

        pygame.draw.line(screen, BLACK, (self.x, self.y), (end_x, end_y), 6)
        pygame.draw.line(screen, WHITE, (self.x, self.y), (end_x, end_y), 2)

        if selected:
            pygame.draw.circle(screen, YELLOW, (self.x, self.y), 30, 3)
            pygame.draw.circle(screen, self.color, (self.x, self.y), self.range, 1)
            screen.blit(small_font.render("← / → Rotate", True, BLACK), (self.x - 45, self.y + 34))


class Bullet:
    def __init__(self, x, y, angle, damage, bullet_type, speed, max_distance):
        self.x = x
        self.y = y
        self.start_x = x
        self.start_y = y
        self.radius = 5
        self.damage = damage
        self.speed = speed
        self.bullet_type = bullet_type
        self.max_distance = max_distance

        rad = math.radians(angle)
        self.dx = math.cos(rad)
        self.dy = -math.sin(rad)

    def update(self):
        self.x += self.dx * self.speed
        self.y += self.dy * self.speed

    def expired(self):
        traveled = math.hypot(self.x - self.start_x, self.y - self.start_y)
        return traveled > self.max_distance or self.x < 0 or self.x > WIDTH or self.y < 0 or self.y > HEIGHT

    def draw(self):
        color = ICE if self.bullet_type == "ice" else YELLOW
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)


def distance_to_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay

    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)

    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0, min(1, t))

    cx = ax + t * dx
    cy = ay + t * dy
    return math.hypot(px - cx, py - cy)


def is_on_path(x, y):
    for i in range(len(path_points) - 1):
        ax, ay = path_points[i]
        bx, by = path_points[i + 1]

        if distance_to_segment(x, y, ax, ay, bx, by) < 50:
            return True

    return False


def can_place_tower(x, y, towers):
    if is_on_path(x, y):
        return False

    if x < 35 or x > WIDTH - 35 or y < 35 or y > HEIGHT - 35:
        return False

    for tower in towers:
        if math.hypot(tower.x - x, tower.y - y) < 65:
            return False

    return True


def draw_background():
    screen.fill(SNOW)

    for i in range(len(path_points) - 1):
        pygame.draw.line(screen, ROAD, path_points[i], path_points[i + 1], 70)
        pygame.draw.line(screen, WHITE, path_points[i], path_points[i + 1], 3)

    tree_positions = [
        (90, 80), (220, 520), (820, 520), (900, 80),
        (550, 60), (70, 430), (930, 350), (560, 520)
    ]

    for x, y in tree_positions:
        pygame.draw.polygon(screen, (40, 110, 80), [(x, y - 30), (x - 22, y + 10), (x + 22, y + 10)])
        pygame.draw.polygon(screen, (30, 90, 70), [(x, y - 10), (x - 26, y + 25), (x + 26, y + 25)])
        pygame.draw.rect(screen, (100, 70, 40), (x - 5, y + 20, 10, 20))


def draw_menu():
    screen.fill(DARK)

    screen.blit(big_font.render("SNOW TOWER DEFENSE", True, CYAN), (180, 55))

    pygame.draw.rect(screen, BLACK, (220, 150, 560, 280))
    pygame.draw.rect(screen, WHITE, (220, 150, 560, 280), 2)

    screen.blit(font.render("GAME INTRODUCTION", True, YELLOW), (390, 180))

    instructions = [
        "Left Click : Place / Select Tower",
        "1 : Normal Tower    2 : Ice Tower",
        "Left / Right Arrow : Rotate tower direction",
        "Click PAUSE button : Pause / Continue",
        "SPACE : Start next wave",
        "Enemies become stronger each wave"
    ]

    for i, text in enumerate(instructions):
        screen.blit(small_font.render(text, True, WHITE), (285, 225 + i * 30))

    mouse = pygame.mouse.get_pos()
    color = (90, 220, 110) if start_button.collidepoint(mouse) else GREEN

    pygame.draw.rect(screen, color, start_button)
    pygame.draw.rect(screen, WHITE, start_button, 3)
    screen.blit(font.render("START GAME", True, BLACK), (425, 520))


def draw_pause_button(paused):
    color = YELLOW if paused else CYAN
    text = "RESUME" if paused else "PAUSE"

    pygame.draw.rect(screen, color, pause_button)
    pygame.draw.rect(screen, WHITE, pause_button, 3)
    screen.blit(small_font.render(text, True, BLACK), (pause_button.x + 30, pause_button.y + 13))


def draw_ui(data, selected_tower_type, selected_tower, paused):
    pygame.draw.rect(screen, BLACK, (10, 10, 330, 175))
    pygame.draw.rect(screen, WHITE, (10, 10, 330, 175), 2)

    screen.blit(font.render(f"MONEY: ${data['money']}", True, YELLOW), (25, 25))
    screen.blit(font.render(f"BASE HP: {data['hp']}", True, RED), (25, 60))
    screen.blit(font.render(f"WAVE: {data['wave']}", True, GREEN), (25, 95))

    tower_text = "NORMAL" if selected_tower_type == "normal" else "ICE"
    cost = TOWER_COST[selected_tower_type]
    screen.blit(small_font.render(f"Selected Tower: {tower_text} (${cost})", True, WHITE), (25, 130))

    if selected_tower:
        screen.blit(small_font.render(f"Tower Angle: {selected_tower.angle % 360} deg", True, CYAN), (25, 152))

    draw_pause_button(paused)


def draw_preview(towers, selected_tower_type):
    mx, my = pygame.mouse.get_pos()
    valid = can_place_tower(mx, my, towers)

    color = GREEN if valid else RED
    tower_range = 200 if selected_tower_type == "normal" else 180

    pygame.draw.circle(screen, color, (mx, my), 24, 3)
    pygame.draw.circle(screen, color, (mx, my), tower_range, 1)


def draw_game_over(wave):
    overlay = pygame.Surface((WIDTH, HEIGHT))
    overlay.set_alpha(220)
    overlay.fill(BLACK)
    screen.blit(overlay, (0, 0))

    screen.blit(big_font.render("GAME OVER", True, RED), (320, 140))
    screen.blit(font.render(f"FINAL WAVE: {wave}", True, WHITE), (410, 260))

    mouse = pygame.mouse.get_pos()
    color = (90, 220, 110) if restart_button.collidepoint(mouse) else GREEN

    pygame.draw.rect(screen, color, restart_button)
    pygame.draw.rect(screen, WHITE, restart_button, 3)
    screen.blit(font.render("RESTART", True, BLACK), (450, 520))


def reset_game():
    return {
        "money": 100,
        "hp": 20,
        "wave": 1,
        "towers": [],
        "enemies": [],
        "bullets": [],
        "spawn_timer": 0,
        "enemies_to_spawn": 0,
        "wave_active": False
    }


game_state = "menu"
data = reset_game()
selected_tower_type = "normal"
selected_tower = None
paused = False

running = True

while running:
    clock.tick(60)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if game_state == "menu":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if start_button.collidepoint(pygame.mouse.get_pos()):
                    data = reset_game()
                    selected_tower_type = "normal"
                    selected_tower = None
                    paused = False
                    game_state = "playing"

        elif game_state == "playing":

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    selected_tower_type = "normal"
                    selected_tower = None

                elif event.key == pygame.K_2:
                    selected_tower_type = "ice"
                    selected_tower = None

                elif event.key == pygame.K_LEFT:
                    if selected_tower:
                        selected_tower.rotate_left()

                elif event.key == pygame.K_RIGHT:
                    if selected_tower:
                        selected_tower.rotate_right()

                elif event.key == pygame.K_SPACE:
                    if not paused:
                        if len(data["enemies"]) == 0 and data["enemies_to_spawn"] == 0:
                            data["enemies_to_spawn"] = 3 + data["wave"]
                            data["wave_active"] = True

            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()

                if pause_button.collidepoint(mx, my):
                    paused = not paused
                    continue

                if not paused:
                    clicked_tower = None

                    for tower in data["towers"]:
                        if tower.rect().collidepoint(mx, my):
                            clicked_tower = tower
                            break

                    if clicked_tower:
                        selected_tower = clicked_tower
                    else:
                        cost = TOWER_COST[selected_tower_type]

                        if can_place_tower(mx, my, data["towers"]) and data["money"] >= cost:
                            data["towers"].append(Tower(mx, my, selected_tower_type))
                            data["money"] -= cost
                            selected_tower = None

        elif game_state == "game_over":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if restart_button.collidepoint(pygame.mouse.get_pos()):
                    data = reset_game()
                    selected_tower_type = "normal"
                    selected_tower = None
                    paused = False
                    game_state = "playing"

    if game_state == "menu":
        draw_menu()

    elif game_state == "playing":
        draw_background()

        if not paused:
            if data["enemies_to_spawn"] > 0:
                data["spawn_timer"] += 1

                if data["spawn_timer"] >= 42:
                    data["spawn_timer"] = 0
                    data["enemies"].append(Enemy(data["wave"]))
                    data["enemies_to_spawn"] -= 1

            for tower in data["towers"]:
                tower.update(data["bullets"])

            for bullet in data["bullets"][:]:
                bullet.update()

                if bullet.expired():
                    data["bullets"].remove(bullet)
                    continue

                for enemy in data["enemies"][:]:
                    dist = math.hypot(enemy.x - bullet.x, enemy.y - bullet.y)

                    if dist < enemy.radius + bullet.radius:
                        enemy.hp -= bullet.damage

                        if bullet.bullet_type == "ice":
                            enemy.slow_timer = 120

                        if bullet in data["bullets"]:
                            data["bullets"].remove(bullet)

                        if enemy.hp <= 0:
                            data["money"] += enemy.reward
                            data["enemies"].remove(enemy)

                        break

            for enemy in data["enemies"][:]:
                enemy.update()

                if enemy.reached_end():
                    data["hp"] -= 2
                    data["enemies"].remove(enemy)

            if data["wave_active"] and len(data["enemies"]) == 0 and data["enemies_to_spawn"] == 0:
                data["wave"] += 1
                data["wave_active"] = False

        for tower in data["towers"]:
            tower.draw(selected_tower == tower)

        for bullet in data["bullets"]:
            bullet.draw()

        for enemy in data["enemies"]:
            enemy.draw()

        if not paused:
            draw_preview(data["towers"], selected_tower_type)

        draw_ui(data, selected_tower_type, selected_tower, paused)

        if paused:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(130)
            overlay.fill(BLACK)
            screen.blit(overlay, (0, 0))
            draw_pause_button(paused)

            text = big_font.render("PAUSED", True, YELLOW)
            screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 240))

        if data["hp"] <= 0:
            game_state = "game_over"

    elif game_state == "game_over":
        draw_background()

        for tower in data["towers"]:
            tower.draw(False)

        draw_game_over(data["wave"])

    pygame.display.flip()

pygame.quit()
