# tests/test_explore.py
from code_scanner.explore import ExploreState
from code_scanner.issues import Issue
from code_scanner.map_renderer import build_room_graph


def test_explore_state_initial_room():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    assert state.current_room_path == "src"
    assert state.robot_pos == (6, 4)
    assert state.overlay_visible is False


def test_explore_state_enter_doorway():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    state.enter_room("src/lib")
    assert state.current_room_path == "src/lib"


def test_explore_state_go_back():
    issues = [
        Issue(type="complexity", file_path="src/lib/helper.py",
              function_name="g", line_number=5, severity="medium", message="y", metrics={}),
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    state.enter_room("src/lib")
    state.go_back()
    assert state.current_room_path == "src"


def test_explore_state_show_hide_overlay():
    issues = [
        Issue(type="complexity", file_path="src/app.py",
              function_name="f", line_number=1, severity="high", message="x", metrics={}),
    ]
    rooms = build_room_graph(issues)
    state = ExploreState(rooms)

    issue = issues[0]
    state.show_overlay(issue)
    assert state.overlay_visible is True
    assert state.overlay_issue == issue

    state.hide_overlay()
    assert state.overlay_visible is False
    assert state.overlay_issue is None
