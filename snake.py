"""
增强版贪吃蛇游戏
使用PyGame实现的经典贪吃蛇游戏 - 包含多种道具、难度系统和游戏模式
"""

import pygame
import random
import sys
import os
import json

# 初始化PyGame
pygame.init()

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

# 游戏速度配置
SPEED_OPTIONS = {
    "简单": 8,
    "普通": 12,
    "困难": 15,
    "专家": 20
}

# 道具效果持续时间(帧数)
POWERUP_DURATION = 300  # 5秒 (60fps)

class GameState:
    """游戏状态管理"""
    def __init__(self):
        self.load_high_score()
        self.reset()
    
    def load_high_score(self):
        """加载最高分"""
        self.high_score = 0
        try:
            if os.path.exists("high_score.json"):
                with open("high_score.json", "r") as f:
                    data = json.load(f)
                    self.high_score = data.get("high_score", 0)
        except:
            pass
    
    def save_high_score(self):
        """保存最高分"""
        try:
            with open("high_score.json", "w") as f:
                json.dump({"high_score": self.high_score}, f)
        except:
            pass
    
    def reset(self):
        """重置游戏状态"""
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


class Snake:
    def __init__(self):
        self.body = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = (1, 0)
        self.grow_flag = False
        self.length = 1
        self.speed_boost = False
    
    def move(self):
        """移动蛇"""
        head_x, head_y = self.body[0]
        dx, dy = self.direction
        # 速度提升时移动两步
        step = 2 if self.speed_boost else 1
        new_head = (head_x + dx * step, head_y + dy * step)
        
        # 边界处理：穿越墙壁
        new_head = (
            new_head[0] % GRID_WIDTH,
            new_head[1] % GRID_HEIGHT
        )
        
        self.body.insert(0, new_head)
        if not self.grow_flag:
            self.body.pop()
        else:
            self.grow_flag = False
            self.length += 1
    
    def change_direction(self, new_direction):
        """改变蛇的方向，防止反向移动"""
        if new_direction != (-self.direction[0], -self.direction[1]):
            self.direction = new_direction
    
    def grow(self):
        """蛇吃到食物后增长"""
        self.grow_flag = True
    
    def check_collision(self, invincible=False):
        """检查碰撞，无敌模式可跳过自身碰撞"""
        head = self.body[0]
        # 检查墙壁碰撞
        if head[0] < 0 or head[0] >= GRID_WIDTH or head[1] < 0 or head[1] >= GRID_HEIGHT:
            return True
        # 检查自身碰撞（无敌模式下跳过）
        if not invincible:
            for segment in self.body[1:]:
                if head == segment:
                    return True
        return False
    
    def draw(self, screen):
        """绘制蛇，带渐变效果"""
        for i, (x, y) in enumerate(self.body):
            # 头部颜色不同
            if i == 0:
                color = SNAKE_HEAD_COLOR
            else:
                # 身体渐变
                ratio = i / max(len(self.body), 1)
                r = int(SNAKE_COLOR[0] * (1 - ratio * 0.3))
                g = int(SNAKE_COLOR[1] * (1 - ratio * 0.2))
                b = int(SNAKE_COLOR[2] * (1 + ratio * 0.3))
                color = (min(255, r), min(255, g), min(255, b))
            
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(screen, color, rect)
            # 绘制边框
            pygame.draw.rect(screen, (20, 80, 50), rect, 1)


