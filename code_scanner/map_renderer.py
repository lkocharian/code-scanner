# code_scanner/map_renderer.py
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from code_scanner.issues import Issue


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


ROBOT_SPRITE = "[◉]"
ROBOT_WIDTH = 3


@dataclass
class PlacedObject:
    x: int
    y: int
    label: str
    file_node: FileNode | None = None
    doorway_path: str | None = None


def _place_objects(room: Room, inner_w: int, inner_h: int) -> list[PlacedObject]:
    objects: list[PlacedObject] = []
    total = len(room.files) + len(room.doorways)
    if total == 0:
        return objects

    # Scatter files in the upper portion of the room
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


def render_room(room: Room, robot_pos: tuple[int, int], width: int, height: int) -> list[str]:
    inner_w = width - 4
    inner_h = height - 4

    if inner_w < 20 or inner_h < 8:
        inner_w = max(inner_w, 20)
        inner_h = max(inner_h, 8)

    grid = [[" " for _ in range(inner_w)] for _ in range(inner_h)]

    # Place file objects on the grid
    placed = _place_objects(room, inner_w, inner_h)
    for obj in placed:
        for ci, ch in enumerate(obj.label):
            px = obj.x + ci
            if 0 <= px < inner_w and 0 <= obj.y < inner_h:
                grid[obj.y][px] = ch

    # Place robot sprite
    rx, ry = robot_pos
    for ci, ch in enumerate(ROBOT_SPRITE):
        px = rx + ci
        if 0 <= px < inner_w and 0 <= ry < inner_h:
            grid[ry][px] = ch

    # Build the framed output with walls
    title = f" {room.path}/ "
    lines: list[str] = []

    # Top wall with title
    top_bar = "═" * inner_w
    title_start = (inner_w - len(title)) // 2
    top_bar = top_bar[:title_start] + title + top_bar[title_start + len(title):]
    lines.append("  ╔" + top_bar + "╗")

    # Room rows with walls (and doorway gaps)
    # Determine doorway positions on the right wall
    doorway_rows: dict[int, str] = {}
    for di, doorway in enumerate(room.doorways):
        dir_name = PurePosixPath(doorway).name + "/"
        dw_row = inner_h // 2 + di * 3 - len(room.doorways)
        dw_row = max(1, min(dw_row, inner_h - 2))
        doorway_rows[dw_row] = doorway
        # Place doorway label inside the grid near the right edge
        label = f"▶ {dir_name}"
        lx = inner_w - len(label) - 1
        for ci, ch in enumerate(label):
            px = lx + ci
            if 0 <= px < inner_w:
                grid[dw_row][px] = ch

    # Parent room doorway on the left wall
    parent_row = inner_h // 2 if room.parent else -1

    for row_idx in range(inner_h):
        row_content = "".join(grid[row_idx])

        # Left wall: gap if parent doorway
        if row_idx == parent_row and room.parent:
            left_wall = " "
        else:
            left_wall = "║"

        # Right wall: gap if child doorway
        if row_idx in doorway_rows:
            right_wall = " "
        else:
            right_wall = "║"

        lines.append("  " + left_wall + row_content + right_wall)

    # Bottom wall
    lines.append("  ╚" + "═" * inner_w + "╝")

    return lines, placed, doorway_rows, parent_row
