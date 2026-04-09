"""
增强版贪吃蛇游戏 v2.0
- 新增音效系统
- 粒子特效
- 屏幕震动
- 统计面板
"""

import pygame
import random
import sys
import os
import json
import math
from collections import deque

# 初始化PyGame和混音器
pygame.init()
pygame.mixer.init()

# 游戏窗口尺寸
WIDTH, HEIGHT = 800, 600
GRID_SIZE = 20
GRID_WIDTH = WIDTH // GRID_SIZE
GRID_HEIGHT = HEIGHT // GRID_SIZE

# 颜色定义
BACKGROUND = (15, 15, 25)
GRID_LINES = (40, 40, 60)
SNAKE_COLOR = (0, 200, 100)
SNAKE_HEAD_COLOR = (0, 255, 150)
FOOD_COLOR = (255, 50, 50)
TEXT_COLOR = (255, 255, 255)
SCORE_COLOR = (255, 200, 100)
GOLD_COLOR = (255, 215, 0)
BLUE_COLOR = (50, 150, 255)
PURPLE_COLOR = (180, 100, 255)
PARTICLE_COLORS = [(255, 100, 100), (100, 255, 100), (100, 100, 255), (255, 255, 100)]

# 游戏速度配置
SPEED_OPTIONS = {
    "简单": 8,
    "普通": 12,
    "困难": 15,
    "专家": 20
}

# 道具效果持续时间(帧数)
POWERUP_DURATION = 300


class SoundManager:
    """音效管理器"""
    def __init__(self):
        self.enabled = True
        try:
            # 创建简单音效（使用系统蜂鸣频率生成）
            self.eat_sound = self._create_beep(600, 0.1)
            self.death_sound = self._create_beep(200, 0.3)
            self.powerup_sound = self._create_beep(800, 0.15)
            self.levelup_sound = self._create_beep(1000, 0.2)
        except:
            self.enabled = False
    
    def _create_beep(self, freq, duration):
        """创建简单的蜂鸣音效"""
        try:
            sample_rate = 22050
            n_samples = int(duration * sample_rate)
            buf = bytearray(n_samples * 2)
            for i in range(n_samples):
                t = i / sample_rate
                volume = 32767 * (1 - i / n_samples) * 0.3
                value = int(volume * math.sin(2 * math.pi * freq * t))
                buf[2*i] = value & 0xFF
                buf[2*i+1] = (value >> 8) & 0xFF
            sound = pygame.mixer.Sound(buffer=buf)
            return sound
        except:
            return None
    
    def play_eat(self):
        if self.enabled and self.eat_sound:
            self.eat_sound.play()
    
    def play_death(self):
        if self.enabled and self.death_sound:
            self.death_sound.play()
    
    def play_powerup(self):
        if self.enabled and self.powerup_sound:
            self.powerup_sound.play()
    
    def play_levelup(self):
        if self.enabled and self.levelup_sound:
            self.levelup_sound.play()


class ParticleSystem:
    """粒子效果系统"""
    def __init__(self):
        self.particles = []
    
    def emit(self, x, y, color, count=10):
        """发射粒子"""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 5)
            self.particles.append({
                'x': x,
                'y': y,
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed,
                'color': color or random.choice(PARTICLE_COLORS),
                'life': 30,
                'size': random.randint(3, 6)
            })
    
    def update(self):
        """更新粒子"""
        for p in self.particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['life'] -= 1
            p['size'] *= 0.95
            if p['life'] <= 0:
                self.particles.remove(p)
    
    def draw(self, screen):
        """绘制粒子"""
        for p in self.particles:
            alpha = int(255 * (p['life'] / 30))
            color = (*p['color'][:3], alpha)
            pygame.draw.circle(screen, p['color'], (int(p['x']), int(p['y'])), max(1, int(p['size'])))


class ScreenShake:
    """屏幕震动效果"""
    def __init__(self):
        self.intensity = 0
        self.offset_x = 0
        self.offset_y = 0
    
    def trigger(self, intensity):
        self.intensity = intensity
    
    def update(self):
        if self.intensity > 0:
            self.offset_x = random.randint(-self.intensity, self.intensity)
            self.offset_y = random.randint(-self.intensity, self.intensity)
            self.intensity *= 0.9
            if self.intensity < 0.5:
                self.intensity = 0
                self.offset_x = 0
                self.offset_y = 0
        else:
            self.offset_x = 0
            self.offset_y = 0


