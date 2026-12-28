import pytest

from tools.blog_tools import parse_roadmap_file, read_file, save_to_file


def test_tools_stay_in_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    outside = tmp_path / "source.md"
    outside.write_text("original")
    save_to_file("draft.md", "draft")
    assert read_file("output/draft.md") == "draft"
    (tmp_path / "output" / "link.md").symlink_to(outside)
    for name in ("../source.md", "link.md", str(outside)):
        with pytest.raises(ValueError):
            save_to_file(name, "changed")
    for reader in (read_file, parse_roadmap_file):
        with pytest.raises(ValueError):
            reader("output/link.md")
    assert outside.read_text() == "original"
