from pathlib import Path


def test_index_html_has_single_orbytl_v_title_in_head():
    content = Path("index.html").read_text(encoding="utf-8")

    assert "<head>" in content and "</head>" in content
    assert content.count("<title>") == 1
    assert content.count("</title>") == 1
    assert "<title>orbytl-v</title>" in content
