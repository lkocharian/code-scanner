# code_scanner/explore.py
import curses
import time
import threading
from pathlib import Path

from code_scanner.issues import Issue
from code_scanner.map_renderer import (
    build_room_graph, render_star_map, render_planet_surface,
    Room, PlacedObject, Planet, FileNode, ROBOT_WIDTH, PLANET_WIDTH, PLANET_HEIGHT,
    COL_DEFAULT, COL_WALL, COL_ROBOT, COL_FILE_OK, COL_FILE_WARN,
    COL_FILE_DANGER, COL_DOORWAY, COL_FLOOR, COL_DECOR, COL_TITLE,
    COL_STATUS, COL_STAR, COL_PLANET, COL_PLANET_NAME,
)
from code_scanner.overlay import format_overlay_lines
from code_scanner.ai_suggestions import get_suggestion


def _init_colors():
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(COL_WALL, curses.COLOR_CYAN, -1)
    curses.init_pair(COL_ROBOT, curses.COLOR_GREEN, -1)
    curses.init_pair(COL_FILE_OK, curses.COLOR_WHITE, -1)
    curses.init_pair(COL_FILE_WARN, curses.COLOR_YELLOW, -1)
    curses.init_pair(COL_FILE_DANGER, curses.COLOR_RED, -1)
    curses.init_pair(COL_DOORWAY, curses.COLOR_MAGENTA, -1)
    curses.init_pair(COL_FLOOR, 8 if curses.COLORS >= 16 else curses.COLOR_WHITE, -1)
    curses.init_pair(COL_DECOR, curses.COLOR_BLUE, -1)
    curses.init_pair(COL_TITLE, curses.COLOR_CYAN, -1)
    curses.init_pair(COL_STATUS, curses.COLOR_GREEN, -1)
    curses.init_pair(COL_STAR, 8 if curses.COLORS >= 16 else curses.COLOR_WHITE, -1)
    curses.init_pair(COL_PLANET, curses.COLOR_CYAN, -1)
    curses.init_pair(COL_PLANET_NAME, curses.COLOR_WHITE, -1)


class ExploreState:
    def __init__(self, rooms: dict[str, Room]):
        self.rooms = rooms
        self.robot_pos = (4, 5)
        self.mode = "starmap"  # "starmap" or "surface"
        self.current_planet: str | None = None
        self.overlay_visible = False
        self.overlay_issue: Issue | None = None
        self.overlay_suggestion: str | None = None
        self._suggestion_loading = False

    def land_on_planet(self, room_path: str):
        if room_path in self.rooms:
            self.current_planet = room_path
            self.mode = "surface"
            self.robot_pos = (4, 5)

    def get_merged_room(self) -> Room | None:
        """Get a merged room containing files from the planet and all child dirs."""
        if not self.current_planet:
            return None
        base = self.current_planet
        merged_files: list[FileNode] = []
        for path, room in self.rooms.items():
            if path == base or path.startswith(base + "/"):
                for fnode in room.files:
                    # Prefix with relative sub-path for clarity
                    if path != base:
                        rel = path[len(base) + 1:]
                        display_name = f"{rel}/{fnode.name}"
                    else:
                        display_name = fnode.name
                    merged_files.append(FileNode(
                        name=display_name,
                        issue_count=fnode.issue_count,
                        issues=fnode.issues,
                    ))
        if not merged_files:
            return None
        from pathlib import PurePosixPath
        name = PurePosixPath(base).name or base
        return Room(path=base, files=merged_files)

    def launch_to_starmap(self):
        self.mode = "starmap"
        self.current_planet = None
        self.robot_pos = (4, 5)

    @property
    def current_room(self) -> Room | None:
        if self.current_planet and self.current_planet in self.rooms:
            return self.rooms[self.current_planet]
        return None

    def move(self, dy: int, dx: int, max_y: int, max_x: int):
        new_y = self.robot_pos[1] + dy
        new_x = self.robot_pos[0] + dx
        if 0 <= new_x < max_x - ROBOT_WIDTH and 0 <= new_y < max_y:
            self.robot_pos = (new_x, new_y)

    def show_overlay(self, issue: Issue):
        self.overlay_visible = True
        self.overlay_issue = issue
        self.overlay_suggestion = None
        self._suggestion_loading = True

    def hide_overlay(self):
        self.overlay_visible = False
        self.overlay_issue = None
        self.overlay_suggestion = None
        self._suggestion_loading = False


