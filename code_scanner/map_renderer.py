# code_scanner/map_renderer.py
import random
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from code_scanner.issues import Issue

# Color IDs (used as curses color pair indices)
COL_DEFAULT = 0
COL_WALL = 1
COL_ROBOT = 2
COL_FILE_OK = 3
COL_FILE_WARN = 4
COL_FILE_DANGER = 5
COL_DOORWAY = 6
COL_FLOOR = 7
COL_DECOR = 8
COL_TITLE = 9
COL_STATUS = 10
COL_STAR = 11
COL_PLANET = 12
COL_PLANET_NAME = 13

# Floor tile patterns (planet surface)
FLOOR_TILES = ["·", "·", "·", "·", " ", " ", "·", " "]

# Spaceship decorations on planet surface
DECORATIONS = [
    ("╤", COL_DECOR),
    ("◇", COL_DECOR),
    ("⊡", COL_DECOR),
    ("░", COL_DECOR),
    ("⌂", COL_DECOR),
    ("∷", COL_DECOR),
    ("⍟", COL_DECOR),
]

# Star map background characters
STAR_CHARS = [
    (".", COL_STAR),
    (".", COL_STAR),
    (".", COL_STAR),
    ("+", COL_STAR),
    ("*", COL_STAR),
    (" ", COL_DEFAULT),
    (" ", COL_DEFAULT),
    (" ", COL_DEFAULT),
    (" ", COL_DEFAULT),
    (" ", COL_DEFAULT),
    (" ", COL_DEFAULT),
    (" ", COL_DEFAULT),
]

ROBOT_SPRITE = "[◉]"
ROBOT_WIDTH = 3

# Planet ASCII art template (5 lines tall, ~8 chars wide)
PLANET_ART = [
    "  .--.  ",
    " /    \\ ",
    "(  {}  )",
    " \\    / ",
    "  '--'  ",
]
PLANET_WIDTH = 8
PLANET_HEIGHT = 5


@dataclass
class FileNode:
    name: str
    issue_count: int
    issues: list[Issue] = field(default_factory=list)


@dataclass
class Room:
    path: str
    files: list[FileNode] = field(default_factory=list)
    doorways: list[str] = field(default_factory=list)
    parent: str | None = None


@dataclass
class PlacedObject:
    x: int
    y: int
    label: str
    file_node: FileNode | None = None
    doorway_path: str | None = None


@dataclass
class Planet:
    x: int
    y: int
    room_path: str
    name: str
    issue_count: int


@dataclass
class ColorCell:
    char: str = " "
    color: int = COL_DEFAULT


def build_room_graph(issues: list[Issue]) -> dict[str, Room]:
    dir_issues: dict[str, dict[str, list[Issue]]] = {}

    for issue in issues:
        parts = PurePosixPath(issue.file_path)
        dir_path = str(parts.parent)
        file_name = parts.name

        if dir_path not in dir_issues:
            dir_issues[dir_path] = {}
        if file_name not in dir_issues[dir_path]:
            dir_issues[dir_path][file_name] = []
        dir_issues[dir_path][file_name].append(issue)

    rooms: dict[str, Room] = {}
    for dir_path, files in dir_issues.items():
        file_nodes = []
        for fname, file_issues in files.items():
            file_nodes.append(FileNode(name=fname, issue_count=len(file_issues), issues=file_issues))

        parent = str(PurePosixPath(dir_path).parent)
        if parent == "." or parent == dir_path:
            parent = None

        rooms[dir_path] = Room(path=dir_path, files=file_nodes, parent=parent)

    for room_path, room in rooms.items():
        for other_path in rooms:
            if other_path == room_path:
                continue
            other_parent = str(PurePosixPath(other_path).parent)
            if other_parent == room_path:
                room.doorways.append(other_path)

    return rooms


# ─── STAR MAP RENDERING ──────────────────────────────────────────────────────


def _find_top_level_rooms(rooms: dict[str, Room]) -> dict[str, list[str]]:
    """Group rooms by their top-level directory. Returns {top_level_path: [all_room_paths_under_it]}."""
    all_paths = sorted(rooms.keys(), key=lambda p: p.count("/"))
    top_levels: dict[str, list[str]] = {}

    for path in all_paths:
        # Check if this path is a child of any existing top-level
        found_parent = False
        for top in top_levels:
            if path.startswith(top + "/"):
                top_levels[top].append(path)
                found_parent = True
                break
        if not found_parent:
            top_levels[path] = [path]

    return top_levels


