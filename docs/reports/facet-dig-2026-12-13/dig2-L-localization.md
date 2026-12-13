---
type: Report
title: "Facet dig, Pass 2: localization rollout"
description: "Facet features mapped to the pipeline localization rollout requirements R1-R7: route staleness, region staleness counts, outage-safe runs, black-frame guard, compare-and-set run writes."
resource: reports/facet-dig-2026-12-13/dig2-L-localization.md
tags: [localization, regions, facet]
timestamp: 2026-12-13T00:00:00Z
okf_version: 0.1
---

# Facet dig, Pass 2: localization rollout

[Index](INDEX.md) · The synthesis plan is kept in a private note because it carries private lab content.

Raw findings from one read-only research agent, targeted at one initiative's recorded requirements and decisions. Source: `ncoevoet/facet` at `332792c79d4d7aa2c15b739c29e05e5d36bf09ed` (MIT). Our-side refs were read at pipeline `ed0535db`. Agent output is unverified unless the plan's spot-check log lists it.

# Facet dig, pass 2: localization rollout

Facet @332792c (MIT). Ours: pipeline = image-scoring-pipeline @ed0535db. Register prefixes: "R/AC/F/reassess-D" = localization-reassessment-2026-11-12.md; "spec09-D/AC" = specs/pipeline-streamlining/09-automatic-selection.md; "rollout" = localization-rollout-plan-2026-11-04.md (§7 hard stops); "hub plan" = synth-photo docs/planning/facet-adoption-2026-12-13.md.

**The brief is out of date in five places:**
- AC1: spec 09 (11-20) reports a scene label on 100% of bird-tagged images. The bar itself is still the owner's.
- AC2: all three direct callers now go through localize_routed (backfill_region_keypoints.py:160-222, shadow_rescan_bird_v1_misses.py:33, redetect_v0_pilot_810.py:266-302).
- #810 is finished.
- Automatic selection is built but switched off (spec 09).
- #715 is closed, and the owner set aside parity as a criterion on 11-15.

The items below therefore target R1 beyond the bird cohort, Phase D routing changes, F6, R2 staleness, R5 preconditions and R6 robustness.

