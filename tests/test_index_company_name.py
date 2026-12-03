from html.parser import HTMLParser
from pathlib import Path


class BodyTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._in_body = False
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "body":
            self._in_body = True

    def handle_endtag(self, tag):
        if tag.lower() == "body":
            self._in_body = False

    def handle_data(self, data):
        if self._in_body:
            self.chunks.append(data)


def _body_text():
    parser = BodyTextParser()
    parser.feed(Path("index.html").read_text(encoding="utf-8"))
    return " ".join(" ".join(parser.chunks).split())


def test_body_shows_company_name_after_greeting():
    assert "Hello ORBYTL" in _body_text()


def test_company_name_not_in_head():
    content = Path("index.html").read_text(encoding="utf-8")
    head = content[content.index("<head>"):content.index("</head>")]
    assert "ORBYTL" not in head
