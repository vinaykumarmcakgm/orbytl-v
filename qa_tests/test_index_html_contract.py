from html.parser import HTMLParser
from pathlib import Path


class IndexStructureParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doctypes = []
        self.start_tags = []
        self.end_tags = []
        self.stack = []
        self.title_elements = []
        self._active_title = None

    def handle_decl(self, decl):
        self.doctypes.append(decl.strip())

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        self.start_tags.append(tag)
        void_elements = {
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
        if tag not in void_elements:
            self.stack.append(tag)
        if tag == "title":
            self._active_title = {"parents": tuple(self.stack[:-1]), "text": []}

    def handle_endtag(self, tag):
        tag = tag.lower()
        self.end_tags.append(tag)
        if tag == "title" and self._active_title is not None:
            self.title_elements.append(
                {
                    "parents": self._active_title["parents"],
                    "text": "".join(self._active_title["text"]),
                }
            )
            self._active_title = None
        if tag in self.stack:
            while self.stack:
                popped = self.stack.pop()
                if popped == tag:
                    break

    def handle_data(self, data):
        if self._active_title is not None:
            self._active_title["text"].append(data)

    def close(self):
        super().close()
        if self._active_title is not None:
            self.title_elements.append(
                {
                    "parents": self._active_title["parents"],
                    "text": "".join(self._active_title["text"]),
                }
            )
            self._active_title = None


def parse_index_html():
    content = Path("index.html").read_text(encoding="utf-8")
    parser = IndexStructureParser()
    parser.feed(content)
    parser.close()
    return content, parser


def test_index_html_is_root_minimal_document_with_standard_sections():
    content, parser = parse_index_html()

    assert Path("index.html").is_file(), "index.html must exist at the repository root"
    assert content.lstrip().lower().startswith("<!doctype html>"), "document should start with the standard HTML5 doctype"
    assert [doctype.lower() for doctype in parser.doctypes] == ["doctype html"]
    assert parser.start_tags.count("html") == 1
    assert parser.end_tags.count("html") == 1
    assert parser.start_tags.count("head") == 1
    assert parser.end_tags.count("head") == 1
    assert parser.start_tags.count("body") == 1
    assert parser.end_tags.count("body") == 1
    assert parser.start_tags.index("html") < parser.start_tags.index("head") < parser.start_tags.index("body")


def test_head_contains_exactly_one_title_with_required_browser_text():
    _, parser = parse_index_html()

    assert len(parser.title_elements) == 1, "there must be exactly one title element in the document"
    title = parser.title_elements[0]
    assert title["parents"] == ("html", "head"), "the title must be inside the head section"
    assert title["text"] == "orbytl-v", "browser tab/window title must be exactly 'orbytl-v'"
