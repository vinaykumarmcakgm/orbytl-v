from pathlib import Path


def test_index_html_exists_and_contains_hello_text():
    index_path = Path("index.html")
    assert index_path.exists()

    content = index_path.read_text(encoding="utf-8")
    assert content.strip() != ""
    assert "Hello" in content
