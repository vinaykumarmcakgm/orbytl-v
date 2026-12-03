"""QA tests for KAN-13: 'Sign in' button beside the 'Hello ORBYTL' greeting."""
import re
from html.parser import HTMLParser
from pathlib import Path

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}
NON_VISIBLE = {"script", "style", "template", "head", "title", "noscript"}
BLOCK = {"address", "article", "aside", "blockquote", "details", "dialog", "dd",
         "div", "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form",
         "h1", "h2", "h3", "h4", "h5", "h6", "header", "hgroup", "hr", "li",
         "main", "nav", "ol", "p", "pre", "section", "table", "ul", "br"}


def is_hidden(tag, attrs):
    style = attrs.get("style", "").replace(" ", "").lower()
    return (tag in NON_VISIBLE or "hidden" in attrs
            or "display:none" in style or "visibility:hidden" in style
            or attrs.get("aria-hidden", "").strip().lower() == "true")


class Events(HTMLParser):
    """Record a flat stream of body events: ('start', tag, attrs, ancestors),
    ('end', tag), ('text', data, ancestors)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # list of (tag, attrs)
        self.events = []
        self.all_starts = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        a = {k.lower(): (v or "") for k, v in attrs}
        self.all_starts.append((tag, a, tuple(self.stack)))
        if any(t == "body" for t, _ in self.stack):
            self.events.append(("start", tag, a, tuple(self.stack)))
        if tag not in VOID:
            self.stack.append((tag, a))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if any(t == "body" for t, _ in self.stack) and tag != "body":
            self.events.append(("end", tag))
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if any(t == "body" for t, _ in self.stack):
            self.events.append(("text", data, tuple(self.stack)))


def parse():
    content = Path("index.html").read_text(encoding="utf-8")
    p = Events()
    p.feed(content)
    p.close()
    return content, p


def buttons(p):
    return [e for e in p.events if e[0] == "start" and e[1] == "button"]


def button_text(p):
    """Text inside the (single) button element."""
    out, depth = [], 0
    for e in p.events:
        if e[0] == "start" and e[1] == "button":
            depth += 1
            continue
        if e[0] == "end" and e[1] == "button":
            depth -= 1
            continue
        if depth and e[0] == "text":
            out.append(e[1])
    return "".join(out)


def visible_text(ancestors):
    return not any(is_hidden(t, a) for t, a in ancestors)


def test_exactly_one_button_in_body_with_text_sign_in():
    _, p = parse()
    assert len(buttons(p)) == 1
    assert button_text(p).strip() == "Sign in"
    # Whole document also has exactly one button (none in head).
    assert [t for t, _, _ in p.all_starts].count("button") == 1


def test_button_is_type_button_not_submit():
    _, p = parse()
    (_, _, attrs, _), = buttons(p)
    assert attrs.get("type", "").strip().lower() == "button"


def test_button_text_does_not_contain_company_name():
    _, p = parse()
    assert "orbytl" not in button_text(p).lower()


def test_button_follows_greeting_with_no_visible_text_between():
    _, p = parse()
    before = []
    for e in p.events:
        if e[0] == "start" and e[1] == "button":
            break
        if e[0] == "text" and visible_text(e[2]):
            before.append(e[1])
    else:
        raise AssertionError("no button found")
    normalised = " ".join("".join(before).split())
    assert normalised.endswith("Hello ORBYTL"), repr(normalised)
    assert normalised == "Hello ORBYTL", repr(normalised)


def test_nothing_visible_after_button():
    _, p = parse()
    after, seen_end = [], False
    for e in p.events:
        if e[0] == "end" and e[1] == "button":
            seen_end = True
            continue
        if seen_end and e[0] == "text" and visible_text(e[2]):
            after.append(e[1])
    assert seen_end
    assert "".join(after).strip() == ""


def test_normalised_visible_body_text_is_hello_orbytl_sign_in():
    _, p = parse()
    txt = "".join(e[1] for e in p.events if e[0] == "text" and visible_text(e[2]))
    assert " ".join(txt.split()) == "Hello ORBYTL Sign in"


def test_greeting_has_exactly_one_plain_space_in_source():
    content, _ = parse()
    assert content.count("Hello ORBYTL") == 1
    assert not re.search(r"Hello(?! ORBYTL)", content)


def test_button_and_ancestors_not_block_level_or_line_breaking():
    _, p = parse()
    (_, _, attrs, ancestors), = buttons(p)
    for tag, a in ancestors:
        if tag in ("html", "body"):
            continue
        assert tag not in BLOCK, f"button wrapped in block element <{tag}>"
        style = a.get("style", "").replace(" ", "").lower()
        assert "display:block" not in style
    style = attrs.get("style", "").replace(" ", "").lower()
    assert "display:block" not in style
    # No line-breaking/block elements between the greeting and the button.
    for e in p.events:
        if e[0] == "start" and e[1] == "button":
            break
        if e[0] == "start":
            assert e[1] not in BLOCK, f"block element <{e[1]}> before button"


def test_button_and_ancestors_not_hidden():
    _, p = parse()
    (_, _, attrs, ancestors), = buttons(p)
    assert not is_hidden("button", attrs)
    for tag, a in ancestors:
        assert not is_hidden(tag, a), f"ancestor <{tag}> hides the button"


def test_greeting_not_hidden():
    _, p = parse()
    found = False
    for e in p.events:
        if e[0] == "text" and "Hello ORBYTL" in e[1]:
            found = True
            assert visible_text(e[2])
    assert found


def test_no_sign_in_behaviour_added():
    content, p = parse()
    tags = [t for t, _, _ in p.all_starts]
    for forbidden in ("script", "form", "a", "iframe", "link", "style", "input",
                      "noscript", "template"):
        assert forbidden not in tags, f"unexpected <{forbidden}>"
    for t, a, _ in p.all_starts:
        assert "href" not in a
        assert "action" not in a and "formaction" not in a
        assert not any(k.startswith("on") for k in a), f"event handler on <{t}>"
    assert "javascript:" not in content.lower()


def test_company_name_only_once_in_body_uppercase():
    content, _ = parse()
    lower = content.lower()
    body = content[lower.index("<body"):lower.index("</body>")]
    assert re.findall(r"orbytl", body, flags=re.IGNORECASE) == ["ORBYTL"]


def test_head_unchanged():
    content, p = parse()
    lower = content.lower()
    head = content[lower.index("<head"):lower.index("</head>")]
    assert "ORBYTL" not in head
    assert content.count("<title>orbytl-v</title>") == 1
    head_tags = [t for t, _, anc in p.all_starts if any(x == "head" for x, _ in anc)]
    assert sorted(head_tags) == ["meta", "title"]
    metas = [a for t, a, _ in p.all_starts if t == "meta"]
    assert [m.get("charset", "").lower() for m in metas] == ["utf-8"]


def test_document_skeleton_unchanged():
    content, p = parse()
    assert content.lstrip().lower().startswith("<!doctype html>")
    tags = [t for t, _, _ in p.all_starts]
    assert tags.count("html") == 1 and tags.count("head") == 1 and tags.count("body") == 1
    html_attrs = [a for t, a, _ in p.all_starts if t == "html"][0]
    assert html_attrs.get("lang") == "en"
    for t, _, anc in p.all_starts:
        if t in ("head", "body"):
            assert [x for x, _ in anc] == ["html"]


def test_no_new_pages_added():
    htmls = sorted(str(x) for x in Path(".").rglob("*.html")
                   if ".git" not in x.parts and "node_modules" not in x.parts)
    assert htmls == ["index.html"], htmls
