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

# Floor tile patterns
FLOOR_TILES = ["·", "·", "·", "·", " ", " ", "·", " "]

# Spaceship decorations — placed randomly in empty space
DECORATIONS = [
    ("╤", COL_DECOR),     # conduit
    ("◇", COL_DECOR),     # power node
    ("⊡", COL_DECOR),     # floor panel
    ("░", COL_DECOR),     # grating
    ("⌂", COL_DECOR),     # console
    ("∷", COL_DECOR),     # data port
    ("⍟", COL_DECOR),     # airlock indicator
]

ROBOT_SPRITE = "[◉]"
ROBOT_WIDTH = 3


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


def _place_objects(room: Room, inner_w: int, inner_h: int) -> list[PlacedObject]:
    objects: list[PlacedObject] = []
    total = len(room.files) + len(room.doorways)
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


def render_room(room: Room, robot_pos: tuple[int, int], width: int, height: int):
    inner_w = width - 4
    inner_h = height - 4

    if inner_w < 20 or inner_h < 8:
        inner_w = max(inner_w, 20)
        inner_h = max(inner_h, 8)

    # Use room path as seed for consistent decoration placement
    seed = hash(room.path) & 0xFFFFFFFF

    # Initialize color grid
    grid: list[list[ColorCell]] = [[ColorCell() for _ in range(inner_w)] for _ in range(inner_h)]

    # Fill floor tiles
    _fill_floor(grid, inner_w, inner_h, seed)

    # Place spaceship decorations
    _place_decorations(grid, inner_w, inner_h, seed)

    # Place file objects on the grid
    placed = _place_objects(room, inner_w, inner_h)
    for obj in placed:
        # Determine color based on issue severity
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

    # Determine doorway positions on the right wall
    doorway_rows: dict[int, str] = {}
    for di, doorway in enumerate(room.doorways):
        dir_name = PurePosixPath(doorway).name + "/"
        dw_row = inner_h // 2 + di * 3 - len(room.doorways)
        dw_row = max(1, min(dw_row, inner_h - 2))
        doorway_rows[dw_row] = doorway
        label = f"▶ {dir_name}"
        lx = inner_w - len(label) - 1
        for ci, ch in enumerate(label):
            px = lx + ci
            if 0 <= px < inner_w:
                grid[dw_row][px] = ColorCell(char=ch, color=COL_DOORWAY)

    # Parent room doorway on the left wall
    parent_row = inner_h // 2 if room.parent else -1
    if room.parent and 0 <= parent_row < inner_h:
        label = "◀ back"
        for ci, ch in enumerate(label):
            if ci < inner_w:
                grid[parent_row][ci] = ColorCell(char=ch, color=COL_DOORWAY)

    # Build output structures
    title = f" {room.path}/ "

    # Top wall
    top_bar = "═" * inner_w
    title_start = (inner_w - len(title)) // 2
    top_bar = top_bar[:title_start] + title + top_bar[title_start + len(title):]

    # Assemble lines and color map for curses rendering
    # Each "line" is a list of (char, color_pair) tuples
    color_lines: list[list[tuple[str, int]]] = []

    # Top border
    top_line = []
    for ch in "  ╔" + top_bar + "╗":
        if ch in ("╔", "╗", "═"):
            top_line.append((ch, COL_WALL))
        elif ch in title:
            top_line.append((ch, COL_TITLE))
        else:
            top_line.append((ch, COL_DEFAULT))
    color_lines.append(top_line)

    # Room content rows
    for row_idx in range(inner_h):
        line: list[tuple[str, int]] = []

        # Left margin
        line.append((" ", COL_DEFAULT))
        line.append((" ", COL_DEFAULT))

        # Left wall
        if row_idx == parent_row and room.parent:
            line.append((" ", COL_DOORWAY))
        else:
            line.append(("║", COL_WALL))

        # Grid cells
        for col_idx in range(inner_w):
            cell = grid[row_idx][col_idx]
            line.append((cell.char, cell.color))

        # Right wall
        if row_idx in doorway_rows:
            line.append((" ", COL_DOORWAY))
        else:
            line.append(("║", COL_WALL))

        color_lines.append(line)

    # Bottom border
    bottom_line = []
    for ch in "  ╚" + "═" * inner_w + "╝":
        if ch in ("╚", "╝", "═"):
            bottom_line.append((ch, COL_WALL))
        else:
            bottom_line.append((ch, COL_DEFAULT))
    color_lines.append(bottom_line)

    return color_lines, placed, doorway_rows, parent_row
