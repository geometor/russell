"""Deterministic source-first assembly and 519-folio completeness tests for walter-russell."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from geometor.russell.assemble import (
    BOOK_DOCSRC,
    EDITION_SLUG,
    assemble_all,
    assemble_book,
    assemble_edition,
    default_repo_root,
    main,
)

REPO_ROOT = default_repo_root()
RES_DIR = REPO_ROOT / "resources" / EDITION_SLUG
FOLIOS_DIR = RES_DIR / "folios"
DOCSRC_BOOK = REPO_ROOT / "docsrc" / BOOK_DOCSRC


def test_519_folio_layer_completeness() -> None:
    """Every scan 0001..0519 must be classified and backed by .rst, .notes.rst, and .json."""
    assert not (RES_DIR / "extracted_text").exists(), "Legacy extracted_text/ must be removed"
    assert not (RES_DIR / "extracted_graphics").exists(), "Legacy extracted_graphics/ must be removed"

    smap_path = RES_DIR / "structure_map.json"
    assert smap_path.is_file()
    smap = json.loads(smap_path.read_text(encoding="utf-8"))
    folios_map = smap["folios"]
    assert len(folios_map) == 519
    assert len(smap["collections"]) == 13
    assert len(smap["units"]) == 49

    graphic_count = 0
    svg_count = 0
    published_png_count = 0

    for idx in range(1, 520):
        fid = f"{idx:04d}"
        assert fid in folios_map, f"Missing {fid} in structure_map.json"
        assert (FOLIOS_DIR / f"{fid}.png").is_file(), f"Missing scan {fid}.png"
        assert (FOLIOS_DIR / f"{fid}.rst").is_file(), f"Missing transcription {fid}.rst"
        assert (FOLIOS_DIR / f"{fid}.notes.rst").is_file(), f"Missing notes {fid}.notes.rst"
        json_path = FOLIOS_DIR / f"{fid}.json"
        assert json_path.is_file(), f"Missing manifest {fid}.json"

        manifest = json.loads(json_path.read_text(encoding="utf-8"))
        assert manifest["folio"] == fid
        for gfx in manifest.get("graphics") or []:
            graphic_count += 1
            bbox = gfx.get("bbox") or []
            assert len(bbox) == 4 and all(isinstance(v, int) and v >= 0 for v in bbox), (
                f"Invalid bbox on {fid}: {bbox}"
            )
            assert bbox[2] > 0 and bbox[3] > 0
            assert (FOLIOS_DIR / gfx["file"]).is_file(), f"Missing crop {gfx['file']}"
            if gfx.get("svg_file"):
                svg_count += 1
                assert (FOLIOS_DIR / gfx["svg_file"]).is_file(), f"Missing SVG {gfx['svg_file']}"
                assert gfx.get("publish_png") is False
            else:
                assert gfx.get("publish_png") is True
                published_png_count += 1

    assert graphic_count == 33
    assert svg_count == 28
    assert published_png_count == 5


def test_assemble_check_clean() -> None:
    """Live ``assemble_edition(..., check=True)`` must report zero diffs and passing audit."""
    res = assemble_edition(REPO_ROOT, write=False, check=True)
    assert res["edition"] == EDITION_SLUG
    assert res["ok"] is True
    assert res["audit_ok"] is True
    assert res["diffs"] == []
    assert res["collections_count"] == 13
    assert res["units_count"] == 49
    assert res["audit"]["total_scans"] == 519
    assert res["audit"]["content_folios"] == 519
    assert res["audit"]["total_graphics"] == 33

    # Verify alias entrypoints return equivalent clean check results
    assert assemble_book(REPO_ROOT, write=False, check=True)["ok"] is True
    assert assemble_all(REPO_ROOT, write=False, check=True)["ok"] is True


def test_cold_rebuild_byte_for_byte_parity(tmp_path: Path) -> None:
    """Cold rebuild into an empty ``tmp_path`` must match ``docsrc/home_study_course/`` byte-for-byte."""
    (tmp_path / "resources").mkdir()
    (tmp_path / "resources" / EDITION_SLUG).symlink_to(RES_DIR)

    res = assemble_edition(tmp_path, write=True)
    assert res["ok"] is True
    assert res["audit_ok"] is True
    assert res["collections_count"] == 13
    assert res["units_count"] == 49

    # Never emit docsrc/sources/ or docsrc/cosmogony/ side effects
    assert not (tmp_path / "docsrc" / "sources").exists()
    assert not (tmp_path / "docsrc" / "cosmogony").exists()

    rebuilt_root = tmp_path / "docsrc" / BOOK_DOCSRC
    expected_files = sorted(
        p.relative_to(DOCSRC_BOOK).as_posix() for p in DOCSRC_BOOK.rglob("*") if p.is_file()
    )
    rebuilt_files = sorted(
        p.relative_to(rebuilt_root).as_posix() for p in rebuilt_root.rglob("*") if p.is_file()
    )
    assert rebuilt_files == expected_files
    assert len(rebuilt_files) == 121  # 88 RST (incl. 13 summaries + 13 notes) + 28 SVG + 5 archival PNG

    for rel in expected_files:
        assert (rebuilt_root / rel).read_bytes() == (DOCSRC_BOOK / rel).read_bytes(), (
            f"Byte mismatch on cold rebuild for {rel}"
        )

    # Re-checking the freshly built tree must yield zero diffs
    chk = assemble_edition(tmp_path, write=False, check=True)
    assert chk["ok"] is True
    assert chk["diffs"] == []


def test_cli_check_json(capsys: object) -> None:
    """CLI ``main(['--repo', ..., '--check', '--json'])`` must exit 0 with clean JSON."""
    rc = main(["--repo", str(REPO_ROOT), "--check", "--json"])
    assert rc == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    payload = json.loads(captured.out)
    assert payload["ok"] is True
    assert payload["audit_ok"] is True
    assert payload["diffs"] == []
