import os
import random
import time
import json
from colorama import init, Fore, Back, Style

init(autoreset=True)

# ==================== КОНСТАНТЫ ====================
EMPTY = ' '
TREE = '🌲'
WATER = '💧'
HELICOPTER = '🚁'
HOSPITAL = '🏥'
SHOP = '🛒'
FIRE = '🔥'

COLORS = {
    EMPTY: Fore.WHITE,
    TREE: Fore.GREEN,
    WATER: Fore.BLUE,
    HELICOPTER: Fore.YELLOW,
    HOSPITAL: Fore.MAGENTA,
    SHOP: Fore.CYAN,
    FIRE: Fore.RED + Back.YELLOW
}

# ==================== ИГРОВЫЕ ПАРАМЕТРЫ ====================
WIDTH = 15
HEIGHT = 15
HELI_SPEED = 2           # начальная скорость (2 клетки за ход)
HELI_WATER_CAPACITY = 3
HELI_MAX_HEALTH = 5
HELI_HEALTH = 5
SCORE = 0
WATER_REFILL_AMOUNT = 3

WEATHER = 'sunny'
WEATHER_DURATION = 0
WEATHER_PROB = {
    'sunny': 0.10,
    'cloudy': 0.05,
    'storm': 0.20
}

# Глобальные переменные мира
land = []
entity = []
heli_x, heli_y = 0, 0
heli_water = 0
burning = {}          # (x, y) -> timer (сколько ходов горит, для распространения и сгорания)

# Счётчик ходов для роста деревьев
turns_since_last_grow = 0
GROW_INTERVAL = 5     # каждые 5 ходов пытаемся вырастить новое дерево

# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_cell_color(cell):
    return COLORS.get(cell, Fore.WHITE)

def count_burning():
    return sum(1 for y in range(HEIGHT) for x in range(WIDTH) if entity[y][x] == 2)

def find_nearest_fire():
    """Возвращает (dx, dy) до ближайшего пожара или None."""
    min_dist = float('inf')
    target = None
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if entity[y][x] == 2:
                dist = abs(x - heli_x) + abs(y - heli_y)
                if dist < min_dist:
                    min_dist = dist
                    target = (x, y)
    if target:
        dx = target[0] - heli_x
        dy = target[1] - heli_y
        return dx, dy
    return None

def compass_arrow(dx, dy):
    if dx > 0 and dy == 0: return "→"
    if dx < 0 and dy == 0: return "←"
    if dx == 0 and dy > 0: return "↓"
    if dx == 0 and dy < 0: return "↑"
    if dx > 0 and dy < 0: return "↗"
    if dx > 0 and dy > 0: return "↘"
    if dx < 0 and dy < 0: return "↖"
    if dx < 0 and dy > 0: return "↙"
    return "●"

def draw_field():
    clear_screen()
    burning_count = count_burning()
    nearest = find_nearest_fire()

    print(f"{Fore.CYAN}=== ВОДОЛЁТНЫЙ ПОЖАРНЫЙ ==={Style.RESET_ALL}")
    print(f"Счёт: {SCORE}   Здоровье: {HELI_HEALTH}/{HELI_MAX_HEALTH}   Вода: {heli_water}/{HELI_WATER_CAPACITY}")
    print(f"Погода: {WEATHER}   Шаг: {HELI_SPEED} клеток   Горит: {burning_count}")
    print()

    # Координатная сетка
    print("  " + "".join(f"{i:2}" for i in range(WIDTH)))
    for y in range(HEIGHT):
        print(f"{y:2} ", end="")
        for x in range(WIDTH):
            if entity[y][x] == 1:
                sym = HELICOPTER
            elif entity[y][x] == 2:
                sym = FIRE
            else:
                sym = land[y][x]
            color = get_cell_color(sym)
            # Если это пожар, показываем таймер (оставшиеся ходы до сгорания)
            if entity[y][x] == 2 and (x, y) in burning:
                timer = burning[(x, y)]
                print(color + sym + Fore.WHITE + str(timer) + Style.RESET_ALL, end="  ")
            else:
                print(color + sym + Style.RESET_ALL, end="  ")
        print()

    # Компас
    if nearest:
        dx, dy = nearest
        arrow = compass_arrow(dx, dy)
        print(f"\n{Fore.CYAN}🧭 Компас: {Fore.YELLOW}{arrow}{Style.RESET_ALL} – ближайший пожар")
    else:
        print(f"\n{Fore.GREEN}🧭 Нет пожаров!{Style.RESET_ALL}")

    print("\nУправление: WASD/стрелки – движение | F – тушить | R – вода | H – госпиталь | P – магазин | S – сохранить | L – загрузить | Q – выход")