def _read_source_snippet(file_path: str, line_number: int, context: int = 50) -> str:
    try:
        lines = Path(file_path).read_text().splitlines()
        start = max(0, line_number - 5)
        end = min(len(lines), line_number + context)
        return "\n".join(lines[start:end])
    except OSError:
        return "(source unavailable)"


def _fetch_suggestion_async(state: ExploreState):
    try:
        if state.overlay_issue is None:
            return
        issue = state.overlay_issue
        snippet = _read_source_snippet(issue.file_path, issue.line_number)
        suggestion = get_suggestion(issue, snippet)
        state.overlay_suggestion = suggestion
    except Exception:
        state.overlay_suggestion = "AI suggestion unavailable."
    finally:
        state._suggestion_loading = False


def _find_nearby_planet(robot_pos: tuple[int, int], planets: list[Planet]) -> Planet | None:
    rx, ry = robot_pos
    for planet in planets:
        # Check if robot overlaps with planet's bounding box (with some padding)
        if (planet.x - 2 <= rx <= planet.x + PLANET_WIDTH + 2 and
                planet.y - 1 <= ry <= planet.y + PLANET_HEIGHT + 1):
            return planet
    return None


def _find_nearby_file(robot_pos: tuple[int, int], placed: list[PlacedObject]) -> Issue | None:
    rx, ry = robot_pos
    proximity = 2
    for obj in placed:
        if obj.file_node is None:
            continue
        if abs(ry - obj.y) <= proximity and obj.x - proximity <= rx <= obj.x + len(obj.label) + proximity:
            if obj.file_node.issues:
                return obj.file_node.issues[0]
    return None


def _draw_color_lines(stdscr, color_lines: list[list[tuple[str, int]]], height: int, width: int):
    for row_idx, line in enumerate(color_lines):
        if row_idx >= height - 1:
            break
        col = 0
        for char, color_id in line:
            if col >= width - 1:
                break
            try:
                attr = curses.color_pair(color_id)
                if color_id == COL_ROBOT:
                    attr |= curses.A_BOLD
                elif color_id == COL_WALL:
                    attr |= curses.A_BOLD
                elif color_id == COL_FILE_DANGER:
                    attr |= curses.A_BOLD
                elif color_id == COL_TITLE:
                    attr |= curses.A_BOLD
                elif color_id == COL_PLANET:
                    attr |= curses.A_BOLD
                elif color_id == COL_PLANET_NAME:
                    attr |= curses.A_BOLD
                stdscr.addch(row_idx, col, char, attr)
            except curses.error:
                pass
            col += 1


