---
type: Research Report
title: Independent Facet comparison and implementation record
description: Findings, product decisions, test cases and evaluation procedures for the Synth Photo ecosystem.
resource: reports/facet-independent-2026-12-13.md
tags: [research, evaluation, scoring, metadata, facet]
timestamp: 2026-12-13T00:00:00Z
okf_version: 0.1
---

# Independent Facet comparison and implementation record

## Decision

Protect human decisions and establish reliable evaluation before changing model defaults. The package includes local implementations and offline experiments. No experiment authorizes a production model, a library rewrite or an automatic removal. The earlier study, the [Facet adoption plan](../planning/facet-adoption-2026-12-13.md), is a separate record.

**Status (2026-12-15):** the implementations described below are local change sets that have not been merged. An independent review on 2026-12-13 asked for changes to each of them, and several depend on owner decisions. None of this describes how any repository behaves today.

The source baseline is [Facet 332792c7](https://github.com/ncoevoet/facet/tree/332792c79d4d7aa2c15b739c29e05e5d36bf09ed). Local default-branch snapshots were used for reproducibility. The current working copies included older branches. The pipeline and backend directory names resolve to the same repository. No reviewed project wiki claims were available.

| Repository | Baseline | Local work | Remaining qualification |
|---|---|---|---|
| synth-photo | 89cf4c6 | Regression CLI, tests and independent comparison | Measure model-specific tolerances on repeat runs |
| image-scoring-pipeline | ed0535db | Sidecar ownership, missing-file safeguards, model activation, focus separation, absolute tag floors and retrieval experiment | Real sidecars, network storage, model weights and product database |
| image-scoring-skills | (private) | Sequence protection and per-tier elimination evidence | Reviewed shoots and editorial evaluation |
| image-scoring-ui | 3f20309 | Numeric availability and provenance presentation | Release the package through the normal process |
| synth-photo-gallery | 013565f | Viewer evidence, consecutive-frame comparison and subject crop | Review on rotated RAW/JPEG pairs and high-DPI displays |
| synth-photo-labeler | 32b8bc4 | Atomic capture, retry recovery, ordered event delivery and correction events | Mobile restart, interrupted network and consumer rollout |
| synth-photo-vision | 93178f1 | Blinded pair selection and grouped preference evaluation | Independent photographer decisions |
| Gallery shell prototype (unpublished) | Local only | Keep the existing measurement harness | Repeat first-grid, scroll, IPC and memory tests before changing the shell |

## Findings beyond the earlier study

These items were found in this pass. Some refine findings of the [adoption plan](../planning/facet-adoption-2026-12-13.md); the others are new.

1. Catalog keyword ownership did not guarantee sidecar preservation. In an isolated writer probe a manually entered field note vanished when the generated collection was written. Facet retained both names in its reconciliation function. A malformed sidecar was recreated and a partial write returned success. See [keyword ownership](https://github.com/ncoevoet/facet/blob/332792c7/processing/xmp_keywords.py) and pipeline modules/tagging_image_processor.py and modules/xmp.py.
2. The Labeler selected 50 exhausted items before filtering attempts, starving the next eligible item. An older or equal device timestamp could also fall behind the polling cursor. Synthetic SQLite cases exercised the actual queries. IDs alone prevent duplicates but cannot make late arrivals visible.
3. The keeper and personal rankers split comparison pairs at random and compute scaling before validation. Facet's [weight optimizer](https://github.com/ncoevoet/facet/blob/332792c7/optimization/weight_optimizer.py) groups photographs. Use the grouping discipline in Vision training/eval_field.py across entire shoots, image identities and rendition hashes.
4. Positive catalog ratings can include program-generated ratings. A correlation with those ratings measures agreement with previous software. Use independent human labels as the promotion criterion. Facet optimization/iqa_eval.py filters by a positive label and available metric, so cohorts can differ between metrics.
5. A checksum establishes file identity. The student exporter can also create reference weights. Assign an explicit bundle role before activation and test mismatched state dictionaries. Previous trained bundles without the role need a verified re-export.
6. The engine already maintains embedding spaces, separates whole images from crops and has localization qualification and freshness checks. Preserve those controls. A matching vector length alone cannot identify an encoder.
7. Gallery already guards stale reads. Its existing review component was disconnected from the viewer. Preview measurements have a distinct extractor version. A rectangular region is an estimate of foreground extent.

## Implemented interfaces and rollout

### Metadata and storage

**Proposed, pending the owner's decision:** the pipeline currently embeds metadata into originals, and the change set would make automatic scoring and tagging write sidecars only. This is decision D1 in the [adoption plan](../planning/facet-adoption-2026-12-13.md); the change set's rating precedence on re-score (D9) is also the owner's decision. The rest of this paragraph describes the change set. Review fields are reconciled against a versioned record of previous generated values. An external edit takes priority over a generated value. Unowned catalog decisions take priority over recomputation. Automatic keywords retain foreign spellings, track ownership and suppress removed suggestions. An explicitly requested manual embedded write is a separate operation. A successful sidecar cannot roll back a failed embedded write. The detailed writer exposes each outcome and the boolean wrapper requires all requested operations to succeed.

Use paired files, non-ASCII captions, comma-bearing keywords, malformed XML and read-only destinations in a disposable folder. Hash originals and foreign metadata before and after. Verify repeated tagging, changed model ratings, manual clearing and external re-addition. Ambiguous paired names and unsupported structures require manual resolution. Database and file writes are separate operations. Retain a backup before a real rollout.

An offline prune applies only after its preview has been confirmed. Durable missing-file history, device identity across remounts and full path relinking remain separate work.

### Annotation delivery

The labeling hub gains an ordered delivery log, so a consumer can resume from a sequence number and receive retractions; the original event is kept for audit. The change set's field and parameter names differ from the pipeline's proposed `human-labeling-sync` spec (sections 02 and 04). They will be aligned to the spec before merge, so they are not documented here. Upgrade the labeling hub before clients, back up its database, and rebuild consumers from sequence zero before using labels for training. Existing timestamp polling stays available for compatibility but cannot recover every late arrival.

The mobile client writes the answer, progress and outbox entry together. A retraction waits for the original acknowledgement. Exhausted rows stay available for explicit retry. Check interrupted delivery, identical timestamps, replay, undo before upload, undo after upload, an older database and more than 500 events. Do not roll a hub back to a version unaware of retractions after clients begin emitting them.

### Scoring regression gate

From the hub, save one JSON object per run. Use a stable corpus digest, input fingerprint, profile and model identifier. Each row has a stable pseudonymous ID, a score map, integer rating or null and label or null. Preserve missing measurements as null.

```json
{"profile":"cpu","manifest":"corpus-digest","model":"weights-digest","preprocessing":"preview-v2","rows":[{"id":"frame-1","scores":{"eye":0.62,"focus":null},"rating":3,"label":null}]}
```

```text
python scripts/scoring_regression.py calibrate repeat1.json repeat2.json repeat3.json --floor 0.001 > tolerances.json
python scripts/scoring_regression.py check repeat1.json holdout.json tolerances.json
python scripts/scoring_regression.py check repeat1.json candidate.json tolerances.json
```

Calibration sets each metric's limit to three times the worst per-sample standard deviation across the repeats, or the floor if that is larger. Choose the floor at the metric's reporting precision. The tolerances file records the corpus, profile, model, preprocessing and run count it came from, and a check refuses tolerances calibrated on a different setup. Review the limits and test them on a separate repeat. Freeze the file before comparing the candidate. Exit codes 0, 1 and 2 indicate parity, drift and invalid evidence. Missing rows, altered columns, duplicate IDs and nonfinite scores invalidate the evidence. A changed discrete output is always reported. A metric that is null in both runs for a sample is counted under not_checked; a metric with no compared value at all invalidates the evidence. Deliberate scoring changes need a reviewed baseline update. Synthetic example runs and a walkthrough are in [scripts/scoring_regression_examples](../../scripts/scoring_regression_examples/README.md).

### Learning and retrieval

Run the following in the owning repository. The preference evaluator was delivered in Vision; it will move into the pipeline's existing grouped evaluation as a shadow tool, so its command will change. Examples show synthetic identifiers. Never commit real image paths or private decisions.

| Command | Input contract | Interpretation |
|---|---|---|
| Vision training/preference_eval.py pairs.jsonl --sample 50 | Each row contains shoot, left, right, left_hash, right_hash, baseline and challenger margins | Up to half the requested pairs target disagreement. Random fill and shuffled output reduce ordering bias. Output contains only IDs. Keep a separate representative holdout. |
| Vision training/preference_eval.py reviewed.jsonl | Same identity fields, delta as left minus right feature vector, baseline as the actual delivered margin, winner as 1 or -1 | Logistic pairwise model with training-fold scaling. Related comparisons stay together. Assess group-weighted gain, bootstrap bounds and a randomized control. Ties and unjudgeable answers must be excluded from decisive training. |
| Pipeline scripts/research/retrieval_eval.py fixture.json --limit 20 | JSON rows with id, scope, model, vec, caption and keywords. Queries under queries with text, vec, scope, model and returned IDs. | Compare approximate hits against exact filtered cosine ranking. Inspect short pages and reciprocal-rank fusion of caption terms, exact keywords and embeddings. This is an offline experiment over pre-authorized data. |

Run the Vision evaluator twice on the same reviewed pairs, once with --subject. Supply left_evidence and right_evidence as Pipeline preview payloads. IDs must be strings matching the payload image IDs, and the corresponding hashes must match the preview rendition hashes. The augmented model uses differences in log(1 + variance) inside and outside the rectangle. Mismatched or absent measurements invalidate that experiment. Report coverage separately, including images without subject regions. The preview hash identifies a rendition and does not replace cross-shoot deduplication of the original image.

The tagger retains its existing behavior unless tagging.keyword_cosine_floor is supplied. tagging.keyword_cosine_floors optionally overrides individual labels. Evaluate the full candidate list, expansions with unrelated terms and genuinely competing species. A display cap can still displace an accepted tag. Cached tag embeddings must match the selected version. No species thresholds have been changed.

## Model and engineering experiment register

| Candidate | Decision | Controlled comparison and stopping rule |
|---|---|---|
| Current TOPIQ, MUSIQ, LIQE and ARNIQA | Retain baseline | Remove one at a time. Measure blind agreement, rank drift, latency and memory on identical cases. |
| BioCLIP 2 | Adapt | Evaluate full frames and localized crops separately. Measure top-k recall, unknown species and precision at fixed coverage. |
| DINOv2 and SigLIP2 | Experiment | Compare cross-shoot retrieval and pose discrimination at fixed false-match rates. |
| BiRefNet | Experiment (the salient-mask route was not adopted on 2026-11-13) | Compare masks with current box estimates using reviewed subjects. Reject if background structure falsely increases subject confidence. |
| Q-ReAlign Mini, Aesthetic Predictor v2.5 and DeQA | Research (the [adoption plan](../planning/facet-adoption-2026-12-13.md) licence register marks Aesthetic Predictor v2.5 as AGPL-3.0: avoid) | Record exact artifacts, preprocessing, usage terms and compute cost before downloading. Benchmark against blind photographer choices. |
| RAM-style tagging and clustered captions | Research | Use human-reviewed vocabulary additions. Track false additions and deleted-tag recurrence. |
| Composition, color and distortion prompts | Advisory | Separate measurements from overall quality. Assess interpretability and reviewer agreement. |
| Temporal context | Research | Segment by shooting context. Evaluate transitions and mixed species against raw per-frame predictions. |
| Preference model | Shadow | Require a positive lower bound on independent groups, acceptable shuffled-label behavior and no protected-cohort regression. Never train from generated stars. |
| Human recognition and automated junk removal | Defer | Neither is required for the wildlife evaluation. Preserve human review. |

## Remaining implementation packages

| Owner | Experiment or deliverable | Acceptance evidence |
|---|---|---|
| Pipeline | Persistent ExifTool, shared decoding, bounded prefetch and GPU cache policy | Same inputs and outputs across repeated cold and warm runs. Compare throughput, stage wait, peak RAM, VRAM and p95 latency. No cache-policy change based on source inspection alone. |
| Pipeline and Gallery | Production hybrid search and cache revisions | Compare exact and approximate results after filters, permission changes and model replacement. Measure database plans and p95 before rollout. |
| Vision and Pipeline | Localization disagreement queue | Retain existing approval and source-freshness controls. Check stale crops, absent detections and transient failures separately. |
| Gallery and Skills | Keeper review and collection browsing | Show actual deciding evidence, ties, alternative poses and protected picks. Measure reversal rate and review time. |
| Pipeline and Gallery | Durable history, relinking and conflict recovery | Preview affected IDs, simulate an unavailable device and concurrent external edits, recover without losing selections. |
| Hub | Release qualification automation | Run the regression gate using owner-approved reference artifacts. Reject empty or partial runs and report exact revisions. |

The reference checkout remains unchanged. The comparison records local behavior and experiment designs. No external model quality, licensing status or runtime speed has been independently certified.
