# tests/test_map_renderer.py
from code_scanner.map_renderer import build_room_graph, render_room, Room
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


def test_render_room_returns_spatial_map():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["src"]

    lines, placed, doorway_rows, parent_row = render_room(room, (4, 3), 60, 20)

    # Should have box-drawing walls
    full_text = "\n".join(lines)
    assert "╔" in full_text
    assert "╚" in full_text
    assert "║" in full_text
    # Should contain the room title
    assert "src/" in full_text
    # Should contain the robot sprite
    assert "[◉]" in full_text
    # Should have placed the file object
    assert len(placed) == 1
    assert "app.py" in placed[0].label


def test_render_room_doorway_gaps():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["src"]

    lines, placed, doorway_rows, parent_row = render_room(room, (4, 3), 60, 20)

    # There should be a doorway row (gap in right wall)
    assert len(doorway_rows) == 1
    # The doorway row should have a space instead of ║ on the right
    for row_idx, dw_path in doorway_rows.items():
        # +1 for the top border line
        line = lines[row_idx + 1]
        assert line.rstrip().endswith(" ") or not line.rstrip().endswith("║")