def in_bounds(x, y):
    return 0 <= x < WIDTH and 0 <= y < HEIGHT

def update_entity_after_move():
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if entity[y][x] == 1:
                entity[y][x] = 0
    entity[heli_y][heli_x] = 1

def move_helicopter(dx, dy):
    global heli_x, heli_y
    nx = heli_x + dx * HELI_SPEED
    ny = heli_y + dy * HELI_SPEED
    if in_bounds(nx, ny):
        heli_x, heli_y = nx, ny
        update_entity_after_move()
        return True
    else:
        print("Нельзя выйти за границу поля!")
        return False

def collect_water():
    global heli_water
    if land[heli_y][heli_x] == WATER:
        heli_water = min(heli_water + WATER_REFILL_AMOUNT, HELI_WATER_CAPACITY)
        print(f"Набрано {WATER_REFILL_AMOUNT} воды. Теперь воды: {heli_water}")
    else:
        print("Здесь нет воды!")

def extinguish_fire():
    global heli_water, SCORE
    if entity[heli_y][heli_x] == 2:
        if heli_water > 0:
            heli_water -= 1
            entity[heli_y][heli_x] = 0
            land[heli_y][heli_x] = TREE    # восстанавливаем дерево
            if (heli_x, heli_y) in burning:
                del burning[(heli_x, heli_y)]
            SCORE += 10
            print("Дерево потушено! +10 очков.")
        else:
            print("Нет воды! Заберите воду из реки.")
    else:
        print("Здесь нет пожара!")

def hospital_heal():
    global HELI_HEALTH, SCORE
    if land[heli_y][heli_x] == HOSPITAL:
        cost = 20
        if SCORE >= cost:
            if HELI_HEALTH < HELI_MAX_HEALTH:
                SCORE -= cost
                HELI_HEALTH = HELI_MAX_HEALTH
                print("Вылечились! Здоровье восстановлено.")
            else:
                print("Здоровье уже максимальное.")
        else:
            print(f"Недостаточно очков (нужно {cost}).")
    else:
        print("Здесь нет госпиталя.")

def shop_upgrade():
    global HELI_WATER_CAPACITY, SCORE, HELI_SPEED
    if land[heli_y][heli_x] == SHOP:
        print("Магазин улучшений:")
        print("1. Увеличить ёмкость воды (50 очков)")
        print("2. Увеличить скорость (100 очков)")
        choice = input("Выберите действие: ").strip()
        if choice == '1':
            if SCORE >= 50:
                SCORE -= 50
                HELI_WATER_CAPACITY += 2
                print(f"Ёмкость воды увеличена до {HELI_WATER_CAPACITY}!")
            else:
                print("Недостаточно очков (нужно 50).")
        elif choice == '2':
            if SCORE >= 100:
                SCORE -= 100
                HELI_SPEED += 1
                print(f"Скорость увеличена до {HELI_SPEED} клеток за ход!")
            else:
                print("Недостаточно очков (нужно 100).")
        else:
            print("Некорректный выбор.")
    else:
        print("Здесь нет магазина.")

def spread_fire():
    """Распространение огня на соседние деревья."""
    # Сначала увеличиваем таймеры и смотрим, какие пожары могут распространиться
    to_spread = []
    for (x, y), timer in burning.items():
        burning[(x, y)] = timer + 1
        # Распространение происходит чаще, чем сгорание (например, каждые 2 хода)
        if timer >= 1 and timer % 2 == 0:  # распространение каждый 2-й тик
            to_spread.append((x, y))

    for x, y in to_spread:
        prob = WEATHER_PROB.get(WEATHER, 0.1)
        if random.random() < prob:
            neighbors = [(x+1, y), (x-1, y), (x, y+1), (x, y-1)]
            random.shuffle(neighbors)
            for nx, ny in neighbors:
                if in_bounds(nx, ny) and land[ny][nx] == TREE and entity[ny][nx] == 0:
                    entity[ny][nx] = 2
                    burning[(nx, ny)] = 0
                    print(f"Пожар распространился на ({nx},{ny})!")
                    break

