import pygame
import sys
import random
import os

pygame.init()

WIDTH = 600
HEIGHT = 640
BOARD_SIZE = 480
BOARD_X = (WIDTH - BOARD_SIZE) // 2
BOARD_Y = 110

window = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Minesweeper")
clock = pygame.time.Clock()

LEVELS = [
    {"name": "Easy", "rows": 8, "cols": 8, "mines": 10},
    {"name": "Medium", "rows": 12, "cols": 12, "mines": 25},
    {"name": "Hard", "rows": 16, "cols": 16, "mines": 40},
]

WHITE = (255, 255, 255)
BLACK = (30, 30, 30)
RED = (220, 60, 60)
YELLOW = (255, 205, 70)
GREEN = (60, 170, 100)
BLUE = (60, 120, 210)
GRAY = (100, 110, 135)

CELL_COLOR = (90, 140, 215)
HOVER_COLOR = (125, 175, 245)
SHADOW_COLOR = (40, 70, 125)
OPEN_COLOR = (228, 232, 240)

NUMBER_COLORS = {
    1: (25, 118, 210),
    2: (56, 142, 60),
    3: (211, 47, 47),
    4: (123, 31, 162),
    5: (255, 143, 0),
    6: (0, 151, 167),
    7: (66, 66, 66),
    8: (120, 120, 120),
}

big_font = pygame.font.SysFont("arial", 52, bold=True)
font = pygame.font.SysFont("arial", 22, bold=True)
small_font = pygame.font.SysFont("arial", 18)

SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")


def load_sound(name):
    try:
        return pygame.mixer.Sound(os.path.join(SOUND_DIR, name))
    except (pygame.error, FileNotFoundError):
        return None


def play_sound(sound):
    if sound is not None:
        sound.play()


click_sound = load_sound("click.wav")
flag_sound = load_sound("flag.wav")
boom_sound = load_sound("boom.wav")
win_sound = load_sound("win.wav")


def make_background():
    bg = pygame.Surface((WIDTH, HEIGHT))

    for y in range(HEIGHT):
        color = (15 + y // 20, 20 + y // 16, 45 + y // 9)
        pygame.draw.line(bg, color, (0, y), (WIDTH, y))

    for i in range(120):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT - 100)
        pygame.draw.circle(bg, (200, 210, 235), (x, y), random.randint(1, 2))

    pygame.draw.circle(bg, (245, 235, 190), (540, 45), 24)

    pygame.draw.polygon(bg, (30, 40, 75), [(0, 640), (0, 560), (150, 470), (330, 640)])
    pygame.draw.polygon(bg, (22, 30, 60), [(180, 640), (440, 490), (600, 590), (600, 640)])
    return bg


background = make_background()


def draw_text(text, text_font, color, center):
    image = text_font.render(text, True, color)
    window.blit(image, image.get_rect(center=center))


def draw_button(rect, text, color):
    if rect.collidepoint(pygame.mouse.get_pos()):
        color = (min(color[0] + 35, 255), min(color[1] + 35, 255), min(color[2] + 35, 255))

    pygame.draw.rect(window, BLACK, rect.move(0, 4), border_radius=12)
    pygame.draw.rect(window, color, rect, border_radius=12)
    draw_text(text, font, WHITE, rect.center)


