---
type: Documentation Index
title: Remote GPU experiments — 2026-12-13
description: Experiment 1 of the remote GPU experiment queue, run on the remote GPU runner's shell container (RTX 3070) — per-image empty_cache cost, VRAM and host memory after unload, and per-model load time, latency and memory.
resource: reports/remote-gpu-experiments-2026-12-13/INDEX.md
tags: [reports, gpu, benchmark, research, facet]
timestamp: 2026-12-14T00:00:00Z
okf_version: 0.1
---

# Remote GPU experiments — 2026-12-13

The first experiment in a queue of GPU studies collected from the synth-photo and image-scoring repositories. It ran on 2026-12-14 04:49 UTC in the pipeline's GPU shell container on a remote PC, reached through the GPU runner channel. The run was read-only: nothing was written to a database, XMP sidecar, photo or repository on that PC. Experiments 2–4 are planned and not yet run (see [What's next](#whats-next)).

The numbers below come from the run's JSON output and were re-read for this report. Ideas tested here come from the [facet adoption plan](../../planning/facet-adoption-2026-12-13.md): defect D12, area E and rank 15.

## Setup

| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 3070, 8 GB (about 6.7 GB free at start) |
| Stack | torch 2.10.0+cu128, torchvision 0.25.0, timm 1.0.31, pyiqa 0.1.16, transformers 5.3.0, open_clip 3.3.0, ultralytics 8.4.203, onnxruntime 1.22.1. TensorFlow 2.20.0 is also installed in the image. |
| Images | 30 real wildlife renditions, resized to 512 px, JPEG quality 85 |
| Scorer stack (1A, 1B) | `liqe`, `topiq_nr`, `arniqa`, `musiq-spaq`, `musiq-ava` (pyiqa); load time for all five: 38.634 s |

## Exp 1A — per-image `torch.cuda.empty_cache()` (facet D12)

Alternating arms over the same 30 images: **B** calls `empty_cache()` after every image, as the pipeline does today; **P** does not.

| Run | Arm | Wall s | ms/img median | ms/img p95 | Peak alloc MiB | Peak reserved MiB |
|---|---|---|---|---|---|---|
| 0 | B | 3.1209 | 98.76 | 116.49 | 1159 | 1252 |
| 1 | P | 2.7846 | 87.08 | 118.66 | 1159 | 1312 |
| 2 | B | 3.1154 | 94.4 | 120 | 1159 | 1250 |
| 3 | P | 2.7077 | 87.37 | 101.03 | 1159 | 1314 |
| 4 | B | 3.1137 | 97.88 | 116.97 | 1159 | 1250 |
| 5 | P | 2.7402 | 87.91 | 102.46 | 1159 | 1312 |

- **Result:** P is **12.04% faster** (median 2.7402 s vs 3.1154 s, ratio 0.8796). The ranges don't overlap: the slowest P run (2.7846 s) is faster than the fastest B run (3.1137 s).
- **Scores:** identical (max absolute difference 0).
- **Memory:** the same peak allocation (1,159 MiB); P reserves about 60 MiB more.
- **Reading:** dropping the per-image call in the pipeline's scoring loop is safe for this torch-only stack and saves about 10 ms per image. Re-check before changing it while TensorFlow models share the process, because this run didn't cover that case.

## Exp 1B — VRAM and host memory after unload (facet area E, ticket af-vgjkd)

| Stage | VmRSS MiB | RssAnon MiB | CUDA alloc MiB | CUDA reserved MiB | Device free MiB |
|---|---|---|---|---|---|
| Before loading | 622 | 340 | 0 | 0 | 6711 |
| Loaded and warm | 1970 | 1400 | 1067 | 1312 | 5746 |
| After `del`, `gc.collect()`, `empty_cache()` | 1970 | 1400 | 9 | 26 | 7032 |
| After `malloc_trim(0)` (returned 1) | 1960 | 1390 | 9 | 26 | 7032 |

- **VRAM:** unloading gives back **1286 MiB** to the device.
- **Host memory:** unloading frees nothing, and `malloc_trim(0)` frees only 10 MiB. The CUDA context and Python's allocator keep host memory until the process exits, so releasing host RAM between phases needs a process exit (the runner's idle-exit), not a trim call.

## Exp 1C — per-model load time, latency and memory (facet rank 15)

Each model was profiled alone, in run order.

| Model | Load s | ms/img median | ms/img p95 | Peak alloc MiB | Peak reserved MiB | Host RSS delta MiB |
|---|---|---|---|---|---|---|
| `liqe` | 6.80 | 19.99 | 21.04 | 636 | 722 | 978 |
| `topiq_nr` | 13.49 | 18.94 | 109.63 | 266 | 300 | 1126 |
| `arniqa` | 3.30 | 15.01 | 16.57 | 138 | 158 | 764 |
| `musiq-spaq` | 2.45 | 18.2 | 21.52 | 202 | 250 | 929 |
| `musiq-ava` | 2.66 | 17.97 | 24.06 | 202 | 250 | 969 |
| `clip_vit_b32` | — | — | — | — | — | failed: script bug (see below) |
| `siglip2_base` | — | — | — | — | — | failed: script bug (see below) |
| `bioclip_2` | 54.54 | 25.34 | 42.39 | 1658 | 1712 | 748 |
| `blip_base` | 19.02 | 161.17 | 175.92 | 1011 | 1076 | 1004 |
| `bird_detect_v1` | 2.49 | 10.66 | 12.61 | 58 | 68 | 966 |

- **Slowest loads:** `bioclip_2` takes 54.542 s to load, the largest share of cold-start time. It is the first candidate for faster loading (offline hub mode, skipping weight initialisation).
- **Slowest inference:** `blip_base` captions run at about 161 ms per image, roughly eight times any scorer.
- **`topiq_nr`:** its p95 (109.6 ms) is far above its median (18.9 ms), which points to warm-up jitter. A longer warm-up would confirm it.
- **Failures:** `clip_vit_b32` and `siglip2_base` failed in the benchmark script, not the models. With transformers 5.3, `get_image_features` returns a `BaseModelOutputWithPooling` object instead of a tensor, and the script read `.shape` on it. A re-run should take the pooled output. The pipeline's own call sites may need the same check against transformers 5.3.

## What's next

| # | Experiment | Source | Status |
|---|---|---|---|
| 1C re-run | `clip_vit_b32` and `siglip2_base` with the pooled-output fix | this report | planned |
| 2 | Scoring inputs: GPU latency, VRAM, and padding vs JPEG decomposition (`square512` vs `inside512`) | pipeline #570 | script ready, not run |
| 3 | Two-level BioCLIP 2 taxon gate on `field_eye_v1` | pipeline #413, spec 06 | script ready, not run |
| 4 | Field D1 detector confidence and size sweep on `field_eye_calib_v1`; student scorer `E2_s42` latency and its results-log row | vision, pipeline #323 | script ready, not run |

Experiments 2–4 run only after the owner's go-ahead. Each one adds a section to this report.
