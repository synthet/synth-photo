---
type: Plan
title: Facet adoption plan
description: What to adopt or adapt from the ncoevoet/facet photo scoring and culling project, which defects in our own code it exposed, what is already built and what is rejected.
resource: docs/planning/facet-adoption-2026-12-13.md
tags: [planning, facet, culling, scoring, xmp, mcp, evaluation, adoption]
timestamp: 2026-12-13T00:00:00Z
okf_version: 0.1
---

# Facet adoption plan

Source: [ncoevoet/facet](https://github.com/ncoevoet/facet) at `332792c79d4d7aa2c15b739c29e05e5d36bf09ed`, MIT licence. It is cloned read-only at `D:\Projects\facet`; it is not a sibling and is not in `repos.manifest.json`. Facet is a local photo scoring, culling and gallery engine (Python + FastAPI + Angular, about 1,950 files): nine scoring dimensions, burst/similarity/scene culling, faces, an MCP agent layer, a Lightroom Classic plugin and Immich sync. Its domain overlaps ours almost completely. Facet targets general and human photography, while ours is wildlife-first.

Method: nine read-only research agents each took one area. Every agent read the facet code **and** searched our siblings for the counterpart, marking our state as built, partial, absent or contradicts, with path evidence. Raw findings, about 115 items: [facet dig reports](../reports/facet-dig-2026-12-13/INDEX.md). The lead session spot-checked the load-bearing claims (section 9). Ticket: `is-ixndz`.

Facet code refs are `path:line@332792c`. Our refs use the sibling folder names and HEADs read on 2026-12-13: pipeline = `image-scoring-pipeline` @ `ed0535db`, skills = `image-scoring-skills` @ `51dfc5b`, gallery @ `d6a444c`, labeler @ `d7fe9d8`, vision @ `690ff47`, kestrel @ `32a37b6`, lightroom-classic-mcp @ `630e020`. A rename to `synth-photo-engine` and `synth-photo-lab` is pending.

**Coverage.** Studied: scoring and calibration (A), learning from labels (B), culling (C), faces and grouping (D), scan performance (E), data layer and interop (F), MCP agent layer and gallery UX (G), engineering practice (H), and tagging, captions, moments, OCR and search (I). Not studied: the Angular client beyond the agent and core services, Docker and installer packaging, macOS launcher, i18n tooling, Immich sync beyond its lessons, WebDAV, the face-match and person routers in depth, and most of `CHANGELOG.md` (582 KB).

## 1. Goal

Done means:

- Every mechanism in the studied areas (see Coverage) has a recorded disposition (adopt, adapt, already built, reject) with evidence on both sides. Per-item facet refs and our-side evidence live in the linked reports; this plan ranks them.
- Defects in our own code that facet's practice exposed are listed with verified evidence (section 2), so the owner can decide whether to file them in the owning repo.
- Nothing is implemented, filed or changed in any sibling by this plan. Every item is a proposal.

## 2. Defects in our code that facet's practice exposed

These are the most valuable output. **V** means the lead session read the cited lines and the next hop that turns them into the stated effect; **A** means agent-reported and not yet re-read. Four further findings (S1–S4), mostly authorization and validation gaps in our MCP servers, because this repository is public, are kept in an untracked local note (`docs/private/facet-security-findings-2026-12-13.md`) until they are fixed. Numbers D3–D5 are not used in this public table.

| # | Repo | Defect | Evidence | Facet's rule | Check |
|---|---|---|---|---|---|
| D1 | pipeline | **Originals are rewritten in place** with `exiftool -overwrite_original`: every format on the keyword path, RAW on the scoring path. This is documented behaviour (`docs/architecture/pipeline/phases/scoring.md:151`, `keywords.md:39`), so the fix is a policy change that needs an owner decision and a doc update | `modules/scoring.py:751-767` (`use_embedded=is_raw` for .nef/.nrw) → `xmp.py:756-760` → `_write_metadata_embedded` (docstring: "This modifies the original file") → `xmp.py:797` on the file path itself; `modules/tagging.py:990-1001` passes `use_embedded=True` unconditionally; also `pipeline.py:863-868` (A) | Proprietary RAW always gets a sidecar; embedding into originals is opt-in (`processing/xmp_export.py:516-518`) | V |
| D2 | pipeline | Writing keywords **replaces the whole `dc:subject` bag** with the DB keyword list, so keywords present only in the file are lost (whether the metadata phase imports file keywords into that list was not checked) | `modules/xmp.py:698-708`; exiftool path `-Subject=` under `-sep ','` splits keywords containing commas (A) | Keyword ownership marker: remove only names the tool wrote (`processing/xmp_keywords.py:43-85`). Kestrel already does this (`kestrel-py/src/kestrel/xmp.py:110-115,207-213`) | V |
| D6 | pipeline | `prune_missing_files` **deletes image rows** for any path that does not resolve. An unmounted NAS or changed drive letter would wipe ratings and labels (dry run is the default) | `modules/mcp/tools/maintenance.py:122-175`; `utils.resolve_file_path` returns None when the file does not exist (`modules/utils.py:334-351`), so an unreachable volume counts as missing | Mark missing/inaccessible in a side table; "deleted" only if the parent directory is readable (`db/file_state.py`) | V |
| D7 | pipeline | Student scorer loads checkpoints with `strict=False` and never checks the result (an untrained head would score silently) | `modules/student_scoring.py:112` | One definition, `strict=True`, hard error (`models/aesthetic_head.py:3-16,58-81`) | V |
| D8 | skills | `bracket_frames` needs EV to keep moving one way in **capture order**, so base-first brackets (0, −, +) are missed and a burst ranker picks an arbitrary rung | `scripts/neardupe_study/cluster/segment.py:145-166` | Judge the **sorted** EV ladder: steps ≥0.5, span ≥1.0, evenness ≤0.34 (`utils/sequence.py:147-186`) | V |
| D9 | pipeline | Computed rating/label **overwrites a manual rating** on every scoring run | `pipeline.py:853-868`, `scoring.py:736-741` (no rating-source field found in `modules`) | Score-derived stars only when unrated (`processing/rating_writer.py:44-107`) | A; the review sub-agent read the same lines |
| D10 | pipeline | RAW+JPEG pairs **share one sidecar**: `get_xmp_path` is `with_suffix('.xmp')`, with no collision check | `modules/xmp.py:70-81` | Refuse shared basenames; support full-name sidecars (`processing/xmp_import.py:321-444`) | A |
| D11 | pipeline | Forced rescan **drops manual stacks and cover overrides**; the stacks table cannot tell manual from detected | `modules/db_legacy.py:9700-9760`, `db_schema/core.py:48` | Snapshot human groups, re-attach after re-detection, compare-and-set writes (`db/person_carry_over.py`, `db/sequence_overrides.py`) | A |
| D12 | pipeline | `torch.cuda.empty_cache()` runs **before every image** (throughput, not safety) | `modules/pipeline.py:636-641` | Reclaim once per pass group (`processing/multi_pass.py:740-880`) | V |

## 3. Top adopt candidates, ranked by value per effort

Effort: S ≤ 1 session, M = 2–5, L = multi-week. All facet code is MIT; model weight licences are in section 6.

Small defect fixes go alongside rank 1, S each: D6 (count a file as missing only when its parent directory is readable), D7 (strict checkpoint load), D8 (sorted-EV bracket test) and D12 (drop per-image `empty_cache`, after measuring).

| Rank | Idea | Owner | Effort | Facet ref | Our state | Report |
|---|---|---|---|---|---|---|
| 1 | **XMP write safety bundle**: fix D1 (owner picks the new default), D2, D10; D9 after rank 19 supplies a "user touched" signal; atomic temp+fsync+`os.replace` sidecar writes with an identity re-check; refuse exiftool 13.23–13.27 (it corrupts darktable sidecars while exiting 0) | pipeline | M | `processing/xmp_export.py:516-595,1131-1212` | contradicts; kestrel built part of it (atomic write, rating policy; keyword ownership is session-side) | [F](../reports/facet-dig-2026-12-13/area-f-data-interop.md) |
| 2 | **MCP safety bundle**: fix S1–S4 (private note); `expected_count` on filter-scoped writes; result envelopes with `next_offset`; "library text is untrusted data" note on every tool | pipeline, gallery | M | `api/agent/{nonce,tools_write,limits,tools_common}.py` | partial / contradicts | [G](../reports/facet-dig-2026-12-13/area-g-agent-ux.md) |
| 3 | **Persistent exiftool session** (`-stay_open`, random-token end markers, `taskkill /T` on Windows, 30 s idle reaper). Facet measured 343 → 4.2 ms per sidecar export | pipeline (and kestrel previews) | M | `utils/exiftool_process.py` | absent: 2–5 processes per image | [E](../reports/facet-dig-2026-12-13/area-e-scan-performance.md) |
| 4 | **Scoring regression gate**: frozen private cohort; per-column tolerance = max(3 × worst run-to-run std, floor); hold-out run; per-case report; printed NOT CHECKED block; baseline parsed from the documented table, so an improvement also fails until the doc is updated | pipeline, vision | M | `testdb/check_reference.py`, `testdb/ci_compare.py`, `.github/workflows/face-gate.yml` | partial: one-off noise floors only; vision and kestrel have no CI | [H](../reports/facet-dig-2026-12-13/area-h-engineering.md) |
| 5 | **Held-out McNemar apply gate** for any learned weight or threshold change: photo-connected folds via union-find; apply only if p < 0.05 and gain ≥ 2 pp; **measure every gate's false-pass rate on random labels** (facet measured its old gate passing pure noise 30–45% of the time in the docstring's setting and 31–92% across the settings in commit `b0e4b862`) | pipeline, kestrel | S–M | `optimization/weight_optimizer.py:216-269,638-757` | partial: grouped CV and bootstrap exist, no null simulation | [A](../reports/facet-dig-2026-12-13/area-a-scoring.md), [B](../reports/facet-dig-2026-12-13/area-b-learning.md) |
| 6 | **Bradley-Terry weight fit for Kestrel's criteria composite**: softplus loss, a tie term with matched curvature (lets EQUAL labels count), prior toward current weights, weights in [0, 0.6]; culling → pairs rule (each reject vs 2 kept, ≤12 per group, no same-asset or bracket pairs); per-source reliability weights; agent-written labels excluded | kestrel, labeler | M | `optimization/{weight_optimizer,label_pairs}.py`, `comparison/comparison_manager.py:431-529` | partial: ADR-0010 plans a refit, no pair builder. Kestrel takes inputs only through its approved spec, which defers preference training to a later slice, so this is an owner spec-revision proposal and facet's constants are not carried over | [B](../reports/facet-dig-2026-12-13/area-b-learning.md) |
| 7 | **Normalisation provenance**: persist anchors with n/date, stamp a config/fusion version on every score row, flag >10% percentile drift; add a parity test across the three `rescale_percentile` copies | pipeline | S | `config/percentile_normalizer.py:115-135`, `optimization/insights_miner.py:176-206` | partial: anchors hard-coded (61,350 images, May 2026) | [A](../reports/facet-dig-2026-12-13/area-a-scoring.md) |
| 8 | **Corrections survive re-detection** (D11): side table keyed on member paths, group key = smallest path, `applied_at` pending stamp, dismissed suggestions keyed by sha256 of the sorted members | pipeline stacks | M | `db/sequence_overrides.py`, `db/stack_suggestions.py` | contradicts; kestrel locks bursts (no unlock; a rename drops the lock) | [C](../reports/facet-dig-2026-12-13/area-c-culling.md), [D](../reports/facet-dig-2026-12-13/area-d-faces.md) |
| 9 | **Model licence registry** (deferred; see section 8 Q5): code licence, weights licence, commercial status and replacement per model, wired to the loader and doctor, with a generated doc and `--check` | pipeline | M | `licensing.py`, `scripts/gen_third_party_models.py` | partial: prose in README and model docs | [H](../reports/facet-dig-2026-12-13/area-h-engineering.md) |
| 10 | **Agent cull apply skips only what the user changed** (per-path snapshot), instead of refusing the whole group | pipeline `agent_cull` | M | `api/routers/burst_culling.py:2548-2682` | partial: whole-group fingerprint | [G](../reports/facet-dig-2026-12-13/area-g-agent-ux.md) |
| 11 | **Disagreement-driven pair selection** for the labeler: weight 2.0 where rankers disagree, else 0.5, plus embedding distance, sampled proportionally, with a random slice kept for unbiased accuracy; flag left/right win rates outside 30–70% | labeler (+ pipeline export) | M | `comparison/pair_selector.py:47-161` | absent | [B](../reports/facet-dig-2026-12-13/area-b-learning.md) |
| 12 | **Prevalence-weighted threshold selection** + split-half rule (choose on half A, ship only if it wins on half B). Facet's blink F1 peaked at 0.35 on a 48%-positive sample but 0.55 at the real 0.74% rate | vision | S | `optimization/model_eval.py:1593-1740`, `analyzers/face_permissive.py:51-58` | partial: stated in plans, not in code | [B](../reports/facet-dig-2026-12-13/area-b-learning.md), [D](../reports/facet-dig-2026-12-13/area-d-faces.md) |
| 13 | **Gallery agent UX**: refuse agent navigation over unsaved decisions or an open modal; one "assistant changed N photos" notice per call; user activity journal read by cursor; undo snackbar (invert or deferred commit); shortcut registry with scope conflicts; staleness guard | gallery | S–M each | `client/src/app/core/{agent,services}/*` | absent / partial | [G](../reports/facet-dig-2026-12-13/area-g-agent-ux.md) |
| 14 | **Culling UX**: a plain-language reason on every non-keeper; a strictness margin keep-budget (keep every frame within (100−s)/100 × 5 of the best); subject close-up strip at a common scale | gallery, kestrel, pipeline | S–M | `api/routers/burst_culling.py:389-448,1538-1655,2050-2069` | partial | [C](../reports/facet-dig-2026-12-13/area-c-culling.md) |
| 15 | **Scan memory discipline**: VRAM profiles + first-fit-decreasing pass packing against total − 1.3 GiB; CPU RAM budget at 1.6× declared weights; `malloc_trim(0)` after unloads; OOM → halve batch → NULL, never a neutral score | pipeline | M | `models/model_manager.py`, `utils/system_memory.py`, `models/saliency_scorer.py:372-396` | absent | [E](../reports/facet-dig-2026-12-13/area-e-scan-performance.md) |
| 16 | **Perf proof protocol**: cell-exact DB comparator (floats by bit pattern, BLOBs by sha256) + alternating B/P timing runs; PASS needs median ≤ 0.80 × baseline and disjoint ranges; per-stage busy/wait/occupancy ledger | pipeline | S | `scripts/perf/compare.py`, `processing/stage_timing.py` | partial: per-engine parity only | [E](../reports/facet-dig-2026-12-13/area-e-scan-performance.md) |
| 17 | **Cheap scan wins**: drop per-image `empty_cache` (D12); skip random init + offline HF cache for warm models (gated on a poison test); RAW decode slot timeouts that fail fast on stalled NAS; exposure-faithful demosaic (`no_auto_bright`) on the fallback route; CUDA doctor (kernel launch, sm arch list, onnxruntime/onnxruntime-gpu conflict) | pipeline | S each | `utils/{fast_load,device,onnx_runtime,image_loading}.py` | absent / contradicts | [E](../reports/facet-dig-2026-12-13/area-e-scan-performance.md) |
| 18 | **Contract and CI gates**: full-schema OpenAPI → openapi-typescript types + `git diff --exit-code` (assert the file is tracked first); ratchets that refuse unparseable counts and run the same interpreter; release guard on every push (CHANGELOG section non-empty, versions agree); ORT CUDA link check without a GPU | pipeline, gallery | S–M | `scripts/dump_openapi.py`, `client/scripts/gen-api-types.mjs`, `scripts/{check_mypy_ratchet,release,check_ort_cuda_link}.py` | partial: route-list contract check only | [H](../reports/facet-dig-2026-12-13/area-h-engineering.md) |
| 19 | **Data-layer patterns**: per-field edit clocks with provenance (newest-wins XMP round trip; also the "user touched" signal D9 needs); embedding revision token that invalidates derived caches; thumbnail render-version stamp; Postgres `tsvector` + GIN full-text search over filename, keywords and caption | pipeline | S–M | `db/{metadata_edits,embedding_revision,render_version,fts}.py` | partial / absent | [F](../reports/facet-dig-2026-12-13/area-f-data-interop.md) |
| 20 | **Culling algorithms**: chained-cluster splitting (re-split components over 50 at threshold +0.02); look-alike pairs pairing new frames with earlier keepers across bursts; zero-shot junk / no-subject sweep that must also beat a "real photo" prompt set by a margin | skills, pipeline | S–M | `api/similarity_groups.py:146-166`, `api/lookalike_pairs.py`, `models/junk_classifier.py:70-91` | partial | [C](../reports/facet-dig-2026-12-13/area-c-culling.md) |
| 21 | **Lightroom Classic applier design** for `lightroom-classic-mcp`: an offline versioned manifest applied in chunks of 200 (one Ctrl+Z each); scanner→catalog prefix map; set only when unset; pick flags via `setRawMetadata('pickStatus')`; score **bands** as text fields, because plugin metadata has no numeric type; the return trip sends only values that differ from what the last apply wrote | lightroom | L | `facet.lrplugin/FacetApply.lua`, `processing/lightroom_sync.py` | partial: per-selection commands only | [F](../reports/facet-dig-2026-12-13/area-f-data-interop.md) |
| 22 | **Agent-workflow rules for the hub/framework**: list vacuous-gate traps (root tsconfig with `files: []`, pipe exit codes, `git diff` on untracked files); fault injection must be shown red and then restored by retyping, with `git status --porcelain` checked afterwards; multi-site change checklists that cite the regression they prevent; spec sections for UNVERIFIED premises, premises the tree contradicted, and a ruling table for adversarial review; cheap gates while iterating, full gate to close | hub, synthet-code-framework | S | `CLAUDE.md:88-106`, `.claude/patterns/*`, `.claude/specs/open-gaps-120.md`, `GOAL.md` | partial | [H](../reports/facet-dig-2026-12-13/area-h-engineering.md) |
| 23 | **Search correctness**: check whether filtered pgvector HNSW queries return short pages (`ef_search` defaults to 40; nothing in the pipeline sets `hnsw.ef_search` or `iterative_scan`), using EXPLAIN on the live DB; pick the search text encoder from the stored rows and filter on `model_version` (search ignores it today); add an `id` tiebreak to the search ORDER BY | pipeline | S | `api/routers/search.py:156-290,416-467,787-850` | partial; the short-page effect is unverified until run | [I](../reports/facet-dig-2026-12-13/area-i-tagging-search.md) |
| 24 | **Tag acceptance on a set-independent score**: max-pool prompts per label, accept on the raw cosine (or our stored sigmoid relevance) with per-tag thresholds, plus an abstain gate (top-1 ≥ floor and top-1 − top-2 ≥ margin), instead of softmax ≥ 0.2 over the candidate list | pipeline | S | `models/prompt_scorer.py:44-68`, `models/moment_classifier.py:94-111` | partial: our 2026-09-24 report recommends it; the code still uses softmax | [I](../reports/facet-dig-2026-12-13/area-i-tagging-search.md) |
| 25 | **Hybrid retrieval** (embedding + `tsvector` + exact keyword, fused by reciprocal rank rather than facet's per-page min-max), plus captions embedded into the text space as a second signal for presence and search | pipeline, gallery | M | `api/routers/search.py:704-1009`, `models/moment_classifier.py:1-46` | absent / partial | [I](../reports/facet-dig-2026-12-13/area-i-tagging-search.md) |
| 26 | **Temporal smoothing of per-frame zero-shot labels** (Viterbi over a stay-biased transition matrix, posterior as confidence, weight ≤ 0.3, segmented at adaptive burst gaps) to fix isolated misreads such as orca fins routed as birds | pipeline `scene_route` | M | `models/moment_smoothing.py:18-129` | absent | [I](../reports/facet-dig-2026-12-13/area-i-tagging-search.md) |
| 27 | **Offline reverse geocoding** (bundled GeoNames KD-tree): no network, so sensitive nest and roost coordinates never leave the machine | pipeline | S | `analyzers/reverse_geocode.py` | partial: Nominatim only, off by default | [I](../reports/facet-dig-2026-12-13/area-i-tagging-search.md) |
| 28 | **Keyword hierarchy** with stable ids, provenance and deletion tombstones (a removed keyword is not re-added by the next tagging run); a strict closed-vocabulary output contract for any future VLM labeller | pipeline, lightroom | L / S | `db/keyword_hierarchy*.py`, `models/vlm_tagger.py:586-649` | partial / absent | [I](../reports/facet-dig-2026-12-13/area-i-tagging-search.md) |

Lower-ranked adapt items (details in the reports): a deterministic rule-based critique from percentile metrics (gallery); advisory distortion attributes from stored embeddings (pipeline); a route-mismatch explanation plus physical guards on scene routing (pipeline `scene_route.py`); damped weight recommendations (±3 pp per run, A→B→A swing detection); category-level preservation when weights change, with snapshots and undo; a pose gate and NULL eye verdicts on turned heads (vision, once closed-eye labels exist); decode-once and a shared 1024 px image across models (L); a watch mode with debounce and a subprocess per scan; decode-ahead for kestrel; panorama detection from summed drift (rare in wildlife); capsules and memories (product scope).

## 4. Lessons worth keeping

Facet's hard-won lessons, each with a ref in the reports:

- **NULL is not neutral.** Facet found 18,797 + 62,981 rows holding 5.0 placeholders and moved them to NULL. A failed face pass once scored as a full 10 and pushed the worst frames up (`CHANGELOG.md:115,457`). Our pipeline already renormalises over the models present; `focus_quality.py:268-272` still returns 1.0 as "no evidence", and vision `heuristics.py:19` returns 0.0.
- **Measure a gate's false-pass rate on random labels before trusting it.**
- **Replaying stored rows cannot test a change to how rows are written.** A recompute over old rows passes by construction.
- **A user config list freezes shipped defaults.** Our `scoring.fusion` override has the same shape (`score_normalization.py:98-113`).
- **Judge memory on a chunk's peak, not its trough**; clear the CUDA cache outside the `except` block; glibc keeps freed arenas until `malloc_trim`.
- **Batch composition changes stored scores by up to 5e-3.** Claim bit parity only at a pinned batch size.
- **"Zero photos saved" was the only failure check**, and a dead GPU thread stamped 95,000 unscored photos as complete.
- **exiftool exits 1 for one bad file in a batch**, and versions 13.23–13.27 corrupt XMP while exiting 0.
- **Averaged centroids lose people (or groups) that drift over time.** A 50% previous-owner rule recovered 95% of what was dropped.
- **Exact matchers beat approximate ones for detection that must be repeatable.** FLANN gave 244–249 panorama sets across five runs on an unchanged library.
- **Licence metadata disagrees between HF weights and code repos.** Check both. The PyPI "Apache" label on pyiqa is wrong according to facet.
- **Language models rank pictures poorly; pairwise comparison beats absolute scores** (VAB: best model 26.5% vs experts 68.9%). This supports our split of models for evidence and humans for preference.
- **A behaviour change updates its own docs in the same change.** Prose has no gate.

## 5. Already built on our side (no action)

Embedding-space separation by model (`modules/embedding_spaces.py`); relink of moved files by content hash (facet has none and asks the user to assert identity); adaptive scene gaps (skills `segment.py:72-78,170-195`, ahead of facet); two-stage pHash → embedding duplicate check (skills `signals.py`); pairwise-agreement evaluation with paired bootstrap (`score_analytics`); learned scores kept as shadow, never overwriting the main score; complete-linkage merge suggestions instead of union-find chains (skills); pre-registered ship rules; resume with a 120 s stale-claim grace; a generated UI tool contract with a drift check (gallery driftara catalog).

## 6. Model and licence register

As stated by facet; **verify upstream before acting.**

| Component | Licence (per facet) | Relevance |
|---|---|---|
| pyiqa 0.1.16 (LIQE, TOPIQ, ARNIQA, MUSIQ loaders) | code PolyForm Noncommercial 1.0.0; weights CC BY-NC-SA 4.0 | We depend on it (`requirements.txt:41`, `modules/engines/*`) |
| InsightFace buffalo_l | package MIT; weights non-commercial research only | Not used by us |
| aesthetic-predictor-v2-5 | AGPL-3.0, unmaintained since 2024-12-18 (facet `CLAUDE.md` dependencies section; `improvement-roadmap-2026-08.md`) | Avoid |
| Q-ReAlign Mini 0.8B | weights Apache-2.0; code repo has no LICENSE; benchmarks self-reported (SRCC 0.879) | Candidate permissive shadow IQA model |
| LAION aesthetic MLP head | Apache-2.0 | Reference |
| BiRefNet (subject box) | MIT | Possible subject crop source |
| YuNet / SFace | MIT / Apache-2.0 | Human faces only; rejected for wildlife |

## 7. Rejected, with reasons

- Facet's human-face stack (InsightFace, YuNet, SFace, MediaPipe, OFIQ, skin tone): not applicable to wildlife, and mostly licence-gated. This matches `cv-library-report-adoption-2026-11-01.md`.
- Weighted best-of-burst blend and per-category weight tables: the 2026-11-01 plan already rejected weighted composites. Facet's *bounded tie-breaker* nudges near-ties; Kestrel ADR 0012 instead breaks exact ties only and flags near-ties as contested.
- Plain Laplacian-variance sharpness with an ISO bump, and eye-patch Laplacian/(mean+1): weaker than our noise-corrected focus measure.
- Learned keeper head for the skills decider: the decider is label-free by design, and the owner-picks learned ranker came out negative. Only the "must beat the shipped heuristic" gate is reusable.
- Online auto-retrain: conflicts with the pre-registered, shadow-first policy.
- Multi-face 0.7 × min + 0.3 × mean aggregation: a soft second bird is not a fault in wildlife.
- Public reference-image licence gate and outbound webhooks: no current need.
- Facet's commit hygiene, which rejects agent attribution trailers: it conflicts with our required attribution.

## 8. Open questions for the owner

1. Defects D1–D12 (section 2) and S1–S4 (private note): should each be filed as an issue or ticket in its owning repo, and which first? D1 and D2 change user files.
2. Should the XMP fix in rank 1 reuse Kestrel's `xmp.py` (ownership, atomic write, rating policy), for example by extracting it into a shared module, or should the pipeline port it?
3. Pick flags (partly answered by a private second-pass note: a controlled Lightroom Classic 15.5.1 import shows pick/good pairs set the catalog pick; the refresh case is still open): our `xmp.py:354-366` treats `xmpDM:pick` as a Lightroom Classic 13.2+ flag, while facet's INTEROP says XMP cannot carry Pick. The hub's manual Lightroom QA item (unfinished-business-2026-10-26) would settle it.
4. The scoring regression gate (rank 4): a local pre-merge receipt now? The pipeline workflows all run on `ubuntu-latest` and the cohort is private, so CI would need a self-hosted runner, which is a separate decision.
5. The pyiqa licence (section 6) matters only if anything is ever distributed or used commercially. Is the licence registry (rank 8) worth it now, or should it be deferred?

### Recommendations (decided by a Fable review sub-agent, not owner calls)

| Q | Recommendation | Confidence | Needs owner |
|---|---|---|---|
| Q1 | File D1, D2, D6, D9, D10 and D11 first, then D7, D8 and D12. Do **not** file S1–S4 as public issues or hub tickets (the engine and gallery repos and `.agent-flow/tickets.jsonl` are public): use private security advisories, or fix first and disclose after | 0.85 | yes |
| Q2 | Port the behaviours (ownership marker, atomic write, rating policy) into the pipeline with shared test vectors; no shared module now. Kestrel renders whole sidecars, the pipeline edits existing ones, and Kestrel's remote is private | 0.80 | yes |
| Q3 | Treat the XMP pick flag as unverified until the manual Lightroom QA (pipeline #110) runs; until then the catalog route in rank 21 is the reliable path | 0.75 | yes |
| Q4 | Local pre-merge receipt only for now | 0.85 | no |
| Q5 | Defer the registry; first verify the pyiqa and weights licences upstream and correct section 6 | 0.80 | no |
| Q6 | Fix the safety items before the other ranks: split D1 (stop embedding by default), S1 and S3 out of the M bundles and land them first, then D2 and S2, all ahead of rank 3, which rewrites the same exiftool path | 0.85 | yes |

Q4 and Q5 are reversible plan choices and are taken as recorded. The others need the owner: they involve filing in other repositories, a security disclosure route, a change to documented behaviour, or a Lightroom test only the owner can run.

## 9. Spot-check log

Read by the lead session on 2026-12-13, against working trees at that time:

| Claim | Where read | Result |
|---|---|---|
| D1 NEF embed | pipeline `modules/scoring.py:748-768`, `rg overwrite_original modules/xmp.py` (797, 893) | Confirmed |
| D2 keyword replace | pipeline `modules/xmp.py:695-710` | Confirmed |
| D6 prune | pipeline `modules/mcp/tools/maintenance.py:120-176` | Confirmed; dry run by default |
| D7 strict=False | pipeline `modules/student_scoring.py:105-116` | Confirmed |
| D1 next hop | pipeline `modules/xmp.py:750-800` | Confirmed: embedded write targets the original file |
| D6 next hop | pipeline `modules/utils.py:334-351` | Confirmed: None when the file is not found |
| S1–S4 | see the private local note | Confirmed |
| D1 keyword path | pipeline `modules/tagging.py:990-1004`; `docs/architecture/pipeline/phases/scoring.md:149-153` | Confirmed: `use_embedded=True` unconditionally; embedding is documented |
| Facet gate numbers | facet `optimization/weight_optimizer.py:650-668` (docstring: old rule 30–45%, new ≤5%) and commit `b0e4b862` message (31–92% → 2–4% across settings) | Both stated by facet |
| D8 bracket order | skills `scripts/neardupe_study/cluster/segment.py:143-168` | Confirmed |
| D12 empty_cache | pipeline `modules/pipeline.py:632-643` | Confirmed |
| Facet bracket rule | facet `utils/sequence.py:147-186` | Confirmed: sorted-EV test |
| Facet nonce | facet `api/agent/nonce.py:18-40` | Confirmed: 300 s TTL, 256/16 caps, sha256 of the sorted path set |
| Area I: no ef_search/iterative_scan | `rg "ef_search\|iterative_scan"` over the pipeline (no hits); `rg model_version modules/similar_search.py` (no hits) | Confirmed absent; the short-page effect itself needs EXPLAIN on the live DB |
| Area I: softmax tag acceptance | pipeline `modules/tagging.py:383-396` | Confirmed: accepts on `probs_list` ≥ threshold, top-k |
| Facet roadmap verdicts | facet `.claude/specs/improvement-roadmap-2026-08.md` | Read in full |