class Cell:
    def __init__(self, row, col, size):
        self.row = row
        self.col = col
        self.size = size
        self.rect = pygame.Rect(BOARD_X + col * size, BOARD_Y + row * size, size, size)
        self.is_mine = False
        self.neighbor_mines = 0
        self.is_open = False
        self.is_flagged = False
        self.exploded = False

    def draw_flag(self):
        s = self.size
        x = self.rect.centerx - s // 10
        top = self.rect.y + s // 5
        bottom = self.rect.bottom - s // 4
        pygame.draw.line(window, WHITE, (x, top), (x, bottom), 3)
        points = [(x, top), (x + s // 3, top + s // 8), (x, top + s // 4)]
        pygame.draw.polygon(window, RED, points)

    def draw(self, number_font, hovered):
        box = self.rect.inflate(-4, -4)

        if self.is_open:
            color = RED if self.exploded else OPEN_COLOR
            pygame.draw.rect(window, color, box, border_radius=6)

            if self.is_mine:
                pygame.draw.circle(window, BLACK, box.center, self.size // 4)
            elif self.neighbor_mines > 0:
                color = NUMBER_COLORS[self.neighbor_mines]
                text = number_font.render(str(self.neighbor_mines), True, color)
                window.blit(text, text.get_rect(center=box.center))
        else:
            color = HOVER_COLOR if hovered else CELL_COLOR
            pygame.draw.rect(window, SHADOW_COLOR, box, border_radius=6)
            pygame.draw.rect(window, color, (box.x, box.y, box.width, box.height - 4), border_radius=6)

            if self.is_flagged:
                self.draw_flag()


class Board:
    def __init__(self, rows, cols, mines):
        self.rows = rows
        self.cols = cols
        self.mines = mines
        self.cell_size = BOARD_SIZE // cols
        self.font = pygame.font.SysFont("arial", int(self.cell_size * 0.6), bold=True)
        self.first_click = True

        self.grid = []
        for r in range(rows):
            row_cells = []
            for c in range(cols):
                row_cells.append(Cell(r, c, self.cell_size))
            self.grid.append(row_cells)

    def get_neighbors(self, row, col):
        neighbors = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                r = row + dr
                c = col + dc
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    neighbors.append(self.grid[r][c])
        return neighbors

    def place_mines(self, safe_row, safe_col):
        placed = 0
        while placed < self.mines:
            r = random.randint(0, self.rows - 1)
            c = random.randint(0, self.cols - 1)

            if abs(r - safe_row) <= 1 and abs(c - safe_col) <= 1:
                continue
            if self.grid[r][c].is_mine:
                continue

            self.grid[r][c].is_mine = True
            placed += 1

        self.count_neighbor_mines()
        self.first_click = False

    def count_neighbor_mines(self):
        for row in self.grid:
            for cell in row:
                count = 0
                for n in self.get_neighbors(cell.row, cell.col):
                    if n.is_mine:
                        count += 1
                cell.neighbor_mines = count

    def get_cell_at(self, pos):
        for row in self.grid:
            for cell in row:
                if cell.rect.collidepoint(pos):
                    return cell
        return None

    def reveal_cell(self, cell):
        if cell.is_open or cell.is_flagged:
            return 0

        if cell.is_mine:
            cell.exploded = True
            self.reveal_all_mines()
            return -1

        opened = 0
        stack = [cell]
        while stack:
            current = stack.pop()
            if current.is_open or current.is_flagged:
                continue

            current.is_open = True
            opened += 1

            if current.neighbor_mines == 0:
                for n in self.get_neighbors(current.row, current.col):
                    if not n.is_open and not n.is_mine:
                        stack.append(n)
        return opened

    def reveal_all_mines(self):
        for row in self.grid:
            for cell in row:
                if cell.is_mine:
                    cell.is_open = True

    def count_flags(self):
        total = 0
        for row in self.grid:
            for cell in row:
                if cell.is_flagged and not cell.is_open:
                    total += 1
        return total

    def is_won(self):
        for row in self.grid:
            for cell in row:
                if not cell.is_mine and not cell.is_open:
                    return False
        return True

    def draw(self, hovered):
        for row in self.grid:
            for cell in row:
                cell.draw(self.font, cell is hovered)


start_button = pygame.Rect(200, 340, 200, 60)

level_buttons = [
    pygame.Rect(150, 220, 300, 60),
    pygame.Rect(150, 310, 300, 60),
    pygame.Rect(150, 400, 300, 60),
]
level_colors = [GREEN, BLUE, RED]
back_button = pygame.Rect(225, 500, 150, 45)

menu_button = pygame.Rect(150, 602, 140, 30)
restart_button = pygame.Rect(310, 602, 140, 30)

next_button = pygame.Rect(200, 370, 200, 45)
again_button = pygame.Rect(200, 430, 200, 45)
levels_button = pygame.Rect(200, 490, 200, 45)

game_state = "start"
level_index = 0
board = None
start_time = None
final_time = 0
score = 0
popups = []


def start_level(index):
    global board, game_state, level_index, start_time, final_time, score
    level_index = index
    level = LEVELS[index]
    board = Board(level["rows"], level["cols"], level["mines"])
    game_state = "playing"
    start_time = None
    final_time = 0
    score = 0
    popups.clear()


def elapsed_seconds():
    if start_time is None:
        return 0
    return (pygame.time.get_ticks() - start_time) // 1000


def click_cell(cell, button):
    global game_state, start_time, final_time, score

    if button == 3:
        if not cell.is_open:
            cell.is_flagged = not cell.is_flagged
            play_sound(flag_sound)
        return

    if button != 1 or cell.is_flagged:
        return

    if board.first_click:
        board.place_mines(cell.row, cell.col)
        start_time = pygame.time.get_ticks()

    result = board.reveal_cell(cell)

    if result == -1:
        final_time = elapsed_seconds()
        game_state = "lost"
        play_sound(boom_sound)
    elif result > 0:
        points = result * 10
        score += points
        popups.append({"text": f"+{points}", "x": cell.rect.centerx, "y": cell.rect.y, "life": 45})

        if board.is_won():
            final_time = elapsed_seconds()
            score += 100 * (level_index + 1)
            game_state = "won"
            play_sound(win_sound)
        else:
            play_sound(click_sound)


def draw_popups():
    for popup in popups[:]:
        popup["y"] -= 1.2
        popup["life"] -= 1
        if popup["life"] <= 0:
            popups.remove(popup)
            continue
        draw_text(popup["text"], font, YELLOW, (popup["x"], int(popup["y"])))


def draw_start_screen():
    draw_text("MINESWEEPER", big_font, YELLOW, (WIDTH // 2, 200))
    draw_button(start_button, "START", GREEN)
    draw_text("Left click: open    Right click: flag", small_font, WHITE, (WIDTH // 2, 450))


def draw_menu():
    draw_text("SELECT LEVEL", big_font, WHITE, (WIDTH // 2, 130))
    for i in range(len(LEVELS)):
        level = LEVELS[i]
        text = f"{level['name']}  ({level['rows']}x{level['cols']})"
        draw_button(level_buttons[i], text, level_colors[i])
    draw_button(back_button, "BACK", GRAY)


def draw_game():
    seconds = elapsed_seconds() if game_state == "playing" else final_time
    mines_left = LEVELS[level_index]["mines"] - board.count_flags()

    draw_text(f"Level {level_index + 1}: {LEVELS[level_index]['name']}", font, YELLOW, (WIDTH // 2, 35))
    draw_text(f"Score: {score}     Time: {seconds}     Mines: {mines_left}", font, WHITE, (WIDTH // 2, 75))

    hovered = None
    if game_state == "playing":
        hovered = board.get_cell_at(pygame.mouse.get_pos())
    board.draw(hovered)
    draw_popups()

    if game_state == "playing":
        draw_button(menu_button, "LEVELS", GRAY)
        draw_button(restart_button, "RESTART", BLUE)


def draw_end_message():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 165))
    window.blit(overlay, (0, 0))

    pygame.draw.rect(window, (35, 45, 80), (100, 180, 400, 380), border_radius=20)

    if game_state == "won":
        last_level = level_index == len(LEVELS) - 1
        title = "All levels done!" if last_level else "You Win!"
        draw_text(title, big_font, YELLOW, (WIDTH // 2, 230))
        if not last_level:
            draw_button(next_button, "NEXT LEVEL", GREEN)
    else:
        draw_text("Game Over", big_font, RED, (WIDTH // 2, 230))

    draw_text(f"Score: {score}     Time: {final_time} s", font, WHITE, (WIDTH // 2, 300))
    draw_button(again_button, "PLAY AGAIN", BLUE)
    draw_button(levels_button, "LEVELS", GRAY)


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type != pygame.MOUSEBUTTONDOWN:
            continue

        pos = event.pos
        left = event.button == 1

        if game_state == "start":
            if left and start_button.collidepoint(pos):
                game_state = "menu"

        elif game_state == "menu":
            if left:
                for i in range(len(level_buttons)):
                    if level_buttons[i].collidepoint(pos):
                        start_level(i)
                if back_button.collidepoint(pos):
                    game_state = "start"

        elif game_state == "playing":
            if left and menu_button.collidepoint(pos):
                game_state = "menu"
            elif left and restart_button.collidepoint(pos):
                start_level(level_index)
            else:
                cell = board.get_cell_at(pos)
                if cell is not None:
                    click_cell(cell, event.button)

        else:
            if left and game_state == "won" and level_index < len(LEVELS) - 1 and next_button.collidepoint(pos):
                start_level(level_index + 1)
            elif left and again_button.collidepoint(pos):
                start_level(level_index)
            elif left and levels_button.collidepoint(pos):
                game_state = "menu"

    window.blit(background, (0, 0))

    if game_state == "start":
        draw_start_screen()
    elif game_state == "menu":
        draw_menu()
    else:
        draw_game()
        if game_state in ("won", "lost"):
            draw_end_message()

    pygame.display.update()
    clock.tick(60)
