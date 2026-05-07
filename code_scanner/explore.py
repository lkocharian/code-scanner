# code_scanner/explore.py
import curses
import threading
from pathlib import Path

from code_scanner.issues import Issue
from code_scanner.map_renderer import (
    build_room_graph, render_room, Room, PlacedObject, ROBOT_WIDTH,
)
from code_scanner.overlay import format_overlay_lines
from code_scanner.ai_suggestions import get_suggestion


class ExploreState:
    def __init__(self, rooms: dict[str, Room]):
        self.rooms = rooms
        self.current_room_path = self._find_start_room()
        self.robot_pos = (4, 5)
        self.overlay_visible = False
        self.overlay_issue: Issue | None = None
        self.overlay_suggestion: str | None = None
        self._suggestion_loading = False

    def _find_start_room(self) -> str:
        if not self.rooms:
            return ""
        return min(self.rooms.keys(), key=lambda p: p.count("/"))

    @property
    def current_room(self) -> Room:
        return self.rooms[self.current_room_path]

    def enter_room(self, room_path: str):
        if room_path in self.rooms:
            self.current_room_path = room_path
            self.robot_pos = (4, 5)

    def go_back(self):
        parent = self.current_room.parent
        if parent and parent in self.rooms:
            self.current_room_path = parent
            self.robot_pos = (4, 5)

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
    if state.overlay_issue is None:
        return
    issue = state.overlay_issue
    snippet = _read_source_snippet(issue.file_path, issue.line_number)
    suggestion = get_suggestion(issue, snippet)
    state.overlay_suggestion = suggestion
    state._suggestion_loading = False


def _find_nearby_object(
    robot_pos: tuple[int, int],
    placed: list[PlacedObject],
    doorway_rows: dict[int, str],
    parent_row: int,
    inner_w: int,
    room: Room,
) -> Issue | str | None:
    rx, ry = robot_pos
    proximity = 2

    # Check file objects
    for obj in placed:
        if obj.file_node is None:
            continue
        if abs(ry - obj.y) <= proximity and obj.x - proximity <= rx <= obj.x + len(obj.label) + proximity:
            if obj.file_node.issues:
                return obj.file_node.issues[0]

    # Check doorway gaps (right wall)
    for dw_row, dw_path in doorway_rows.items():
        if abs(ry - dw_row) <= proximity and rx >= inner_w - 15:
            return dw_path

    # Check parent doorway (left wall)
    if room.parent and abs(ry - parent_row) <= proximity and rx <= 5:
        return "__parent__"

    return None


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

        while True:
            stdscr.clear()
            height, width = stdscr.getmaxyx()

            inner_w = width - 4
            inner_h = height - 4

            room_lines, placed, doorway_rows, parent_row = render_room(
                state.current_room, state.robot_pos, width, height
            )
            for i, line in enumerate(room_lines):
                if i < height - 1:
                    try:
                        stdscr.addnstr(i, 0, line, width - 1)
                    except curses.error:
                        pass

            status = " [◉] Move: ←↑↓→  Interact: Enter  Back: Esc  Quit: q"
            try:
                stdscr.addnstr(height - 1, 0, status, width - 1)
            except curses.error:
                pass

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
                            stdscr.addnstr(start_y + i, start_x, ov_line, ov_width)
                        except curses.error:
                            pass

            stdscr.refresh()

            key = stdscr.getch()

            if state.overlay_visible:
                if key == 27:  # Esc
                    state.hide_overlay()
                continue

            if key == ord("q"):
                break
            elif key == curses.KEY_UP:
                state.move(-1, 0, inner_h, inner_w)
            elif key == curses.KEY_DOWN:
                state.move(1, 0, inner_h, inner_w)
            elif key == curses.KEY_LEFT:
                state.move(0, -1, inner_h, inner_w)
            elif key == curses.KEY_RIGHT:
                state.move(0, 1, inner_h, inner_w)
            elif key == 27:  # Esc — go back
                state.go_back()
            elif key in (curses.KEY_ENTER, 10, 13):
                target = _find_nearby_object(
                    state.robot_pos, placed, doorway_rows, parent_row, inner_w, state.current_room
                )
                if isinstance(target, Issue):
                    state.show_overlay(target)
                    thread = threading.Thread(target=_fetch_suggestion_async, args=(state,))
                    thread.daemon = True
                    thread.start()
                elif target == "__parent__":
                    state.go_back()
                elif isinstance(target, str):
                    state.enter_room(target)

    curses.wrapper(_main)
