"""Publication-grade 1950–1952 Swannanoa title-parity and apparatus regression tests."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCSRC = REPO_ROOT / "docsrc"
HSC_DIR = DOCSRC / "home_study_course"
RES_DIR = REPO_ROOT / "resources" / "home_study_course"

EXPECTED_PRELUDE_TITLE = (
    "Prelude to Intimate Home Study Course of Universal Law, Natural Science and Philosophy"
)

EXPECTED_UNIT_TITLES: dict[str, str] = {
    f"part_{u:02d}": (
        f"Unit {u} — Lessons "
        + ", ".join(str(n) for n in range(4 * (u - 1) + 1, 4 * u + 1))
    )
    for u in range(1, 13)
}

EXPECTED_LESSON_TITLES: dict[int, str] = {
    1: "Lesson 1 — Meditation Scientifically Explained",
    2: "Lesson 2 — Continuation of Meditation Scientifically Explained: Further Considering Technique",
    3: "Lesson 3 — Continuation of Meditation Scientifically Explained",
    4: "Lesson 4 — How to Meditate and Questions Answered Concerning Meditation",
    5: "Lesson 5 — Prayer Scientifically Explained: The Power of Prayer",
    6: "Lesson 6 — Continuation of Prayer Scientifically Explained: Relationship of Prayer to Meditation",
    7: "Lesson 7 — The Story of My Illumining",
    8: "Lesson 8 — Questions and Answers Concerning Meditation, Prayer and Cosmic Consciousness",
    9: "Lesson 9 — First Principles",
    10: "Lesson 10 — This Sexed Electric Universe",
    11: "Lesson 11 — How to Think: Thinking Scientifically Explained",
    12: "Lesson 12 — Answers to Students' Questions",
    13: "Lesson 13 — Prelude",
    14: "Lesson 14",
    15: "Lesson 15 — Man Must Know Man",
    16: 'Lesson 16 — Answers to Students\' Questions Who Want to "Know What to Do About It"',
    17: "Lesson 17 — We Add One More Idea: The Fulcrum and the Lever",
    18: "Lesson 18 — First Steps Toward Explaining the Supreme Mystery of Life and Death",
    19: "Lesson 19 — Continuing the Mystery of Life and Death",
    20: "Lesson 20 — Students' Deeper Questions Answered",
    21: "Lesson 21 — Deeper Thoughts of Life and Death",
    22: "Lesson 22",
    23: "Lesson 23 — Confusion of Ideas Regarding Spiritual and Physical",
    24: "Lesson 24 — Questions from Students",
    25: "Lesson 25 — We Still Search for Simplicity",
    26: "Lesson 26 — Sound, Silence and Wave-Vibrations",
    27: "Lesson 27 — Preface",
    28: "Lesson 28 — Questions Concerning Faith, Belief and Faith Healing",
    29: "Lesson 29 — The Spiritual Significance of Electric Polarity",
    30: "Lesson 30 — Reincarnation",
    31: "Lesson 31 — The Supreme Mystery of the Ages (Reincarnation Continued)",
    32: "Lesson 32 — Answers to Students' Questions",
    33: "Lesson 33 — Knowledge Alone Can Save the Human Race from Another Dark Age",
    34: "Lesson 34 — The Rise and Fall of Man",
    35: "Lesson 35 — Hard Facts Man Must Face or Perish from the Earth",
    36: "Lesson 36 — The Remedy for World Destruction and the Dawn of a New Day in Human Relations",
    37: "Lesson 37 — Reincarnation Continued from Lesson 31: Unlawful Beliefs",
    38: "Lesson 38 — Spiritual Relations and the Relation of Man and Woman to Nature and to Each Other",
    39: "Lesson 39 — Reincarnation Continued: Through Cosmic Knowing We Multiply Ourselves into Transcendent Beings",
    40: "Lesson 40 — Answers to Students' Questions",
    41: "Lesson 41 — Prelude",
    42: "Lesson 42 — One More Step Toward Building the Cube-Sphere Wave-Field",
    43: "Lesson 43 — We Continue the Cube-Sphere of the Four Dimensional Universe of Time and Curved Motion",
    44: "Lesson 44 — Answers to Students' Questions",
    45: "Lesson 45 — Prelude to Last Four Lessons",
    46: "Lesson 46 — As on Earth So Is It in Heaven",
    47: "Lesson 47 — We Now Consider the Making of Matter",
    48: "Lesson 48 — The Supreme Question and the Supreme Mystery of Creation",
}

_UNDERLINE_RE = re.compile(r"^[=\-~^\"+#*`]{3,}$")


def _parse_frontmatter(text: str) -> dict[str, str]:
    meta: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if meta:
                break
            continue
        if not s.startswith(":"):
            break
        k, v = s[1:].split(":", 1)
        meta[k.strip()] = v.strip()
    return meta


def _extract_h1(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    for i in range(1, len(lines)):
        if re.fullmatch(r"=+", lines[i]) and lines[i - 1].strip():
            prev = lines[i - 1].rstrip()
            if not re.fullmatch(r"=+", prev):
                return prev, lines[i]
    raise AssertionError("No H1 heading found")


def test_unit_containers_match_1950_1952_printed_unit_titles() -> None:
    """All 12 Unit containers must carry exact Swannanoa Unit titles on H1, :title:, and :breadcrumb_title:."""
    for part_slug, expected_title in EXPECTED_UNIT_TITLES.items():
        idx_path = HSC_DIR / part_slug / "index.rst"
        text = idx_path.read_text(encoding="utf-8")
        meta = _parse_frontmatter(text)
        h1, underline = _extract_h1(text)

        assert h1 == expected_title, f"{part_slug} H1 mismatch: {h1!r}"
        assert len(underline) >= len(h1)
        assert meta.get("title") == expected_title
        assert meta.get("breadcrumb_title") == expected_title
        assert meta.get("excerpt"), f"{part_slug} missing :excerpt:"
        assert "Notes: notes" in meta.get("tracks", "")
        assert not re.search(r"\bPart\s+[IVX]+\b", h1)


def test_prelude_and_all_48_lessons_match_1950_1952_printed_titles() -> None:
    """Prelude and all 48 Lessons must match the 1950–1952 Swannanoa opening folios verbatim."""
    prelude_text = (HSC_DIR / "prelude.rst").read_text(encoding="utf-8")
    prelude_meta = _parse_frontmatter(prelude_text)
    prelude_h1, prelude_ul = _extract_h1(prelude_text)
    assert prelude_h1 == EXPECTED_PRELUDE_TITLE
    assert len(prelude_ul) >= len(prelude_h1)
    assert prelude_meta.get("title") == EXPECTED_PRELUDE_TITLE
    assert prelude_meta.get("breadcrumb_title") == "Prelude"
    assert prelude_meta.get("excerpt")
    assert ".. container:: provenance-colophon" in prelude_text

    for num, expected_title in EXPECTED_LESSON_TITLES.items():
        part_num = (num - 1) // 4 + 1
        lesson_path = HSC_DIR / f"part_{part_num:02d}" / f"lesson_{num:02d}.rst"
        text = lesson_path.read_text(encoding="utf-8")
        meta = _parse_frontmatter(text)
        h1, underline = _extract_h1(text)

        assert h1 == expected_title, f"Lesson {num} H1 mismatch: {h1!r} != {expected_title!r}"
        assert len(underline) >= len(h1)
        assert meta.get("title") == expected_title
        assert meta.get("breadcrumb_title") == f"Lesson {num}"
        assert meta.get("excerpt"), f"Lesson {num} missing scannable :excerpt:"
        assert ":math:" not in h1
        assert not re.search(r"\(Part\s+[IVX]+\)", h1)
        assert not re.search(r"\b(?:pp?\.|Folio)\s*\d+", h1)
        assert ".. container:: provenance-colophon" in text


def test_summaries_notes_and_sources_hygiene() -> None:
    """All 13 summaries & 13 notes must have clean headings, rubrics, and provenance colophons; no _stats.rst.inc."""
    assert not list((DOCSRC / "sources").rglob("_stats.rst.inc")), (
        "docsrc/sources/ must remain clean without _stats.rst.inc"
    )

    summary_paths = [HSC_DIR / "summary.rst"] + [
        HSC_DIR / f"part_{u:02d}" / "summary.rst" for u in range(1, 13)
    ]
    for path in summary_paths:
        text = path.read_text(encoding="utf-8")
        h1, underline = _extract_h1(text)
        assert len(underline) >= len(h1)
        assert ".. rubric::" in text, f"Missing .. rubric:: in {path.relative_to(REPO_ROOT)}"
        assert not h1.isupper(), f"ALL-CAPS heading in {path.relative_to(REPO_ROOT)}: {h1}"
        assert not re.search(r"\bPart\s+[IVX]+\b", h1)

    notes_paths = [HSC_DIR / "notes.rst"] + [
        HSC_DIR / f"part_{u:02d}" / "notes.rst" for u in range(1, 13)
    ]
    for path in notes_paths:
        text = path.read_text(encoding="utf-8")
        h1, underline = _extract_h1(text)
        assert len(underline) >= len(h1)
        assert ".. rubric::" in text, f"Missing .. rubric:: in {path.relative_to(REPO_ROOT)}"
        assert ".. container:: provenance-colophon" in text, (
            f"Missing provenance-colophon in {path.relative_to(REPO_ROOT)}"
        )
        assert not h1.isupper(), f"ALL-CAPS heading in {path.relative_to(REPO_ROOT)}: {h1}"


def test_all_rst_heading_underlines_match_or_exceed_heading_length() -> None:
    """Every RST heading underline across docsrc/ and resources/ must be >= heading text length."""
    roots = [
        DOCSRC,
        RES_DIR / "folios",
        RES_DIR / "summaries",
        RES_DIR / "notes",
    ]
    short: list[str] = []
    for base in roots:
        for rst in sorted(base.rglob("*.rst")):
            lines = rst.read_text(encoding="utf-8").splitlines()
            for i in range(1, len(lines)):
                ul = lines[i]
                if _UNDERLINE_RE.match(ul) and lines[i - 1].strip():
                    heading = lines[i - 1].rstrip()
                    if not _UNDERLINE_RE.match(heading) and len(ul) < len(heading):
                        short.append(f"{rst.relative_to(REPO_ROOT)}:{i + 1} ({len(ul)} < {len(heading)})")
    assert short == [], f"Short RST heading underlines found: {short[:10]}"
