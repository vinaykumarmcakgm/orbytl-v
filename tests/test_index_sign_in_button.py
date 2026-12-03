import re
from html.parser import HTMLParser
from pathlib import Path

BLOCK_TAGS = {
    "div", "p", "section", "article", "header", "footer", "main", "nav",
    "aside", "ul", "ol", "li", "form", "table", "h1", "h2", "h3", "h4",
    "h5", "h6", "br", "hr", "pre", "blockquote",
}


class BodyParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_body = False
        self.body_tags = []
        self.events = []  # ("text", data) or ("button_start",) / ("button_end",)
        self.button_texts = []
        self._in_button = False
        self._button_buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.in_body = True
            return
        if self.in_body:
            self.body_tags.append((tag, dict(attrs)))
            if tag == "button":
                self._in_button = True
                self._button_buf = []
                self.events.append(("button_start", ""))

    def handle_endtag(self, tag):
        if tag == "body":
            self.in_body = False
        elif self.in_body and tag == "button":
            self._in_button = False
            self.button_texts.append("".join(self._button_buf))
            self.events.append(("button_end", ""))

    def handle_data(self, data):
        if self.in_body:
            self.events.append(("text", data))
            if self._in_button:
                self._button_buf.append(data)


def _content():
    return Path("index.html").read_text(encoding="utf-8")


def _parse():
    p = BodyParser()
    p.feed(_content())
    p.close()
    return p


def _body_source():
    content = _content()
    lower = content.lower()
    return content[lower.index("<body"):lower.index("</body>")]


def test_body_has_exactly_one_sign_in_button():
    p = _parse()
    buttons = [t for t, _ in p.body_tags if t == "button"]
    assert len(buttons) == 1
    assert [t.strip() for t in p.button_texts] == ["Sign in"]


def test_button_directly_follows_greeting():
    p = _parse()
    idx = next(i for i, e in enumerate(p.events) if e[0] == "button_start")
    before = " ".join(" ".join(d for k, d in p.events[:idx] if k == "text").split())
    assert before == "Hello ORBYTL"


def test_normalised_body_text_is_greeting_then_button():
    p = _parse()
    text = " ".join(" ".join(d for k, d in p.events if k == "text").split())
    assert text == "Hello ORBYTL Sign in"


def test_no_block_level_wrappers_or_hidden_attributes():
    p = _parse()
    for tag, attrs in p.body_tags:
        assert tag not in BLOCK_TAGS
        assert "hidden" not in attrs
        assert attrs.get("aria-hidden", "").lower() != "true"
        style = (attrs.get("style") or "").replace(" ", "").lower()
        assert "display:none" not in style
        assert "visibility:hidden" not in style


def test_no_sign_in_behaviour_added():
    lower = _content().lower()
    assert "<script" not in lower
    assert "<form" not in lower
    assert "<a " not in lower and "<a>" not in lower
    assert "href" not in lower


def test_company_name_only_in_greeting():
    body = _body_source()
    assert re.findall(r"orbytl", body, flags=re.IGNORECASE) == ["ORBYTL"]
    p = _parse()
    assert "orbytl" not in p.button_texts[0].lower()


def test_head_unchanged():
    content = _content()
    assert content.lower().startswith("<!doctype html>")
    head = content[content.index("<head>"):content.index("</head>")]
    assert head.count("<title>orbytl-v</title>") == 1
    assert '<meta charset="utf-8">' in head
    assert "ORBYTL" not in head