def _place_planets(rooms: dict[str, Room], width: int, height: int) -> list[Planet]:
    planets = []

    # Only create planets for top-level directories; merge children into them
    top_level_groups = _find_top_level_rooms(rooms)
    count = len(top_level_groups)
    if count == 0:
        return planets

    # Arrange planets in a grid-like spread across the screen
    cols = max(1, min(4, count))
    rows_needed = (count + cols - 1) // cols
    col_spacing = width // (cols + 1)
    row_spacing = height // (rows_needed + 1)

    for idx, (top_path, child_paths) in enumerate(top_level_groups.items()):
        col = idx % cols
        row = idx // cols
        x = col_spacing * (col + 1) - PLANET_WIDTH // 2
        y = row_spacing * (row + 1) - PLANET_HEIGHT // 2
        x = max(2, min(x, width - PLANET_WIDTH - 2))
        y = max(1, min(y, height - PLANET_HEIGHT - 2))

        # Sum issues across all child rooms
        total_issues = 0
        for cp in child_paths:
            if cp in rooms:
                total_issues += sum(f.issue_count for f in rooms[cp].files)

        name = PurePosixPath(top_path).name if top_path != "." else "(root)"
        planets.append(Planet(x=x, y=y, room_path=top_path, name=name, issue_count=total_issues))

    return planets


def render_star_map(
    rooms: dict[str, Room],
    robot_pos: tuple[int, int],
    width: int,
    height: int,
) -> tuple[list[list[tuple[str, int]]], list[Planet]]:
    grid: list[list[ColorCell]] = [[ColorCell() for _ in range(width)] for _ in range(height)]

    # Fill starfield background
    rng = random.Random(12345)
    for y in range(height):
        for x in range(width):
            char, col = STAR_CHARS[rng.randint(0, len(STAR_CHARS) - 1)]
            grid[y][x] = ColorCell(char=char, color=col)

    # Place planets
    planets = _place_planets(rooms, width, height)
    for planet in planets:
        # Determine planet color by issue severity
        if planet.issue_count >= 5:
            pcol = COL_FILE_DANGER
        elif planet.issue_count >= 2:
            pcol = COL_FILE_WARN
        else:
            pcol = COL_PLANET

        # Draw planet ASCII art
        # Center marker for the planet body
        fill = "!!" if planet.issue_count >= 3 else "! " if planet.issue_count >= 1 else "  "
        art_lines = [
            "  .--.  ",
            " /    \\ ",
            f"( {fill}   )",
            " \\    / ",
            "  '--'  ",
        ]
        for dy, art_line in enumerate(art_lines):
            for dx, ch in enumerate(art_line):
                px = planet.x + dx
                py = planet.y + dy
                if 0 <= px < width and 0 <= py < height and ch != " ":
                    grid[py][px] = ColorCell(char=ch, color=pcol)

        # Draw planet name below
        name_x = planet.x + (PLANET_WIDTH - len(planet.name)) // 2
        name_y = planet.y + PLANET_HEIGHT
        for ci, ch in enumerate(planet.name):
            px = name_x + ci
            if 0 <= px < width and 0 <= name_y < height:
                grid[name_y][px] = ColorCell(char=ch, color=COL_PLANET_NAME)

    # Place robot/ship
    rx, ry = robot_pos
    for ci, ch in enumerate(ROBOT_SPRITE):
        px = rx + ci
        if 0 <= px < width and 0 <= ry < height:
            grid[ry][px] = ColorCell(char=ch, color=COL_ROBOT)

    # Convert to color_lines format
    color_lines: list[list[tuple[str, int]]] = []
    for row in grid:
        color_lines.append([(cell.char, cell.color) for cell in row])

    return color_lines, planets


# ─── PLANET SURFACE RENDERING ────────────────────────────────────────────────


