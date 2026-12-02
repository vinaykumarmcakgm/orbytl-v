from html.parser import HTMLParser
from pathlib import Path


class SectionHierarchyParser(HTMLParser):
    """Record element parents as written in the source document."""

    VOID_ELEMENTS = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.parents = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        self.parents.append((tag, tuple(self.stack)))
        if tag not in self.VOID_ELEMENTS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index] == tag:
                del self.stack[index:]
                break


def test_head_and_body_are_top_level_sections_inside_html():
    parser = SectionHierarchyParser()
    parser.feed(Path("index.html").read_text(encoding="utf-8"))

    head_parents = [parents for tag, parents in parser.parents if tag == "head"]
    body_parents = [parents for tag, parents in parser.parents if tag == "body"]

    assert head_parents == [("html",)], "head should be a direct child section of html"
    assert body_parents == [("html",)], "body should be a direct child section of html, not nested in head or another element"