def run_explore(issues: list[Issue]):
    if not issues:
        print("  [◉_◉] >>> NO ISSUES FOUND. NOTHING TO EXPLORE.")
        return

    rooms = build_room_graph(issues)
    if not rooms:
        print("  [◉_◉] >>> NO ISSUES FOUND. NOTHING TO EXPLORE.")
        return

    state = ExploreState(rooms)

    def _main(stdscr):
        curses.curs_set(0)
        stdscr.nodelay(False)
        stdscr.keypad(True)
        _init_colors()

        while True:
            stdscr.clear()
            height, width = stdscr.getmaxyx()

            if state.mode == "starmap":
                _render_starmap_frame(stdscr, state, rooms, height, width)
            else:
                _render_surface_frame(stdscr, state, height, width)

            stdscr.refresh()

            stdscr.nodelay(state.overlay_visible)
            key = stdscr.getch()

            if state.overlay_visible:
                if key == 27:
                    state.hide_overlay()
                else:
                    time.sleep(0.2)
                continue

            if key == ord("q"):
                if state.mode == "surface":
                    state.launch_to_starmap()
                else:
                    break
            elif key == curses.KEY_UP:
                max_y = height - 2 if state.mode == "starmap" else height - 6
                max_x = width - 2 if state.mode == "starmap" else width - 6
                state.move(-1, 0, max_y, max_x)
            elif key == curses.KEY_DOWN:
                max_y = height - 2 if state.mode == "starmap" else height - 6
                max_x = width - 2 if state.mode == "starmap" else width - 6
                state.move(1, 0, max_y, max_x)
            elif key == curses.KEY_LEFT:
                max_y = height - 2 if state.mode == "starmap" else height - 6
                max_x = width - 2 if state.mode == "starmap" else width - 6
                state.move(0, -1, max_y, max_x)
            elif key == curses.KEY_RIGHT:
                max_y = height - 2 if state.mode == "starmap" else height - 6
                max_x = width - 2 if state.mode == "starmap" else width - 6
                state.move(0, 1, max_y, max_x)
            elif key == 27:  # Esc
                if state.mode == "surface":
                    state.launch_to_starmap()
            elif key in (curses.KEY_ENTER, 10, 13):
                if state.mode == "starmap":
                    _handle_starmap_interact(stdscr, state, rooms, height, width)
                else:
                    _handle_surface_interact(stdscr, state, height, width)

    curses.wrapper(_main)


def _render_starmap_frame(stdscr, state: ExploreState, rooms: dict[str, Room], height: int, width: int):
    color_lines, planets = render_star_map(rooms, state.robot_pos, width, height - 1)
    _draw_color_lines(stdscr, color_lines, height, width)

    status = " [◉] STAR MAP  |  ←↑↓→ Fly  Enter: Land  q: Quit"
    try:
        stdscr.addnstr(height - 1, 0, status, width - 1, curses.color_pair(COL_STATUS) | curses.A_BOLD)
    except curses.error:
        pass


def _render_surface_frame(stdscr, state: ExploreState, height: int, width: int):
    room = state.get_merged_room()
    if room is None:
        return

    color_lines, placed = render_planet_surface(room, state.robot_pos, width, height - 1)
    _draw_color_lines(stdscr, color_lines, height, width)

    status = " [◉] PLANET SURFACE  |  ←↑↓→ Move  Enter: Inspect  Esc/q: Launch"
    try:
        stdscr.addnstr(height - 1, 0, status, width - 1, curses.color_pair(COL_STATUS) | curses.A_BOLD)
    except curses.error:
        pass

    # Overlay
    if state.overlay_visible and state.overlay_issue:
        ov_width = min(width - 4, 60)
        ov_height = min(height - 4, 20)
        ov_lines = format_overlay_lines(
            state.overlay_issue, state.overlay_suggestion, ov_width, ov_height
        )
        start_y = (height - ov_height) // 2
        start_x = (width - ov_width) // 2
        for i, ov_line in enumerate(ov_lines):
            if start_y + i < height - 1:
                try:
                    stdscr.addnstr(
                        start_y + i, start_x, ov_line, ov_width,
                        curses.color_pair(COL_WALL)
                    )
                except curses.error:
                    pass


def _handle_starmap_interact(stdscr, state: ExploreState, rooms: dict[str, Room], height: int, width: int):
    color_lines, planets = render_star_map(rooms, state.robot_pos, width, height - 1)
    planet = _find_nearby_planet(state.robot_pos, planets)
    if planet:
        state.land_on_planet(planet.room_path)


def _handle_surface_interact(stdscr, state: ExploreState, height: int, width: int):
    room = state.get_merged_room()
    if room is None:
        return

    color_lines, placed = render_planet_surface(room, state.robot_pos, width, height - 1)
    target = _find_nearby_file(state.robot_pos, placed)
    if target:
        state.show_overlay(target)
        thread = threading.Thread(target=_fetch_suggestion_async, args=(state,), daemon=True)
        thread.start()
