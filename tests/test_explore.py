# tests/test_explore.py
from code_scanner.explore import ExploreState
from code_scanner.issues import Issue
from code_scanner.map_renderer import build_room_graph


def test_explore_state_starts_on_starmap():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    assert state.mode == "starmap"
    assert state.current_planet is None
    assert state.overlay_visible is False


def test_explore_state_land_on_planet():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    state.land_on_planet("src")
    assert state.mode == "surface"
    assert state.current_planet == "src"
    assert state.current_room is not None
    assert state.current_room.path == "src"


def test_explore_state_launch_back_to_starmap():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    state.land_on_planet("src")
    state.launch_to_starmap()
    assert state.mode == "starmap"
    assert state.current_planet is None


def test_explore_state_show_hide_overlay():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    state.land_on_planet("src")
    issue = issues[0]
    state.show_overlay(issue)
    assert state.overlay_visible is True
    assert state.overlay_issue == issue

    state.hide_overlay()
    assert state.overlay_visible is False
    assert state.overlay_issue is None
