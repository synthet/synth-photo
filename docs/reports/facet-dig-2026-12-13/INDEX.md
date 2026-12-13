---
type: Documentation Index
title: Facet dig — 2026-12-13
description: Per-area raw findings from a read-only study of the ncoevoet/facet photo scoring and culling project, compared with the synth-photo siblings.
resource: reports/facet-dig-2026-12-13/INDEX.md
tags: [reports, facet, research, adoption]
timestamp: 2026-12-13T00:00:00Z
okf_version: 0.1
---

# Facet dig — 2026-12-13

Source: [ncoevoet/facet](https://github.com/ncoevoet/facet) at `332792c79d4d7aa2c15b739c29e05e5d36bf09ed`, MIT licence. Nine read-only research agents each studied one area of facet and searched our sibling repositories for the counterpart of every idea. The synthesis, ranking and dispositions are in the [adoption plan](../../planning/facet-adoption-2026-12-13.md).

- [Area A: Scoring model, normalisation and calibration](area-a-scoring.md) — Scoring dimensions, percentile normalisation, category routing, weight learning gates and model licences.
- [Area B: Learning from user choices](area-b-learning.md) — Pairwise labels, Bradley-Terry fits, McNemar apply gates, pair selection, keeper heads and drift checks.
- [Area C: Culling: bursts, brackets, similarity and auto-cull](area-c-culling.md) — Bracket and panorama protection, keeper rules, chained-cluster splitting, look-alike pairs and junk sweep.
- [Area D: Faces, people and grouping persistence](area-d-faces.md) — Person carry-over across rescans, NULL-not-neutral signals, prevalence-weighted thresholds and pose gates.
- [Area E: Scan pipeline, performance and VRAM](area-e-scan-performance.md) — Persistent exiftool, VRAM profiles and pass packing, memory budgets, decode-once and parity benchmarking.
- [Area F: Data layer, search and interop](area-f-data-interop.md) — XMP safety, keyword ownership, missing-file states, edit clocks, cache revisions and the Lightroom applier.
- [Area G: MCP agent layer and gallery UX](area-g-agent-ux.md) — Confirm nonces bound to target sets, expected counts, origin gates, change notices, activity journal and undo.
- [Area H: Engineering practice and agent workflow](area-h-engineering.md) — Golden scoring gates with measured tolerances, contract generation, licence registry, ratchets and spec discipline.
- [Area I: Tagging, captions, moments and search](area-i-tagging-search.md) — Set-independent tag acceptance, filtered pgvector search exactness, hybrid retrieval, encoder selection, temporal label smoothing and API speed proofs.

## Pass 2: localization rollout and near-duplicate cleanup

Three targeted agents read each initiative's requirements and owner decision register first. Only the localization report is public. The near-duplicate reports and the synthesis plan carry private lab content and are kept in a private note.

- [Pass 2: localization rollout](dig2-L-localization.md) — Facet features mapped to the pipeline localization rollout requirements R1-R7: route staleness, salient-mask clipping check, region staleness counts, outage-safe runs, black-frame guard, compare-and-set run writes.
