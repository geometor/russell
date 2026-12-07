"""Deterministic source-first Book Codex assembler for Walter & Lao Russell's *Home Study Course*.

Compiles 100% of the *Home Study Course* Book Codex under ``docsrc/home_study_course/``
directly from ``resources/home_study_course/`` on every ``publish assemble`` invocation:

- Book Root and all 12 Unit ``.. collection::`` containers compiled declaratively from
  ``structure_map.json["collections"]`` via ``sync_collection_containers``
- All 13 curated analytical summaries (Book Root + Units 1–12) compiled deterministically
  from ``resources/home_study_course/summaries/``
- All 13 scholarly notes & archival provenance files (Book Root + Units 1–12) compiled
  deterministically from ``resources/home_study_course/notes/`` with compact zero-table
  GitHub provenance colophons rendered via ``render_provenance_colophon``
- Prelude and all 48 Lessons compiled directly from the 519-folio flat witness layer under
  ``resources/home_study_course/folios/``, healing cross-folio paragraph continuations cleanly,
  appending compact ``render_provenance_colophon`` archival attribution across every unit,
  syncing all 28 calibrated ``.euclid-graphic`` SVGs and 5 archival halftone/chalkboard plates
  (inverting monochrome white-ground plates cleanly for dark mode), and pruning superseded
  routine diagram ``.g*.png`` copies from ``docsrc/home_study_course/`` while preserving them
  inside ``resources/home_study_course/folios/`` for side-by-side ``publish folio`` review.

Usage::

    python -m geometor.russell.assemble --check
    python -m geometor.russell.assemble
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from photon_platform.publish.folio_assemble import (
        FolioGraphic,
        FolioRecord,
        audit_edition_structure,
        invert_archival_plate,
        load_folio_graphics,
        render_provenance_colophon,
        sync_collection_containers,
    )
except ModuleNotFoundError:  # Fallback to sibling photon-platform/publish checkout
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        FolioGraphic,
        FolioRecord,
        audit_edition_structure,
        invert_archival_plate,
        load_folio_graphics,
        render_provenance_colophon,
        sync_collection_containers,
    )

EDITION_SLUG = "home_study_course"
BOOK_DOCSRC = "home_study_course"
GH_ORG = "geometor"
GH_REPO = "russell"

_FOLIO_META_LINE_RE = re.compile(
    r"^:(?:folio|page|section|language|book|title|unit|kind|status|continues_prev):(?:\s|$)"
)
_DIRECTIVE_START_RE = re.compile(r"^\.\.\s+[a-zA-Z0-9_-]+::")
_PICTURE_LINE_RE = re.compile(r"^\.\.\s+(?:picture|image|figure)::\s*(\S+)")
_HEADING_UNDERLINE_RE = re.compile(r"^[=\-~^\"+#*`]{3,}$")
_HYPHEN_END_RE = re.compile(r"([A-Za-z\u00C0-\u024F])-\s*$")

__all__ = [
    "BOOK_DOCSRC",
    "EDITION_SLUG",
    "assemble_all",
    "assemble_book",
    "assemble_edition",
    "compile_unit_body",
    "default_repo_root",
    "main",
]


def default_repo_root() -> Path:
    """Return the root directory of the ``geometor/walter-russell`` repository."""
    return Path(__file__).resolve().parents[3]


def _write_if_changed(path: Path, content: str, *, write: bool) -> bool:
    """Write UTF-8 ``content`` to ``path`` if it differs from disk."""
    existing = path.read_text(encoding="utf-8") if path.is_file() else None
    changed = existing != content
    if write and changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return changed


def _write_bytes_if_changed(path: Path, data: bytes, *, write: bool) -> bool:
    """Write raw ``data`` bytes to ``path`` if they differ from disk."""
    existing = path.read_bytes() if path.is_file() else None
    changed = existing != data
    if write and changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return changed


def _rst_heading(title: str, char: str) -> str:
    """Format a single-line RST heading underlined with ``char``."""
    clean = " ".join(title.splitlines()).strip()
    return f"{clean}\n{char * max(len(clean), 4)}"


def _format_frontmatter(fields: list[tuple[str, str]]) -> str:
    """Format ordered ``(key, value)`` RST frontmatter lines omitting empty values."""
    return "\n".join(f":{k}: {v}" for k, v in fields if v)


def _split_rst_blocks(lines: list[str]) -> list[str]:
    """Split RST lines into indentation-aware blocks preserving multi-line directives."""
    blocks: list[str] = []
    n = len(lines)
    i = 0
    while i < n:
        while i < n and not lines[i].strip():
            i += 1
        if i >= n:
            break
        if _DIRECTIVE_START_RE.match(lines[i]):
            start = i
            i += 1
            while i < n:
                if lines[i].strip() and not lines[i].startswith((" ", "\t")):
                    break
                i += 1
            blocks.append("\n".join(lines[start:i]).rstrip())
        else:
            start = i
            i += 1
            while i < n and lines[i].strip():
                if _DIRECTIVE_START_RE.match(lines[i]):
                    break
                i += 1
            blocks.append("\n".join(lines[start:i]).rstrip())
    return blocks


def _parse_folio_file(folio_path: Path) -> tuple[dict[str, str], list[str]]:
    """Parse ``<NNNN>.rst`` into ``(meta, body_blocks)``."""
    lines = folio_path.read_text(encoding="utf-8").splitlines()
    meta: dict[str, str] = {}
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            if meta:
                break
            continue
        if _FOLIO_META_LINE_RE.match(s):
            key, val = s[1:].split(":", 1)
            meta[key.strip()] = val.strip()
            i += 1
            continue
        break
    while i < len(lines) and not lines[i].strip():
        i += 1
    return meta, _split_rst_blocks(lines[i:])


def _is_heading_block(block: str) -> bool:
    """Return True if ``block`` is a 2-line or overlined 3-line RST heading."""
    ls = [ln.rstrip() for ln in block.strip().splitlines() if ln.strip()]
    if len(ls) == 2 and _HEADING_UNDERLINE_RE.match(ls[1].strip()):
        return True
    return bool(
        len(ls) == 3
        and _HEADING_UNDERLINE_RE.match(ls[0].strip())
        and _HEADING_UNDERLINE_RE.match(ls[2].strip())
    )


def _is_picture_block(block: str) -> bool:
    """Return True if ``block`` is a ``.. picture::`` / ``figure::`` / ``image::`` directive."""
    first = block.strip().splitlines()[0].strip() if block.strip() else ""
    return bool(_PICTURE_LINE_RE.match(first))


def _is_structural_block(block: str) -> bool:
    """Return True if ``block`` is a heading, directive, horizontal rule, or anchor."""
    s = block.strip()
    if not s or _is_heading_block(s) or s == "* * *":
        return True
    first = s.splitlines()[0].lstrip()
    return bool(_DIRECTIVE_START_RE.match(first) or first.startswith((".. _", ".. [")))


def _join_prose(prev: str, nxt: str) -> str:
    """Join continuation prose across a folio boundary, healing trailing line hyphens."""
    p = prev.rstrip()
    n = nxt.strip()
    if _HYPHEN_END_RE.search(p) and not p.endswith("--"):
        return _HYPHEN_END_RE.sub(r"\1", p) + n
    return p + " " + n


def _block_targets_superseded_png(block: str, superseded_pngs: set[str]) -> bool:
    """Return True if ``block`` embeds a ``.g*.png`` superseded by a calibrated SVG."""
    if not superseded_pngs:
        return False
    first = block.strip().splitlines()[0].strip() if block.strip() else ""
    match = _PICTURE_LINE_RE.match(first)
    if not match:
        return False
    return Path(match.group(1)).name in superseded_pngs


def _render_revamped_plates_admonition(plates: list[dict[str, str]]) -> str:
    """Render the ``GEOMETOR Revamped Cosmogony Plates`` admonition block for a lesson."""
    lines: list[str] = [
        ".. admonition:: GEOMETOR Revamped Cosmogony Plates",
        "   :class: note",
        "",
        "   This lesson's core geometric diagrams have been reconstructed as precision parametric vector plates:",
        "",
    ]
    for plate in plates:
        svg_path = str(plate.get("path") or "").strip()
        caption = str(plate.get("caption") or "").strip()
        if not svg_path:
            continue
        lines.extend(
            [
                f"   .. figure:: {svg_path}",
                "      :align: center",
                "      :width: 96%",
                "",
                f"      {caption}",
                "",
            ]
        )
    return "\n".join(lines).rstrip()


def compile_unit_body(
    unit: dict[str, Any],
    folios_dir: Path,
) -> tuple[str, list[FolioGraphic]]:
    """Compile de-paginated English RST body for one unit from ``folios/<NNNN>.rst``.

    Strips routine diagram ``.. picture:: *.g*.png`` directives superseded by calibrated
    ``.g*.svg`` vectors while retaining archival halftone/chalkboard plates and healing
    cross-folio paragraph continuations marked with ``:continues_prev: true``.

    Args:
        unit: Unit metadata dictionary from ``structure_map.json["units"]``.
        folios_dir: Path to ``resources/home_study_course/folios/``.

    Returns:
        Tuple ``(compiled_rst_body, unit_graphics)`` where ``unit_graphics`` lists all
        ``FolioGraphic`` records declared across the unit's folios.
    """
    fids: list[str] = [str(f) for f in unit.get("folios") or []]

    unit_graphics: list[FolioGraphic] = []
    superseded_pngs: set[str] = set()
    for fid in fids:
        gfx_list = load_folio_graphics(folios_dir / f"{fid}.json", fid)
        unit_graphics.extend(gfx_list)
        for gfx in gfx_list:
            if gfx.svg_exists and not gfx.publish_png:
                superseded_pngs.add(gfx.file)

    assembled: list[str] = []
    for fid in fids:
        fmeta, raw_blocks = _parse_folio_file(folios_dir / f"{fid}.rst")
        blocks = [
            blk
            for blk in raw_blocks
            if not _block_targets_superseded_png(blk, superseded_pngs)
        ]
        if not blocks:
            continue

        continues_prev = str(fmeta.get("continues_prev", "")).lower() == "true"
        if continues_prev and assembled:
            leading_pics: list[str] = []
            idx = 0
            while idx < len(blocks) and _is_picture_block(blocks[idx]):
                leading_pics.append(blocks[idx])
                idx += 1
            if idx < len(blocks) and not _is_structural_block(blocks[idx]):
                # Find last non-structural prose block to merge into (skipping trailing plates if any)
                target_pos = len(assembled) - 1
                while target_pos >= 0 and _is_picture_block(assembled[target_pos]):
                    target_pos -= 1
                if target_pos >= 0 and not _is_structural_block(assembled[target_pos]):
                    assembled[target_pos] = _join_prose(assembled[target_pos], blocks[idx])
                    assembled.extend(leading_pics)
                    assembled.extend(blocks[idx + 1 :])
                    continue

        assembled.extend(blocks)

    return "\n\n".join(assembled).strip(), unit_graphics


def _render_published_png_bytes(src_png: Path, *, invert: bool) -> bytes:
    """Return deterministic bytes for a published archival plate PNG (optionally inverted)."""
    if not invert:
        return src_png.read_bytes()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_out = Path(tmpdir) / src_png.name
        invert_archival_plate(src_png, tmp_out)
        return tmp_out.read_bytes()


def _sync_directory_graphics(
    *,
    graphics: list[FolioGraphic],
    folios_dir: Path,
    target_dir: Path,
    rel_prefix: str,
    write: bool,
) -> list[str]:
    """Sync calibrated SVGs and published archival PNGs into ``target_dir`` and prune superseded PNGs."""
    changed: list[str] = []
    published_pngs: set[str] = set()
    superseded_pngs: set[str] = set()
    seen_svgs: set[str] = set()
    seen_pngs: set[str] = set()

    for gfx in graphics:
        if gfx.svg_file and gfx.svg_exists and gfx.svg_file not in seen_svgs:
            seen_svgs.add(gfx.svg_file)
            src_svg = folios_dir / gfx.svg_file
            dst_svg = target_dir / gfx.svg_file
            if _write_bytes_if_changed(dst_svg, src_svg.read_bytes(), write=write):
                changed.append(f"{rel_prefix}{gfx.svg_file}")

        if gfx.publish_png and gfx.png_exists and gfx.file not in seen_pngs:
            seen_pngs.add(gfx.file)
            published_pngs.add(gfx.file)
            src_png = folios_dir / gfx.file
            dst_png = target_dir / gfx.file
            expected = _render_published_png_bytes(src_png, invert=gfx.invert_png)
            if _write_bytes_if_changed(dst_png, expected, write=write):
                changed.append(f"{rel_prefix}{gfx.file}")
        elif not gfx.publish_png and gfx.svg_exists:
            superseded_pngs.add(gfx.file)

    if target_dir.is_dir():
        for existing_png in sorted(target_dir.glob("*.g*.png")):
            if existing_png.name in superseded_pngs and existing_png.name not in published_pngs:
                if write:
                    existing_png.unlink()
                changed.append(f"pruned:{rel_prefix}{existing_png.name}")

    return changed


def _render_unit_colophon(
    fids: list[str],
    folio_map_entries: dict[str, Any],
    *,
    folios_dir: Path,
    repo_root: Path,
    unit_rel_docsrc: str,
) -> str:
    """Render compact zero-table Archival Provenance colophon via ``render_provenance_colophon``."""
    records = [
        FolioRecord(
            folio_id=fid,
            rst_path=folios_dir / f"{fid}.rst",
            png_path=folios_dir / f"{fid}.png",
            notes_path=folios_dir / f"{fid}.notes.rst",
            json_path=folios_dir / f"{fid}.json",
            page=str((folio_map_entries.get(fid) or {}).get("page") or ""),
        )
        for fid in fids
    ]
    resolved_folios = folios_dir.resolve()
    resolved_root = repo_root.resolve()
    try:
        resolved_folios.relative_to(resolved_root)
        colophon_root = resolved_root
    except ValueError:
        colophon_root = resolved_folios.parents[2]
    return render_provenance_colophon(
        records,
        repo_root=colophon_root,
        gh_org=GH_ORG,
        gh_repo=GH_REPO,
        unit_rel_docsrc=unit_rel_docsrc,
    ).strip()


def assemble_edition(
    repo_root: Path | str | None = None,
    *,
    write: bool = True,
    check: bool = False,
) -> dict[str, Any]:
    """Deterministically audit and compile ``docsrc/home_study_course/`` from archival folios.

    Args:
        repo_root: Repository root directory (defaults to auto-detected ``geometor/walter-russell``).
        write: Write updated files to ``docsrc/home_study_course/`` when True.
        check: Dry-run verification mode (forces ``write=False`` and fails if any diffs exist).

    Returns:
        JSON-serializable assembly report dictionary compatible with ``publish assemble``.
    """
    do_write = bool(write) and not bool(check)
    root = Path(repo_root).expanduser().resolve() if repo_root else default_repo_root()
    ed_dir = root / "resources" / EDITION_SLUG
    folios_dir = ed_dir / "folios"
    summaries_dir = ed_dir / "summaries"
    notes_dir = ed_dir / "notes"
    book_docsrc = root / "docsrc" / BOOK_DOCSRC

    smap = json.loads((ed_dir / "structure_map.json").read_text(encoding="utf-8"))
    audit = audit_edition_structure(ed_dir)

    containers: list[dict[str, Any]] = list(smap.get("collections") or [])
    parts_meta: list[dict[str, Any]] = list(smap.get("parts") or [])
    smap_units: list[dict[str, Any]] = list(smap.get("units") or [])
    folio_entries: dict[str, Any] = dict(smap.get("folios") or {})

    unit_folios_by_part: dict[str, list[str]] = {}
    for umeta in smap_units:
        p_slug = str(umeta.get("part") or "")
        if p_slug:
            unit_folios_by_part.setdefault(p_slug, []).extend(
                str(f) for f in (umeta.get("folios") or [])
            )

    diffs: list[str] = []
    written_files: list[str] = []

    # 1. Sync Book Root and all 12 Unit .. collection:: containers
    coll_results = sync_collection_containers(book_docsrc, containers, write=do_write)
    for cr in coll_results:
        if cr.get("changed"):
            rel_c = str(cr.get("path") or "index.rst")
            diffs.append(rel_c)
            if do_write:
                written_files.append(rel_c)

    # 2. Sync Book Root graphics (0002.g1.svg) and prune any superseded 0002.g1.png
    root_graphics = load_folio_graphics(folios_dir / "0002.json", "0002")
    for chg in _sync_directory_graphics(
        graphics=root_graphics,
        folios_dir=folios_dir,
        target_dir=book_docsrc,
        rel_prefix="",
        write=do_write,
    ):
        diffs.append(chg)
        if do_write:
            written_files.append(chg)

    # 3. Sync Book Root and Units 1–12 curated summaries & scholarly notes (with provenance colophon)
    root_sum_src = summaries_dir / "index.rst"
    if root_sum_src.is_file():
        content = root_sum_src.read_text(encoding="utf-8")
        if _write_if_changed(book_docsrc / "summary.rst", content, write=do_write):
            diffs.append("summary.rst")
            if do_write:
                written_files.append("summary.rst")

    root_notes_src = notes_dir / "index.rst"
    if root_notes_src.is_file():
        all_fids = sorted(folio_entries.keys())
        root_colophon = _render_unit_colophon(
            all_fids,
            folio_entries,
            folios_dir=folios_dir,
            repo_root=root,
            unit_rel_docsrc=BOOK_DOCSRC,
        )
        notes_body = root_notes_src.read_text(encoding="utf-8").rstrip()
        notes_content = f"{notes_body}\n\n{root_colophon}\n" if root_colophon else f"{notes_body}\n"
        if _write_if_changed(book_docsrc / "notes.rst", notes_content, write=do_write):
            diffs.append("notes.rst")
            if do_write:
                written_files.append("notes.rst")

    for pmeta in parts_meta:
        part_slug = str(pmeta["slug"])
        part_sum_src = summaries_dir / f"{part_slug}.rst"
        if part_sum_src.is_file():
            content = part_sum_src.read_text(encoding="utf-8")
            rel_ps = f"{part_slug}/summary.rst"
            if _write_if_changed(book_docsrc / part_slug / "summary.rst", content, write=do_write):
                diffs.append(rel_ps)
                if do_write:
                    written_files.append(rel_ps)

        part_notes_src = notes_dir / f"{part_slug}.rst"
        if part_notes_src.is_file():
            part_fids = unit_folios_by_part.get(part_slug) or []
            part_colophon = _render_unit_colophon(
                part_fids,
                folio_entries,
                folios_dir=folios_dir,
                repo_root=root,
                unit_rel_docsrc=f"{BOOK_DOCSRC}/{part_slug}",
            )
            pnotes_body = part_notes_src.read_text(encoding="utf-8").rstrip()
            pnotes_content = (
                f"{pnotes_body}\n\n{part_colophon}\n" if part_colophon else f"{pnotes_body}\n"
            )
            rel_pn = f"{part_slug}/notes.rst"
            if _write_if_changed(
                book_docsrc / part_slug / "notes.rst", pnotes_content, write=do_write
            ):
                diffs.append(rel_pn)
                if do_write:
                    written_files.append(rel_pn)

    # 4. Compile Prelude + all 48 Lessons directly from resources/home_study_course/folios/
    graphics_by_part: dict[str, list[FolioGraphic]] = {}
    units_out: list[dict[str, Any]] = []

    for umeta in smap_units:
        slug = str(umeta["slug"])
        part_slug = str(umeta.get("part") or "")
        filename = str(umeta.get("filename") or f"{slug.rsplit('/', 1)[-1]}.rst")
        order_val = int(umeta.get("order") or 0)
        canon_id = str(umeta.get("canonical_id") or slug)
        breadcrumb = str(umeta.get("breadcrumb_title") or canon_id)
        anchor = str(umeta.get("anchor") or "")
        title = str(umeta.get("title") or canon_id)
        folios: list[str] = [str(f) for f in umeta.get("folios") or []]
        folios_csv = ", ".join(folios)
        folio_first = folios[0] if folios else ""

        body_rst, unit_gfx = compile_unit_body(umeta, folios_dir)
        if part_slug:
            graphics_by_part.setdefault(part_slug, []).extend(unit_gfx)

        unit_colophon = _render_unit_colophon(
            folios,
            folio_entries,
            folios_dir=folios_dir,
            repo_root=root,
            unit_rel_docsrc=f"{BOOK_DOCSRC}/{part_slug}" if part_slug else BOOK_DOCSRC,
        )

        fm_rows: list[tuple[str, str]] = [
            ("layout", "book"),
            ("order", str(order_val)),
            ("title", title),
            ("canonical_id", canon_id),
            ("breadcrumb_title", breadcrumb),
            ("folio", folio_first),
            ("folios", folios_csv),
        ]
        for opt_k in ("excerpt", "card_image", "media_style"):
            if umeta.get(opt_k):
                fm_rows.append((opt_k, str(umeta[opt_k])))

        parts: list[str] = [_format_frontmatter(fm_rows)]
        if anchor:
            parts.append(f".. _{anchor}:")
        parts.append(_rst_heading(title, "="))
        revamped = umeta.get("revamped_plates") or []
        if revamped:
            parts.append(_render_revamped_plates_admonition(revamped))
        parts.append(body_rst)
        if unit_colophon:
            parts.append(unit_colophon)

        rendered = "\n\n".join(p for p in parts if p).rstrip() + "\n"
        rel_out = f"{part_slug}/{filename}" if part_slug else filename
        dst_path = book_docsrc / rel_out

        changed_files: list[str] = []
        if _write_if_changed(dst_path, rendered, write=do_write):
            changed_files.append(rel_out)
            diffs.append(rel_out)
            if do_write:
                written_files.append(rel_out)

        units_out.append(
            {
                "unit": slug,
                "canonical_id": canon_id,
                "folios": folios,
                "changed_files": changed_files,
            }
        )

    # 5. Sync part-level calibrated SVGs and published archival PNGs; prune superseded diagram PNGs
    for part_slug, part_gfx in sorted(graphics_by_part.items()):
        for chg in _sync_directory_graphics(
            graphics=part_gfx,
            folios_dir=folios_dir,
            target_dir=book_docsrc / part_slug,
            rel_prefix=f"{part_slug}/",
            write=do_write,
        ):
            diffs.append(chg)
            if do_write:
                written_files.append(chg)

    audit_ok = bool(audit.get("ok"))
    return {
        "edition": EDITION_SLUG,
        "audit": audit,
        "audit_ok": audit_ok,
        "ok": audit_ok and (do_write or not diffs),
        "collections": coll_results,
        "collections_count": len(coll_results),
        "units": units_out,
        "units_count": len(units_out),
        "diffs": [] if do_write else diffs,
        "written": written_files,
    }


def assemble_book(
    repo_root: Path | str | None = None,
    *,
    write: bool = True,
    check: bool = False,
) -> dict[str, Any]:
    """Assemble the *Home Study Course* Book Codex (alias for ``assemble_edition``)."""
    return assemble_edition(repo_root=repo_root, write=write, check=check)


def assemble_all(
    repo_root: Path | str | None = None,
    *,
    write: bool = True,
    check: bool = False,
) -> dict[str, Any]:
    """Assemble all source-backed editions in ``geometor/walter-russell``."""
    return assemble_edition(repo_root=repo_root, write=write, check=check)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for ``python -m geometor.russell.assemble``."""
    parser = argparse.ArgumentParser(
        description="Assemble docsrc/home_study_course/ deterministically from archival folios.",
    )
    parser.add_argument(
        "--repo",
        default=None,
        help="Path to repository root (default: auto-detected).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Dry-run audit and check for diffs without writing files.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit compact JSON assembly report.",
    )
    args = parser.parse_args(argv)
    res = assemble_edition(args.repo, write=not args.check, check=args.check)
    if args.as_json:
        print(json.dumps(res, indent=2, default=str))
    else:
        mode = "CHECK" if args.check else "ASSEMBLED"
        audit = res["audit"]
        print(
            f"[{mode}] walter-russell:{EDITION_SLUG}: "
            f"{audit['content_folios']}/{audit['total_scans']} content folios, "
            f"graphics={audit['total_graphics']}, "
            f"collections={res['collections_count']}, "
            f"units={res['units_count']}, diffs={len(res['diffs'])}, audit_ok={res['audit_ok']}"
        )
        for d in res["diffs"][:20]:
            print(f"  ! diff -> {d}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
