import pygame
import socket
import pickle
import math
import random
import sys

WIDTH, HEIGHT = 1000, 800
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Agar.io Клон")

SERVER_IP = "lkdhkwc80b.localto.net"
PORT = 4219
WORLD_WIDTH, WORLD_HEIGHT = 5000, 5000
MAX_MASS = 500

font_large = pygame.font.SysFont("Arial", 42, bold=True)
font_medium = pygame.font.SysFont("Arial", 26, bold=True)
font_small = pygame.font.SysFont("Arial", 19, bold=True)
font_tiny = pygame.font.SysFont("Arial", 16, bold=False)

BACKGROUND_COLOR = (235, 240, 245)
GRID_COLOR = (228, 232, 236)
TEXT_COLOR = (44, 62, 80)
HINT_COLOR = (127, 140, 141)
SELECTABLE_COLORS = [
    (155, 89, 182), (231, 76, 60), (46, 204, 113),
    (52, 152, 219), (241, 196, 15), (230, 126, 34)
]
FOOD_COLORS = [
    (255, 87, 51), (51, 255, 87), (51, 87, 255),
    (243, 255, 51), (255, 51, 243), (51, 255, 240)
]
BOT_NAMES = [
    "Бот Алекс", "Бот Макс", "Бот Лео", "Бот Кіра", "Бот Зевс",
    "Бот Тітан", "Бот Рекс", "Бот Нова", "Бот Скай", "Бот Вулф"
]


class LocalBot:
    def __init__(self):
        self.radius = random.randint(15, 40)
        self.x = random.randint(int(self.radius), WORLD_WIDTH - int(self.radius))
        self.y = random.randint(int(self.radius), WORLD_HEIGHT - int(self.radius))
        self.color = random.choice(SELECTABLE_COLORS)
        self.name = random.choice(BOT_NAMES)
        angle = random.uniform(0, 2 * math.pi)
        self.speed = 2
        self.dx = math.cos(angle) * self.speed
        self.dy = math.sin(angle) * self.speed

    def move(self):
        self.x += self.dx
        self.y += self.dy
        if self.x - self.radius < 0 or self.x + self.radius > WORLD_WIDTH:
            self.dx *= -1
        if self.y - self.radius < 0 or self.y + self.radius > WORLD_HEIGHT:
            self.dy *= -1


