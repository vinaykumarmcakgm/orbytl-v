"""QA tests for KAN-11: company name "ORBYTL" shown after "Hello" in index.html."""
import re
from html.parser import HTMLParser
from pathlib import Path

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}
NON_VISIBLE = {"script", "style", "template", "head", "title", "noscript"}


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # (tag, hidden)
        self.visible_body = []
        self.head_text = []
        self.title_text = []
        self.hidden_text = []
        self.metas = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            self.metas.append(a)
        style = a.get("style", "").replace(" ", "").lower()
        hidden = (tag in NON_VISIBLE or "hidden" in a
                  or "display:none" in style or "visibility:hidden" in style
                  or a.get("aria-hidden", "").lower() == "true")
        if tag not in VOID:
            self.stack.append((tag, hidden))

    def handle_endtag(self, tag):
        tag = tag.lower()
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        tags = [t for t, _ in self.stack]
        if "head" in tags:
            self.head_text.append(data)
        if "title" in tags:
            self.title_text.append(data)
        if "body" in tags:
            if any(h for _, h in self.stack):
                self.hidden_text.append(data)
            else:
                self.visible_body.append(data)


def parse():
    content = Path("index.html").read_text(encoding="utf-8")
    p = Collector()
    p.feed(content)
    p.close()
    return content, p


def test_visible_body_text_contains_hello_space_orbytl():
    _, p = parse()
    text = "".join(p.visible_body)
    # Exactly one plain space between the words in the source text itself.
    assert re.search(r"Hello ORBYTL", text), repr(text)


def test_visible_body_text_normalised_is_hello_orbytl():
    # Updated for KAN-13: the 'Sign in' button now follows the greeting.
    _, p = parse()
    normalised = " ".join("".join(p.visible_body).split())
    assert normalised == "Hello ORBYTL Sign in", repr(normalised)


def test_company_name_is_uppercase_and_follows_greeting():
    _, p = parse()
    text = "".join(p.visible_body)
    assert "ORBYTL" in text
    assert text.index("Hello") < text.index("ORBYTL")
    # No lowercase/mixed-case variants of the company name in the body.
    assert re.findall(r"orbytl", text, flags=re.IGNORECASE) == ["ORBYTL"]


def test_company_name_not_in_head_title_or_hidden_content():
    content, p = parse()
    assert "ORBYTL" not in "".join(p.head_text)
    assert "ORBYTL" not in "".join(p.title_text)
    assert "ORBYTL" not in "".join(p.hidden_text)
    head_src = content[content.lower().index("<head"):content.lower().index("</head>")]
    assert "ORBYTL" not in head_src


def test_company_name_appears_only_inside_body_in_source():
    content, _ = parse()
    lower = content.lower()
    body_start = lower.index("<body")
    body_end = lower.index("</body>")
    for m in re.finditer("ORBYTL", content):
        assert body_start < m.start() < body_end


def test_title_and_meta_charset_unchanged():
    content, p = parse()
    assert "".join(p.title_text) == "orbytl-v"
    assert content.count("<title>orbytl-v</title>") == 1
    charsets = [m.get("charset", "").lower() for m in p.metas if "charset" in m]
    assert charsets == ["utf-8"]


def test_document_starts_with_doctype():
    content, _ = parse()
    assert content.lstrip().lower().startswith("<!doctype html>")