def _place_objects(room: Room, inner_w: int, inner_h: int) -> list[PlacedObject]:
    objects: list[PlacedObject] = []
    total = len(room.files)
    if total == 0:
        return objects

    cols = max(1, min(3, inner_w // 25))
    col_spacing = inner_w // (cols + 1)
    row_spacing = max(3, inner_h // (total // cols + 3))

    idx = 0
    for fnode in room.files:
        marker = "!" * min(fnode.issue_count, 3)
        label = f"[{fnode.name}]{marker}"
        col = idx % cols
        row = idx // cols
        x = col_spacing * (col + 1) - len(label) // 2
        y = 2 + row * row_spacing
        x = max(1, min(x, inner_w - len(label) - 1))
        y = min(y, inner_h - 3)
        objects.append(PlacedObject(x=x, y=y, label=label, file_node=fnode))
        idx += 1

    return objects


def _fill_floor(grid: list[list[ColorCell]], inner_w: int, inner_h: int, seed: int):
    rng = random.Random(seed)
    for y in range(inner_h):
        for x in range(inner_w):
            if grid[y][x].char == " ":
                tile = FLOOR_TILES[rng.randint(0, len(FLOOR_TILES) - 1)]
                grid[y][x] = ColorCell(char=tile, color=COL_FLOOR)


def _place_decorations(grid: list[list[ColorCell]], inner_w: int, inner_h: int, seed: int, count: int = 8):
    rng = random.Random(seed + 42)
    placed = 0
    attempts = 0
    while placed < count and attempts < count * 10:
        attempts += 1
        x = rng.randint(1, inner_w - 2)
        y = rng.randint(1, inner_h - 2)
        if grid[y][x].color == COL_FLOOR and grid[y][x].char in ("·", " "):
            decor_char, decor_col = DECORATIONS[rng.randint(0, len(DECORATIONS) - 1)]
            grid[y][x] = ColorCell(char=decor_char, color=decor_col)
            placed += 1


def render_planet_surface(
    room: Room,
    robot_pos: tuple[int, int],
    width: int,
    height: int,
) -> tuple[list[list[tuple[str, int]]], list[PlacedObject]]:
    inner_w = width - 4
    inner_h = height - 4

    if inner_w < 20 or inner_h < 8:
        inner_w = max(inner_w, 20)
        inner_h = max(inner_h, 8)

    seed = hash(room.path) & 0xFFFFFFFF

    grid: list[list[ColorCell]] = [[ColorCell() for _ in range(inner_w)] for _ in range(inner_h)]

    _fill_floor(grid, inner_w, inner_h, seed)
    _place_decorations(grid, inner_w, inner_h, seed)

    # Place file objects
    placed = _place_objects(room, inner_w, inner_h)
    for obj in placed:
        if obj.file_node:
            if obj.file_node.issue_count >= 3:
                col = COL_FILE_DANGER
            elif obj.file_node.issue_count >= 1:
                col = COL_FILE_WARN
            else:
                col = COL_FILE_OK
        else:
            col = COL_DEFAULT

        for ci, ch in enumerate(obj.label):
            px = obj.x + ci
            if 0 <= px < inner_w and 0 <= obj.y < inner_h:
                grid[obj.y][px] = ColorCell(char=ch, color=col)

    # Place robot sprite
    rx, ry = robot_pos
    for ci, ch in enumerate(ROBOT_SPRITE):
        px = rx + ci
        if 0 <= px < inner_w and 0 <= ry < inner_h:
            grid[ry][px] = ColorCell(char=ch, color=COL_ROBOT)

    # Build framed output
    planet_name = PurePosixPath(room.path).name or room.path
    title = f" Planet: {planet_name}/ "

    color_lines: list[list[tuple[str, int]]] = []

    # Top wall
    top_line: list[tuple[str, int]] = []
    top_bar = "═" * inner_w
    title_start = (inner_w - len(title)) // 2
    top_bar = top_bar[:title_start] + title + top_bar[title_start + len(title):]
    for ch in "  ╔" + top_bar + "╗":
        if ch in title and ch not in ("╔", "╗", "═"):
            top_line.append((ch, COL_TITLE))
        elif ch in ("╔", "╗", "═"):
            top_line.append((ch, COL_WALL))
        else:
            top_line.append((ch, COL_DEFAULT))
    color_lines.append(top_line)

    # Room content rows
    for row_idx in range(inner_h):
        line: list[tuple[str, int]] = []
        line.append((" ", COL_DEFAULT))
        line.append((" ", COL_DEFAULT))
        line.append(("║", COL_WALL))

        for col_idx in range(inner_w):
            cell = grid[row_idx][col_idx]
            line.append((cell.char, cell.color))

        line.append(("║", COL_WALL))
        color_lines.append(line)

    # Bottom wall
    bottom_line: list[tuple[str, int]] = []
    for ch in "  ╚" + "═" * inner_w + "╝":
        if ch in ("╚", "╝", "═"):
            bottom_line.append((ch, COL_WALL))
        else:
            bottom_line.append((ch, COL_DEFAULT))
    color_lines.append(bottom_line)

    return color_lines, placed
