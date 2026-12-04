# Making Legaldoomscrolling Write Faster (or Ditching Ollama Entirely)

Legaldoomscrolling Write defaults to Ollama + Qwen 3.5 9B because it is free, local, and private. On a modern MacBook Pro it runs at roughly **8–12 tokens/second** — fast enough for interactive practice but noticeably slower than cloud APIs. This guide covers every way to make it faster, ordered by effort and cost.

---

## Tier 1 — Free, same hardware, same model

These tweaks squeeze more speed out of what you already have.

### 1.1 GPU layers (`num_gpu`)

Ollama offloads model computation to your GPU in layers. By default it auto-detects, but auto-detect is conservative.

**Check your current offload:**
```bash
ollama ps
```
Look for `GPU layers: XX/XX`. If the second number is the total layers and the first is lower, you are not using your full GPU.

**Force maximum offload** in the Modelfile:
```dockerfile
PARAMETER num_gpu 999
```

Then rebuild:
```bash
ollama create lds-write -f Modelfile
```

**Effect:** Usually +30–60% speed on Apple Silicon. On machines with unified memory (M-series Macs) there is no VRAM limit — you can offload the entire model.

### 1.2 Reduce context window

The default `ctx_size` in our Modelfile is 4096 tokens. Large IRAC analyses and long outlines eat context. But if you mostly write short IRACs (under 1500 words), you can shrink this.

```dockerfile
PARAMETER num_ctx 2048
```

Smaller context = less memory pressure = faster inference. Measure your typical output length. If your IRACs average 800 tokens, 2048 is plenty.

### 1.3 Lower temperature + repeat penalty

The Modelfile sets `temperature 0.4` for deterministic output. Going lower (0.1–0.2) reduces random sampling overhead slightly and makes the model less verbose. Verbose output is slower output.

```dockerfile
PARAMETER temperature 0.2
PARAMETER repeat_penalty 1.1
```

### 1.4 Keep the model hot

Ollama unloads models from GPU after 5 minutes of inactivity (default). This causes the next prompt to reload slowly.

**Option A — configure Ollama globally:**
```bash
launchctl setenv OLLAMA_KEEP_ALIVE "30m"
# Or for permanent: add to ~/.zshrc
export OLLAMA_KEEP_ALIVE="30m"
```

**Option B — our app already passes `keep_alive="30m"`** in every LLM call. This should suffice, but if you still see reload delays, increase it.

### 1.5 Quantization: Q4 vs Q8

The `qwen3.5:9b` model is a Q4_K_M quantization (4-bit, mixed). You can download a Q8_0 version (8-bit) for higher quality but it is roughly 2× slower and uses 2× memory.

For speed: stick with Q4. Only move to Q8 if you notice factual degradation in legal rules.

### 1.6 Expected speed gains (Apple Silicon)

| Configuration | Typical tok/sec |
|---|---|
| Baseline Q4, auto GPU layers | 8–10 |
| + forced full GPU offload | 12–16 |
| + `num_ctx` 2048 | 14–18 |
| + `temperature` 0.2 + low verbosity prompt | 16–20 |

A fully tuned M3 Pro can hit ~20 tok/sec, which feels close to GPT-3.5 Turbo.

---

## Tier 2 — Swap the backend (still local, still free)

### 2.1 MLX (Apple Silicon native)

On Apple Silicon, Apple's **MLX framework** is often 20–40% faster than Ollama for the same Q4 model, because it avoids Ollama's overhead and uses native Metal kernels.

**Trade-off:** No REST API out of the box. Legaldoomscrolling Write would need a custom `llm_client.py` adapter. Not implemented yet — product default stays Ollama. When adding it, gate with `IRAC_LLM_BACKEND=mlx` and keep Ollama as fallback; never silent cloud.

**When to consider:** If you are on an M3/M4 Mac and want maximum speed without buying anything. Worth a dedicated integration pass after Tier 1 is applied.

### 2.2 llama.cpp directly

Ollama is essentially a wrapper around llama.cpp. Running llama.cpp directly (via the `llama-server` binary) removes the Ollama daemon overhead and gives raw parameter control.

**Trade-off:** Command-line only, no GUI, manual model conversion. More fragile.

**When to consider:** If you are on Linux with a discrete GPU and want to squeeze every frame. On macOS the gains over Ollama are marginal.

### 2.3 LM Studio

A GUI alternative to Ollama with better GPU management, built-in model browser, and an API-compatible local server.

**Pros:** Easier to manage multiple models, better GPU visibility, nicer UX.
**Cons:** Closed-source, occasional stability issues with server mode, heavier resource usage.

