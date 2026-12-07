"""Codex continuity, folio correlation, and archival plate tests for walter-russell."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCSRC = REPO_ROOT / "docsrc"
HSC_DIR = DOCSRC / "home_study_course"
COSMOGONY_DIR = DOCSRC / "cosmogony"
FOLIOS_DIR = REPO_ROOT / "resources" / "home_study_course" / "folios"


def _extract_frontmatter_folios(text: str) -> list[str]:
    found: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if found:
                break
            continue
        if not s.startswith(":"):
            break
        m = re.match(r"^:folios?:\s*(.+)$", s)
        if m:
            for tok in re.findall(r"\b\d{4}\b", m.group(1)):
                if tok not in found:
                    found.append(tok)
    return found


def test_all_519_folio_scans_exist() -> None:
    scans = sorted(p.name for p in FOLIOS_DIR.glob("*.png") if re.fullmatch(r"\d{4}\.png", p.name))
    expected = [f"{i:04d}.png" for i in range(1, 520)]
    assert scans == expected


def test_home_study_course_100_percent_folio_coverage_and_monotonic() -> None:
    rst_files = sorted(HSC_DIR.rglob("*.rst"))
    assert len(rst_files) == 88  # index + prelude + 12 units + 48 lessons + 13 summaries + 13 notes

    for rst_path in rst_files:
        text = rst_path.read_text(encoding="utf-8")
        assert ".. folio::" not in text, (
            f"Forbidden inline .. folio:: directive in {rst_path.relative_to(REPO_ROOT)}"
        )
        assert _extract_frontmatter_folios(text), (
            f"Missing :folio:/:folios: frontmatter badge in {rst_path.relative_to(REPO_ROOT)}"
        )

    ordered_leaves = [HSC_DIR / "index.rst", HSC_DIR / "prelude.rst"] + sorted(
        HSC_DIR.glob("part_*/lesson_*.rst")
    )
    seen_folios: list[str] = []
    for leaf in ordered_leaves:
        seen_folios.extend(_extract_frontmatter_folios(leaf.read_text(encoding="utf-8")))

    expected = [f"{i:04d}" for i in range(1, 520)]
    assert seen_folios == expected, "Folios 0001..0519 must appear in strict monotonic sequence"


def test_cosmogony_100_percent_folio_coverage() -> None:
    rst_files = sorted(COSMOGONY_DIR.rglob("*.rst"))
    assert len(rst_files) == 10  # index + summary + glossary + 7 chapters

    for rst_path in rst_files:
        text = rst_path.read_text(encoding="utf-8")
        assert ".. folio::" not in text, (
            f"Forbidden inline .. folio:: directive in {rst_path.relative_to(REPO_ROOT)}"
        )
        assert _extract_frontmatter_folios(text), (
            f"Missing :folio:/:folios: frontmatter badge in {rst_path.relative_to(REPO_ROOT)}"
        )


def test_legacy_anchors_and_concise_titles_preserved() -> None:
    assert ".. _hsc-prelude:" in (HSC_DIR / "prelude.rst").read_text(encoding="utf-8")
    for n in range(1, 49):
        lesson_paths = list(HSC_DIR.glob(f"part_*/lesson_{n:02d}.rst"))
        assert len(lesson_paths) == 1, f"Expected single leaf for Lesson {n}"
        text = lesson_paths[0].read_text(encoding="utf-8")
        assert f".. _hsc-lesson-{n:02d}:" in text
        m_h1 = re.search(r"^(Lesson \d+(?: — [^\n]+)?)\n=+\s*$", text, re.MULTILINE)
        assert m_h1 is not None, f"Lesson {n} missing canonical Lesson H1"
        assert not m_h1.group(1).startswith("LESSON NUMBER "), (
            f"Lesson {n} still uses unpolished ALL-CAPS title: {m_h1.group(1)}"
        )

    for ch in range(1, 8):
        ch_paths = list(COSMOGONY_DIR.glob(f"{ch:02d}_*.rst"))
        assert len(ch_paths) == 1
        assert f".. _cosmogony-ch{ch}:" in ch_paths[0].read_text(encoding="utf-8")


def test_all_chalkboard_plates_embedded_and_clean() -> None:
    g1_pngs = sorted(HSC_DIR.rglob("*.g1.png"))
    g1_svgs = sorted(HSC_DIR.rglob("*.g1.svg"))
    assert len(g1_pngs) == 5
    assert len(g1_svgs) == 28
    assert (HSC_DIR / "0002.g1.svg").is_file()

    # Superseded routine diagram PNGs must be pruned from docsrc/ while preserved in resources/folios/
    svg_stems = {p.stem for p in g1_svgs}
    for g1_png in g1_pngs:
        assert g1_png.stem not in svg_stems, (
            f"Superseded diagram PNG left in docsrc/: {g1_png.relative_to(REPO_ROOT)}"
        )

    folio_crops = sorted(FOLIOS_DIR.glob("*.g1.png"))
    folio_svgs = sorted(FOLIOS_DIR.glob("*.g1.svg"))
    assert len(folio_crops) == 33
    assert len(folio_svgs) == 28

    all_hsc_rst = "\n".join(p.read_text(encoding="utf-8") for p in HSC_DIR.rglob("*.rst"))
    for g1 in (*g1_pngs, *g1_svgs):
        assert f".. picture:: {g1.name}" in all_hsc_rst, (
            f"Orphaned plate/vector: {g1.relative_to(REPO_ROOT)}"
        )

    for rst_path in DOCSRC.rglob("*.rst"):
        lines = rst_path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            assert not line.strip().startswith(".. py_file::"), f"Forbidden .. py_file:: in {rst_path}"
            if line.strip().startswith(".. picture::"):
                j = i + 1
                while j < len(lines) and (not lines[j].strip() or lines[j].startswith((" ", "\t"))):
                    assert not re.match(r"^\s+:(?:align|width):", lines[j]), (
                        f"Forbidden :align:/:width: on .. picture:: in {rst_path}:{j + 1}"
                    )
                    j += 1
