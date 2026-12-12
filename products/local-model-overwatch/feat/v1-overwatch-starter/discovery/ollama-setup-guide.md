---
title: "Ollama Setup Guide"
source: google-drive
drive_file_id: "1xKr1Sc3VfEuCqoRbT1al647i9cOvYMPZrya7wdP0Pt0"
imported_at: "2026-12-12T20:57:25.387Z"
---

# Pre-Model Ollama Configuration & Optimization Checklist

Here is a task-list checklist covering the general Ollama configuration, optimization, and isolation steps before pulling and tuning individual models:

## 1. System & Hardware Hygiene
- [ ] **Verify dual-channel RAM:** Confirm both memory channels are populated with matching RAM sticks (the JB20B MiniPC already uses 2 × 8 GB DDR4), as single-stick configurations halve peak memory bandwidth.
- [ ] **Confirm SSE4.2 binary compatibility:** Verify that your Ollama / `llama.cpp` build supports `SSE4.2` fallback (builds compiled strictly for `AVX2` will crash with `SIGILL` on the Celeron N5095A).
- [ ] **Close memory-hungry applications:** Shut down browsers with many open tabs and other heavy apps before running inference so models do not spill into disk swap.

## 2. Ollama Runtime & Memory Tuning
- [ ] **Cap the default context window:** Set `OLLAMA_CONTEXT_LENGTH=2048` (overriding the `4096` default) or run `/set parameter num_ctx 2048` inside `ollama run` to keep prompt processing fast and prevent KV-cache bloat.
- [ ] **Quantize the KV cache:** Set `OLLAMA_FLASH_ATTENTION=1` and `OLLAMA_KV_CACHE_TYPE=q8_0` to roughly halve KV-cache memory usage compared to the `f16` default.
- [ ] **Extend model keep-alive:** Set `OLLAMA_KEEP_ALIVE=30m` (up from the 5-minute default) so model weights stay loaded in RAM between test runs or build steps.
- [ ] **Limit concurrency:** Run one model at a time for maximum CPU speed so models do not compete for memory bandwidth (only adjust `OLLAMA_NUM_PARALLEL` if you must serve multiple concurrent requests).

## 3. Processor Routing & Speed Benchmarking
- [ ] **Check processor allocation:** Start a model and run `ollama ps` in a second terminal to inspect the `PROCESSOR` column (`100% CPU`, `100% GPU`, or split).
- [ ] **Benchmark CPU vs. iGPU:** Measure baseline throughput with `ollama run --verbose`, then compare against forced CPU-only mode (`OLLAMA_VULKAN=0`, or `CUDA_VISIBLE_DEVICES=-1` on NVIDIA) and keep whichever is faster.

## 4. Network Isolation & Air-Gapped Setup
- [ ] **Disable Ollama cloud features (if needed):** Set `OLLAMA_NO_CLOUD` and restart the Ollama server.
- [ ] **Verify localhost binding:** Confirm Ollama and any connected IDE/agent tools (such as Cline) point strictly to `127.0.0.1:11434` (`localhost:11434`).
- [ ] **Lock down IDE / host egress:** Disable IDE telemetry and auto-updates, and add an outbound firewall rule (e.g., `ufw` on Linux) blocking non-loopback traffic.
- [ ] **Pre-pull models before disconnecting:** Download all required models while online, since Ollama only serves models already in its local library.
- [ ] **Verify offline operation:** Disconnect external networking, rerun a test prompt, and check active sockets with `ss -tupn` (Linux) to confirm no unexpected outbound connections occur.

*Sources grounding this checklist: dual-channel RAM and swap avoidance 1, 2; SSE4.2 fallback 3; context window, KV-cache quantization, keep-alive, and concurrency 2, 4-6; `ollama ps`, `--verbose`, and `OLLAMA_VULKAN=0` / `CUDA_VISIBLE_DEVICES=-1` 2, 3, 7-10; `OLLAMA_NO_CLOUD`, localhost binding, `ufw`, pre-pulling, and `ss -tupn` verification 11-16.*
