import pygame

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 32
        self.height = 32
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.velocity_y = 0
        self.gravity = 0.8
        self.jump_strength = 15
        self.on_ground = False
        self.jump_buffer = 0
        self.flipped = False

    def update(self):
        if self.flipped:
            if not self.on_ground:
                self.velocity_y -= self.gravity
        else:
            if not self.on_ground:
                self.velocity_y += self.gravity

        self.y += self.velocity_y
        self.rect.x = self.x
        self.rect.y = self.y

        if self.jump_buffer > 0:
            self.jump_buffer -= 1

        if self.on_ground and self.jump_buffer > 0:
            self.velocity_y = self.jump_strength if self.flipped else -self.jump_strength
            self.on_ground = False
            self.jump_buffer = 0

    def jump(self):
        if self.on_ground:
            self.velocity_y = self.jump_strength if self.flipped else -self.jump_strength
            self.on_ground = False
        else:
            self.jump_buffer = 10

    def get_position(self):
        return self.x, self.y

    def set_position(self, x, y):
        self.x = x
        self.y = y
        self.rect.x = x
        self.rect.y = y

    def draw(self, screen, camera_x):
        color = (255, 100, 0) if self.flipped else (255, 255, 0)
        pygame.draw.rect(screen, color, pygame.Rect(
            self.x - camera_x,
            self.y,
            self.width,
            self.height
        ))

    def draw_scaled(self, screen, camera_x, scale):
        p_color = (255, 100, 0) if self.flipped else (255, 255, 0)
        pygame.draw.rect(screen, p_color, (
            (self.x - camera_x) / scale,
            self.y / scale,
            self.width / scale,
            self.height / scale
        ))