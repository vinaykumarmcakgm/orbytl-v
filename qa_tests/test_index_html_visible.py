from html.parser import HTMLParser
from pathlib import Path


class VisibleTextParser(HTMLParser):
    """Collect text a browser would expose from visible document content."""

    NON_VISIBLE_TAGS = {"head", "title", "meta", "link", "script", "style", "noscript"}

    def __init__(self):
        super().__init__()
        self._hidden_depth = 0
        self._text_parts = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = {name.lower(): (value or "") for name, value in attrs}
        style = attrs_dict.get("style", "").replace(" ", "").lower()
        is_hidden = (
            tag.lower() in self.NON_VISIBLE_TAGS
            or "hidden" in attrs_dict
            or "display:none" in style
            or "visibility:hidden" in style
        )
        if is_hidden or self._hidden_depth:
            self._hidden_depth += 1

    def handle_endtag(self, tag):
        if self._hidden_depth:
            self._hidden_depth -= 1

    def handle_data(self, data):
        if not self._hidden_depth:
            self._text_parts.append(data)

    @property
    def visible_text(self):
        return " ".join(part.strip() for part in self._text_parts if part.strip())


def test_root_index_html_exists_and_is_not_empty():
    index_path = Path("index.html")

    assert index_path.is_file(), "index.html must exist at the repository root"
    assert index_path.read_text(encoding="utf-8").strip(), "index.html must not be empty"


def test_hello_is_visible_body_text_not_only_metadata_or_hidden_content():
    parser = VisibleTextParser()
    parser.feed(Path("index.html").read_text(encoding="utf-8"))

    assert "Hello" in parser.visible_text, (
        "The rendered page must visibly include the exact text 'Hello'; "
        "placing it only in metadata, scripts, comments, or hidden elements is not sufficient."
    )
