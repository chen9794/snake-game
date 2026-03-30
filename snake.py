"""
Python贪吃蛇游戏
使用PyGame实现的经典贪吃蛇游戏
"""

import pygame
import random
import sys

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

# 游戏速度
FPS = 10

class Snake:
    def __init__(self):
        self.body = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = (1, 0)  # 向右移动
        self.grow_flag = False
        
    def move(self):
        """移动蛇"""
        head_x, head_y = self.body[0]
        dx, dy = self.direction
        
        new_head = (head_x + dx, head_y + dy)
        self.body.insert(0, new_head)
        
        if not self.grow_flag:
            self.body.pop()
        else:
            self.grow_flag = False
            
    def change_direction(self, new_direction):
        """改变蛇的方向"""
        if new_direction != (-self.direction[0], -self.direction[1]):
            self.direction = new_direction
            
    def grow(self):
        """蛇吃到食物后增长"""
        self.grow_flag = True
        
    def check_collision(self):
        """检查碰撞"""
        head = self.body[0]
        
        # 检查墙壁碰撞
        if head[0] < 0 or head[0] >= GRID_WIDTH or head[1] < 0 or head[1] >= GRID_HEIGHT:
            return True
            
        # 检查自身碰撞
        for segment in self.body[1:]:
            if head == segment:
                return True
                
        return False
        
    def draw(self, screen):
        """绘制蛇"""
        for i, (x, y) in enumerate(self.body):
            color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            pygame.draw.rect(screen, color, (x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE))

class Food:
    def __init__(self):
        self.position = self.generate_position()
        
    def generate_position(self):
        """生成食物的随机位置"""
        return (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
        
    def respawn(self, snake_body):
        """重新生成食物，避开蛇的身体"""
        while True:
            self.position = self.generate_position()
            if self.position not in snake_body:
                break
        
    def draw(self, screen):
        """绘制食物"""
        x, y = self.position
        pygame.draw.rect(screen, FOOD_COLOR, (x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE))

def draw_grid(screen):
    """绘制网格线"""
    for x in range(0, WIDTH, GRID_SIZE):
        pygame.draw.line(screen, GRID_LINES, (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, GRID_SIZE):
        pygame.draw.line(screen, GRID_LINES, (0, y), (WIDTH, y), 1)

def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("贪吃蛇游戏")
    clock = pygame.time.Clock()
    
    snake = Snake()
    food = Food()
    score = 0
    game_over = False
    font = pygame.font.Font(None, 36)
    small_font = pygame.font.Font(None, -24)
    
    # 检查食物位置是否在蛇身上
    if food.position in snake.body:
        food.respawn(snake.body)
    
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
            if event.type == pygame.KEYDOWN:
                if not game_over:
                    if event.key == pygame.K_UP:
                        snake.change_direction((0, -1))
                    elif event.key == pygame.K_DOWN:
                        snake.change_direction((0, 1))
                    elif event.key == pygame.K_LEFT:
                        snake.change_direction((-1, 0))
                    elif event.key == pygame.K_RIGHT:
                        snake.change_direction((1, 0))
                else:
                    # 游戏结束后按空格键重新开始
                    if event.key == pygame.K_SPACE:
                        snake = Snake()
                        food = Food()
                        score = 0
                        game_over = False
                        if food.position in snake.body:
                            food.respawn(snake.body)
        
        if not game_over:
            snake.move()
            
            # 检查是否吃到食物
            if snake.body[0] == food.position:
                snake.grow()
                score += 1
                food.respawn(snake.body)
                
            # 检查碰撞
            if snake.check_collision():
                game_over = True
        
        # 绘制背景
        screen.fill(BACKGROUND)
        draw_grid(screen)
        
        # 绘制蛇和食物
        snake.draw(screen)
        food.draw(screen)
        
        # 绘制分数
        score_text = font.render(f"分数: {score}", True, SCORE_COLOR)
        screen.blit(score_text, (10, 10))
        
        # 绘制控制提示
        controls_text = small_font.render("控制: ↑ ↓ ← → | 重新开始: 空格键", True, TEXT_COLOR)
        screen.blit(controls_text, (10, HEIGHT - 30))
        
        if game_over:
            # 绘制游戏结束信息
            game_over_text = font.render("游戏结束!", True, (255, 50, 50))
            restart_text = small_font.render("按空格键重新开始", True, TEXT_COLOR)
            screen.blit(game_over_text, (WIDTH // 2 - game_over_text.get_width() // 2, HEIGHT // 2 - 30))
            screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2))
            
        pygame.display.flip()
        clock.tick(FPS)

if __name__ == "__main__":
    main()