def update_fires():
    """Сгорание деревьев, если горят слишком долго (>=5 ходов)."""
    global SCORE
    to_remove = []
    for (x, y), timer in burning.items():
        if timer >= 5:   # дерево горит 5 ходов, затем сгорает
            entity[y][x] = 0
            land[y][x] = EMPTY
            SCORE -= 5
            print(f"Дерево ({x},{y}) сгорело! -5 очков.")
            to_remove.append((x, y))
    for key in to_remove:
        if key in burning:
            del burning[key]

def random_fire_start():
    prob = WEATHER_PROB.get(WEATHER, 0.1)
    if random.random() < prob:
        possible = []
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if land[y][x] == TREE and entity[y][x] == 0:
                    possible.append((x, y))
        if possible:
            x, y = random.choice(possible)
            entity[y][x] = 2
            burning[(x, y)] = 0
            print(f"Возник пожар на ({x},{y})!")

def grow_trees():
    """Периодическое вырастание новых деревьев на пустых клетках."""
    global turns_since_last_grow
    turns_since_last_grow += 1
    if turns_since_last_grow >= GROW_INTERVAL:
        turns_since_last_grow = 0
        # Ищем пустые клетки (не вода, не госпиталь, не магазин)
        empty_cells = []
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if land[y][x] == EMPTY and entity[y][x] == 0:
                    empty_cells.append((x, y))
        if empty_cells:
            x, y = random.choice(empty_cells)
            land[y][x] = TREE
            print(f"На пустом месте выросло новое дерево! ({x},{y})")

def change_weather():
    global WEATHER, WEATHER_DURATION
    if WEATHER_DURATION <= 0:
        WEATHER = random.choice(['sunny', 'cloudy', 'storm'])
        WEATHER_DURATION = random.randint(3, 6)
        print(f"Погода изменилась: {WEATHER}")
    else:
        WEATHER_DURATION -= 1

# ==================== СОХРАНЕНИЕ / ЗАГРУЗКА (полная) ====================
def save_game(filename="save.json"):
    data = {
        "width": WIDTH, "height": HEIGHT,
        "land": land,
        "entity": entity,
        "heli_x": heli_x, "heli_y": heli_y,
        "heli_water": heli_water,
        "heli_water_capacity": HELI_WATER_CAPACITY,
        "heli_health": HELI_HEALTH,
        "heli_max_health": HELI_MAX_HEALTH,
        "score": SCORE,
        "burning": burning,          # сохраняем словарь целиком
        "weather": WEATHER,
        "weather_duration": WEATHER_DURATION,
        "heli_speed": HELI_SPEED,
        "turns_since_last_grow": turns_since_last_grow
    }
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("Игра сохранена.")

def load_game(filename="save.json"):
    global WIDTH, HEIGHT, land, entity, heli_x, heli_y, heli_water
    global HELI_WATER_CAPACITY, HELI_HEALTH, HELI_MAX_HEALTH, SCORE, burning
    global WEATHER, WEATHER_DURATION, HELI_SPEED, turns_since_last_grow
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        WIDTH = data["width"]
        HEIGHT = data["height"]
        land = data["land"]
        entity = data["entity"]
        heli_x = data["heli_x"]
        heli_y = data["heli_y"]
        heli_water = data["heli_water"]
        HELI_WATER_CAPACITY = data["heli_water_capacity"]
        HELI_HEALTH = data["heli_health"]
        HELI_MAX_HEALTH = data["heli_max_health"]
        SCORE = data["score"]
        burning = data["burning"]        # полный словарь
        WEATHER = data["weather"]
        WEATHER_DURATION = data["weather_duration"]
        HELI_SPEED = data.get("heli_speed", 2)
        turns_since_last_grow = data.get("turns_since_last_grow", 0)
        print("Игра загружена.")
    except FileNotFoundError:
        print("Файл сохранения не найден.")
    except Exception as e:
        print(f"Ошибка загрузки: {e}")