```json
[
 {
  "title": "Derive route decisions from stored probabilities, and count route-stale skips",
  "area": "scene route",
  "facet_ref": ".claude/patterns/panorama-detection.md:50-69@332792c; db/render_version.py:55-77@332792c",
  "how": "Facet caches the detector's raw answer, keyed by a content signature plus a settings fingerprint that includes _MATCHER_ID and _DETECTOR_REV. It re-derives labels on every pass from the raw answer and the current overrides, and never reads labels back. Its pending predicate is SQL that compares the stored stamp with what the current settings demand.",
  "why_it_matters": "Phase D changes thresholds, SR-1 and the prompt set. Each change should become a countable set of images to fix, with no decode or classification.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "Raw probs and cosines are stored (scene_route.py:189-209), which is built. A skip is stored as a disabled run whose detail is 'scene_version:top_label' (localization.py:652-691). That detail holds no threshold, and the top label isn't the routing input, because detectors_to_run is multi-label (scene_route.py:165-176). The lane picks only images with no current run or a retryable one (localization_lane.py:233-245). Folder re-submits drop unchanged legacy images (localization_policy.py filter_auto_eligible). So only an explicit image selection re-routes a skip. Spec 09 counts about 164 bird-tagged skips. Proposal: put a hash of ROUTES, run_thresholds and the version into the skip detail, and add a count of skips where probs->>'wildlife_bird' >= the current threshold.",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Re-queuing more than 200 images is a hard stop (rollout §7), so the output is a count plus the owner's go.",
  "serves": "R1, R7 (SR-1 and the thresholds stay owner calls; this makes their effect measurable first)",
  "conflicts": "none"
 },
 {
  "title": "Prompt-free salient mask as a clipping check for medium and small boxes (rejected: #715 decision)",
  "area": "box refinement (F6)",
  "facet_ref": "models/saliency_scorer.py:47-88,111-121,234-313@332792c; api/subject_bbox.py:13-42@332792c",
  "how": "BiRefNet runs at 1024 px with a sigmoid threshold of 0.3. The box comes from the first and last non-empty column and row, with a minimum of 50 px, and an area above 0.9 means no subject. It costs about 2.4 GiB of activations per image, and the batch size is derived from free VRAM. Our adaptation: mask the detector box padded by 0.5 per side, and keep the components that touch the box. Union the box with the mask box only when the mask crosses a box edge without reaching the crop border. Refuse otherwise, with a reason code.",
  "why_it_matters": "Test whether a prompt-free mask finds clipped tails and legs that the detector box misses. Reassessment F6 expects a box-prompted SAM mask can extend a clipped box, so compare both arms on the 390 labels. Facet has no refiner; this adaptation is ours.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "docs/planning/models/subject-evidence-model-roles.md (Subject mask) already specifies edge-touch flags for cut-off subjects, with U2-Net-p or a box-prompted SAM as candidates. The pipeline only re-runs YOLO on padded small COCO boxes (localization_cascade.py:54-60,85-91). The 390 #694 labels hold 62 medium or small poor_crop.",
  "disposition": "reject (conflicts with the #715 decision, 2026-11-13)",
  "effort": "M",
  "licence_note": "code MIT; facet lists the BiRefNet weights as MIT, which needs checking on HF; loads with trust_remote_code=True, so pin the revision",
  "risk": "Not proposed. #715, the same idea, was decided not adopted on 2026-11-13 (decision C: mask acceptance is owned by the v2 decider's mask checks) and closed as not planned. The salient object may also be a branch or a second bird. fp16 on CPU is 45x slower (:161-182).",
  "serves": "F6, reassess-D6, masks as a region type",
  "conflicts": "#715 decision C (2026-11-13): not adopted"
 },
 {
  "title": "Stale-version counts for regions (applies 'Thumbnail render-version stamp')",
  "area": "versioned regions",
  "facet_ref": "db/render_version.py:55-94@332792c; CHANGELOG.md:692@332792c",
  "how": "Facet has an expected-version SQL expression and a pending predicate. The count is never computed on a request path; it goes through the stats cache. A scanned_at watermark makes each later repair run a single indexed query.",
  "why_it_matters": "The Stage 7 exit gate needs counts of current, stale, negative, retryable, terminal and legacy-unversioned runs, plus 'stale versions reopen work'.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "Runs carry detector_config_hash, source_hash and rendition_hash (localization.py:369-392), so the stamp is built. The hash covers weights, imgsz, conf, max_det and the literal 'v1' (:149-157), but max_regions_per_class is applied after it (:637) and the rank_boxes rule is outside it. The gate is defined in localization-rollout.md:1343,1408, and neither the lane nor the runner has a stale predicate or count.",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Counts only. Any reopen is a GPU backfill, which needs the owner (rollout §7).",
  "serves": "R2, measurable backfills, the #638 recount",
  "conflicts": "none if it stays report-only"
 },
 {
  "title": "An environment-only failure should not demote a good current run",
  "area": "run persistence",
  "facet_ref": "processing/multi_pass.py:66-69,2069-2100,2478-2497@332792c; facet.py:420-440@332792c; analyzers/face_permissive.py:90-101@332792c; CHANGELOG.md:115@332792c",
  "how": "When a saliency or face pass fails, it sets a failed flag, and the save skips that pass's columns, so the stored values survive. This holds even under --force. A whole-chunk exception flags every photo in the chunk. face_details=None means 'unknown, keep the stored faces'.",
  "why_it_matters": "An attempt that learned nothing about the image should not change what current-run readers see.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "By design, the newest attempt becomes current: a3ea5b90 made source_unavailable retryable, and tests/test_localization_phase.py:425 retries a retryable current run. But detector_unavailable (localization.py:558-562) and source_unavailable (:564-570) write before the current run is read (:582), and environment_missing (:590-597) writes before the unchanged check (:621). So an explicit selection, a new-image folder re-submit or a maintenance script run during an outage replaces good detected runs with empty ones. Keypoint readers then lose the box (backfill_region_keypoints.py:62-63). Auto-select is unaffected (localization_auto_select.py:72-77).",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Retries read current retryable runs (localization_lane.py:240-245). Keep the failed attempt unpublished only when a reusable current run exists, and count it separately.",
  "serves": "R6, R2",
  "conflicts": "none recorded; it changes intended behaviour, so the owner should confirm"
 },
 {
  "title": "Geometric agreement in selection freshness (applies 'Re-detection refuses rather than guesses')",
  "area": "selection carry-over",
  "facet_ref": "faces/redetection.py:12-14,51-90@332792c",
  "how": "A confirmed item needs exactly one IoU >= 0.5 match, plus cosine >= 0.85, otherwise the whole photo is refused. An ambiguous unassigned row loses its label, and nothing is moved by guesswork.",
  "why_it_matters": "After #638, species reads selections only. A selection whose box no longer agrees with the current run on the same source is worth flagging.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "selection_freshness exists (localization_freshness.py:31-53). It checks source_changed and rendition_changed against the current run, but not geometry, and it is off (an authority control, and set-freshness is a hard stop). All 4,667 active selections point at non-current runs (spec 09). Proposal: a report-only class per selection: confirmed (one IoU >= 0.5 match), diverged (none) or ambiguous (several).",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Measure only. Moving or revoking a selection is a hard stop.",
  "serves": "R5, a sibling precondition to spec09-AC-12",
  "conflicts": "none"
 },
 {
  "title": "A decode with no signal is a decode failure",
  "area": "decode",
  "facet_ref": "utils/image_transforms.py:19-48@332792c; api/routers/photo_refresh.py:87-88@332792c",
  "how": "LibRaw zero-fills a truncated RAW and returns a full-size black frame. Facet therefore requires peak luminance >= 4 on the encoded thumbnail. It uses the maximum, never the mean: the zero-filled frame peaks at exactly 0, and real night frames measure 83 or more.",
  "why_it_matters": "Today a black frame would most likely be stored as a measured no_detection or a route skip, both treated as final. This is untested on our data.",
  "our_owner": "pipeline",
  "our_state": "absent",
  "our_evidence": "decode_for_localization (localization.py:333-356) has no signal check, and rg getextrema|has_signal finds nothing in modules or scripts. Auto-select declines no_detection (localization_auto_select.py:97-98).",
  "disposition": "adopt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Low: only the rawpy and ImageMagick routes are exposed. Map the case to terminal decode_error with source_hash, so the S4-3 skip applies.",
  "serves": "R6, R2",
  "conflicts": "none"
 },
 {
  "title": "Write only if the current run is still the one that was read",
  "area": "concurrency",
  "facet_ref": "api/routers/photo_refresh.py:54-125@332792c; faces/redetection.py:21-58@332792c",
  "how": "Facet snapshots the row first and computes outside the lock. It then runs BEGIN IMMEDIATE, compares the row tuple and the file identity with the snapshot, and returns 409 'changed' on a mismatch. Re-detection checks a sha256 snapshot of the face rows.",
  "why_it_matters": "The lane, WebUI jobs and maintenance scripts can each localize the same image.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "The partial unique index makes a duplicate current run fail loudly, and selection writes lock FOR UPDATE (localization_selection.py:84,129,170). The gap is a stale-read overwrite: write_run demotes whatever is current (:439-444) without comparing it with the run read at :582. redetect_v0_pilot_810.py and shadow_rescan_bird_v1_misses.py bypass the lane's in-flight check (localization_lane.py:175).",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "On a lost race, store the result unpublished rather than retrying.",
  "serves": "R6, resumable backfills",
  "conflicts": "none"
 },
 {
  "title": "Golden regions per case (applies 'Per-profile golden outputs' and 'Per-case report')",
  "area": "regression gate",
  "facet_ref": "testdb/check_reference.py:706-708,820-821,1118@332792c; testdb/reference_tolerances/16gb.json:8@332792c",
  "how": "Facet compares the stored subject box and face boxes by IoU against bbox_iou_min (0.98 on 16gb). That value is derived as the minimum IoU across repeat runs minus a margin. Cases such as subject-small and subject-edge are reported separately, each with 3-5 licence-checked photos.",
  "why_it_matters": "It would catch a region regression from a change to weights, imgsz, decode or the rank rule before a backfill.",
  "our_owner": "pipeline",
  "our_state": "absent",
  "our_evidence": "No golden region fixtures exist (only tests/test_v1_promotion_gate.py). The #810 per-batch IoU check (median 0.999) was a one-off.",
  "disposition": "adapt",
  "effort": "M",
  "licence_note": "code MIT; use the owner's own photos, kept local",
  "risk": "Golden means stable under the same config, not good framing. Candidate cases: bird under 0.5% of the frame, edge cut, several birds, flight, route negatives, black frame.",
  "serves": "R2, R5, AC6",
  "conflicts": "would conflict with reassess-D6 if used as a framing gate"
 },
 {
  "title": "Smooth routing across a burst, only towards running detection (applies 'Smooth per-frame zero-shot labels', plan rank 26)",
  "area": "scene route",
  "facet_ref": "models/moment_smoothing.py:18-22,85-129@332792c",
  "how": "Facet runs Viterbi over a stay-biased transition matrix (stay 0.6, forward 0.3, weight <= 0.3) within adaptive-gap segments. Our use: give detection to a skipped frame whose burst posterior for wildlife_bird reaches the threshold. Never skip a frame because of its neighbours.",
  "why_it_matters": "It recovers isolated missed birds without changing the per-frame threshold.",
  "our_owner": "pipeline",
  "our_state": "absent",
  "our_evidence": "Routing is per frame (localization_runner.py:139-164).",
  "disposition": "adapt",
  "effort": "M",
  "licence_note": "code MIT",
  "risk": "Burst identity should come from capture time, not from stacks the user has edited.",
  "serves": "R1",
  "conflicts": "none: it only adds detection, which matches the spec-05 fail-open rule"
 },
 {
  "title": "Scene labels for the rest of the library from stored thumbnails, with parity first",
  "area": "backfill",
  "facet_ref": "CHANGELOG.md:1699@332792c; facet.py:400-418@332792c",
  "how": "Facet's saliency backfill reads the stored 640 px thumbnails: 127k photos in about 6 h on a 16 GB GPU, with no NAS and no RAW decode. It skips rows already done, so it resumes.",
  "why_it_matters": "R1 covers every image. SigLIP2-base sees 224 px anyway.",
  "our_owner": "pipeline",
  "our_state": "partial",
  "our_evidence": "Spec 09 reports the bird cohort fully labelled. No count of unlabelled non-bird images was taken here. classify_cohort.py decodes the localization rendition. Thumbnails keep orientation as a tag (rendition.py:17-18). The upsert key is (image_id, scene_version) (scene_route.py:189-196).",
  "disposition": "adapt",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Apply the orientation, use a distinct version suffix, and run a top-label and p(bird) parity check on a 200-image pilot (hard stop). The labels are for coverage and planning, not routing.",
  "serves": "R1",
  "conflicts": "none"
 },
 {
  "title": "Subject and background sharpness, prominence and placement as scores",
  "area": "subject metrics",
  "facet_ref": "models/saliency_scorer.py:544-567@332792c",
  "how": "bg_separation = min(10, 2 x var_lap(subject)/var_lap(background)). Prominence = min(10, 20 x mask fraction). Placement is a rule-of-thirds score on the centroid.",
  "why_it_matters": "It is a known wildlife cue, but here it is a scoring input.",
  "our_owner": "skills",
  "our_state": "partial",
  "our_evidence": "A private lab study keeps subject and background coherence as evidence only.",
  "disposition": "reject (conflicts with the rollout decision summary: production IQA and culling stay full-frame; also hub plan §7)",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "n/a",
  "serves": "none",
  "conflicts": "rollout decision summary; hub plan §7"
 },
 {
  "title": "Already built: measured nothing vs never measured; reject, don't clamp; one coordinate space",
  "area": "contracts",
  "facet_ref": "facet.py:400-418@332792c; CHANGELOG.md:704,1503@332792c; api/routers/saliency.py:177-184@332792c; processing/social_crop.py:33-42@332792c",
  "how": "Facet's resume selector keys on 'never stored', not 'no box'. It uses one normalized_frame_xyxy space and drops boxes from a foreign pixel space. It clips face boxes and rejects saliency boxes above 0.9 of the frame.",
  "why_it_matters": "It confirms our design.",
  "our_owner": "pipeline",
  "our_state": "built",
  "our_evidence": "We have explicit run statuses and the decisions table (spec09-D4), and backfill_bird_bbox.py skips images that have a current run. rank_boxes drops rather than clamps (bird_detection.py:171-213). Runs store coord_space and display dimensions. Our near-full-frame rule only flags, at 0.90 (rendition.py:355-360), and that is by design.",
  "disposition": "already-built",
  "effort": "S",
  "licence_note": "code MIT",
  "risk": "Facet's clipping and 0.9 rejection contradict our design; keep ours.",
  "serves": "R2",
  "conflicts": "none"
 }
]
```

