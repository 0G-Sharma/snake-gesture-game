import cv2
import pygame
import mediapipe as mp
import sys
import random
import numpy as np
from collections import deque
import os

# -------------------- INIT --------------------
pygame.init()
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Gesture Snake")

clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 40)
big_font = pygame.font.SysFont(None, 80)

BLACK = (0, 0, 0)
GREEN = (0, 220, 0)
RED = (255, 60, 60)
WHITE = (255, 255, 255)
YELLOW = (255, 255, 0)

# -------------------- PLAYER NAME --------------------
def get_player_name():
    name = ""
    while True:
        screen.fill(BLACK)
        screen.blit(big_font.render("Enter Player Name", True, WHITE),
                    (WIDTH//2 - 300, HEIGHT//3))
        screen.blit(big_font.render(name, True, GREEN),
                    (WIDTH//2 - 200, HEIGHT//2))
        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN and name:
                    return name
                elif e.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif len(name) < 12 and e.unicode.isprintable():
                    name += e.unicode

player_name = get_player_name()

# -------------------- HIGH SCORE --------------------
HS_FILE = "highscore.txt"
def load_hs():
    if os.path.exists(HS_FILE):
        n, s = open(HS_FILE).read().split(",")
        return n, int(s)
    return "None", 0

def save_hs(n, s):
    open(HS_FILE, "w").write(f"{n},{s}")

high_name, high_score = load_hs()

# -------------------- GAME VARIABLES --------------------
SNAKE_RADIUS = 32      # 🔥 DOUBLE SIZE
FOOD_RADIUS = 28       # 🔥 DOUBLE SIZE
BASE_SPEED = 8

snake_pos = np.array([WIDTH//2, HEIGHT//2], float)
snake_body = deque([snake_pos.copy()])
snake_length = 15
score = 0

def new_food():
    return np.array([random.randint(80, WIDTH-80),
                     random.randint(80, HEIGHT-80)], float)

food_pos = new_food()

game_over = False
paused = False

# 🔹 STORE LAST VELOCITY
last_velocity = np.array([BASE_SPEED, 0], float)

# -------------------- MEDIAPIPE --------------------
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1,
                       min_detection_confidence=0.8,
                       min_tracking_confidence=0.8)
mp_draw = mp.solutions.drawing_utils

CAM_W, CAM_H = 260, 200

# -------------------- GESTURES --------------------
def is_fist(hand):
    tips = [8, 12, 16, 20]
    bases = [6, 10, 14, 18]
    return all(hand.landmark[t].y > hand.landmark[b].y for t, b in zip(tips, bases))

def is_palm(hand):
    tips = [8, 12, 16, 20]
    bases = [6, 10, 14, 18]
    return all(hand.landmark[t].y < hand.landmark[b].y for t, b in zip(tips, bases))

# -------------------- RESET --------------------
def reset_game():
    global snake_pos, snake_body, snake_length, score, food_pos, game_over, last_velocity
    snake_pos[:] = WIDTH//2, HEIGHT//2
    snake_body.clear()
    snake_body.append(snake_pos.copy())
    snake_length = 15
    score = 0
    food_pos = new_food()
    game_over = False
    last_velocity = np.array([BASE_SPEED, 0], float)

# -------------------- GAME LOOP --------------------
print("🎮 Gesture Snake Running")
running = True
while running:
    clock.tick(60)
    screen.fill(BLACK)

    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

    ret, frame = cap.read()
    if not ret:
        continue

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    res = hands.process(rgb)

    speed = BASE_SPEED + score // 50
    velocity = last_velocity.copy()

    if res.multi_hand_landmarks:
        hand = res.multi_hand_landmarks[0]
        mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

        if is_palm(hand):
            paused = True
        elif paused:
            paused = False

        if game_over and is_fist(hand):
            reset_game()

        if not paused and not game_over:
            base = hand.landmark[5]
            tip = hand.landmark[8]
            vec = np.array([tip.x-base.x, tip.y-base.y])
            mag = np.linalg.norm(vec)

            if mag > 0.03:
                velocity = vec / mag * speed
                last_velocity = velocity.copy()

    if not paused and not game_over:
        snake_pos += last_velocity

    # WALL COLLISION
    if not game_over:
        if snake_pos[0] < 0 or snake_pos[0] > WIDTH or snake_pos[1] < 0 or snake_pos[1] > HEIGHT:
            game_over = True

    # BODY FOLLOW
    if np.linalg.norm(snake_body[-1]-snake_pos) > SNAKE_RADIUS * 1.2:
        snake_body.append(snake_pos.copy())
    while len(snake_body) > snake_length:
        snake_body.popleft()

    # SELF COLLISION
    for seg in list(snake_body)[:-10]:
        if np.linalg.norm(seg-snake_pos) < SNAKE_RADIUS:
            game_over = True

    # FOOD
    if np.linalg.norm(snake_pos-food_pos) < SNAKE_RADIUS + FOOD_RADIUS:
        snake_length += 5
        score += 10
        food_pos = new_food()

    if score > high_score:
        high_score = score
        high_name = player_name
        save_hs(high_name, high_score)

    # DRAW SNAKE
    for i, seg in enumerate(snake_body):
        pygame.draw.circle(screen, (0, 255-i, 0), seg.astype(int), SNAKE_RADIUS)

    pygame.draw.circle(screen, RED, food_pos.astype(int), FOOD_RADIUS)

    # UI
    screen.blit(font.render(f"Player: {player_name}", True, WHITE), (40, 30))
    screen.blit(font.render(f"Score: {score}", True, WHITE), (40, 70))
    screen.blit(font.render(f"High: {high_score} ({high_name})", True, WHITE), (40, 110))

    if paused:
        screen.blit(big_font.render("PAUSED", True, YELLOW),
                    (WIDTH//2 - 120, HEIGHT//2 - 50))

    if game_over:
        screen.blit(big_font.render("GAME OVER", True, RED),
                    (WIDTH//2 - 200, HEIGHT//2 - 120))
        screen.blit(font.render("✊ Make a FIST to Restart", True, GREEN),
                    (WIDTH//2 - 200, HEIGHT//2))

    # CAMERA PIP
    cam = cv2.resize(frame, (CAM_W, CAM_H))
    cam = cv2.cvtColor(cam, cv2.COLOR_BGR2RGB)
    surf = pygame.surfarray.make_surface(np.rot90(cam))
    screen.blit(surf, (WIDTH-CAM_W-20, 20))

    pygame.display.flip()

pygame.quit()
cap.release()
cv2.destroyAllWindows()
