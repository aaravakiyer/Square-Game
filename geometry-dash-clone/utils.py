import random
import pygame

def generate_random_platforms(num_platforms, screen_width, min_height, max_height):
    platforms = []
    for _ in range(num_platforms):
        width = random.randint(50, 150)
        height = random.randint(min_height, max_height)
        x_position = random.randint(0, screen_width - width)
        y_position = random.randint(100, 400)  # Example range for vertical positioning
        platforms.append((x_position, y_position, width, height))
    return platforms

def check_collision(rect1, rect2):
    return rect1.colliderect(rect2)

def reset_game_state():
    # Reset game variables to their initial state
    pass

def load_image(file_path):
    return pygame.image.load(file_path).convert_alpha()