## LESSONS

- **A missing box is not the same as never measured.** Facet's backfill selected on subject_bbox IS NULL, so it re-ran 1,899 of 13,720 photos with no subject on every upgrade, for the same result (CHANGELOG.md:704; facet.py:400-418).
- **One failure path forgot to flag its photos.** A whole-chunk exception left them unflagged, so a full save overwrote the stored metrics with NULL, and the retry never saw the batch (multi_pass.py:2090-2097; CHANGELOG.md:115). A fixed batch of 8 ran out of memory on small cards and stored neutral values that looked like results (CHANGELOG.md:1124).
- **Coordinate spaces drift silently.**
  - A dimension backfill from 640 px thumbnails corrupted 42,676 of 126,661 rows, because the face boxes were in original pixels. Dimensions are now set to NULL only where two independent proofs agree (CHANGELOG.md:1503).
  - 63% of face boxes did not match the thumbnail space: 25,021 exact, 35,649 scaled and 4,905 with a count mismatch (.claude/specs/scoring-defects.md D10).
- **A decoder upgrade can rotate images twice.**
  - pillow-heif 1.6 did this.
  - Facet now detects the decoder's behaviour at runtime on a synthetic frame.
  - It repairs existing rows by their swapped stored dimensions: it rotates the stored boxes and clears the derived subject columns (CHANGELOG.md:692).
