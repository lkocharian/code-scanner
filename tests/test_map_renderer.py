# tests/test_map_renderer.py
from code_scanner.map_renderer import (
    build_room_graph, render_room, Room,
    COL_WALL, COL_ROBOT, COL_FILE_WARN, COL_DOORWAY, COL_FLOOR, COL_DECOR,
)
from code_scanner.issues import Issue


def test_build_room_graph_groups_by_directory():
    issues = [
        Issue(type="complexity", file_path="code_scanner/ui.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="code_scanner/scanner.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
        Issue(type="documentation", file_path="code_scanner/analyzers/complexity.py",
              function_name="h", line_number=10, severity="low", message="z", metrics={}),
    ]
    rooms = build_room_graph(issues)

    assert "code_scanner" in rooms
    assert "code_scanner/analyzers" in rooms
    assert len(rooms) == 2

    cs_room = rooms["code_scanner"]
    assert len(cs_room.files) == 2
    assert any(f.name == "ui.py" for f in cs_room.files)
    assert any(f.name == "scanner.py" for f in cs_room.files)
    assert "code_scanner/analyzers" in cs_room.doorways


def test_build_room_graph_counts_issues_per_file():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="documentation", file_path="src/app.py",
              function_name="f", line_number=1, severity="low", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    src_room = rooms["src"]
    app_file = [f for f in src_room.files if f.name == "app.py"][0]
    assert app_file.issue_count == 2


def test_room_has_parent():
    issues = [
        Issue(type="complexity", file_path="a/b/c.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    assert rooms["a/b"].parent == "a"


def test_render_room_returns_color_grid():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["src"]

    color_lines, placed, doorway_rows, parent_row = render_room(room, (4, 3), 60, 20)

    # color_lines is a list of lists of (char, color_id) tuples
    assert len(color_lines) > 0
    assert isinstance(color_lines[0], list)
    assert isinstance(color_lines[0][0], tuple)

    # Flatten to check content
    all_chars = "".join(ch for line in color_lines for ch, _ in line)
    assert "╔" in all_chars
    assert "╚" in all_chars
    assert "src/" in all_chars
    assert "[◉]" in all_chars

    # Should have placed the file object
    assert len(placed) == 1
    assert "app.py" in placed[0].label


def test_render_room_has_floor_tiles_and_decorations():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["src"]

    color_lines, placed, doorway_rows, parent_row = render_room(room, (4, 3), 60, 20)

    # Check for floor tiles and decorations in color data
    colors_used = set()
    for line in color_lines:
        for _, col in line:
            colors_used.add(col)

    assert COL_FLOOR in colors_used
    assert COL_DECOR in colors_used
    assert COL_WALL in colors_used
    assert COL_ROBOT in colors_used


def test_render_room_doorway_gaps():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["src"]

    color_lines, placed, doorway_rows, parent_row = render_room(room, (4, 3), 60, 20)

    assert len(doorway_rows) == 1
    # Doorway content should use COL_DOORWAY
    doorway_colors = set()
    for row_idx, dw_path in doorway_rows.items():
        line = color_lines[row_idx + 1]  # +1 for top border
        for ch, col in line:
            if col == COL_DOORWAY:
                doorway_colors.add(col)
    assert COL_DOORWAY in doorway_colors
