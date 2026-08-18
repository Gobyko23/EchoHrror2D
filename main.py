import pygame
import math
import random
import os
import sys

# --- ฟังก์ชันช่วยแปลง Path ให้รองรับ PyInstaller ---
def resource_path(relative_path):
    """ดึง Absolute Path ของไฟล์ สำหรับทั้งตอน Dev และหลัง Build PyInstaller"""
    try:
        # ถ้า Build ด้วย PyInstaller (แบบ --onefile) ไฟล์จะถูกเก็บใน _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # ถ้าไม่ได้ใช้ PyInstaller ให้ใช้ Path ปัจจุบันของโปรเจกต์
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1000, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
icon = pygame.image.load(resource_path(r'img/ad.png'))
pygame.display.set_icon(icon)
pygame.display.set_caption("It's Can Hear")
clock = pygame.time.Clock()

# --- โหลดไฟล์เสียง .wav ---
snd_pulse = pygame.mixer.Sound(resource_path(r"SFX/Pulse.wav"))
snd_collect = pygame.mixer.Sound(resource_path(r"SFX/collect.wav"))
snd_game_over = pygame.mixer.Sound(resource_path(r"SFX/GameOver.wav"))
snd_jumpscare = pygame.mixer.Sound(resource_path(r"SFX/JumpScare.wav"))

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
CYAN = (0, 230, 255)
RED = (255, 50, 50)
YELLOW = (255, 220, 0)
GRAY = (40, 40, 50)


class SoundPulse:
    def __init__(self, x, y, max_radius=200, speed=4):
        self.x = x
        self.y = y
        self.radius = 5
        self.max_radius = max_radius
        self.speed = speed
        self.max_alpha = 255
        self.alpha = 255
        self.alive = True

    def update(self):
        self.radius += self.speed
        progress = self.radius / self.max_radius
        self.alpha = int(self.max_alpha * (1.0 - progress))

        if self.radius >= self.max_radius or self.alpha <= 0:
            self.alpha = 0
            self.alive = False

    def draw_ring(self, surface):
        if self.alpha <= 0:
            return
        pulse_surf = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        color = (0, 230, 255, self.alpha)
        pygame.draw.circle(
            pulse_surf, color, (int(self.radius), int(self.radius)), int(self.radius), width=3
        )
        surface.blit(pulse_surf, (self.x - self.radius, self.y - self.radius))


class SoundStalker:

    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.target_pos = pygame.Vector2(x, y)
        self.speed = 2.0
        self.is_investigating = False

        # --- เสียงฝีเท้า และ เสียงหัวใจ ---
        self.step_sound = pygame.mixer.Sound(
            resource_path(r"SFX/EnemyFootStep.wav")
        )
        self.heart_sound = pygame.mixer.Sound(
            resource_path(r"SFX/HeartBeat.wav")
        )

        self.step_cooldown = 250  # เล่นเสียงก้าวทุกๆ 0.25 วินาที
        self.last_step_time = 0

        self.heart_cooldown = 600  # เสียงหัวใจเต้นเป็นจังหวะ (เช่น ทุกๆ 0.6 วินาที)
        self.last_heart_time = 0

    def listen_to_pulse(self, pulse_x, pulse_y, sound_radius):
        dist = self.pos.distance_to(pygame.Vector2(pulse_x, pulse_y))
        if dist <= sound_radius:
            self.target_pos = pygame.Vector2(pulse_x, pulse_y)
            self.is_investigating = True

    def update(self, pulses, player_pos):
        current_time = pygame.time.get_ticks()
        dist_to_player = self.pos.distance_to(player_pos)

        # --------------------------------------------------
        # 1. ระบบเสียงหัวใจ (ทำงานตลอดเวลาเมื่อผีอยู่ใกล้)
        # --------------------------------------------------
        heart_listen_dist = 350.0  # ระยะที่เริ่มได้ยินเสียงหัวใจ

        if dist_to_player < heart_listen_dist:
            if current_time - self.last_heart_time >= self.heart_cooldown:
                # คำนวณความดัง (0.0 ถึง 1.0)
                heart_volume = 1.0 - (dist_to_player / heart_listen_dist)

                # สั่งเล่นเสียงหัวใจตามความดังที่คำนวณได้
                self.heart_sound.set_volume(heart_volume)
                self.heart_sound.play()
                self.last_heart_time = current_time

        # --------------------------------------------------
        # 2. เช็กคลื่นเสียงเพื่อกำหนดเป้าหมายการเดิน
        # --------------------------------------------------
        active_pulses = [p for p in pulses if p.alive and p.alpha > 0]

        if len(active_pulses) > 0:
            for p in active_pulses:
                dist_to_pulse = self.pos.distance_to(pygame.Vector2(p.x, p.y))
                if dist_to_pulse <= p.max_radius:
                    self.is_investigating = True
                    self.target_pos = pygame.Vector2(player_pos.x, player_pos.y)
                    break
        else:
            self.is_investigating = False

        # --------------------------------------------------
        # 3. การเคลื่อนที่ และ เสียงฝีเท้าผี
        # --------------------------------------------------
        if self.is_investigating:
            direction = self.target_pos - self.pos
            if direction.length() > 5:
                self.pos += direction.normalize() * self.speed

                # --- เล่นเสียงฝีเท้า ---
                if current_time - self.last_step_time >= self.step_cooldown:
                    step_listen_dist = 400.0
                    if dist_to_player < step_listen_dist:
                        step_volume = 1.0 - (dist_to_player / step_listen_dist)
                    else:
                        step_volume = 0.0

                    self.step_sound.set_volume(step_volume)
                    self.step_sound.play()
                    self.last_step_time = current_time
            else:
                self.is_investigating = False


    def draw(self, surface):
        pygame.draw.circle(surface, RED, (int(self.pos.x), int(self.pos.y)), 12)


