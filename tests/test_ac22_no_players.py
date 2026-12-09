"""AC-22: when the age and potential filters leave no players, Who to sign shows a note, not an error."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")


def _slider(app, label):
    return [s for s in app.sidebar.slider if s.label == label][0]


def test_ac22_no_players_shows_a_note_not_an_error():
    app = AppTest.from_file(APP, default_timeout=180)
    app.session_state["screen"] = "Who to sign"
    app.run()
    _slider(app, "Minimum potential").set_value(99).run()
    _slider(app, "Maximum age").set_value(18).run()
    assert not app.exception, [e.value for e in app.exception]
    assert any("No data for" in i.value for i in app.info)
    assert not app.dataframe  # the shortlist and pass-on tables are replaced by the note


def test_ac22_normal_filters_still_show_both_tables():
    app = AppTest.from_file(APP, default_timeout=180)
    app.session_state["screen"] = "Who to sign"
    app.run()
    assert not app.exception and not app.info
    assert len(app.dataframe) == 2