# ==================== ГЕНЕРАЦИЯ МИРА ====================
def generate_river():
    y = random.randint(1, HEIGHT-2)
    for x in range(WIDTH):
        land[y][x] = WATER
        if random.random() < 0.2 and y+1 < HEIGHT:
            land[y+1][x] = WATER
        if random.random() < 0.2 and y-1 >= 0:
            land[y-1][x] = WATER

def generate_trees(count=40):
    for _ in range(count):
        x = random.randint(0, WIDTH-1)
        y = random.randint(0, HEIGHT-1)
        if land[y][x] == EMPTY:
            land[y][x] = TREE

def place_objects():
    for obj in [HOSPITAL, SHOP]:
        while True:
            x = random.randint(0, WIDTH-1)
            y = random.randint(0, HEIGHT-1)
            if land[y][x] == EMPTY:
                land[y][x] = obj
                break

def init_world():
    global land, entity, heli_x, heli_y, heli_water, burning, HELI_HEALTH, SCORE, HELI_WATER_CAPACITY, HELI_SPEED, turns_since_last_grow
    land = [[EMPTY for _ in range(WIDTH)] for _ in range(HEIGHT)]
    entity = [[0 for _ in range(WIDTH)] for _ in range(HEIGHT)]
    generate_river()
    generate_trees()
    place_objects()
    heli_x = WIDTH // 2
    heli_y = HEIGHT // 2
    entity[heli_y][heli_x] = 1
    heli_water = HELI_WATER_CAPACITY
    HELI_HEALTH = HELI_MAX_HEALTH
    SCORE = 0
    burning.clear()
    turns_since_last_grow = 0

# ==================== НАСТРОЙКА РАЗМЕРА ПОЛЯ ====================
def choose_size():
    print("Выберите размер поля:")
    print("1. Маленькое (10x10)")
    print("2. Среднее (15x15)")
    print("3. Большое (20x20)")
    choice = input("Ваш выбор: ").strip()
    if choice == '1':
        return 10, 10
    elif choice == '2':
        return 15, 15
    else:
        return 20, 20

# ==================== ГЛАВНЫЙ ЦИКЛ ====================
def game_loop():
    global HELI_HEALTH, SCORE, heli_water, WEATHER_DURATION, WEATHER, HELI_SPEED, HELI_WATER_CAPACITY, HELI_MAX_HEALTH, WIDTH, HEIGHT
    # Выбор размера поля
    WIDTH, HEIGHT = choose_size()
    # Базовая инициализация параметров (можно оставить как есть)
    HELI_SPEED = 2
    HELI_WATER_CAPACITY = 3
    HELI_MAX_HEALTH = 5
    init_world()

    running = True
    while running:
        draw_field()
        cmd = input("> ").strip().lower()
        if cmd == 'w':
            move_helicopter(0, -1)
        elif cmd == 's':
            move_helicopter(0, 1)
        elif cmd == 'a':
            move_helicopter(-1, 0)
        elif cmd == 'd':
            move_helicopter(1, 0)
        elif cmd == 'f':
            extinguish_fire()
        elif cmd == 'r':
            collect_water()
        elif cmd == 'h':
            hospital_heal()
        elif cmd == 'p':
            shop_upgrade()
        elif cmd == 's':
            save_game()
        elif cmd == 'l':
            load_game()
            draw_field()
        elif cmd == 'q':
            print("Выход из игры.")
            running = False
            break
        else:
            print("Неизвестная команда. Используйте: w/a/s/d, f, r, h, p, s, l, q")
            time.sleep(1)
            continue

        # Обновление мира (тик)
        spread_fire()
        update_fires()
        random_fire_start()
        grow_trees()
        change_weather()

        # Урон от пожара, если вертолёт на горящей клетке
        if entity[heli_y][heli_x] == 2:
            HELI_HEALTH -= 1
            print(f"Вертолёт попал в пожар! Здоровье: {HELI_HEALTH}/{HELI_MAX_HEALTH}")
            if HELI_HEALTH <= 0:
                print("Вертолёт уничтожен! Игра окончена.")
                running = False

        time.sleep(0.4)

if __name__ == "__main__":
    try:
        game_loop()
    except KeyboardInterrupt:
        print("\nИгра прервана.")