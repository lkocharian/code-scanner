# tests/test_map_renderer.py
from code_scanner.map_renderer import (
    build_room_graph, render_star_map, render_planet_surface, Room,
    COL_WALL, COL_ROBOT, COL_FILE_WARN, COL_FLOOR, COL_DECOR,
    COL_STAR, COL_PLANET, COL_PLANET_NAME,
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


def test_render_star_map_has_starfield_and_planets():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="lib/util.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)

    color_lines, planets = render_star_map(rooms, (4, 3), 60, 20)

    assert len(color_lines) > 0
    assert len(planets) == 2

    # Check colors used include stars and planets
    colors_used = set()
    for line in color_lines:
        for _, col in line:
            colors_used.add(col)

    assert COL_STAR in colors_used or COL_DEFAULT in colors_used
    assert COL_ROBOT in colors_used
    assert COL_PLANET in colors_used or COL_FILE_WARN in colors_used

    # Planet names should appear
    planet_names = {p.name for p in planets}
    assert "src" in planet_names
    assert "lib" in planet_names


def test_star_map_merges_child_directories_into_parent_planet():
    issues = [
        Issue(type="complexity", file_path="code_scanner/ui.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="code_scanner/analyzers/complexity.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)

    color_lines, planets = render_star_map(rooms, (4, 3), 60, 20)

    # Should be ONE planet (code_scanner), not two separate ones
    assert len(planets) == 1
    assert planets[0].name == "code_scanner"
    # Issue count should include child dirs
    assert planets[0].issue_count == 2


def test_render_planet_surface_has_floor_and_files():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["src"]

    color_lines, placed = render_planet_surface(room, (4, 3), 60, 20)

    colors_used = set()
    all_chars = ""
    for line in color_lines:
        for ch, col in line:
            colors_used.add(col)
            all_chars += ch

    assert COL_FLOOR in colors_used
    assert COL_DECOR in colors_used
    assert COL_WALL in colors_used
    assert COL_ROBOT in colors_used
    assert "[◉]" in all_chars
    assert "app.py" in all_chars

    assert len(placed) == 1
    assert "app.py" in placed[0].label


def test_render_planet_surface_title():
    issues = [
        Issue(type="complexity", file_path="code_scanner/ui.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    room = rooms["code_scanner"]

    color_lines, placed = render_planet_surface(room, (4, 3), 60, 20)

    all_chars = "".join(ch for line in color_lines for ch, _ in line)
    assert "Planet: code_scanner/" in all_chars
