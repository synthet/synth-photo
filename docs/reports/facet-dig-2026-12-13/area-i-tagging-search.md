---
type: Report
title: "Facet dig, area I: Tagging, captions, moments and search"
description: Set-independent tag acceptance, filtered pgvector search exactness, hybrid retrieval, encoder selection, temporal label smoothing and API speed proofs.
resource: reports/facet-dig-2026-12-13/area-i-tagging-search.md
tags: [tagging, search, embeddings, facet]
timestamp: 2026-12-13T00:00:00Z
okf_version: 0.1
---

# Facet dig, area I: Tagging, captions, moments and search

[Index](INDEX.md) · [Adoption plan](../../planning/facet-adoption-2026-12-13.md)

Raw findings from one read-only research agent. Source: `ncoevoet/facet` at `332792c79d4d7aa2c15b739c29e05e5d36bf09ed` (MIT), cloned at `D:\Projects\facet`. Facet refs are `path:line@332792c`. Our-side paths are relative to each sibling checkout as of 2026-12-13. Agent output is unverified unless the [adoption plan](../../planning/facet-adoption-2026-12-13.md#9-spot-check-log) lists it as spot-checked.

# Facet dig, area I: tagging, captions, moments, OCR, search, API speed

Source: ncoevoet/facet @ 332792c (MIT), read-only. Our refs are relative to each sibling: pipeline = D:\Projects\image-scoring-pipeline, gallery = D:\Projects\synth-photo-gallery. Every "absent" is backed by an rg search. Item 2 is unverified at runtime.

```json
[
 {
  "title": "Accept keywords on a set-independent score, with max-pooled prompts and an abstain gate",
  "area": "tag quality control",
  "facet_ref": "models/prompt_scorer.py:44-68@332792c; models/tagger.py:141-199@332792c; models/moment_classifier.py:38-49,94-111@332792c; config/scoring_config.default.json:2649-2669,3334@332792c",
  "how": "Each label has several prompts. The cosine of every prompt is max-pooled back to its label (np.maximum.at), and a tag is accepted on that raw cosine (shipped config: tag_threshold_percent 8, so cosine >= 0.08), never on a softmax. The moment classifier adds an 'other' gate: top-1 cosine >= min_confidence AND top-1 minus top-2 >= min_margin, with separate thresholds per signal (caption 0.12/0.01, image 0.10/0.01 for SigLIP; 0.30/0.02 and 0.20/0.01 for open_clip).",
  "why_it_matters": "A softmax over the candidate list changes whenever the list changes, and sibling tags absorb probability mass. Our own 2026-09-24 report reached the same conclusion but the code was not changed.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "modules/tagging.py:385-395 accepts softmax >= 0.2 (top 5) over DEFAULT_KEYWORDS (:222). keyword_relevance.py:30-60 computes a set-independent sigmoid(cos/0.18) but only stores it. keywords-captions-species-comparison-2026-09-24.md:95,270 recommends per-tag thresholds on that score. scene_route.py:134-145 mean-pools prompts. The BioCLIP margin was tested only on softmax-x100 probabilities (bird-species-abstention-2026-10-08.md:37-49).",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT; no new model",
  "risk": "Per-tag thresholds need labelled calibration (the #377 cohort has 339 frames). Compare max and mean pooling on held-out data."
 },
 {
  "title": "Filtered pgvector text search may return fewer rows than asked (unverified)",
  "area": "semantic search exactness",
  "facet_ref": "api/routers/search.py:416-467@332792c; api/routers/search.py:787-850@332792c",
  "how": "Facet's vector index cannot apply a WHERE clause, so it over-fetches k = min(limit x 4, 1000) and then post-filters by visibility and threshold. For the uncapped candidate set it runs KNN at the 4096 ceiling. Only when the 4096th hit still passes the threshold does it fall back to an exact full scan, so the passing set is provably complete.",
  "why_it_matters": "An approximate index followed by a post-filter truncates results silently.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "modules/similar_search.py:410-416,528-539 orders by `<=>` under folder, rating, label, keyword and date filters, with LIMIT up to 100 (api/routers/similar.py:142). There is an HNSW index on image_embeddings_512 (db_schema/embeddings.py:73). rg finds no hnsw.ef_search or hnsw.iterative_scan anywhere in the pipeline. The gallery offers 48 and 96 results (src/components/Search/SearchPage.tsx:24). Per the pgvector docs, ef_search defaults to 40 and caps an HNSW scan. NOT verified on the live database: check with EXPLAIN and the installed pgvector version.",
  "disposition": "adopt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "A higher ef_search costs latency. iterative_scan needs pgvector 0.8 or later. A very selective filter is better served by an exact scan."
 },
 {
  "title": "Hybrid retrieval: embedding, full text and exact keyword together",
  "area": "semantic search ranking",
  "facet_ref": "api/routers/search.py:704-759,762-784,878-915,999-1009@332792c",
  "how": "The result is the union of embedding hits, FTS5 hits (caption, translated caption, OCR text, plus tags and filenames in the default scope) and exact manual-tag hits, which score 1.0. The blend is 0.7 x embedding + 0.3 x FTS. scope=text searches only the text columns and skips the encoder. Raw user text is sanitised into a safe FTS expression first. Flaw: BM25 is min-max normalised within the page, so the worst FTS hit scores 0 and adds nothing. Use reciprocal rank fusion instead.",
  "why_it_matters": "CLIP is weak on proper nouns, so a `species:` keyword should outrank it. This is retrieval ranking, not the quality composite the 2026-11-01 plan rejected.",
  "our_owner": "pipeline",
  "our_state": "absent",
  "our_evidence": "similar_search.py:422-546 is pure CLIP. A keyword is only an AND filter using LIKE '%kw%' (:388-398). rg finds no tsvector or ts_rank in modules/. Hub plan rank 19 already proposes tsvector + GIN; this item is the fusion layer on top of it.",
  "disposition": "adapt",
  "effort": "M",
  "licence_note": "code MIT",
  "risk": "The fusion weights need a small labelled query set; otherwise the tuning is anecdotal."
 },
 {
  "title": "Pick the search text encoder from the stored embeddings, not from config",
  "area": "model-change safety",
  "facet_ref": "api/routers/search.py:156-290,873-875@332792c; models/tagger.py:158-176@332792c; utils/embedding.py:69-112@332792c",
  "how": "The stored dimension is the majority in a 1,000-row sample, with LENGTH() run inside the subquery so no blobs are read. The configured model with that dimension wins; otherwise facet falls back to the profile and warns. Rows of another dimension are counted and skipped with one warning. Caches are keyed on (model, dim).",
  "why_it_matters": "A library outlives the model that filled it. Facet found mixed 768/1152 rows crashing whole passes.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "Four sites read tagging.clip_model: tagging.py:235, similar_search.py:298, embedding_extractors.py:220-222 and clip_accessibility.py:130. Search hard-codes the clip_vit_b32_image space and the 512 table (similar_search.py:482-486). Rows store model_version (tagging.py:944-952), but search never filters on it (no model_version in similar_search.py). Switching clip_model to another 512-d checkpoint would mix two spaces silently.",
  "disposition": "adopt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Low. Filtering on model_version may hide rows until they are re-embedded, so report the count it drops."
 },
 {
  "title": "Smooth per-frame zero-shot labels along the burst timeline",
  "area": "moments / temporal smoothing",
  "facet_ref": "models/moment_smoothing.py:18-129@332792c; facet.py:720-770@332792c; config/scoring_config.default.json:2877-2886@332792c",
  "how": "Each frame gives a softmax vector (temperature 0.05 for SigLIP, 0.02 for open_clip). Transitions form a row-stochastic matrix of stay + forward bias + a 0.01 floor, raised to the power `weight`. The Viterbi path gives the label, and the forward-backward posterior gives the confidence. The timeline is split at gaps over 6 h, and weight 0 reproduces the per-frame argmax. Shipped config: stay 0.7, forward 0.0, weight 0.3. Optionally, frames with a top-2 margin below 0.04 go to a VLM tie-break that picks one label or 'other'.",
  "why_it_matters": "Neighbouring frames correct a context-blind classifier's isolated misreads, and the posterior reports the run's certainty.",
  "our_owner": "pipeline",
  "our_state": "absent",
  "our_evidence": "scene_route stores per-image probs and cosines as JSON (scene_route.py:189-212), but nothing smooths across frames: rg finds no viterbi or smoothing in the pipeline or kestrel-py. Behaviour (perched, in flight) exists only as prompt synonyms inside wildlife_bird (scene_route.py:27-33). Orca fins scored as birds at p up to 0.98 (scene_route.py:87-89) is the kind of isolated misread this fixes.",
  "disposition": "adapt",
  "effort": "M",
  "licence_note": "code MIT; scipy BSD",
  "risk": "It can hide a real one-frame change, such as a take-off. Segment at the skills adaptive burst gaps (segment.py:72-78), not at 6 h, and keep weight at 0.3 or below."
 },
 {
  "title": "Embed captions into the text space and use them as a second signal",
  "area": "caption pipeline",
  "facet_ref": "facet.py:620-700@332792c; models/moment_classifier.py:1-12,38-46@332792c; api/routers/caption.py:94-142@332792c",
  "how": "Each caption is encoded once by the CLIP/SigLIP text tower and stored as caption_embedding. Classification uses it when present, else the image vector, with separate thresholds, because caption cosines run about 2.4 x higher. Generation is gated (skipped when the moment is 'other' or below caption_min_confidence) and single-flight per path. A translation is stored only if the caption is unchanged.",
  "why_it_matters": "Our report found that captions answer \"is there a bird\" better than any keyword rule. A text-space caption vector makes that usable for presence fusion and for search.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "BLIP captions are stored (tagging.py:1094-1108), off by default (config.json tagging.captions_default false). keywords-captions-species-comparison-2026-09-24.md:72-73,101,276 shows Florence-2 captions at 99-100% bird recall and recommends presence fusion. Only the BLIP vision vector is stored (tagging.py:961-967); captions get no text-space embedding.",
  "disposition": "adapt",
  "effort": "M",
  "licence_note": "code MIT; Florence-2 MIT, BLIP BSD-3 (verify upstream)",
  "risk": "Generative captions hallucinate type names (report:122). Use them for presence and search, never for species."
 },
 {
  "title": "A strict output contract for any VLM that emits tags or labels",
  "area": "VLM routing and safety",
  "facet_ref": "models/vlm_tagger.py:19-21,106-115,126-167,586-649@332792c; models/vlm_backend.py:115-237@332792c",
  "how": "The prompt lists the config vocabulary by category. Parsing drops a `</think>` preamble, strips bullets, quotes and category prefixes, rejects candidates over 4 words, snaps to the vocabulary at Levenshtein <= 2, dedupes and caps the count. Qwen3.5 thinking is pinned off, because the 4B chat template opens a <think> block and spends max_new_tokens on prose. Remote Ollama and OpenAI-compatible backends run at temperature 0. A failing image records [] and the run continues. Flaws: unmatched tags are kept (:644), so out-of-vocabulary text leaks, and logprob confidences map to comma segments by index, so they misalign once a tag is dropped (:743-764).",
  "why_it_matters": "VLM free text is not a label until it is validated against a closed set.",
  "our_owner": "pipeline",
  "our_state": "absent",
  "our_evidence": "rg finds no qwen, ollama or vlm in pipeline modules/. The Florence-2 caption trial is pending (#421, report:266). skills prompts/species-caption.md is free-form by design. Remote proxies exist only for BLIP (tagging.py:506-515). Area H already covers the model-change checklist.",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT; Qwen3.5 weights Apache-2.0 per facet docs/THIRD_PARTY_MODELS.md:40-41",
  "risk": "Only worth building when a VLM labeller is actually adopted."
 },
 {
  "title": "Semantic search as a gallery filter, with a calibrated per-encoder threshold and a keyed cache",
  "area": "search UX / API latency",
  "facet_ref": "api/routers/search.py:293-328,787-915@332792c; config/scoring_config.default.json:3335,3342@332792c",
  "how": "semantic_candidates returns the uncapped set that passes the threshold (embedding, FTS and manual-tag hits together), and the gallery filters, sorts and pages it with its normal WHERE. The set is cached 120 s, LRU of 4, keyed on (query, threshold, model block, user, db change token). The ordered JSON is cached per direction, so page 2 skips the sort. The default threshold is the active encoder's calibrated search_threshold_percent (5 for SigLIP2, 15 for CLIP-L), coerced if the config value is malformed.",
  "why_it_matters": "Search then composes with every filter and pages like the grid.",
  "our_owner": "gallery",
  "our_state": "partial",
  "our_evidence": "synth-photo-gallery SearchPage.tsx:24 caps results at 96. Its minimum similarity defaults to none (:182). The backend has filters but no calibrated default (similar.py:142-150) and no result cache.",
  "disposition": "adapt",
  "effort": "M",
  "licence_note": "code MIT",
  "risk": "An uncapped set needs the exactness guard from item 2."
 },
 {
  "title": "Keyword hierarchy with stable IDs, provenance and deletion tombstones",
  "area": "tag ownership and hierarchy",
  "facet_ref": "db/keyword_hierarchy.py:17-72,75-101@332792c; db/keyword_hierarchy_sync.py:25-82@332792c; api/keyword_catalog.py:50-108@332792c",
  "how": "Nodes have UUIDs that survive rename and move, and sibling names are unique case-folded. Limits: depth 16, 20,000 nodes, 50 direct assignments per photo. Each assignment carries a source (user, xmp or catalog). A deletions table records a user's removal, so a re-import cannot bring it back. Bulk rename or merge works as preview, then an HMAC token over the snapshot digest (600 s, at most 10,000 photos), then apply, which recomputes and returns 409 if anything changed. AI tags are never touched.",
  "why_it_matters": "Wildlife keywords are a taxonomy (Order|Family|Species). Without tombstones, the next tagging run brings back a keyword the user removed.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "Keywords are flat keywords_dim + image_keywords.source with a replace-only-auto rule (docs/architecture/pipeline/phases/keywords.md:132-142). The pipeline writes flat `species:Name` (bird_species.py:8) and no lr:hierarchicalSubject (rg). kestrel writes `Kestrel|Species|Name` (kestrel-py/src/kestrel/xmp.py:95-106,154). rg finds no keyword rename, merge or delete API in the pipeline or the gallery. lightroom-classic-mcp add_keywords keeps only the leaf of a `>` path (CommandHandlers.lua:128-145).",
  "disposition": "adapt",
  "effort": "L",
  "licence_note": "code MIT",
  "risk": "The Lightroom hierarchy round trip and its delimiter rules need checking first."
 },
 {
  "title": "Offline reverse geocoding",
  "area": "location metadata",
  "facet_ref": "analyzers/reverse_geocode.py:1-29@332792c",
  "how": "reverse_geocoder bundles a ~30 MB GeoNames extract and loads a KD-tree once (about 1 s). No network, no key, no rate limit.",
  "why_it_matters": "Nest and roost coordinates of sensitive species should not leave the machine. Nominatim's usage policy also limits bulk lookups.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "modules/geocoding/provider.py:25-46 knows only Nominatim, and geocoding is disabled by default. No offline provider exists in modules/geocoding/.",
  "disposition": "adopt",
  "effort": "S",
  "licence_note": "code MIT; verify the reverse_geocoder and GeoNames data licences upstream (GeoNames is believed CC BY 4.0)",
  "risk": "It resolves to the nearest town, not a precise place. Keep Nominatim as an option."
 },
 {
  "title": "Prove API speed changes with identical results and cache-miss timings",
  "area": "API latency",
  "facet_ref": ".claude/specs/viewer-api-speed.md:18-45,56-81,164-188,443-467,507-535,817-867@332792c",
  "how": "Acceptance requires identical ordered result lists through the real routes on a copy of the library, with cache HIT and MISS timed separately. ORDER BY must be total. Covering indexes that include the hide columns took the default page from 1006 to 23 ms. Indexes are built one per autocommit, so they resume after a kill. A SQL guard keeps only finite floats (+Inf f_stop caused 500s). A query rewrite beat a cache (972 to 38 ms).",
  "why_it_matters": "Speed work measured only on warm caches, or that reorders results, ships regressions.",
  "our_owner": "gallery",
  "our_state": "partial",
  "our_evidence": "Gallery list queries end in i.id (electron/db.ts:133-144), so that part is built. The text search ORDER BY has no id tiebreak (similar_search.py:410-413). focus-evidence-synergy-2026-10-23.md:96 already rejects non-finite values. Area E has the cell-exact comparator; this adds the HIT/MISS and identical-order gate.",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "n/a (process)",
  "risk": "Low."
 },
 {
  "title": "Zoom to the key subject and make AI verdicts composable filters",
  "area": "competitor product lessons",
  "facet_ref": ".claude/specs/research-2026-08/research-competitors-2026-08.md:51-56,111,128,263-267,303-307@332792c",
  "how": "Two commercial cullers shipped key-subject ranking, including a zoom that jumps to the key subject when there is no face. One editor made AI verdicts advisory filter tags that combine with stars and labels. Lightroom 15.4 was pulled after 'Delete Rejected' inside the Duplicates view deleted everything in view.",
  "why_it_matters": "For birds, the key subject is the detected bird box we already store. Destructive actions must re-derive their target set on the server.",
  "our_owner": "gallery",
  "our_state": "partial",
  "our_evidence": "rg finds no zoom-to-box or subject zoom in synth-photo-gallery src/. Bird boxes reach the gallery (electron/normalizedBirdBbox.ts). Area C rank 14 proposes a close-up strip, and plan D6 covers the server-side target set.",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "n/a (product idea)",
  "risk": "Low."
 }
]
```

LESSONS

- **A library outlives the model that filled it.** Mixed CLIP-768 and SigLIP-1152 rows raised a bare shape error that killed the whole post-scan tail. In capsules, 26% of 10-seed draws hit a 1152-d seed. Guard per row, count the skips and warn once (models/tagger.py:158-176; .claude/specs/viewer-api-speed.md:186@332792c).
- **A cache that never hits looks fine.** The old change token changed on every request, and a size+mtime token missed 169 of 599 external commits. A data_version sentinel missed none (viewer-api-speed.md:168-170). The Postgres analogue is a revision row bumped by trigger (plan rank 19).
- **Cache hits prove nothing about an index.** Time HIT and MISS separately. A new index silently reordered tied rows, so album page 2 shared only 16 of 48 paths (viewer-api-speed.md:180, 817-835).
- **Split the TTL of an availability probe.** One uniform 5-minute TTL pinned the slow fallback after a single transient failure. Re-check success every 300 s and failure every 30 s, and count fallbacks in /metrics (api/routers/search.py:63-87).
- **Chat templates differ within one model family.** Qwen3.5-4B opens a <think> block and spends its whole token budget on prose. Pin enable_thinking off (models/vlm_tagger.py:106-115).
- **"Could not run" is not "found nothing".** OCR returns None (retry) or '' (evaluated, empty). A card with no kernels reported CUDA as available, so OCR silently returned nothing for a whole library (analyzers/ocr.py:9-18, 82-90).

SURPRISES

- **Caption cosines run about 2.4 x image cosines,** and calibrated search thresholds differ 3 x between encoders (5% for SigLIP2, 15% for CLIP-L). A single threshold across signals or encoders is wrong (moment_classifier.py:38-46; config 3335, 3342).
- **Priors nudge at the cosine scale, before the temperature,** so a weight of 0.04 flips only near-ties and never moves the 'other' gate (moment_classifier.py:82-111). Bird-box count and area could be our structural priors; facet's face rules do not transfer.
- **Bugs in facet's own tag path:** RAM++ accepts a threshold and never applies it (models/ram_tagger.py:149-206). The deprecated VLM composition analyzer returns 5.0 on error (models/vlm_composition.py:122-128), which breaks facet's own NULL-is-not-neutral rule.
- **Vocabulary discovery** clusters caption embeddings with HDBSCAN (min_cluster_size 30) and names clusters by TF-IDF. It writes a side proposal file, never the live config (models/moment_discovery.py:55-166). It is worth revisiting once caption embeddings exist. This is not the culling use of HDBSCAN that the 2026-11-01 plan rejected.
- **Competitor lessons:** local processing no longer differentiates; per-subject verdicts are expected; trust has converged on "advisory, never destructive". One small bird-culling entrant groups bursts into scenes, ranks by sharpness and moves rejects instead of deleting them; its name also contains "Kestrel", which is a naming overlap only (research-competitors-2026-08.md:229, 259-268).
- **Skipped for wildlife:** OCR (easyocr then tesseract, min_confidence 0.4) and the colour and form facets (36-bin hue mode, Matsuda harmony).
