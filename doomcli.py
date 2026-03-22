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


@dataclass
class Player:
    x: float = 3.5
    y: float = 3.5
    angle: float = 0.0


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


def build_frame(width: int, height: int, player: Player, world_map: list[str]) -> list[str]:
    frame = [[" " for _ in range(width)] for _ in range(height)]

    for column in range(width):
        ray_angle = player.angle - FOV / 2 + (column / max(width - 1, 1)) * FOV
        distance = cast_ray(world_map, player.x, player.y, ray_angle)
        corrected = distance * math.cos(ray_angle - player.angle)
        wall_height = int(height / max(corrected, 0.1))
        ceiling = max(0, height // 2 - wall_height // 2)
        floor = min(height, height // 2 + wall_height // 2)
        wall_char = shade_for_distance(distance)

        for row in range(height):
            if row < ceiling:
                frame[row][column] = " "
            elif row < floor:
                frame[row][column] = wall_char
            else:
                frame[row][column] = floor_shade(row, height)

    hud = f" doomcli  x={player.x:4.1f} y={player.y:4.1f} a={math.degrees(player.angle)%360:6.1f}  q=quit "
    if height > 0:
        for idx, char in enumerate(hud[:width]):
            frame[0][idx] = char

    return ["".join(row) for row in frame]


def try_move(player: Player, dx: float, dy: float, world_map: list[str]) -> None:
    next_x = player.x + dx
    next_y = player.y + dy
    if not is_wall(world_map, next_x, player.y):
        player.x = next_x
    if not is_wall(world_map, player.x, next_y):
        player.y = next_y


def handle_input(player: Player, key: int, delta: float, world_map: list[str]) -> bool:
    if key in (ord("q"), ord("Q")):
        return False

    move_step = MOVE_SPEED * delta
    turn_step = TURN_SPEED * delta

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

    player.angle %= math.tau
    return True


def game_loop(stdscr: curses.window) -> None:
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    player = Player()
    last = time.perf_counter()

    while True:
        now = time.perf_counter()
        delta = min(now - last, 0.05)
        last = now

        height, width = stdscr.getmaxyx()
        playable_height = max(8, height - 1)
        frame = build_frame(width, playable_height, player, MAP_LAYOUT)

        for row, line in enumerate(frame):
            try:
                stdscr.addstr(row, 0, line[:width])
            except curses.error:
                pass

        footer = " move: wasd | turn: arrows | meme goal: prove cli doom is possible "
        try:
            stdscr.addstr(playable_height, 0, footer[:width])
        except curses.error:
            pass

        stdscr.refresh()
        key = stdscr.getch()
        if not handle_input(player, key, delta, MAP_LAYOUT):
            break
        time.sleep(0.01)


def main() -> None:
    curses.wrapper(game_loop)


if __name__ == "__main__":
    main()
