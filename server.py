import socket
import threading
import pickle
import random
import math
import time

# Налаштування сервера
SERVER_IP = "localhost"
PORT = 5555

# Параметри світу та ліміт очок
WORLD_WIDTH, WORLD_HEIGHT = 5000, 5000
MAX_MASS = 500

# Ігрові дані
players = {}
foods = []
COLORS = [
    (255, 87, 51), (51, 255, 87), (51, 87, 255),
    (243, 255, 51), (255, 51, 243), (51, 255, 240)
]

# Генерація початкової їжі по всій карті
for _ in range(800):
    foods.append({
        'x': random.randint(10, WORLD_WIDTH - 10),
        'y': random.randint(10, WORLD_HEIGHT - 10),
        'color': random.choice(COLORS)
    })


def get_distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def game_logic_loop():
    global foods
    while True:
        time.sleep(0.02)

        for p_id, p_data in list(players.items()):
            # Перевірка з'їдання їжі
            for food in foods[:]:
                if get_distance(p_data['x'], p_data['y'], food['x'], food['y']) < p_data['radius']:
                    if food in foods:
                        foods.remove(food)
                    p_data['radius'] = min(MAX_MASS, p_data['radius'] + 0.5)
                    foods.append({
                        'x': random.randint(10, WORLD_WIDTH - 10),
                        'y': random.randint(10, WORLD_HEIGHT - 10),
                        'color': random.choice(COLORS)
                    })

            # Перевірка зіткнень між гравцями
            for other_id, other_data in list(players.items()):
                if p_id != other_id:
                    dist = get_distance(p_data['x'], p_data['y'], other_data['x'], other_data['y'])
                    if dist < p_data['radius'] and p_data['radius'] > other_data['radius'] * 1.1:
                        p_data['radius'] = min(MAX_MASS, p_data['radius'] + other_data['radius'] * 0.3)
                        other_data['x'] = random.randint(50, WORLD_WIDTH - 50)
                        other_data['y'] = random.randint(50, WORLD_HEIGHT - 50)
                        other_data['radius'] = 15


def client_handler(conn, player_id):
    print(f"[ПІДКЛЮЧЕНО] Гравець {player_id} очікує налаштувань...")

    try:
        # Відправляємо клієнту його ID
        conn.send(pickle.dumps(player_id))

        # Отримуємо від клієнта колір та ім'я
        received_data = pickle.loads(conn.recv(1024))
        if isinstance(received_data, (tuple, list)) and len(received_data) == 2 and isinstance(received_data[1], str):
            chosen_color = received_data[0]
            chosen_name = received_data[1]
        else:
            chosen_color = received_data
            chosen_name = f"Гравець {player_id}"

        # Захист на випадок некоректного формату кольору
        if not (isinstance(chosen_color, (tuple, list)) and len(chosen_color) in (3, 4)):
            chosen_color = random.choice(COLORS)

        # Створюємо гравця на сервері
        players[player_id] = {
            'x': random.randint(50, WORLD_WIDTH - 50),
            'y': random.randint(50, WORLD_HEIGHT - 50),
            'radius': 15,
            'color': chosen_color,
            'name': chosen_name
        }
        print(f"[ГРАЄ] {chosen_name} (ID: {player_id}) увійшов у гру.")

    except Exception as e:
        print(f"[ПОМИЛКА СТАРТУ] {e}")
        conn.close()
        return

    while True:
        try:
            data = conn.recv(64)
            if not data:
                break

            target_dx, target_dy = pickle.loads(data)

            if player_id in players:
                p = players[player_id]
                distance = math.sqrt(target_dx ** 2 + target_dy ** 2)
                speed = max(1.2, 80 / p['radius'])

                if distance > 5:
                    p['x'] += (target_dx / distance) * speed
                    p['y'] += (target_dy / distance) * speed

                p['x'] = max(p['radius'], min(WORLD_WIDTH - p['radius'], p['x']))
                p['y'] = max(p['radius'], min(WORLD_HEIGHT - p['radius'], p['y']))

            game_state = (players, foods)
            conn.send(pickle.dumps(game_state))

        except Exception:
            break

    if player_id in players:
        del players[player_id]
    conn.close()
    print(f"[ВИЙШОВ] Гравець {player_id}")


# Ініціалізація сокета з дозволом швидкого перезапуску порту
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((SERVER_IP, PORT))
server.listen()
print(f"[ЗАПУСК] Сервер працює на {SERVER_IP}:{PORT}. Очікування гравців...")

threading.Thread(target=game_logic_loop, daemon=True).start()

player_count = 0
while True:
    conn, addr = server.accept()
    player_count += 1
    threading.Thread(target=client_handler, args=(conn, player_count), daemon=True).start()
