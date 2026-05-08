import pygame
import sys
import random
import os

# --- Функция для работы путей внутри .exe ---
def resource_path(relative_path):
    """ Получает абсолютный путь к ресурсу, работает для обычной папки и для PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Константы ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
GRID_SIZE = 64
COLS = SCREEN_WIDTH // GRID_SIZE
ROWS = SCREEN_HEIGHT // GRID_SIZE
MOVE_SPEED = 6 

COLOR_GRID = (255, 255, 255, 20)
COLOR_TEXT = (240, 240, 240)
COLOR_MOVE = (0, 255, 100, 60)
COLOR_ATTACK = (255, 50, 50, 80)
COLOR_SPELL = (100, 200, 255)

def load_sprite(path, color_fallback):
    try:
        image = pygame.image.load(resource_path(path)).convert_alpha()
        return pygame.transform.scale(image, (GRID_SIZE, GRID_SIZE))
    except (pygame.error, FileNotFoundError):
        surf = pygame.Surface((GRID_SIZE, GRID_SIZE))
        surf.fill(color_fallback)
        return surf

class Unit:
    def __init__(self, name, x, y, sprite_path, color, hp, side, u_type="warrior"):
        self.name = name
        self.grid_x = x
        self.grid_y = y
        self.pixel_x = x * GRID_SIZE
        self.pixel_y = y * GRID_SIZE
        self.image = load_sprite(sprite_path, color)
        self.max_hp = hp
        self.hp = hp
        self.side = side
        self.u_type = u_type
        
        self.move_range = 2 if u_type == "mage" else 3
        self.attack_range = 4 if u_type == "mage" else 1
        self.damage = 35 if u_type == "mage" else 25

    def update_animation(self):
        target_x = self.grid_x * GRID_SIZE
        target_y = self.grid_y * GRID_SIZE
        
        if self.pixel_x < target_x:
            self.pixel_x = min(target_x, self.pixel_x + MOVE_SPEED)
        elif self.pixel_x > target_x:
            self.pixel_x = max(target_x, self.pixel_x - MOVE_SPEED)
            
        if self.pixel_y < target_y:
            self.pixel_y = min(target_y, self.pixel_y + MOVE_SPEED)
        elif self.pixel_y > target_y:
            self.pixel_y = max(target_y, self.pixel_y - MOVE_SPEED)

    def is_moving(self):
        return abs(self.pixel_x - self.grid_x * GRID_SIZE) > 2 or abs(self.pixel_y - self.grid_y * GRID_SIZE) > 2

    def draw(self, screen, font):
        pos = (self.pixel_x, self.pixel_y)
        screen.blit(self.image, pos)
        bar_width = GRID_SIZE - 10
        hp_ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(screen, (40, 40, 40), (pos[0]+5, pos[1], bar_width, 6))
        pygame.draw.rect(screen, (0, 255, 150), (pos[0]+5, pos[1], bar_width * hp_ratio, 6))
        name_tag = font.render(self.name, True, COLOR_TEXT)
        screen.blit(name_tag, (pos[0]+5, pos[1]-18))

class BattleGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("For the alliance")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Verdana", 14)
        self.ui_font = pygame.font.SysFont("Verdana", 22, bold=True)
        
        try:
            self.bg_img = pygame.image.load(resource_path("background.png")).convert()
            self.bg_img = pygame.transform.scale(self.bg_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
        except (pygame.error, FileNotFoundError):
            self.bg_img = None
            
        self.tree_img = load_sprite("tree.png", (34, 139, 34))
        self.stone_img = load_sprite("stone.png", (128, 128, 128))
        
        self.level = 1
        self.reset_level()

    def reset_level(self):
        self.heroes = [
            Unit("Arthur", 1, 4, "hero.png", (50, 150, 255), 100, 'player', "warrior"),
            Unit("Merlin", 1, 2, "hero.png", (180, 100, 255), 70, 'player', "mage")
        ]
        self.enemies = []
        for i in range(self.level + 1):
            ex, ey = random.randint(8, 11), random.randint(1, 7)
            self.enemies.append(Unit(f"Orc {i+1}", ex, ey, "enemy.png", (255, 80, 80), 60 + (self.level * 10), 'enemy'))
        
        self.units = self.heroes + self.enemies
        self.obstacles = {}
        for _ in range(12 + self.level * 2):
            ox, oy = random.randint(0, COLS-1), random.randint(0, ROWS-1)
            occupied = [(u.grid_x, u.grid_y) for u in self.units]
            if (ox, oy) not in occupied and (ox, oy) not in self.obstacles:
                self.obstacles[(ox, oy)] = random.choice(["tree", "stone"])

        self.current_idx = 0
        self.ai_timer = 0
        self.spell_effect = None
        self.message = f"УРОВЕНЬ {self.level}"

    def next_turn(self):
        self.units = [u for u in self.units if u.hp > 0]
        self.heroes = [u for u in self.heroes if u.hp > 0]
        self.enemies = [u for u in self.enemies if u.hp > 0]
        if not self.enemies:
            self.message = "ПОБЕДА! Нажми ENTER для следующего уровня"
            return
        self.current_idx = (self.current_idx + 1) % len(self.units)
        self.ai_timer = pygame.time.get_ticks()

    def update(self):
        for u in self.units:
            u.update_animation()
        if self.current_unit.is_moving() or not self.enemies:
            return
        if self.current_unit.side == 'enemy':
            if pygame.time.get_ticks() - self.ai_timer > 700:
                self.enemy_ai_logic()

    def enemy_ai_logic(self):
        u = self.current_unit
        target = min(self.heroes, key=lambda h: abs(h.grid_x - u.grid_x) + abs(h.grid_y - u.grid_y), default=None)
        if not target:
            return
        dist = abs(target.grid_x - u.grid_x) + abs(target.grid_y - u.grid_y)
        if dist <= u.attack_range:
            target.hp -= u.damage
            self.message = f"{u.name} атакует {target.name}!"
            self.next_turn()
        else:
            dx = 1 if target.grid_x > u.grid_x else -1 if target.grid_x < u.grid_x else 0
            dy = 1 if target.grid_y > u.grid_y else -1 if target.grid_y < u.grid_y else 0
            new_x, new_y = u.grid_x + dx, u.grid_y
            if (new_x, new_y) not in self.obstacles and not any(un.grid_x == new_x and un.grid_y == new_y for un in self.units):
                u.grid_x = new_x
            else:
                new_x, new_y = u.grid_x, u.grid_y + dy
                if (new_x, new_y) not in self.obstacles and not any(un.grid_x == new_x and un.grid_y == new_y for un in self.units):
                    u.grid_y = new_y
            self.next_turn()

    @property
    def current_unit(self):
        if self.current_idx >= len(self.units):
            self.current_idx = 0
        return self.units[self.current_idx]

    def handle_click(self, gx, gy):
        if self.current_unit.side != 'player' or self.current_unit.is_moving() or not self.enemies:
            return
        u = self.current_unit
        target = next((unit for unit in self.units if unit.grid_x == gx and unit.grid_y == gy), None)
        dist = abs(gx - u.grid_x) + abs(gy - u.grid_y)
        if target and target.side == 'enemy' and dist <= u.attack_range:
            target.hp -= u.damage
            if u.u_type == "mage":
                self.spell_effect = ((u.pixel_x+32, u.pixel_y+32), (target.pixel_x+32, target.pixel_y+32))
            self.message = f"{u.name} нанес урон!"
            self.next_turn()
        elif not target and dist <= u.move_range and (gx, gy) not in self.obstacles:
            u.grid_x, u.grid_y = gx, gy
            self.next_turn()

    def draw(self):
        if self.bg_img:
            self.screen.blit(self.bg_img, (0, 0))
        else:
            self.screen.fill((20, 40, 20))
            
        for i in range(0, SCREEN_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, (255, 255, 255, 10), (i, 0), (i, SCREEN_HEIGHT))
        for i in range(0, SCREEN_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, (255, 255, 255, 10), (0, i), (SCREEN_WIDTH, i))
            
        for (ox, oy), o_type in self.obstacles.items():
            img = self.tree_img if o_type == "tree" else self.stone_img
            self.screen.blit(img, (ox * GRID_SIZE, oy * GRID_SIZE))
            
        if self.current_unit.side == 'player' and not self.current_unit.is_moving() and self.enemies:
            u = self.current_unit
            overlay = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
            for dx in range(-u.attack_range, u.attack_range + 1):
                for dy in range(-u.attack_range, u.attack_range + 1):
                    dist = abs(dx) + abs(dy)
                    nx, ny = u.grid_x + dx, u.grid_y + dy
                    if 0 <= nx < COLS and 0 <= ny < ROWS:
                        if (nx, ny) in self.obstacles:
                            continue
                        if dist <= u.attack_range:
                            overlay.fill(COLOR_ATTACK)
                            self.screen.blit(overlay, (nx * GRID_SIZE, ny * GRID_SIZE))
                        elif dist <= u.move_range:
                            overlay.fill(COLOR_MOVE)
                            self.screen.blit(overlay, (nx * GRID_SIZE, ny * GRID_SIZE))
                            
        for u in self.units:
            u.draw(self.screen, self.font)
            
        if self.spell_effect:
            pygame.draw.line(self.screen, COLOR_SPELL, self.spell_effect[0], self.spell_effect[1], 4)
            self.spell_effect = None
            
        msg_surf = self.ui_font.render(self.message, True, (255, 220, 100))
        self.screen.blit(msg_surf, (20, SCREEN_HEIGHT - 45))
        pygame.display.flip()

    def run(self):
        while True:
            self.clock.tick(60)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_click(event.pos[0]//GRID_SIZE, event.pos[1]//GRID_SIZE)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN and not self.enemies:
                        self.level += 1
                        self.reset_level()
            self.update()
            self.draw()

if __name__ == "__main__":
    BattleGame().run()