"""Generate narration takes for every line of a video with Indic Parler-TTS, loading the model once.

Run with the brew-audio venv:
  .venv/Scripts/python.exe scripts/narrate.py --lines <work>/lines.json --out-dir <work>/narration/raw --takes 2
  ... --ids L03 --takes 3 --first-take 3 --seed 2024        # more takes of one line, numbered t3..t5
  ... --lines <work>/lines_alt.json --ids L03 --first-take 6 # takes from a respelled "tts" text

Reads each line's "tts" text (what the model should say: numbers as Hindi words, respellings) and writes
<out-dir>/<id>_t<k>.wav at 44.1 kHz.

Lines are sorted by length and batched, because one batch costs about as much time as its longest line.
Memory grows with batch size x line length: on 8 GB of RAM a batch of 8 lines of 7 to 9 s grew to 9 GB and
stalled the machine, so a batch is capped both by count (--max-batch) and by its estimated seconds of speech
(--batch-seconds). Measured on an i5-1335U laptop: about 2 to 4 minutes per batch.
"""
import argparse
import json
import time
from pathlib import Path

import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

# Keep in step with the voice in SKILL.md Preferences; --description overrides it for one run.
VOICE = "A female speaker delivers a confident, clear and warm English product narration at a steady, moderate pace, professional and friendly, with very clean audio."


def est_seconds(text):
    return len(text.split()) / 2.35 + 0.6  # the model reads about 140 words a minute, plus edges


def batches(items, max_batch, budget):
    out, cur = [], []
    for it in items:
        if cur and (len(cur) >= max_batch or sum(est_seconds(x[2]) for x in cur + [it]) > budget):
            out.append(cur)
            cur = []
        cur.append(it)
    return out + ([cur] if cur else [])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lines", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--ids", default="", help="comma-separated subset of line ids")
    ap.add_argument("--takes", type=int, default=2)
    ap.add_argument("--first-take", type=int, default=1, help="number of the first take, to add takes later")
    ap.add_argument("--max-batch", type=int, default=6)
    ap.add_argument("--batch-seconds", type=float, default=32, help="estimated speech seconds per batch (lower it if the machine pages)")
    ap.add_argument("--seed", type=int, default=1008)
    ap.add_argument("--description", default=VOICE)
    args = ap.parse_args()

    lines = json.loads(args.lines.read_text(encoding="utf-8"))
    if args.ids:
        keep = set(args.ids.split(","))
        lines = [l for l in lines if l["id"] in keep]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    name = "ai4bharat/indic-parler-tts"
    t0 = time.time()
    # float32 on CPU: bfloat16 is only faster on CPUs with AMX / AVX512-bf16
    model = ParlerTTSForConditionalGeneration.from_pretrained(name, torch_dtype=torch.float32,
                                                              low_cpu_mem_usage=True).eval()
    tok = AutoTokenizer.from_pretrained(name)  # pads prompts on the left, as in training
    desc_tok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    sr = model.config.sampling_rate
    print(f"model loaded in {time.time() - t0:.0f}s, sr={sr}", flush=True)

    items = [(l["id"], k, l["tts"]) for l in lines for k in range(args.first_take, args.first_take + args.takes)]
    items.sort(key=lambda it: len(tok(it[2]).input_ids))  # similar lengths share a batch: less padding
    groups = batches(items, args.max_batch, args.batch_seconds)
    print(f"{len(items)} takes in {len(groups)} batches", flush=True)
    for bi, chunk in enumerate(groups):
        torch.manual_seed(args.seed + bi)
        d = desc_tok([args.description] * len(chunk), return_tensors="pt", padding=True)
        p = tok([it[2] for it in chunk], return_tensors="pt", padding=True)
        t1 = time.time()
        with torch.inference_mode():
            out = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                                 prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask,
                                 do_sample=True, return_dict_in_generate=True)
        for i, (lid, k, _) in enumerate(chunk):
            audio = out.sequences[i, :out.audios_length[i]].float().cpu().numpy().squeeze()
            path = args.out_dir / f"{lid}_t{k}.wav"
            sf.write(path, audio, sr)
            print(f"  {path.name}: {len(audio) / sr:.2f}s", flush=True)
        print(f"batch {bi + 1}/{len(groups)} ({len(chunk)} takes) in {time.time() - t1:.0f}s", flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
