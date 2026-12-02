from html.parser import HTMLParser
from pathlib import Path


class BodyBoldTextParser(HTMLParser):
    """Collect visible body text and text enclosed by <strong>/<b> elements."""

    NON_VISIBLE_TAGS = {"script", "style", "template", "head", "title", "meta", "link"}
    BOLD_TAGS = {"strong", "b"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.visible_body_chunks = []
        self.bold_chunks_by_element = []
        self._active_bold = []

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
        in_body_before_push = any(open_tag == "body" for open_tag, _ in self.stack)
        self.stack.append((tag, hidden))
        if in_body_before_push and tag in self.BOLD_TAGS and not self._is_hidden():
            self._active_bold.append([])

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.BOLD_TAGS and self._active_bold:
            self.bold_chunks_by_element.append(self._active_bold.pop())
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self._in_visible_body():
            self.visible_body_chunks.append(data)
            for chunks in self._active_bold:
                chunks.append(data)

    def _is_hidden(self):
        return any(hidden for _, hidden in self.stack)

    def _in_visible_body(self):
        return any(tag == "body" for tag, _ in self.stack) and not self._is_hidden()


def normalized_text(chunks):
    return " ".join("".join(chunks).split())


def test_good_morning_is_visible_after_hello_in_body_text():
    parser = BodyBoldTextParser()
    parser.feed(Path("index.html").read_text(encoding="utf-8"))

    visible_text = normalized_text(parser.visible_body_chunks)
    hello_index = visible_text.find("Hello")
    good_morning_index = visible_text.find("good morning")

    assert hello_index != -1, "the original visible Hello text must remain in the body"
    assert good_morning_index != -1, "visible body text must include the exact phrase 'good morning'"
    assert hello_index < good_morning_index, "'good morning' must appear after the existing Hello content"


def test_good_morning_text_is_enclosed_in_bold_formatting_element():
    parser = BodyBoldTextParser()
    parser.feed(Path("index.html").read_text(encoding="utf-8"))

    bold_texts = [normalized_text(chunks) for chunks in parser.bold_chunks_by_element]
    assert "good morning" in bold_texts, (
        "the exact 'good morning' text must be inside a <strong> or <b> element so it renders bold"
    )