class GameState:
    """游戏状态管理"""
    def __init__(self):
        self.load_high_score()
        self.reset()
        self.start_time = None
        self.play_time = 0

    def load_high_score(self):
        self.high_score = 0
        try:
            if os.path.exists("high_score.json"):
                with open("high_score.json", "r") as f:
                    data = json.load(f)
                    self.high_score = data.get("high_score", 0)
        except:
            pass

    def save_high_score(self):
        try:
            with open("high_score.json", "w") as f:
                json.dump({"high_score": self.high_score}, f)
        except:
            pass

    def reset(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.difficulty = "普通"
        self.paused = False
        self.game_over = False
        self.game_won = False
        self.current_powerup = None
        self.powerup_timer = 0
        self.invincible = False
        self.start_time = pygame.time.get_ticks()

    def get_play_time(self):
        if self.start_time:
            elapsed = (pygame.time.get_ticks() - self.start_time) // 1000
            minutes = elapsed // 60
            seconds = elapsed % 60
            return f"{minutes:02d}:{seconds:02d}"
        return "00:00"


class Snake:
    def __init__(self):
        self.body = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = (1, 0)
        self.grow_flag = False
        self.length = 1
        self.speed_boost = False
        self.trail = deque(maxlen=10)

    def move(self):
        head_x, head_y = self.body[0]
        dx, dy = self.direction
        step = 2 if self.speed_boost else 1
        new_head = (head_x + dx * step, head_y + dy * step)
        new_head = (new_head[0] % GRID_WIDTH, new_head[1] % GRID_HEIGHT)
        
        # 添加轨迹
        self.trail.append(self.body[0].copy())
        
        self.body.insert(0, new_head)
        if not self.grow_flag:
            self.body.pop()
        else:
            self.grow_flag = False
            self.length += 1

    def change_direction(self, new_direction):
        if new_direction != (-self.direction[0], -self.direction[1]):
            self.direction = new_direction

    def grow(self):
        self.grow_flag = True

    def check_collision(self, invincible=False):
        head = self.body[0]
        if head in self.body[1:] and not invincible:
            return True
        return False

    def reset(self):
        self.body = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = (1, 0)
        self.grow_flag = False
        self.length = 1
        self.speed_boost = False
        self.trail.clear()


class Food:
    def __init__(self):
        self.position = (0, 0)
        self.type = "normal"
        self.color = FOOD_COLOR
        self.spawn()

    def spawn(self):
        self.position = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
        rand = random.random()
        if rand < 0.1:
            self.type = "gold"
            self.color = GOLD_COLOR
        elif rand < 0.2:
            self.type = "speed"
            self.color = BLUE_COLOR
        elif rand < 0.25:
            self.type = "invincible"
            self.color = PURPLE_COLOR
        else:
            self.type = "normal"
            self.color = FOOD_COLOR

    def draw(self, screen):
        x, y = self.position
        rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        
        # 发光效果
        glow_surface = pygame.Surface((GRID_SIZE + 8, GRID_SIZE + 8), pygame.SRCALPHA)
        glow_color = (*self.color, 50)
        pygame.draw.rect(glow_surface, glow_color, glow_surface.get_rect(), border_radius=8)
        screen.blit(glow_surface, (x * GRID_SIZE - 4, y * GRID_SIZE - 4))
        
        # 主食物
        pygame.draw.rect(screen, self.color, rect, border_radius=6)
        
        # 高光
        highlight = tuple(min(255, c + 50) for c in self.color)
        pygame.draw.rect(screen, highlight, (rect.x + 4, rect.y + 4, 6, 6), border_radius=3)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("贪吃蛇 v2.0 - 增强版")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        # 新增系统
        self.sound = SoundManager()
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        
        self.game_state = GameState()
        self.snake = Snake()
        self.food = Food()
        self.frame_count = 0
        
        self.show_difficulty_menu()

    def show_difficulty_menu(self):
        """显示难度选择菜单"""
        menu_running = True
        while menu_running:
            self.screen.fill(BACKGROUND)
            title = self.font.render("选择难度", True, TEXT_COLOR)
            self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 150))
            
            y_pos = 250
            for diff, speed in SPEED_OPTIONS.items():
                rect = pygame.Rect(WIDTH // 2 - 100, y_pos, 200, 50)
                mouse_pos = pygame.mouse.get_pos()
                hover = rect.collidepoint(mouse_pos)
                
                color = (60, 60, 80) if not hover else (80, 80, 100)
                pygame.draw.rect(self.screen, color, rect, border_radius=10)
                
                text = self.small_font.render(f"{diff} ({speed} FPS)", True, TEXT_COLOR)
                self.screen.blit(text, (rect.centerx - text.get_width() // 2, rect.centery - text.get_height() // 2))
                
                if hover and pygame.mouse.get_pressed()[0]:
                    self.game_state.difficulty = diff
                    self.clock.tick(1)
                    return
                
                y_pos += 70
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]:
                        keys = list(SPEED_OPTIONS.keys())
                        self.game_state.difficulty = keys[event.key - pygame.K_1]
                        return
            
            pygame.display.flip()
            self.clock.tick(30)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP or event.key == pygame.K_w:
                    self.snake.change_direction((0, -1))
                elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                    self.snake.change_direction((0, 1))
                elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                    self.snake.change_direction((-1, 0))
                elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                    self.snake.change_direction((1, 0))
                elif event.key == pygame.K_SPACE:
                    if self.game_state.game_over or self.game_state.game_won:
                        self.snake.reset()
                        self.food.spawn()
                        self.game_state.reset()
                        self.particles.particles.clear()
                elif event.key == pygame.K_p or event.key == pygame.K_ESCAPE:
                    self.game_state.paused = not self.game_state.paused

    def update(self):
        if self.game_state.paused or self.game_state.game_over or self.game_state.game_won:
            return

        self.frame_count += 1
        speed = SPEED_OPTIONS.get(self.game_state.difficulty, 12)
        
        if self.frame_count % (30 // speed) == 0:
            self.snake.move()
            
            # 检查碰撞
            if self.snake.check_collision(self.game_state.invincible):
                self.game_state.lives -= 1
                self.shake.trigger(15)
                self.sound.play_death()
                self.particles.emit(
                    self.snake.body[0][0] * GRID_SIZE + GRID_SIZE // 2,
                    self.snake.body[0][1] * GRID_SIZE + GRID_SIZE // 2,
                    (255, 50, 50),
                    30
                )
                if self.game_state.lives <= 0:
                    self.game_state.game_over = True
                    self.game_state.save_high_score()
                else:
                    self.snake.reset()
                    self.food.spawn()
                    self.game_state.current_powerup = None
            
            # 检查食物碰撞
            if self.snake.body[0] == self.food.position:
                self.snake.grow()
                self.game_state.score += 1 if self.food.type == "normal" else 5
                
                # 播放音效
                if self.food.type == "gold":
                    self.sound.play_powerup()
                    self.game_state.current_powerup = "speed_boost"
                    self.game_state.powerup_timer = POWERUP_DURATION
                    self.snake.speed_boost = True
                elif self.food.type == "invincible":
                    self.sound.play_powerup()
                    self.game_state.invincible = True
                    self.game_state.powerup_timer = POWERUP_DURATION
                else:
                    self.sound.play_eat()
                
                # 粒子效果
                self.particles.emit(
                    self.food.position[0] * GRID_SIZE + GRID_SIZE // 2,
                    self.food.position[1] * GRID_SIZE + GRID_SIZE // 2,
                    self.food.color,
                    15
                )
                
                self.food.spawn()
                
                # 更新最高分
                if self.game_state.score > self.game_state.high_score:
                    self.game_state.high_score = self.game_state.score
                
                # 升级
                if self.game_state.score > 0 and self.game_state.score % 10 == 0:
                    self.game_state.level = self.game_state.score // 10 + 1
                    self.sound.play_levelup()
            
            # 更新道具状态
            if self.game_state.powerup_timer > 0:
                self.game_state.powerup_timer -= 1
                if self.game_state.powerup_timer == 0:
                    self.game_state.invincible = False
                    self.snake.speed_boost = False
                    self.game_state.current_powerup = None
        
        # 更新粒子和震动
        self.particles.update()
        self.shake.update()

    def draw(self):
        # 应用屏幕震动
        surface = pygame.Surface((WIDTH, HEIGHT))
        surface.fill(BACKGROUND)
        
        # 绘制网格
        for x in range(0, WIDTH, GRID_SIZE):
            pygame.draw.line(surface, GRID_LINES, (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, GRID_SIZE):
            pygame.draw.line(surface, GRID_LINES, (0, y), (WIDTH, y))
        
        # 绘制食物
        self.food.draw(surface)
        
        # 绘制蛇轨迹
        for i, pos in enumerate(self.snake.trail):
            alpha = int(100 * (i / len(self.snake.trail)))
            trail_color = (SNAKE_COLOR[0], SNAKE_COLOR[1], SNAKE_COLOR[2], alpha)
            rect = pygame.Rect(pos[0] * GRID_SIZE + 2, pos[1] * GRID_SIZE + 2, GRID_SIZE - 4, GRID_SIZE - 4)
            pygame.draw.rect(surface, SNAKE_COLOR, rect, border_radius=4)
        
        # 绘制蛇
        for i, pos in enumerate(self.snake.body):
            color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            if self.game_state.invincible and i == 0:
                color = PURPLE_COLOR
            rect = pygame.Rect(pos[0] * GRID_SIZE + 1, pos[1] * GRID_SIZE + 1, GRID_SIZE - 2, GRID_SIZE - 2)
            pygame.draw.rect(surface, color, rect, border_radius=5)
            
            # 眼睛
            if i == 0:
                eye_size = 3
                dx, dy = self.snake.direction
                eye_offset = 5
                if dx == 1:
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx + 3, rect.centery - 4), eye_size)
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx + 3, rect.centery + 4), eye_size)
                elif dx == -1:
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx - 3, rect.centery - 4), eye_size)
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx - 3, rect.centery + 4), eye_size)
                elif dy == -1:
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx - 4, rect.centery - 3), eye_size)
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx + 4, rect.centery - 3), eye_size)
                else:
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx - 4, rect.centery + 3), eye_size)
                    pygame.draw.circle(surface, (255, 255, 255), (rect.centerx + 4, rect.centery + 3), eye_size)
        
        # 绘制粒子
        self.particles.draw(surface)
        
        # 绘制UI
        self.draw_ui(surface)
        
        # 应用震动偏移
        final_surface = pygame.Surface((WIDTH, HEIGHT))
        final_surface.blit(surface, (self.shake.offset_x, self.shake.offset_y))
        
        self.screen.blit(final_surface, (0, 0))
        pygame.display.flip()

    def draw_ui(self, surface):
        """绘制UI面板"""
        # 顶部信息栏背景
        pygame.draw.rect(surface, (20, 20, 35), (0, 0, WIDTH, 50))
        
        # 分数
        score_text = self.font.render(f"分数: {self.game_state.score}", True, SCORE_COLOR)
        surface.blit(score_text, (20, 12))
        
        # 最高分
        high_text = self.small_font.render(f"最高: {self.game_state.high_score}", True, TEXT_COLOR)
        surface.blit(high_text, (150, 16))
        
        # 生命
        lives_text = self.small_font.render(f"生命: {'❤' * self.game_state.lives}", True, (255, 100, 100))
        surface.blit(lives_text, (300, 16))
        
        # 等级
        level_text = self.small_font.render(f"等级: {self.game_state.level}", True, GOLD_COLOR)
        surface.blit(level_text, (420, 16))
        
        # 时长
        time_text = self.small_font.render(f"时间: {self.game_state.get_play_time()}", True, TEXT_COLOR)
        surface.blit(time_text, (520, 16))
        
        # 速度
        speed_text = self.small_font.render(f"速度: {self.game_state.difficulty}", True, BLUE_COLOR)
        surface.blit(speed_text, (650, 16))
        
        # 道具状态
        if self.game_state.current_powerup:
            powerup_text = self.small_font.render(f"道具: {self.game_state.current_powerup}", True, PURPLE_COLOR)
            surface.blit(powerup_text, (20, 55))
            # 道具倒计时条
            bar_width = 100
            bar_height = 4
            bar_x = 120
            bar_y = 65
            pygame.draw.rect(surface, (50, 50, 70), (bar_x, bar_y, bar_width, bar_height), border_radius=2)
            fill_width = int(bar_width * (self.game_state.powerup_timer / POWERUP_DURATION))
            pygame.draw.rect(surface, PURPLE_COLOR, (bar_x, bar_y, fill_width, bar_height), border_radius=2)
        
        # 游戏状态提示
        if self.game_state.paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            self.screen.blit(overlay, (0, 0))
            pause_text = self.font.render("游戏暂停 - 按 P 继续", True, TEXT_COLOR)
            self.screen.blit(pause_text, (WIDTH // 2 - pause_text.get_width() // 2, HEIGHT // 2))
        
        if self.game_state.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            game_over_text = self.font.render("游戏结束!", True, (255, 100, 100))
            self.screen.blit(game_over_text, (WIDTH // 2 - game_over_text.get_width() // 2, HEIGHT // 2 - 50))
            restart_text = self.small_font.render("按空格键重新开始", True, TEXT_COLOR)
            self.screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2))
        
        # 控制提示
        controls_text = self.small_font.render("↑↓←→/WASD移动 | P暂停 | 空格重新开始", True, (100, 100, 100))
        self.screen.blit(controls_text, (WIDTH // 2 - controls_text.get_width() // 2, HEIGHT - 30))

    def run(self):
        while True:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(60)


if __name__ == "__main__":
    game = Game()
    game.run()
