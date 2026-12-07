"""Performance and caching acceptance tests (Issue #31)."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def test_ac21_loaders_cached_with_filter_parameters():
    source = (ROOT / "streamlit_app.py").read_text()
    tree = ast.parse(source)

    loader_names = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("load_")
    }

    decorators = {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and any(
            (isinstance(d, ast.Call)
             and isinstance(d.func, ast.Attribute)
             and d.func.attr == "cache_data")
            for d in node.decorator_list
        )
        for node.name in [node.name]
    }

    assert loader_names
    assert loader_names <= decorators

    assert "ttl=600" in source
    assert 'load_shortlist(position_group: str, max_age: float | None = None, min_potential: float | None = None)' in source
    assert 'load_pass_on(position_group: str)' in source
