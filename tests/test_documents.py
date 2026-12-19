"""Readers must be able to follow every local link, and every result file must be explained."""

import re

import pytest

from config import ROOT

PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")), ROOT / "sql/README.md",
         ROOT / "python/README.md", ROOT / "tableau/README.md", ROOT / "data/README.md"]


def anchors(text: str) -> set[str]:
    titles = re.findall(r"^#+ (.+)$", text, flags=re.M)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles}


@pytest.mark.parametrize("page", PAGES, ids=lambda page: str(page.relative_to(ROOT)))
def test_local_links_work(page):
    for link in re.findall(r"\]\(([^)\s]+)\)", page.read_text()):
        if link.startswith(("http", "mailto")):
            continue
        path, _, section = link.partition("#")
        target = (page.parent / path).resolve() if path else page
        assert target.exists(), link
        if section:
            assert section in anchors(target.read_text()), link


@pytest.mark.parametrize("guide, pattern", [
    ("docs/README.md", "docs/results/*.*"), ("sql/README.md", "sql/*/*.sql"),
    ("python/README.md", "python/**/*.py")])
def test_guides_list_every_file(guide, pattern):
    text = (ROOT / guide).read_text()
    missing = [path.name for path in ROOT.glob(pattern) if path.name not in text]
    assert not missing