- **Fast numerical paths need exact fallbacks.** cv2.meanStdDev reports about 1e-8 on constant regions, which flipped bg_separation from 10 to 0 on 359 of 6,090 synthetic scenes. Facet recomputes those cases from exact integer sums (CHANGELOG.md:928; saliency_scorer.py:569-590).
- **A definition that looks like a bug can be a stored contract.** Prominence counts non-zero pixels while the box uses >128, and the code says 'do not unify: that would change stored scores' (saliency_scorer.py:475-482).
- **Precision over recall where a wrong label costs trust.** Panorama detection runs at about 96% precision with recall deliberately incomplete, and three falsified approaches are recorded as 'do not retry' (panorama-detection.md:25-41).

## SURPRISES

- **The key subject is never stored.** Facet resolves it on demand, because a rescan rewrites the photos table wholesale. Faces beat saliency, and when neither exists the answer is 'none', never a guessed centre crop.
  - The weights are derived in closed form: a named face wins down to 0.4x the linear size, or 16% of the area (api/routers/saliency.py:167-201,289-303).
- **The heatmap cache is keyed by the raw thumbnail bytes**, so it invalidates itself (saliency.py:48-53).
- **BiRefNet's memory is activations, not weights:** 2.32 GiB per image plus a 0.28 GiB intercept, against 0.36 GiB of weights. That is how a planner that priced weights still got the run killed (saliency_scorer.py:234-288).
- **The expected render_version depends on state computed after the thumbnail exists** (sequence kind). A route decision has the same shape: it depends on thresholds set after the probabilities were stored.
