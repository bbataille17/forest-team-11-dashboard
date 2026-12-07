"""Screen 2 opens and shows its style tables (Issue #22)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")


def test_screen2_opens_with_its_class_table(engine):
    app = AppTest.from_file(APP, default_timeout=90).run()
    app.sidebar.radio[0].set_value("Styles of play").run()
    assert not app.exception, [e.value for e in app.exception]
    classes = app.dataframe[0].value
    assert list(classes.columns) == ["Style", "Class", "Points per match", "Team-seasons"]
    assert len(classes) > 0