def get_distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def draw_world_grid(cx, cy, my_x, my_y, zoom):
    grid_step = 100
    half_w = (WIDTH / 2) / zoom
    half_h = (HEIGHT / 2) / zoom

    start_x = int(max(0, my_x - half_w) // grid_step) * grid_step
    end_x = int(min(WORLD_WIDTH, my_x + half_w)) + grid_step
    start_y = int(max(0, my_y - half_h) // grid_step) * grid_step
    end_y = int(min(WORLD_HEIGHT, my_y + half_h)) + grid_step

    top_screen = int(cy + (0 - my_y) * zoom)
    bottom_screen = int(cy + (WORLD_HEIGHT - my_y) * zoom)
    left_screen = int(cx + (0 - my_x) * zoom)
    right_screen = int(cx + (WORLD_WIDTH - my_x) * zoom)

    for gx in range(start_x, end_x, grid_step):
        if 0 <= gx <= WORLD_WIDTH:
            sx = int(cx + (gx - my_x) * zoom)
            pygame.draw.line(screen, GRID_COLOR, (sx, max(0, top_screen)), (sx, min(HEIGHT, bottom_screen)), 1)

    for gy in range(start_y, end_y, grid_step):
        if 0 <= gy <= WORLD_HEIGHT:
            sy = int(cy + (gy - my_y) * zoom)
            pygame.draw.line(screen, GRID_COLOR, (max(0, left_screen), sy), (min(WIDTH, right_screen), sy), 1)

    world_rect = pygame.Rect(left_screen, top_screen, int(WORLD_WIDTH * zoom), int(WORLD_HEIGHT * zoom))
    pygame.draw.rect(screen, (180, 188, 196), world_rect, max(2, int(6 * zoom)))


def draw_hud(my_radius, leaderboard_list):
    """Малює панель маси зліва та таблицю лідерів ТОП-5 справа."""
    # 1. Панель маси (лівий верхній кут)
    mass_surf = pygame.Surface((220, 46), pygame.SRCALPHA)
    mass_surf.fill((44, 62, 80, 190))
    screen.blit(mass_surf, (15, 15))
    pygame.draw.rect(screen, (44, 62, 80), (15, 15, 220, 46), 2, border_radius=6)

    score_text = font_medium.render(f"Маса: {int(my_radius)} / {MAX_MASS}", True, (255, 255, 255))
    screen.blit(score_text, (25, 23))

    # 2. Таблиця лідерів (правий верхній кут)
    sorted_leaders = sorted(leaderboard_list, key=lambda item: item[1], reverse=True)[:5]
    panel_w = 240
    panel_h = 45 + len(sorted_leaders) * 28
    panel_x = WIDTH - panel_w - 15
    panel_y = 15

    lb_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    lb_surf.fill((44, 62, 80, 190))
    screen.blit(lb_surf, (panel_x, panel_y))
    pygame.draw.rect(screen, (44, 62, 80), (panel_x, panel_y, panel_w, panel_h), 2, border_radius=6)

    title_txt = font_small.render("ТАБЛИЦЯ ЛІДЕРІВ", True, (241, 196, 15))
    screen.blit(title_txt, (panel_x + (panel_w - title_txt.get_width()) // 2, panel_y + 10))

    for idx, (name, mass, is_me) in enumerate(sorted_leaders, start=1):
        row_color = (46, 204, 113) if is_me else (255, 255, 255)
        short_name = name[:12] + ".." if len(name) > 12 else name
        row_text = font_tiny.render(f"{idx}. {short_name}: {int(mass)}", True, row_color)
        screen.blit(row_text, (panel_x + 15, panel_y + 15 + idx * 26))


def draw_cell_label(x, y, name, radius, draw_r):
    """Відображає ім'я та поточну масу всередині кульки."""
    name_surf = font_small.render(name, True, (255, 255, 255))
    shadow_surf = font_small.render(name, True, (0, 0, 0))

    if draw_r >= 22:
        screen.blit(shadow_surf, (x - name_surf.get_width() // 2 + 1, y - name_surf.get_height() + 1))
        screen.blit(name_surf, (x - name_surf.get_width() // 2, y - name_surf.get_height()))

        mass_surf = font_tiny.render(str(int(radius)), True, (255, 255, 255))
        mass_shadow = font_tiny.render(str(int(radius)), True, (0, 0, 0))
        screen.blit(mass_shadow, (x - mass_surf.get_width() // 2 + 1, y + 3))
        screen.blit(mass_surf, (x - mass_surf.get_width() // 2, y + 2))
    else:
        screen.blit(shadow_surf, (x - name_surf.get_width() // 2 + 1, y - name_surf.get_height() // 2 + 1))
        screen.blit(name_surf, (x - name_surf.get_width() // 2, y - name_surf.get_height() // 2))


def show_name_menu():
    player_name = ""
    while True:
        screen.fill(BACKGROUND_COLOR)

        title = font_large.render("ВВЕДІТЬ ВАШЕ ІМ'Я", True, TEXT_COLOR)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 3 - 50))

        input_box = pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 - 25, 400, 50)
        pygame.draw.rect(screen, (255, 255, 255), input_box)
        pygame.draw.rect(screen, TEXT_COLOR, input_box, 3)

        display_text = player_name if player_name else "Гравець"
        text_color = TEXT_COLOR if player_name else HINT_COLOR
        txt_surface = font_medium.render(display_text, True, text_color)
        screen.blit(txt_surface, (input_box.x + 15, input_box.y + 10))

        hint = font_tiny.render("Введіть нік (до 15 символів) та натисніть ENTER", True, HINT_COLOR)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 60))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return player_name.strip() if player_name.strip() else "Гравець"
                elif event.key == pygame.K_BACKSPACE:
                    player_name = player_name[:-1]
                else:
                    if len(player_name) < 15 and event.unicode.isprintable():
                        player_name += event.unicode


def show_mode_menu():
    selected_mode = 0
    while True:
        screen.fill(BACKGROUND_COLOR)
        title = font_large.render("ОБЕРІТЬ РЕЖИМ ГРИ", True, TEXT_COLOR)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 3 - 50))

        opt1_color = (46, 204, 113) if selected_mode == 0 else TEXT_COLOR
        opt2_color = (46, 204, 113) if selected_mode == 1 else TEXT_COLOR

        opt1 = font_medium.render(f"{'> ' if selected_mode == 0 else '  '}Одиночна гра (з ботами)", True, opt1_color)
        opt2 = font_medium.render(f"{'> ' if selected_mode == 1 else '  '}Мультиплеєр (онлайн)", True, opt2_color)

        screen.blit(opt1, (WIDTH // 2 - 200, HEIGHT // 2 - 20))
        screen.blit(opt2, (WIDTH // 2 - 200, HEIGHT // 2 + 30))

        hint = font_tiny.render("Стрілочки [Вгору / Вниз]. ENTER для підтвердження", True, HINT_COLOR)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 150))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_DOWN, pygame.K_UP):
                    selected_mode = 1 - selected_mode
                elif event.key == pygame.K_RETURN:
                    return "single" if selected_mode == 0 else "multi"


def show_color_menu():
    selected_index = 0
    while True:
        screen.fill(BACKGROUND_COLOR)
        title = font_large.render("ОБЕРІТЬ КОЛІР КУЛЬКИ", True, TEXT_COLOR)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 3 - 50))

        start_x = WIDTH // 2 - (len(SELECTABLE_COLORS) * 70) // 2 + 35
        y_pos = HEIGHT // 2
        for i, color in enumerate(SELECTABLE_COLORS):
            x_pos = start_x + i * 70
            if i == selected_index:
                pygame.draw.circle(screen, TEXT_COLOR, (x_pos, y_pos), 32, 4)
            pygame.draw.circle(screen, color, (x_pos, y_pos), 25)

        hint = font_tiny.render("Стрілочки [Вліво / Вправо]. ENTER для старту гри", True, HINT_COLOR)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 100))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    selected_index = (selected_index + 1) % len(SELECTABLE_COLORS)
                elif event.key == pygame.K_LEFT:
                    selected_index = (selected_index - 1) % len(SELECTABLE_COLORS)
                elif event.key == pygame.K_RETURN:
                    return SELECTABLE_COLORS[selected_index]


def show_game_over_menu(final_score, message="ГРА ЗАКІНЧЕНА!", title_color=(231, 76, 60), player_name="Гравець"):
    selected_option = 0
    while True:
        screen.fill(BACKGROUND_COLOR)

        card_rect = pygame.Rect(WIDTH // 2 - 300, HEIGHT // 4 - 30, 600, 420)
        pygame.draw.rect(screen, (255, 255, 255), card_rect, border_radius=15)
        pygame.draw.rect(screen, title_color, card_rect, 4, border_radius=15)

        title = font_large.render(message, True, title_color)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 4 + 10))

        name_info = font_medium.render(f"Гравець: {player_name}", True, TEXT_COLOR)
        screen.blit(name_info, (WIDTH // 2 - name_info.get_width() // 2, HEIGHT // 4 + 85))

        score_info = font_medium.render(f"Фінальна маса: {int(final_score)} / {MAX_MASS}", True, TEXT_COLOR)
        screen.blit(score_info, (WIDTH // 2 - score_info.get_width() // 2, HEIGHT // 4 + 130))

        opt1_color = (46, 204, 113) if selected_option == 0 else TEXT_COLOR
        opt2_color = (231, 76, 60) if selected_option == 1 else TEXT_COLOR

        opt1 = font_medium.render(f"{'> ' if selected_option == 0 else '  '}Грати знову", True, opt1_color)
        opt2 = font_medium.render(f"{'> ' if selected_option == 1 else '  '}Вийти з гри", True, opt2_color)

        screen.blit(opt1, (WIDTH // 2 - 110, HEIGHT // 2 + 40))
        screen.blit(opt2, (WIDTH // 2 - 110, HEIGHT // 2 + 90))

        hint = font_tiny.render("Стрілочки [Вгору / Вниз]. ENTER для підтвердження", True, HINT_COLOR)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 165))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_DOWN, pygame.K_UP):
                    selected_option = 1 - selected_option
                elif event.key == pygame.K_RETURN:
                    return "restart" if selected_option == 0 else "exit"


def run_singleplayer(player_color, player_name):
    clock = pygame.time.Clock()
    my_x, my_y, my_radius = 2500, 2500, 15
    zoom = 1.0

    foods = [
        {
            'x': random.randint(10, WORLD_WIDTH - 10),
            'y': random.randint(10, WORLD_HEIGHT - 10),
            'color': random.choice(FOOD_COLORS)
        }
        for _ in range(600)
    ]
    bots = [LocalBot() for _ in range(25)]
    while True:
        clock.tick(60)
        screen.fill((245, 245, 245))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        if my_radius >= MAX_MASS:
            return show_game_over_menu(MAX_MASS, "ПЕРЕМОГА!", (46, 204, 113), player_name)

        mouse_x, mouse_y = pygame.mouse.get_pos()
        dx = mouse_x - (WIDTH // 2)
        dy = mouse_y - (HEIGHT // 2)
        dist = math.sqrt(dx ** 2 + dy ** 2)
        speed = max(1.2, 80 / my_radius)

        if dist > 5:
            my_x += (dx / dist) * speed
            my_y += (dy / dist) * speed

        my_x = max(my_radius, min(WORLD_WIDTH - my_radius, my_x))
        my_y = max(my_radius, min(WORLD_HEIGHT - my_radius, my_y))

        for food in foods[:]:
            if get_distance(my_x, my_y, food['x'], food['y']) < my_radius:
                foods.remove(food)
                my_radius = min(MAX_MASS, my_radius + 0.5)
                foods.append({
                    'x': random.randint(10, WORLD_WIDTH - 10),
                    'y': random.randint(10, WORLD_HEIGHT - 10),
                    'color': random.choice(FOOD_COLORS)
                })

        bots_to_remove = set()
        for i, bot in enumerate(bots):
            if bot in bots_to_remove:
                continue
            bot.move()

            for j in range(i + 1, len(bots)):
                other_bot = bots[j]
                if other_bot in bots_to_remove:
                    continue
                dist_bots = get_distance(bot.x, bot.y, other_bot.x, other_bot.y)
                min_dist = bot.radius + other_bot.radius
                if dist_bots < min_dist:
                    overlap = min_dist - dist_bots
                    if dist_bots == 0:
                        dx_bots, dy_bots = 1, 0
                        dist_bots = 1
                    else:
                        dx_bots = (other_bot.x - bot.x) / dist_bots
                        dy_bots = (other_bot.y - bot.y) / dist_bots

                    bot.x -= dx_bots * (overlap / 2)
                    bot.y -= dy_bots * (overlap / 2)
                    other_bot.x += dx_bots * (overlap / 2)
                    other_bot.y += dy_bots * (overlap / 2)

                    rel_dx = other_bot.dx - bot.dx
                    rel_dy = other_bot.dy - bot.dy
                    vel_along_normal = rel_dx * dx_bots + rel_dy * dy_bots

                    if vel_along_normal < 0:
                        impulse = 2 * vel_along_normal / 2
                        bot.dx += impulse * dx_bots
                        bot.dy += impulse * dy_bots
                        other_bot.dx -= impulse * dx_bots
                        other_bot.dy -= impulse * dy_bots

            for food in foods[:]:
                if get_distance(bot.x, bot.y, food['x'], food['y']) < bot.radius:
                    if food in foods:
                        foods.remove(food)
                    bot.radius = min(MAX_MASS, bot.radius + 0.3)
                    foods.append({
                        'x': random.randint(10, WORLD_WIDTH - 10),
                        'y': random.randint(10, WORLD_HEIGHT - 10),
                        'color': random.choice(FOOD_COLORS)
                    })

            dist_to_bot = get_distance(my_x, my_y, bot.x, bot.y)
            if dist_to_bot < my_radius + bot.radius:
                if my_radius > bot.radius * 1.1:
                    my_radius = min(MAX_MASS, my_radius + bot.radius * 0.2)
                    bots_to_remove.add(bot)
                elif bot.radius > my_radius * 1.1:
                    return show_game_over_menu(my_radius, "ВАС З'ЇЛИ!", (231, 76, 60), player_name)
                else:
                    overlap = (my_radius + bot.radius) - dist_to_bot
                    if dist_to_bot == 0:
                        dx_p, dy_p = 1, 0
                    else:
                        dx_p = (bot.x - my_x) / dist_to_bot
                        dy_p = (bot.y - my_y) / dist_to_bot
                    bot.x += dx_p * overlap
                    bot.y += dy_p * overlap
                    bot.dx *= -1
                    bot.dy *= -1

        for dead_bot in bots_to_remove:
            if dead_bot in bots:
                bots.remove(dead_bot)
                bots.append(LocalBot())

        target_zoom = max(0.15, (15 / my_radius) ** 0.5)
        zoom += (target_zoom - zoom) * 0.1
        cx, cy = WIDTH // 2, HEIGHT // 2

        draw_world_grid(cx, cy, my_x, my_y, zoom)

        for food in foods:
            rx = int(cx + (food['x'] - my_x) * zoom)
            ry = int(cy + (food['y'] - my_y) * zoom)
            if -10 < rx < WIDTH + 10 and -10 < ry < HEIGHT + 10:
                pygame.draw.circle(screen, food['color'], (rx, ry), max(2, int(5 * zoom)))

        for bot in bots:
            rx = int(cx + (bot.x - my_x) * zoom)
            ry = int(cy + (bot.y - my_y) * zoom)
            draw_r = max(3, int(bot.radius * zoom))
            if -draw_r < rx < WIDTH + draw_r and -draw_r < ry < HEIGHT + draw_r:
                pygame.draw.circle(screen, bot.color, (rx, ry), draw_r)
                if draw_r >= 22:
                    draw_cell_label(rx, ry, bot.name, bot.radius, draw_r)

        my_draw_r = max(4, int(my_radius * zoom))
        pygame.draw.circle(screen, player_color, (cx, cy), my_draw_r)
        draw_cell_label(cx, cy, player_name, my_radius, my_draw_r)

        # Формуємо дані для таблиці лідерів та інтерфейсу
        leaderboard = [(player_name, my_radius, True)]
        for bot in bots:
            leaderboard.append((bot.name, bot.radius, False))

        draw_hud(my_radius, leaderboard)

        pygame.display.flip()


def run_multiplayer(player_color, player_name):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_socket.connect((SERVER_IP, PORT))
        my_id = pickle.loads(client_socket.recv(64))
        client_socket.send(pickle.dumps((player_color, player_name)))
    except Exception:
        return show_game_over_menu(15, "СЕРВЕР НЕДОСТУПНИЙ", (231, 76, 60), player_name)

    clock = pygame.time.Clock()
    my_radius = 15
    zoom = 1.0

    while True:
        clock.tick(60)
        screen.fill((245, 245, 245))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                client_socket.close()
                pygame.quit()
                sys.exit()

        mouse_x, mouse_y = pygame.mouse.get_pos()
        mouse_dx = mouse_x - (WIDTH // 2)
        mouse_dy = mouse_y - (HEIGHT // 2)

        try:
            client_socket.send(pickle.dumps((mouse_dx, mouse_dy)))
            raw_data = client_socket.recv(65536 * 4)
            if not raw_data:
                break
            players, foods = pickle.loads(raw_data)
        except Exception:
            break

        if my_id in players:
            my_x = players[my_id]['x']
            my_y = players[my_id]['y']
            my_radius = players[my_id]['radius']
        else:
            my_x, my_y, my_radius = 2500, 2500, 15

        if my_radius >= MAX_MASS:
            client_socket.close()
            return show_game_over_menu(MAX_MASS, "ПЕРЕМОГА!", (46, 204, 113), player_name)

        target_zoom = max(0.15, (15 / my_radius) ** 0.5)
        zoom += (target_zoom - zoom) * 0.1
        cx, cy = WIDTH // 2, HEIGHT // 2

        draw_world_grid(cx, cy, my_x, my_y, zoom)

        for food in foods:
            rx = int(cx + (food['x'] - my_x) * zoom)
            ry = int(cy + (food['y'] - my_y) * zoom)
            if -10 < rx < WIDTH + 10 and -10 < ry < HEIGHT + 10:
                pygame.draw.circle(screen, food['color'], (rx, ry), max(2, int(5 * zoom)))

        leaderboard = []
        for p_id, p_data in players.items():
            rx = int(cx + (p_data['x'] - my_x) * zoom)
            ry = int(cy + (p_data['y'] - my_y) * zoom)

            raw_color = p_data['color']
            if isinstance(raw_color, (tuple, list)) and len(raw_color) == 2 and isinstance(raw_color[1], str):
                draw_color, server_name = raw_color[0], raw_color[1]
            else:
                draw_color = raw_color
                server_name = p_data.get('name', 'Гравець')

            if not (isinstance(draw_color, (tuple, list)) and len(draw_color) in (3, 4)):
                draw_color = (155, 89, 182)

            p_draw_r = max(4, int(p_data['radius'] * zoom))
            pygame.draw.circle(screen, draw_color, (rx, ry), p_draw_r)

            p_name = server_name if p_id != my_id else player_name
            draw_cell_label(rx, ry, p_name, p_data['radius'], p_draw_r)
            leaderboard.append((p_name, p_data['radius'], p_id == my_id))

        draw_hud(my_radius, leaderboard)

        pygame.display.flip()

    client_socket.close()
    return show_game_over_menu(my_radius, "ЗВ'ЯЗОК ВТРАЧЕНО", (231, 76, 60), player_name)


def main():
    while True:
        name = show_name_menu()
        mode = show_mode_menu()
        color = show_color_menu()

        if mode == "single":
            action = run_singleplayer(color, name)
        else:
            action = run_multiplayer(color, name)

        if action == "exit":
            break

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
