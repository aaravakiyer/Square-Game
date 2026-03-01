import pygame
import random
import asyncio
from player import Player
from platforms import Platform
from underworld import Underworld

SURFACE_GROUND_Y = 500
UNDERWORLD_CEILING_Y = 100

class Game:
    def __init__(self):
        pygame.init()
        self.width = 800
        self.height = 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Beneath the Surface")
        self.clock = pygame.time.Clock()
        self.running = True
        self.player = Player(100, SURFACE_GROUND_Y - 32)
        self.platforms = []
        self.underworld_platforms = []
        self.underworld = Underworld()
        self.points = 0
        self.in_underworld = False
        self.camera_x = 0
        self.spawn_timer = 0
        self.game_started = False
        self.underworld_cooldown = 0
        self.death_line_hit = False
        self.ground = Platform(0, SURFACE_GROUND_Y, 5000, 20, is_fake=False)
        self.spawn_platforms()
        
        # Speed dynamics
        self.move_speed = 5
        self.underworld_entries = 0
        self.speed_mode_text = ""
        
        # Optimization: Pre-load fonts
        self.font_small = pygame.font.Font(None, 36)
        self.font_large = pygame.font.Font(None, 48)
        self.font_huge = pygame.font.Font(None, 64)

        # Pixelation Setup
        self.pixel_scale = 4
        self.v_width = self.width // self.pixel_scale
        self.v_height = self.height // self.pixel_scale
        self.virtual_screen = pygame.Surface((self.v_width, self.v_height))

        # Background Elements
        self.bird_timer = 0
        self.birds = [{'x': random.randint(0, self.v_width), 'y': random.randint(10, 50), 'speed': random.uniform(0.1, 0.3)} for _ in range(3)]
        
        # Mountains in groups of three (horizontally separated)
        self.mountains = []
        for g in range(4): # 4 distinct groups
            group_start_x = g * 400
            for i in range(3):
                self.mountains.append({
                    'x': group_start_x + i * 40, # Horizontal spacing within group
                    'y': self.v_height - 60 + random.randint(-15, 5), 
                    'w': 70 + random.randint(-10, 10), 
                    'h': 40 + random.randint(-5, 15)
                })
        
        self.volcanoes = [{'x': i * 200, 'y': self.v_height - 70, 'w': 120, 'h': 60} for i in range(8)]
        
        # Load pixel art dinosaur
        try:
            self.dino_img = pygame.image.load("assets/images/dino.png").convert_alpha()
            # Set colorkey to remove white background (if any) or handle transparency
            self.dino_img.set_colorkey((255, 255, 255))
            # Scale it to fit the virtual screen (pixelated)
            self.dino_img = pygame.transform.scale(self.dino_img, (32, 32))
        except:
            self.dino_img = None

    def reset(self):
        self.player = Player(100, SURFACE_GROUND_Y - 32)
        self.platforms = []
        self.underworld_platforms = []
        self.points = 0
        self.in_underworld = False
        self.camera_x = 0
        self.spawn_timer = 0
        self.game_started = False
        self.underworld_cooldown = 0
        self.death_line_hit = False
        self.ground = Platform(0, SURFACE_GROUND_Y, 5000, 20, is_fake=False)
        self.spawn_platforms()
        self.move_speed = 5
        self.underworld_entries = 0
        self.speed_mode_text = ""

    def spawn_platforms(self):
        for i in range(8):
            width = random.randint(100, 160)
            x = 600 + (i * 220)
            y = random.randint(340, 460)
            self.platforms.append(Platform(x, y, width, 20))

    def spawn_new_platform(self):
        width = random.randint(100, 160)
        # Ensure x is far enough from the last platform to avoid vertical overlap
        last_x = self.platforms[-1].rect.right if self.platforms else self.player.x
        x = last_x + random.randint(150, 250)
        y = random.randint(340, 460)
        self.platforms.append(Platform(x, y, width, 20))

    def spawn_return_platforms(self):
        # Spawn a bunch of platforms right where player returns so they dont die
        # Ensure they don't overlap vertically
        last_x = self.player.x
        for i in range(6):
            width = random.randint(100, 160)
            x = last_x + (i * (160 + 100)) # width max + buffer
            y = random.randint(340, 460)
            self.platforms.append(Platform(x, y, width, 20, is_fake=False))

    def spawn_underworld_platform(self):
        width = random.randint(100, 160)
        last_x = self.underworld_platforms[-1].rect.right if self.underworld_platforms else self.player.x
        x = last_x + random.randint(150, 250)
        y = random.randint(UNDERWORLD_CEILING_Y + 50, UNDERWORLD_CEILING_Y + 250)
        p = Platform(x, y, width, 20, is_underworld=True)
        self.underworld_platforms.append(p)

    def setup_underworld(self):
        self.underworld_platforms = []
        # No large ceiling; place platforms near 'top' of screen (Y=100-200)
        last_x = self.player.x - 50
        # First platform is guaranteed and longer to ensure landing
        self.underworld_platforms.append(Platform(last_x, UNDERWORLD_CEILING_Y + 150, 400, 20, is_fake=False, is_underworld=True))
        
        last_x += 400
        for i in range(7):
            width = random.randint(120, 180)
            x = last_x + random.randint(100, 200)
            y = random.randint(UNDERWORLD_CEILING_Y + 100, UNDERWORLD_CEILING_Y + 250)
            p = Platform(x, y, width, 20, is_underworld=True)
            self.underworld_platforms.append(p)
            last_x = x + width

    def handle_collisions(self):
        self.player.on_ground = False

        # Death conditions: Falling out of bounds
        if not self.in_underworld:
            if self.player.rect.top > self.height:
                self.death_line_hit = True
                return
        else:
            # In underworld, falling "up" or "down" too far?
            # Actually user said "die if you fall", which usually means falling off the bottom.
            if self.player.rect.top > self.height or self.player.rect.bottom < 0:
                self.death_line_hit = True
                return

        if not self.in_underworld:
            # Surface ground collision (intro/early game)
            if self.player.rect.bottom >= SURFACE_GROUND_Y:
                if self.game_started and self.player.x > 800: # After intro, ground is gone or dangerous
                    pass # Let them fall
                else:
                    self.player.rect.bottom = SURFACE_GROUND_Y
                    self.player.y = self.player.rect.y
                    self.player.velocity_y = 0
                    self.player.on_ground = True

        current_platforms = self.underworld_platforms if self.in_underworld else self.platforms
        for platform in current_platforms:
            if self.player.rect.colliderect(platform.rect):
                # Robust collision to prevent phasing
                if self.player.flipped: # Underworld (gravity up)
                    # Landing on bottom of platform (from above, moving "up" relative to screen)
                    if self.player.velocity_y <= 0 and abs(self.player.rect.top - platform.rect.bottom) < 20:
                        self.player.rect.top = platform.rect.bottom
                        self.player.y = self.player.rect.y
                        self.player.velocity_y = 0
                        self.player.on_ground = True
                        if not platform.is_fake:
                            self.points += 2
                else: # Surface (gravity down)
                    # Landing on top of platform
                    if self.player.velocity_y >= 0 and abs(self.player.rect.bottom - platform.rect.top) < 20:
                        self.player.rect.bottom = platform.rect.top
                        self.player.y = self.player.rect.y
                        self.player.velocity_y = 0
                        self.player.on_ground = True
                        if not platform.is_fake:
                            self.points += 1
                
                if platform.is_fake and self.underworld_cooldown == 0:
                    self.toggle_underworld()
                    self.underworld_cooldown = 120
                    break # Stop checking after transition

    def toggle_underworld(self):
        self.in_underworld = not self.in_underworld
        if self.in_underworld:
            self.underworld_entries += 1
            self.setup_underworld()
            # Start player LOWER so they "fall up" into the platforms
            self.player.y = UNDERWORLD_CEILING_Y + 400 
            self.player.velocity_y = 0
            self.player.flipped = True
            
            # Speed cycling: 1: Fast(9), 2: Slow(3), 3: Normal(6)
            mode = (self.underworld_entries - 1) % 3
            if mode == 0:
                self.move_speed = 9
                self.speed_mode_text = "FAST MODE"
            elif mode == 1:
                self.move_speed = 3
                self.speed_mode_text = "SLOW MODE"
            else:
                self.move_speed = 6
                self.speed_mode_text = "NORMAL MODE"
        else:
            self.spawn_return_platforms()
            self.player.y = SURFACE_GROUND_Y - 200
            self.player.velocity_y = 0
            self.player.flipped = False
            self.move_speed = 5 # Reset speed for surface
            self.speed_mode_text = ""
        self.player.rect.y = self.player.y

    def update(self):
        if self.death_line_hit:
            return

        if not self.game_started:
            self.player.update()
            self.handle_collisions()
            return

        if self.underworld_cooldown > 0:
            self.underworld_cooldown -= 1

        self.player.x += self.move_speed
        self.player.rect.x = self.player.x
        self.player.update()
        self.handle_collisions()

        self.camera_x = self.player.x - self.width // 4

        self.spawn_timer += 1
        if self.spawn_timer > 90:
            self.spawn_timer = 0
            if self.in_underworld:
                self.spawn_underworld_platform()
            else:
                self.spawn_new_platform()

        self.platforms = [p for p in self.platforms if p.rect.right > self.player.x - 50]
        self.underworld_platforms = [p for p in self.underworld_platforms if p.rect.right > self.player.x - 50]

        # Update Backgrounds
        self.bird_timer += 1
        for bird in self.birds:
            bird['x'] -= bird['speed']
            if bird['x'] < -10:
                bird['x'] = self.v_width + 10
                bird['y'] = random.randint(10, 50)

    def draw_pixel_sun(self, surface):
        # Pixelated Sun
        pygame.draw.circle(surface, (255, 255, 0), (self.v_width - 40, 30), 12)
        pygame.draw.circle(surface, (255, 200, 0), (self.v_width - 40, 30), 14, 2)

    def draw_pixel_mountains(self, surface):
        for i, m in enumerate(self.mountains):
            # Parallax: move slower than camera
            px = (m['x'] - (self.camera_x / self.pixel_scale) * 0.2) % (self.v_width + 100) - 100
            
            # Main mountain polygon
            points = [
                (px, m['y'] + m['h']),
                (px + m['w'] // 2, m['y']),
                (px + m['w'], m['y'] + m['h'])
            ]
            pygame.draw.polygon(surface, (100, 100, 150), points)
            
            # Snow cap (top 30% of the mountain)
            snow_h = m['h'] * 0.3
            snow_points = [
                (px + m['w'] * 0.35, m['y'] + snow_h),
                (px + m['w'] // 2, m['y']),
                (px + m['w'] * 0.65, m['y'] + snow_h)
            ]
            pygame.draw.polygon(surface, (255, 255, 255), snow_points)

    def draw_pixel_birds(self, surface):
        for bird in self.birds:
            # Simple wing flap animation based on timer
            flap = 2 if (self.bird_timer // 10) % 2 == 0 else -1
            pygame.draw.line(surface, (50, 50, 50), (bird['x'], bird['y']), (bird['x'] - 3, bird['y'] - flap), 1)
            pygame.draw.line(surface, (50, 50, 50), (bird['x'], bird['y']), (bird['x'] + 3, bird['y'] - flap), 1)

    def draw_pixel_volcanoes(self, surface):
        for i, v in enumerate(self.volcanoes):
            px = (v['x'] - (self.camera_x / self.pixel_scale) * 0.3) % (self.v_width + v['w']) - v['w']
            points = [
                (px, v['y'] + v['h']),
                (px + v['w'] // 3, v['y']),
                (px + 2 * v['w'] // 3, v['y']),
                (px + v['w'], v['y'] + v['h'])
            ]
            pygame.draw.polygon(surface, (60, 40, 40), points)
            # Lava at peak
            pygame.draw.rect(surface, (255, 69, 0), (px + v['w'] // 3 + 2, v['y'], v['w'] // 3 - 4, 4))

    def draw_pixel_lava_floor(self, surface):
        # Animated Lava Floor
        lava_y = self.v_height - 20
        offset = (self.camera_x / self.pixel_scale) % 20
        for i in range(-1, self.v_width // 10 + 2):
            wave = 2 if (self.bird_timer // 15 + i) % 2 == 0 else 0
            pygame.draw.rect(surface, (255, 69, 0), (i * 20 - offset, lava_y + wave, 20, 20))

    def draw_pixel_dinosaurs(self, surface):
        # Use pixel art if available, else simple blocky silhouettes
        for i in range(3):
            dx = (100 + i * 250 - (self.camera_x / self.pixel_scale) * 0.5) % (self.v_width + 50) - 50
            dy = self.v_height - 50
            if self.dino_img:
                surface.blit(self.dino_img, (dx, dy))
            else:
                pygame.draw.rect(surface, (40, 40, 40), (dx, dy, 20, 15)) # Body
                pygame.draw.rect(surface, (40, 40, 40), (dx + 15, dy - 10, 8, 15)) # Neck/Head

    def draw(self):
        # Redirect all drawing to virtual_screen
        v_screen = self.virtual_screen
        
        if self.in_underworld:
            v_screen.fill((75, 0, 130))
            self.draw_pixel_volcanoes(v_screen)
            self.draw_pixel_dinosaurs(v_screen)
            self.draw_pixel_lava_floor(v_screen)
        else:
            v_screen.fill((135, 206, 250))
            self.draw_pixel_mountains(v_screen)
            self.draw_pixel_sun(v_screen)
            self.draw_pixel_birds(v_screen)

        # Draw adjusted game objects to virtual screen
        if not self.in_underworld:
            # Optimization: Draw ground as a simple rect on v_screen instead of scaling a massive platform
            gx = - (self.camera_x % 1000) / self.pixel_scale
            gy = SURFACE_GROUND_Y / self.pixel_scale
            pygame.draw.rect(v_screen, (50, 180, 50), (gx, gy, 2000 / self.pixel_scale, 20 / self.pixel_scale))
            # Keep colliding with self.ground, but draw it simply

        current_platforms = self.underworld_platforms if self.in_underworld else self.platforms
        for platform in current_platforms:
            platform.draw_scaled(v_screen, self.camera_x, self.pixel_scale)

        # Draw player to virtual screen
        self.player.draw_scaled(v_screen, self.camera_x, self.pixel_scale)

        # Scale virtual screen up to physical screen
        pygame.transform.scale(v_screen, (self.width, self.height), self.screen)

        # Draw Title/UI at full resolution (optional, but requested all pixelated)
        # Note: We can draw to virtual_screen if we want text pixelated too.
        # Let's draw it to virtual_screen for that full pixel effect.
        
        # Points and messages
        points_text = self.font_small.render(f"Points: {self.points}", True, (255, 255, 255))
        self.screen.blit(points_text, (10, 10))

        if self.in_underworld:
            double_text = self.font_small.render("DOUBLE POINTS!", True, (255, 215, 0))
            self.screen.blit(double_text, (10, 40))
            
            # Speed mode indicator
            if self.speed_mode_text:
                speed_text = self.font_small.render(self.speed_mode_text, True, (255, 100, 100))
                self.screen.blit(speed_text, (10, 70))

        if not self.game_started:
            msg = self.font_large.render("Press S to start!", True, (255, 255, 0))
            self.screen.blit(msg, (self.width // 2 - msg.get_width() // 2, 200))

        if self.death_line_hit:
            msg = self.font_huge.render("YOU DIED! Press R to restart", True, (255, 0, 0))
            self.screen.blit(msg, (self.width // 2 - msg.get_width() // 2, self.height // 2))

        pygame.display.flip()

    async def intro_screen(self):
        font = pygame.font.Font(None, 48)
        small_font = pygame.font.Font(None, 36)
        
        # Parallax background elements
        bg_squares = []
        for _ in range(15):
            size = random.choice([20, 40, 60])
            p = size / 400.0
            c = (size // 2 + 10, size // 2 + 10, size + 50)
            bg_squares.append({
                'rect': pygame.Rect(random.randint(0, self.width), random.randint(0, self.height), size, size),
                'parallax': p, 'color': c
            })

        while True:
            # Get mouse pos and calculate parallax offset from center
            mx, my = pygame.mouse.get_pos()
            offset_x = (mx - self.width // 2)
            offset_y = (my - self.height // 2)

            self.virtual_screen.fill((15, 15, 35)) # Deep navy/purple background
            
            # Draw parallax background squares
            for sq in bg_squares:
                draw_x = (sq['rect'].x - offset_x * sq['parallax']) / self.pixel_scale
                draw_y = (sq['rect'].y - offset_y * sq['parallax']) / self.pixel_scale
                pygame.draw.rect(self.virtual_screen, sq['color'], (draw_x, draw_y, sq['rect'].width / self.pixel_scale, sq['rect'].height / self.pixel_scale))

            # Draw "Parallax" Player (Yellow Square)
            player_p_factor = 0.3
            player_draw_x = ((self.v_width - 8) / 2) - (offset_x * player_p_factor / self.pixel_scale)
            player_draw_y = ((self.v_height - 12) / 2) - (offset_y * player_p_factor / self.pixel_scale) 
            pygame.draw.rect(self.virtual_screen, (255, 255, 0), (player_draw_x, player_draw_y, 32 / self.pixel_scale, 32 / self.pixel_scale))

            # Scale up to main screen
            pygame.transform.scale(self.virtual_screen, (self.width, self.height), self.screen)

            title_text = font.render("Beneath the Surface", True, (255, 255, 255))
            question_text = small_font.render("Have you played this game before?", True, (255, 255, 255))
            yes_text = small_font.render("Yes", True, (0, 255, 0))
            no_text = small_font.render("No", True, (255, 0, 0))

            self.screen.blit(title_text, (self.width // 2 - title_text.get_width() // 2, 100))
            self.screen.blit(question_text, (self.width // 2 - question_text.get_width() // 2, 200))
            self.screen.blit(yes_text, (self.width // 2 - 100, 450)) # Lowered buttons
            self.screen.blit(no_text, (self.width // 2 + 50, 450))

            # Option interaction rects
            yes_rect = pygame.Rect(self.width // 2 - 100, 450, yes_text.get_width(), yes_text.get_height())
            no_rect = pygame.Rect(self.width // 2 + 50, 450, no_text.get_width(), no_text.get_height())

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if yes_rect.collidepoint(mouse_x, mouse_y):
                        return "yes"
                    if no_rect.collidepoint(mouse_x, mouse_y):
                        return "no"
            
            await asyncio.sleep(0)

    async def storyline(self):
        font = pygame.font.Font(None, 48)
        storyline_text = [
            "Long ago, the surface and underworld were one.",
            "But a great rift divided them, creating two worlds.",
            "Now, you must navigate both to uncover the truth.",
            "The journey begins now..."
        ]

        current_line = 0
        line_timer = 0
        line_duration = 3000 # 3 seconds per line
        
        while current_line < len(storyline_text):
            dt = self.clock.tick(60)
            line_timer += dt
            
            self.virtual_screen.fill((0, 0, 50))
            # Just some subtle background effect on v_screen
            for _ in range(3):
                rx, ry = random.randint(0, self.v_width), random.randint(0, self.v_height)
                pygame.draw.circle(self.virtual_screen, (200, 200, 255), (rx, ry), 1)

            pygame.transform.scale(self.virtual_screen, (self.width, self.height), self.screen)
            
            # Render and blit the CURRENT line only
            text = font.render(storyline_text[current_line], True, (255, 255, 255))
            text_rect = text.get_rect(center=(self.width // 2, self.height // 2))
            
            # Simple alpha effect (fade in/out)
            alpha = 255
            if line_timer < 500: alpha = int((line_timer / 500) * 255)
            elif line_timer > line_duration - 500: alpha = int(((line_duration - line_timer) / 500) * 255)
            
            text.set_alpha(max(0, min(255, alpha)))
            self.screen.blit(text, text_rect)
            
            pygame.display.flip()

            if line_timer >= line_duration:
                current_line += 1
                line_timer = 0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.MOUSEBUTTONDOWN:
                    current_line += 1
                    line_timer = 0
            
            await asyncio.sleep(0)
        return

    async def run(self):
        choice = await self.intro_screen()
        if choice == "no":
            await self.storyline()

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        self.player.jump()
                    if event.key == pygame.K_s:
                        if not self.game_started:
                            self.game_started = True
                    if event.key == pygame.K_r and self.death_line_hit:
                        self.reset()

            self.update()
            self.draw()
            self.clock.tick(60)
            await asyncio.sleep(0)