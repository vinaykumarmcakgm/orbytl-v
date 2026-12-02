from html.parser import HTMLParser
from pathlib import Path


class VisibleBodyTextParser(HTMLParser):
    """Collect text that would be visible in the document body.

    This intentionally ignores content in non-rendered containers such as
    script/style/template and elements hidden with the common hidden/display:none
    or visibility:hidden mechanisms. The ticket requires the rendered page body
    to visibly include "Hello", not merely contain that string somewhere in the
    source.
    """

    NON_VISIBLE_TAGS = {"script", "style", "template", "head", "title", "meta", "link"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._stack = []
        self._body_depth = 0
        self.visible_text_chunks = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attr_dict = {name.lower(): (value or "") for name, value in attrs}
        style = attr_dict.get("style", "").replace(" ", "").lower()
        hidden = (
            tag in self.NON_VISIBLE_TAGS
            or "hidden" in attr_dict
            or "display:none" in style
            or "visibility:hidden" in style
        )
        self._stack.append((tag, hidden))
        if tag == "body":
            self._body_depth += 1

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "body" and self._body_depth:
            self._body_depth -= 1
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] == tag:
                del self._stack[index:]
                break

    def handle_data(self, data):
        if self._body_depth and not any(hidden for _, hidden in self._stack):
            self.visible_text_chunks.append(data)


def test_rendered_body_visibly_includes_hello_text():
    parser = VisibleBodyTextParser()
    parser.feed(Path("index.html").read_text(encoding="utf-8"))

    visible_body_text = " ".join(
        chunk.strip() for chunk in parser.visible_text_chunks if chunk.strip()
    )
    assert "Hello" in visible_body_text


def test_task_did_not_add_or_change_project_test_files():
    # The subtask explicitly says not to change test files; visible Hello belongs
    # in index.html, not in a new project test added by the implementation.
    assert not Path("tests/test_index_body_hello.py").exists()
