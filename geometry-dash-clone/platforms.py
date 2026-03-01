import pygame
import random

class Platform:
    def __init__(self, x, y, width, height, is_fake=None, is_underworld=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.is_underworld = is_underworld
        
        # 30% chance of being fake if not specified
        if is_fake is None:
            self.is_fake = random.random() < 0.3
        else:
            self.is_fake = is_fake
            
        if is_underworld:
            self.color = (180, 100, 255) # Magenta/Light Purple
        else:
            self.color = (50, 180, 50)
        
        # Optimization: Pre-create surface
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)
        if self.is_fake:
            temp_color = list(self.color) + [120] # Increased alpha
            self.surface.fill(temp_color)
        else:
            self.surface.fill(self.color)
            
        # Add border for underworld platforms
        if is_underworld:
            pygame.draw.rect(self.surface, (220, 180, 255), (0, 0, width, height), 2)
    
    def draw(self, screen, camera_x):
        screen.blit(self.surface, (self.rect.x - camera_x, self.rect.y))

    def draw_scaled(self, screen, camera_x, scale):
        scaled_w = self.rect.width // scale
        scaled_h = self.rect.height // scale
        scaled_x = (self.rect.x - camera_x) // scale
        scaled_y = self.rect.y // scale
        
        # Scale the surface on the fly for the virtual screen
        scaled_surf = pygame.transform.scale(self.surface, (scaled_w, scaled_h))
        screen.blit(scaled_surf, (scaled_x, scaled_y))