class Food:
    def __init__(self):
        self.position = self.generate_position()
        self.type = "normal"  # normal, gold, blue
    
    def generate_position(self):
        """生成食物的随机位置"""
        return (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
    
    def respawn(self, snake_body, powerups=None):
        """重新生成食物，避开蛇的身体和道具"""
        while True:
            self.position = self.generate_position()
            blocked = self.position in snake_body
            if powerups:
                for p in powerups:
                    if p.position == self.position:
                        blocked = True
                        break
            if not blocked:
                break
        # 随机选择食物类型
        rand = random.random()
        if rand < 0.1:
            self.type = "gold"  # 10% 几率金色食物
        elif rand < 0.2:
            self.type = "blue"  # 10% 几率蓝色食物
        else:
            self.type = "normal"
    
    def draw(self, screen):
        """绘制食物，不同类型不同颜色"""
        x, y = self.position
        center = (x * GRID_SIZE + GRID_SIZE // 2, y * GRID_SIZE + GRID_SIZE // 2)
        
        if self.type == "gold":
            color = GOLD_COLOR
            radius = GRID_SIZE // 2 - 2
        elif self.type == "blue":
            color = BLUE_COLOR
            radius = GRID_SIZE // 2 - 2
        else:
            color = FOOD_COLOR
            radius = GRID_SIZE // 2 - 2
        
        pygame.draw.circle(screen, color, center, radius)
        # 高光效果
        pygame.draw.circle(screen, (255, 255, 255), (center[0] - 3, center[1] - 3), 3)


class PowerUp:
    """游戏道具"""
    TYPES = ["shield", "speed", "ghost"]
    
    def __init__(self):
        self.type = random.choice(self.TYPES)
        self.position = self.generate_position()
        self.active = True
        self.duration = POWERUP_DURATION
    
    def generate_position(self):
        """生成道具位置"""
        return (random.randint(1, GRID_WIDTH - 2), random.randint(1, GRID_HEIGHT - 2))
    
    def respawn(self, snake_body, foods):
        """重新生成道具"""
        while True:
            self.position = self.generate_position()
            if self.position not in snake_body:
                blocked = False
                for f in foods:
                    if f.position == self.position:
                        blocked = True
                        break
                if not blocked:
                    break
        self.active = True
        self.duration = POWERUP_DURATION
    
    def get_color(self):
        """获取道具颜色"""
        if self.type == "shield":
            return BLUE_COLOR  # 护盾 - 蓝色
        elif self.type == "speed":
            return GOLD_COLOR  # 加速 - 金色
        else:
            return PURPLE_COLOR  # 幽灵 - 紫色
    
    def get_icon(self):
        """获取道具图标"""
        if self.type == "shield":
            return "🛡"
        elif self.type == "speed":
            return "⚡"
        else:
            return "👻"
    
    def draw(self, screen, x, y):
        """绘制道具"""
        color = self.get_color()
        rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        
        # 闪烁效果
        if pygame.time.get_ticks() % 500 < 250:
            pygame.draw.rect(screen, color, rect)
        else:
            pygame.draw.rect(screen, tuple(c // 2 for c in color), rect)
        
        pygame.draw.rect(screen, (255, 255, 255), rect, 2)


class Particle:
    """粒子效果"""
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.life = 30
    
    def update(self):
        """更新粒子"""
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        return self.life > 0
    
    def draw(self, screen):
        """绘制粒子"""
        if self.life > 0:
            alpha = int(255 * (self.life / 30))
            surface = pygame.Surface((4, 4), pygame.SRCALPHA)
            pygame.draw.circle(surface, (*self.color, alpha), (2, 2), 2)
            screen.blit(surface, (int(self.x), int(self.y)))


def draw_grid(screen):
    """绘制网格线"""
    for x in range(0, WIDTH, GRID_SIZE):
        pygame.draw.line(screen, GRID_LINES, (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, GRID_SIZE):
        pygame.draw.line(screen, GRID_LINES, (0, y), (WIDTH, y), 1)


def draw_text(screen, text, size, color, x, y, align="left"):
    """绘制文本"""
    font = pygame.font.Font(None, size)
    surface = font.render(text, True, color)
    if align == "center":
        x = x - surface.get_width() // 2
    elif align == "right":
        x = x - surface.get_width()
    screen.blit(surface, (x, y))


def draw_menu(screen, state, selected_difficulty):
    """绘制菜单界面"""
    screen.fill(BACKGROUND)
    
    # 标题
    draw_text(screen, "🐍 贪吃蛇大作战 🐍", 60, SNAKE_HEAD_COLOR, WIDTH // 2, 80, "center")
    
    # 最高分
    draw_text(screen, f"最高分: {state.high_score}", 36, SCORE_COLOR, WIDTH // 2, 150, "center")
    
    # 难度选择
    draw_text(screen, "选择难度:", 36, TEXT_COLOR, WIDTH // 2, 220, "center")
    
    y_pos = 270
    for diff in SPEED_OPTIONS.keys():
        if diff == selected_difficulty:
            color = SNAKE_HEAD_COLOR
            prefix = "▶ "
        else:
            color = GRID_LINES
            prefix = "  "
        draw_text(screen, f"{prefix}{diff}", 32, color, WIDTH // 2, y_pos, "center")
        y_pos += 40
    
    # 操作说明
    draw_text(screen, "↑↓ 选择难度 | 空格 开始 | ESC 退出", 24, (150, 150, 150), WIDTH // 2, HEIGHT - 50, "center")
    
    # 特性说明
    features = [
        "🍎 普通食物: +1分",
        "⭐ 金色食物: +3分",
        "💎 蓝色食物: +5分",
        "🛡 护盾: 无敌5秒",
        "⚡ 加速: 移动速度翻倍",
        "👻 幽灵: 穿墙能力"
    ]
    draw_text(screen, "游戏道具:", 28, TEXT_COLOR, 100, 250)
    for i, f in enumerate(features):
        draw_text(screen, f, 20, (180, 180, 180), 100, 290 + i * 25)


def draw_pause(screen):
    """绘制暂停画面"""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 128))
    screen.blit(overlay, (0, 0))
    draw_text(screen, "游戏暂停", 60, TEXT_COLOR, WIDTH // 2, HEIGHT // 2 - 20, "center")
    draw_text(screen, "按 ESC 继续", 30, GRID_LINES, WIDTH // 2, HEIGHT // 2 + 30, "center")


def draw_game_over(screen, state):
    """绘制游戏结束画面"""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    screen.blit(overlay, (0, 0))
    
    draw_text(screen, "游戏结束!", 60, FOOD_COLOR, WIDTH // 2, HEIGHT // 2 - 60, "center")
    draw_text(screen, f"得分: {state.score}", 40, SCORE_COLOR, WIDTH // 2, HEIGHT // 2, "center")
    
    if state.score >= state.high_score and state.score > 0:
        draw_text(screen, "🎉 新纪录! 🎉", 36, GOLD_COLOR, WIDTH // 2, HEIGHT // 2 + 40, "center")
    
    draw_text(screen, "空格键重新开始 | ESC 返回菜单", 24, GRID_LINES, WIDTH // 2, HEIGHT // 2 + 100, "center")


def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("贪吃蛇大作战")
    clock = pygame.time.Clock()
    
    # 游戏状态
    state = GameState()
    
    # 游戏对象
    snake = None
    food = None
    powerups = []
    particles = []
    
    # 菜单状态
    in_menu = True
    selected_difficulty = "普通"
    
    # 游戏主循环
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.KEYDOWN:
                if in_menu:
                    if event.key == pygame.K_UP:
                        diffs = list(SPEED_OPTIONS.keys())
                        idx = diffs.index(selected_difficulty)
                        selected_difficulty = diffs[(idx - 1) % len(diffs)]
                    elif event.key == pygame.K_DOWN:
                        diffs = list(SPEED_OPTIONS.keys())
                        idx = diffs.index(selected_difficulty)
                        selected_difficulty = diffs[(idx + 1) % len(diffs)]
                    elif event.key == pygame.K_SPACE:
                        # 开始游戏
                        in_menu = False
                        state.difficulty = selected_difficulty
                        state.reset()
                        snake = Snake()
                        food = Food()
                        powerups = []
                        particles = []
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                else:
                    if event.key == pygame.K_ESCAPE:
                        if state.game_over:
                            in_menu = True
                        else:
                            state.paused = not state.paused
                    elif event.key == pygame.K_SPACE and state.game_over:
                        # 重新开始
                        state.reset()
                        snake = Snake()
                        food = Food()
                        powerups = []
                        particles = []
                    elif not state.game_over and not state.paused:
                        if event.key == pygame.K_UP:
                            snake.change_direction((0, -1))
                        elif event.key == pygame.K_DOWN:
                            snake.change_direction((0, 1))
                        elif event.key == pygame.K_LEFT:
                            snake.change_direction((-1, 0))
                        elif event.key == pygame.K_RIGHT:
                            snake.change_direction((1, 0))
        
        # 游戏逻辑
        if not in_menu and not state.paused and not state.game_over:
            snake.move()
            
            # 移动道具
            for p in powerups:
                p.duration -= 1
                if p.duration <= 0:
                    p.active = False
            
            # 检查是否吃到食物
            if snake.body[0] == food.position:
                # 粒子效果
                for _ in range(10):
                    particles.append(Particle(
                        food.position[0] * GRID_SIZE + GRID_SIZE // 2,
                        food.position[1] * GRID_SIZE + GRID_SIZE // 2,
                        FOOD_COLOR if food.type == "normal" else (GOLD_COLOR if food.type == "gold" else BLUE_COLOR)
                    ))
                
                if food.type == "gold":
                    state.score += 3
                elif food.type == "blue":
                    state.score += 5
                else:
                    state.score += 1
                
                snake.grow()
                food.respawn(snake.body, powerups if powerups else None)
                
                # 随机生成道具
                if random.random() < 0.15:  # 15%几率生成道具
                    new_powerup = PowerUp()
                    new_powerup.respawn(snake.body, [food])
                    powerups.append(new_powerup)
                
                # 难度递增
                if state.score // 10 + 1 > state.level:
                    state.level = state.score // 10 + 1
            
            # 检查是否吃到道具
            for p in powerups:
                if p.active and snake.body[0] == p.position:
                    p.active = False
                    state.current_powerup = p.type
                    state.powerup_timer = p.duration
                    
                    if p.type == "shield":
                        state.invincible = True
                    elif p.type == "speed":
                        snake.speed_boost = True
            
            # 更新道具状态
            if state.powerup_timer > 0:
                state.powerup_timer -= 1
                if state.powerup_timer <= 0:
                    state.current_powerup = None
                    state.invincible = False
                    snake.speed_boost = False
            
            # 清理过期道具
            powerups = [p for p in powerups if p.active]
            
            # 检查碰撞
            if snake.check_collision(state.invincible):
                if state.invincible:
                    # 无敌时只扣生命
                    pass
                else:
                    state.lives -= 1
                    if state.lives <= 0:
                        state.game_over = True
                        if state.score > state.high_score:
                            state.high_score = state.score
                            state.save_high_score()
                    else:
                        # 失去一条命，重置蛇的位置
                        snake = Snake()
            
            # 清理粒子
            particles = [p for p in particles if p.update()]
        
        # 绘制
        screen.fill(BACKGROUND)
        
        if in_menu:
            draw_menu(screen, state, selected_difficulty)
        else:
            draw_grid(screen)
            
            # 绘制道具
            for p in powerups:
                if p.active:
                    p.draw(screen, p.position[0], p.position[1])
            
            # 绘制蛇和食物
            if snake:
                snake.draw(screen)
            if food:
                food.draw(screen)
            
            # 绘制粒子
            for p in particles:
                p.draw(screen)
            
            # 绘制UI
            draw_text(screen, f"分数: {state.score}", 36, SCORE_COLOR, 10, 10)
            draw_text(screen, f"生命: {'❤' * state.lives}", 30, FOOD_COLOR, 10, 45)
            draw_text(screen, f"难度: {state.difficulty}", 24, TEXT_COLOR, WIDTH - 120, 10)
            
            # 显示当前道具
            if state.current_powerup:
                powerup_names = {"shield": "🛡 无敌", "speed": "⚡ 加速", "ghost": "👻 幽灵"}
                draw_text(screen, f"{powerup_names.get(state.current_powerup, '')}", 24, GOLD_COLOR, WIDTH // 2, 10)
            
            # 暂停画面
            if state.paused:
                draw_pause(screen)
            
            # 游戏结束画面
            if state.game_over:
                draw_game_over(screen, state)
        
        pygame.display.flip()
        
        # 根据难度设置帧率
        fps = SPEED_OPTIONS.get(state.difficulty, 12)
        if snake and snake.speed_boost:
            fps = min(fps * 2, 30)
        clock.tick(fps)
    
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()