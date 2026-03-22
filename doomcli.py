#!/usr/bin/env python3
from __future__ import annotations

import curses
import math
import time
from dataclasses import dataclass

MAP_LAYOUT = [
    "################",
    "#..............#",
    "#..##.....##...#",
    "#..............#",
    "#..#..##..#....#",
    "#..............#",
    "#....###.......#",
    "#..............#",
    "#..##......##..#",
    "#..............#",
    "################",
]

FOV = math.pi / 3
MAX_DEPTH = 18.0
MOVE_SPEED = 3.2
TURN_SPEED = 1.8
SHOT_RANGE = 9.0
SHOT_CONE = 0.12


@dataclass
class Player:
    x: float = 3.5
    y: float = 3.5
    angle: float = 0.0


@dataclass
class Enemy:
    x: float = 10.5
    y: float = 5.5
    alive: bool = True


@dataclass
class GameState:
    player: Player
    enemy: Enemy
    message: str = "find the target"
    won: bool = False


def is_wall(world_map: list[str], x: float, y: float) -> bool:
    grid_x = int(x)
    grid_y = int(y)
    if grid_y < 0 or grid_y >= len(world_map):
        return True
    if grid_x < 0 or grid_x >= len(world_map[grid_y]):
        return True
    return world_map[grid_y][grid_x] == "#"


def cast_ray(world_map: list[str], x: float, y: float, angle: float, max_depth: float = MAX_DEPTH) -> float:
    step = 0.03
    distance = 0.0
    while distance < max_depth:
        test_x = x + math.cos(angle) * distance
        test_y = y + math.sin(angle) * distance
        if is_wall(world_map, test_x, test_y):
            return distance
        distance += step
    return max_depth


def normalize_angle(angle: float) -> float:
    while angle <= -math.pi:
        angle += math.tau
    while angle > math.pi:
        angle -= math.tau
    return angle


def has_line_of_sight(world_map: list[str], x1: float, y1: float, x2: float, y2: float) -> bool:
    dx = x2 - x1
    dy = y2 - y1
    distance = math.hypot(dx, dy)
    if distance == 0:
        return True
    steps = max(1, int(distance / 0.05))
    for step in range(1, steps):
        ratio = step / steps
        test_x = x1 + dx * ratio
        test_y = y1 + dy * ratio
        if is_wall(world_map, test_x, test_y):
            return False
    return True


def shade_for_distance(distance: float, max_depth: float = MAX_DEPTH) -> str:
    ratio = distance / max_depth
    if ratio < 0.16:
        return "@"
    if ratio < 0.28:
        return "#"
    if ratio < 0.4:
        return "O"
    if ratio < 0.56:
        return "="
    if ratio < 0.72:
        return "-"
    if ratio < 0.88:
        return "."
    return " "


def floor_shade(row: int, height: int) -> str:
    ratio = row / max(height, 1)
    if ratio < 0.78:
        return " "
    if ratio < 0.84:
        return "."
    if ratio < 0.9:
        return "-"
    if ratio < 0.96:
        return "="
    return "#"


