=========
changelog
=========

0.3.0 (2026-12-05)
------------------

- Standardized the complete 519-scan *Home Study Course* archive (``resources/home_study_course/folios/0001``–``0519``) into the canonical flat Digital Scriptorium folio layer (519 Docutils-clean ``.rst``, 519 ``.notes.rst``, 519 ``.json`` manifests, 33 NCC-calibrated ``[x, y, w, h]`` graphics including 28 ``.euclid-graphic`` SVGs and 5 dark-mode archival plates), complete ``structure_map.json`` (13 collections, 49 units), and full ``publish folio`` side-by-side reviewability.
- Implemented deterministic Book Codex assembler (``geometor.russell.assemble``) compiling all 108 files of ``docsrc/home_study_course/`` strictly from ``resources/home_study_course/`` (leaving ``docsrc/cosmogony/`` and ``docsrc/sources/`` untouched) with cold-rebuild byte-for-byte parity tests (``tests/test_assemble.py``).
- Retired legacy ``extracted_text/`` and ``extracted_graphics/`` directories and pruned 27 superseded raster diagram PNGs from ``docsrc/home_study_course/`` while retaining them in ``resources/home_study_course/folios/``.
- Verified with ``publish assemble --check`` (``diffs=[]``), ``publish audit-book --strict`` (``0`` issues, ``0`` advisories), ``publish folio-links`` (``566/566`` badges), ``pytest`` (15 passed), ``ruff`` (0 issues), and clean Sphinx build (0 warnings).

0.2.4 (2026-12-01)
------------------

- **Collections, Folio Badges & Summaries**: Migrated all 559 inline ``.. folio::`` directives to frontmatter ``:folios:`` for bottom-bar folio badges, replaced contrived manual tables of contents on ``home_study_course/index.rst`` and ``cosmogony/index.rst`` with clean ``.. collection::`` navigation, removed duplicated ``cosmogony/people/`` and ``cosmogony/bibliography.rst`` apparatus, enriched chapter cards with curated ``:excerpt:`` and vector ``:card_image:`` metadata, and added analytical ``summary.rst`` pages across both books and all twelve parts.

0.2.3 (2026-11-15)
------------------

- Ensure canonical GEOMETOR ``logo.png`` and ``favicon.ico`` brand assets are provisioned in ``docsrc/_static/`` and rendered in site headers and browser tabs.

0.2.2 (2026-11-14)
------------------

- Standardized top-level ``About`` page (``docsrc/about/index.rst`` promoted to top header ``:order: 10``) with the three-pillar GEOMETOR semantic-extraction mission and archival provenance; retired ``docsrc/mission/`` stubs cleanly into Home and ``About``.

0.2.1 (2026-11-14)
------------------

* Standardized Book Title Page with publication metadata, reading instructions, and structured navigation.
* Added top-level Header Navigation (``Book``, ``People``, ``Bibliography``, ``Usage``) and dedicated Reader's Guide (``docsrc/usage/``).
* Enhanced ``People`` directory with featured Author and Translator biographical profiles.
* Standardized structural section headings and terminology in English across codex indices.

0.2.0 (2026-11-11)
------------------

* Parametric 3D Cosmogony models, interactive codex viewer, and exporters.

0.1.0 (2026-10-31)
------------------

- Initialized ``geometor/russell`` repository and consolidated archival sources in ``resources/home_study_course/`` (48 structured XHTML lessons, 12 unit PDFs, 179 high-resolution extracted diagram plates, and compiled EPUB/PDF editions).