**When to consider:** If you want a graphical model manager and don't mind a closed-source tool.

---

## Tier 3 — Upgrade hardware

### 3.1 Apple Silicon tiers

| Chip | Inference speed (Q4, full offload) | Notes |
|---|---|---|
| M1 Air (7-core) | 6–8 tok/sec | Struggles with long context |
| M2 Pro (12-core) | 10–14 tok/sec | Comfortable for daily use |
| M3 Pro (12-core) | 14–18 tok/sec | Sweet spot for this app |
| M3 Max (16-core) | 20–28 tok/sec | Fast enough to feel "instant" |
| M4 Max | 25–35 tok/sec | Overkill for this use case |

Upgrading from an M1 Air to an M3 Pro roughly doubles speed. Upgrading to M3 Max roughly triples it.

### 3.2 External GPU (not recommended for Mac)

Apple Silicon does not support external GPUs via Thunderbolt. Intel Macs do, but Legaldoomscrolling Write performs poorly on Intel because the model is optimized for ARM/Metal.

**Verdict:** If you need more speed than an M3 Max, a desktop PC with an RTX 4090 is cheaper and faster than any Mac upgrade.

### 3.3 Desktop PC / Linux + NVIDIA

An RTX 3090 or 4090 with CUDA is the gold standard for local LLMs:

- RTX 3090 (24GB VRAM): ~40–60 tok/sec for Q4 9B models
- RTX 4090 (24GB VRAM): ~60–80 tok/sec
- Dual RTX 4090: not worth it for 9B models (single GPU is plenty)

**When to consider:** If you already have a gaming PC, or if you are serious about local AI and want near-cloud speed for under $2,000.

---

## Tier 5 — Smaller models (quality trade-off)

If speed is the only metric that matters, you can swap Qwen 3.5 9B for smaller models:

| Model | Size | Speed (M3 Pro) | Legal reasoning quality |
|---|---|---|---|
| Qwen 3.5 9B (default) | 9B | 14–18 t/s | Good for 1L–2L |
| Phi-4 | 14B | 12–15 t/s | Excellent reasoning, slightly slower |
| Mistral 7B Instruct | 7B | 20–25 t/s | Acceptable, weaker on citations |
| Llama 3.1 8B | 8B | 18–22 t/s | Decent, worse on minority rules |
| Gemma 4 9B IT | 9B | 16–20 t/s | Google's model, uneven legally |

**Our recommendation:** Stay on Qwen 3.5 9B. It was selected because it handles legal citation formatting, element lists, and IRREAC structure reliably. Smaller models hallucinate citations more often. The speed gain of 7B models is only ~20% — not worth the accuracy drop.

If you want to experiment, the Modelfile is the only thing you change:

```dockerfile
FROM mistral:7b-instruct-v0.3-q4_K_M
```

Rebuild and test. If grading quality drops, switch back.

---

## Decision matrix

| Your situation | Recommended action | Expected speed |
|---|---|---|
| M1/M2 Air, feels sluggish | Force GPU offload + ctx 2048 + temp 0.2 | +40% |
| M3 Pro, still want faster | Same tweaks, or try MLX backend | +60% |
| Bar exam in 2 weeks, need every edge | MLX or RTX 4090 desktop | 3–4× |
| Budget is unlimited | M4 Max laptop or RTX 4090 tower | 5×+ |

---

## Quick wins checklist

- [x] Rebuild Modelfile with `num_gpu 999` (shipped in repo Modelfile; re-run `bash setup.sh`)
- [ ] Set `OLLAMA_KEEP_ALIVE=30m` in shell config (app already passes `keep_alive="30m"` per call)
- [ ] Shrink `num_ctx` to 2048 if your IRACs are short
- [ ] Close browser tabs during study sessions (memory pressure)
- [ ] Disable Spotlight indexing during heavy use (`sudo mdutil -a -i off`)
- [ ] Quit Dropbox / OneDrive / Google Drive (they spike CPU)

The first item alone typically gives a solid Apple Silicon speedup with zero cost. Rebuilt `lds-write` also carries the Case Brief Rule ≠ Holding system prompt from `Modelfile`.

### Native mlx-lm (not done)

`SPEEDUPS` Tier 2.1 is still research: a true `mlx-lm` adapter in `llm_client.py`, separate from Ollama. Product default remains Ollama + `qwen3.5:9b` (see `setup.sh` / `tests/test_setup_sh.py`). Do not silently switch the base to `qwen3.5:9b-mlx`; use `IRAC_BASE_MODEL=…` only when you mean it.