def draw_enemy(frame: list[list[str]], depth_buffer: list[float], width: int, height: int, player: Player, enemy: Enemy) -> None:
    if not enemy.alive:
        return

    dx = enemy.x - player.x
    dy = enemy.y - player.y
    distance = math.hypot(dx, dy)
    if distance <= 0.1 or distance >= MAX_DEPTH:
        return

    angle_to_enemy = math.atan2(dy, dx)
    relative_angle = normalize_angle(angle_to_enemy - player.angle)
    if abs(relative_angle) > FOV / 2:
        return

    screen_x = int((relative_angle + FOV / 2) / FOV * width)
    sprite_height = max(1, int(height / distance))
    sprite_width = max(1, sprite_height // 2)
    top = max(1, height // 2 - sprite_height // 2)
    bottom = min(height, top + sprite_height)
    left = max(0, screen_x - sprite_width // 2)
    right = min(width, left + sprite_width)

    for column in range(left, right):
        if distance >= depth_buffer[min(column, width - 1)]:
            continue
        for row in range(top, bottom):
            if 0 <= row < height:
                frame[row][column] = "&" if distance < SHOT_RANGE else "M"


def build_frame(width: int, height: int, state: GameState, world_map: list[str]) -> list[str]:
    frame = [[" " for _ in range(width)] for _ in range(height)]
    depth_buffer: list[float] = []
    player = state.player

    for column in range(width):
        ray_angle = player.angle - FOV / 2 + (column / max(width - 1, 1)) * FOV
        distance = cast_ray(world_map, player.x, player.y, ray_angle)
        corrected = distance * math.cos(ray_angle - player.angle)
        wall_height = int(height / max(corrected, 0.1))
        ceiling = max(0, height // 2 - wall_height // 2)
        floor = min(height, height // 2 + wall_height // 2)
        wall_char = shade_for_distance(distance)
        depth_buffer.append(distance)

        for row in range(height):
            if row < ceiling:
                frame[row][column] = " "
            elif row < floor:
                frame[row][column] = wall_char
            else:
                frame[row][column] = floor_shade(row, height)

    draw_enemy(frame, depth_buffer, width, height, player, state.enemy)

    center = width // 2
    if 0 <= center < width and height > 2:
        frame[height // 2][center] = "+"

    enemy_status = "down" if not state.enemy.alive else "alive"
    hud = (
        f" doomcli  target={enemy_status}  x={player.x:4.1f} y={player.y:4.1f} "
        f"a={math.degrees(player.angle) % 360:6.1f}  q=quit "
    )
    if height > 0:
        for idx, char in enumerate(hud[:width]):
            frame[0][idx] = char
    if height > 1:
        for idx, char in enumerate(state.message[:width]):
            frame[1][idx] = char

    return ["".join(row) for row in frame]


def try_move(player: Player, dx: float, dy: float, world_map: list[str]) -> None:
    next_x = player.x + dx
    next_y = player.y + dy
    if not is_wall(world_map, next_x, player.y):
        player.x = next_x
    if not is_wall(world_map, player.x, next_y):
        player.y = next_y


def try_shoot(state: GameState, world_map: list[str]) -> None:
    if not state.enemy.alive:
        state.message = "the room is already clear"
        return

    dx = state.enemy.x - state.player.x
    dy = state.enemy.y - state.player.y
    distance = math.hypot(dx, dy)
    angle_to_enemy = math.atan2(dy, dx)
    relative_angle = abs(normalize_angle(angle_to_enemy - state.player.angle))

    if distance <= SHOT_RANGE and relative_angle <= SHOT_CONE and has_line_of_sight(
        world_map, state.player.x, state.player.y, state.enemy.x, state.enemy.y
    ):
        state.enemy.alive = False
        state.won = True
        state.message = "target down. cli doom meme validated."
    else:
        state.message = "shot fired. nothing dropped."


def handle_input(state: GameState, key: int, delta: float, world_map: list[str]) -> bool:
    if key in (ord("q"), ord("Q")):
        return False

    move_step = MOVE_SPEED * delta
    turn_step = TURN_SPEED * delta
    player = state.player

    if key == curses.KEY_LEFT:
        player.angle -= turn_step
    elif key == curses.KEY_RIGHT:
        player.angle += turn_step
    elif key in (ord("w"), ord("W")):
        try_move(player, math.cos(player.angle) * move_step, math.sin(player.angle) * move_step, world_map)
    elif key in (ord("s"), ord("S")):
        try_move(player, -math.cos(player.angle) * move_step, -math.sin(player.angle) * move_step, world_map)
    elif key in (ord("a"), ord("A")):
        strafe = player.angle - math.pi / 2
        try_move(player, math.cos(strafe) * move_step, math.sin(strafe) * move_step, world_map)
    elif key in (ord("d"), ord("D")):
        strafe = player.angle + math.pi / 2
        try_move(player, math.cos(strafe) * move_step, math.sin(strafe) * move_step, world_map)
    elif key == ord(" "):
        try_shoot(state, world_map)

    player.angle %= math.tau
    return True


def game_loop(stdscr: curses.window) -> None:
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    state = GameState(player=Player(), enemy=Enemy())
    last = time.perf_counter()

    while True:
        now = time.perf_counter()
        delta = min(now - last, 0.05)
        last = now

        height, width = stdscr.getmaxyx()
        playable_height = max(8, height - 1)
        frame = build_frame(width, playable_height, state, MAP_LAYOUT)

        for row, line in enumerate(frame):
            try:
                stdscr.addstr(row, 0, line[:width])
            except curses.error:
                pass

        footer = " move: wasd | turn: arrows | shoot: space | q: quit "
        try:
            stdscr.addstr(playable_height, 0, footer[:width])
        except curses.error:
            pass

        stdscr.refresh()
        key = stdscr.getch()
        if not handle_input(state, key, delta, MAP_LAYOUT):
            break
        time.sleep(0.01)


def main() -> None:
    curses.wrapper(game_loop)


if __name__ == "__main__":
    main()
