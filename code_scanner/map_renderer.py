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


def render_room(room: Room, robot_pos: tuple[int, int], width: int, height: int) -> list[str]:
    inner_width = max(width - 6, 30)
    lines: list[str] = []

    title = f" {room.path}/ "
    lines.append("  +" + "-" * inner_width + "+")
    lines.append("  |" + title.ljust(inner_width) + "|")
    lines.append("  +" + "-" * inner_width + "+")
    lines.append("  |" + " " * inner_width + "|")

    for fnode in room.files:
        marker = "!" * min(fnode.issue_count, 3)
        label = f"  [{fnode.name}]{marker}"
        padding = inner_width - len(label)
        lines.append("  |" + label + " " * max(padding, 0) + "|")

    lines.append("  |" + " " * inner_width + "|")

    for doorway in room.doorways:
        dir_name = PurePosixPath(doorway).name
        dw_label = f"  --> {dir_name}/"
        padding = inner_width - len(dw_label)
        lines.append("  |" + dw_label + " " * max(padding, 0) + "|")

    lines.append("  |" + " " * inner_width + "|")

    # Place robot
    rx, ry = robot_pos
    if 3 <= ry < len(lines) and 4 <= rx < inner_width + 2:
        row_list = list(lines[ry])
        label = "[@]"
        for ci, ch in enumerate(label):
            if rx + ci < len(row_list) - 1:
                row_list[rx + ci] = ch
        lines[ry] = "".join(row_list)

    lines.append("  +" + "-" * inner_width + "+")
    return lines