class Objective:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.radius = 8

    def draw(self, surface):
        pygame.draw.circle(surface, YELLOW, (int(self.pos.x), int(self.pos.y)), self.radius)


# --- ฟังก์ชันวาด Jumpscare แบบสั่นจอ + กระพริบสี ---
def trigger_jumpscare():
    snd_jumpscare.play()
    jumpscare_duration = 90  # จำนวนเฟรม (ประมาณ 1.5 วินาที ที่ 60FPS)

    for i in range(jumpscare_duration):
        # 1. สุ่มการสั่นของหน้าจอ (Screen Shake)
        shake_x = random.randint(-15, 15)
        shake_y = random.randint(-15, 15)

        # 2. สลับสีพื้นหลัง กระพริบ แดง/ดำ
        bg_color = RED if i % 4 < 2 else BLACK
        screen.fill(bg_color)

        # 3. วาดใบหน้าผีขนาดใหญ่ (Slender/Stalker Face) กลางหน้าจอ
        center_x = (WIDTH // 2) + shake_x
        center_y = (HEIGHT // 2) + shake_y

        # หัวผี
        pygame.draw.circle(screen, RED, (center_x, center_y), 160)
        # ดวงตาสีแดงกลวงๆ
        pygame.draw.circle(screen, BLACK, (center_x - 50, center_y - 30), 25)
        pygame.draw.circle(screen, BLACK, (center_x + 50, center_y - 30), 25)
        pygame.draw.circle(screen, WHITE, (center_x - 50, center_y - 30), 10)
        pygame.draw.circle(screen, WHITE, (center_x + 50, center_y - 30), 10)
        # ปากอ้ากว้างสยองขวัญ
        pygame.draw.ellipse(
            screen, BLACK, (center_x - 40, center_y + 20, 80, 70)
        )

        # 4. แสดงผลและล็อคเฟรมเรต
        pygame.display.flip()
        clock.tick(60)

    # เมื่อ Jumpscare จบ ให้เล่นเสียง Game Over ต่อ
    snd_game_over.play()


player_pos = pygame.Vector2(400, 300)
player_speed = 1

pulses = []
pulse_cooldown = 1500
last_pulse_time = 0

# --------------------------------------------------
# ฟังก์ชันรีเซ็ตสถานะเกมใหม่ (Reset Game)
# --------------------------------------------------
def reset_game():
    global player_pos, player_speed, pulse_cooldown, last_pulse_time, pulses
    global enemy, objectives, collected_count, game_over, game_won

    player_pos = pygame.Vector2(400, 300)
    player_speed = 1.8

    pulse_cooldown = 1500
    last_pulse_time = 0
    pulses = []

    # สุ่มตำแหน่งเกิดผีใหม่ ให้ห่างจากผู้เล่น
    min_distance_from_player = 250.0
    while True:
        spawn_x = random.randint(50, WIDTH - 30)
        spawn_y = random.randint(50, HEIGHT - 30)
        spawn_pos = pygame.Vector2(spawn_x, spawn_y)
        if spawn_pos.distance_to(player_pos) > min_distance_from_player:
            enemy = SoundStalker(spawn_x, spawn_y)
            break

    # สร้างจุดเก็บของใหม่
    NUM_OBJECTIVES = 10
    objectives = [
        Objective(random.randint(50, WIDTH - 50), random.randint(50, HEIGHT - 50))
        for _ in range(NUM_OBJECTIVES)
    ]

    collected_count = 0
    game_over = False
    game_won = False


# เริ่มต้นเกมครั้งแรก
reset_game()


running = True
while running:
    clock.tick(60)
    current_time = pygame.time.get_ticks()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            # --------------------------------------------------
            # ปุ่มควบคุมเมื่อเกมจบ (Game Over / Game Won)
            # --------------------------------------------------
            if game_over or game_won:
                if event.key == pygame.K_r:
                    reset_game()  # กด R เพื่อเริ่มเกมใหม่
                elif event.key == pygame.K_ESCAPE:
                    running = False  # กด ESC เพื่อออกจากเกม


            if event.key == pygame.K_SPACE and not game_over and not game_won:
                # --------------------------------------------------
                # ตรวจสอบว่าพ้นช่วง Cooldown แล้วหรือยัง
                # --------------------------------------------------
                if current_time - last_pulse_time >= pulse_cooldown:
                    if collected_count < 5:
                        max_res = random.randint(200,300)
                        new_pulse = SoundPulse(player_pos.x, player_pos.y, max_radius=max_res, speed=random.randint(3,7))
                        pulses.append(new_pulse)
                        enemy.listen_to_pulse(player_pos.x, player_pos.y, sound_radius=max_res)
                        snd_pulse.play()
                        last_pulse_time = current_time  # อัปเดตเวลาล่าสุดที่ปล่อยคลื่น
                        
                    else:
                        max_res = random.randint(100,400)
                        new_pulse = SoundPulse(player_pos.x, player_pos.y, max_radius=max_res, speed=random.randint(2,5))
                        pulses.append(new_pulse)
                        enemy.listen_to_pulse(player_pos.x, player_pos.y, sound_radius=max_res +100)
                        snd_pulse.play()
                        last_pulse_time = current_time  # อัปเดตเวลาล่าสุดที่ปล่อยคลื่น

    if not game_over and not game_won:
        keys = pygame.key.get_pressed()
        move = pygame.Vector2(0, 0)
        if keys[pygame.K_a]:
            move.x -= 1
        if keys[pygame.K_d]:
            move.x += 1
        if keys[pygame.K_w]:
            move.y -= 1
        if keys[pygame.K_s]:
            move.y += 1

        if move.length() > 0:
            player_pos += move.normalize() * player_speed
            player_pos.x = max(10, min(WIDTH - 10, player_pos.x))
            player_pos.y = max(10, min(HEIGHT - 10, player_pos.y))

        enemy.update(pulses,player_pos)

        for p in pulses[:]:
            p.update()
            if not p.alive:
                pulses.remove(p)

        for obj in objectives[:]:
            if player_pos.distance_to(obj.pos) < 15:
                objectives.remove(obj)
                collected_count += 1
                snd_collect.play()
                if collected_count >= 10:
                    game_won = True
                if collected_count < 5:
                    enemy.speed = random.uniform(2.0,3.0)
                else:
                    enemy.speed = random.uniform(2.5,3.5)
                    enemy.step_cooldown = 100
                    enemy.heart_cooldown = 400
                    player_speed = random.randint(2,3)

        # --- ตรวจจับการโดนผีจับเพื่อสั่ง Jumpscare ---
        if player_pos.distance_to(enemy.pos) < 20:
            trigger_jumpscare()  # แสดงภาพ + เสียง Jumpscare
            game_over = True     # เข้าสู่สถานะ Game Over

    screen.fill(GRAY)

    pygame.draw.circle(screen, WHITE, (int(player_pos.x), int(player_pos.y)), 8)
    enemy.draw(screen)

    for obj in objectives:
        obj.draw(screen)

    darkness = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    darkness.fill((0, 0, 0, 255))

    for p in pulses:
        if p.alpha > 0:
            mask_surf = pygame.Surface((p.radius * 2, p.radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                mask_surf,
                (255, 255, 255, p.alpha),
                (int(p.radius), int(p.radius)),
                int(p.radius),
            )
            darkness.blit(
                mask_surf,
                (p.x - p.radius, p.y - p.radius),
                special_flags=pygame.BLEND_RGBA_SUB,
            )
            p.draw_ring(screen)

    screen.blit(darkness, (0, 0))

    font = pygame.font.SysFont(None, 36)
    small_font = pygame.font.SysFont(None, 28)
    
    score_text = font.render(f"Pages Collected: {collected_count}/10", True, WHITE)
    tutorial_text = font.render(f"Prees Space to Scan", True, YELLOW)
    screen.blit(score_text, (20, 20))
    screen.blit(tutorial_text, (int(screen.get_width() -300), 20))

# --------------------------------------------------
    # แสดงหน้าจอ Game Over / Game Won พร้อมข้อความกด Restart
    # --------------------------------------------------
    if game_over:
        msg = font.render("GAME OVER - Caught by the Stalker!", True, RED)
        restart_msg = small_font.render("Press [ R ] to Restart | [ ESC ] to Quit", True, WHITE)
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 20))
        screen.blit(restart_msg, (WIDTH // 2 - restart_msg.get_width() // 2, HEIGHT // 2 + 30))

    elif game_won:
        msg = font.render("YOU ESCAPED! All pages collected.", True, CYAN)
        restart_msg = small_font.render("Press [ R ] to Restart | [ ESC ] to Quit", True, WHITE)
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 20))
        screen.blit(restart_msg, (WIDTH // 2 - restart_msg.get_width() // 2, HEIGHT // 2 + 30))

    pygame.display.flip()

pygame.quit()