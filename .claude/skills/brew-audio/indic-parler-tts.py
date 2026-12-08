"""Narrate a UTF-8 text file with Indic Parler-TTS."""
import argparse
from pathlib import Path

import torch, soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--text-file", type=Path, required=True, help="script to narrate, UTF-8")
parser.add_argument("--description", required=True, help="how the voice should sound")
parser.add_argument("--out", type=Path, required=True, help="where to save the wav, e.g. <project>/videos/<slug>/narration.wav")
args = parser.parse_args()
prompt = args.text_file.read_text(encoding="utf-8-sig").strip()

device = "cuda:0" if torch.cuda.is_available() else "cpu"
name = "ai4bharat/indic-parler-tts"
# float16 on GPU is the fast path. On CPU, float32 is the reliable choice:
# bfloat16 is only faster on CPUs with AMX / AVX512-bf16.
dtype = torch.float16 if device.startswith("cuda") else torch.float32

model = ParlerTTSForConditionalGeneration.from_pretrained(
    name, torch_dtype=dtype, low_cpu_mem_usage=True
).to(device).eval()
tok = AutoTokenizer.from_pretrained(name)
desc_tok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)

d = desc_tok(args.description, return_tensors="pt").to(device)
p = tok(prompt, return_tensors="pt").to(device)

with torch.inference_mode():
    out = model.generate(
        input_ids=d.input_ids, attention_mask=d.attention_mask,
        prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask,
    )

# soundfile needs float32 numpy; the model output may be bfloat16/float16.
audio = out.float().cpu().numpy().squeeze()
args.out.parent.mkdir(parents=True, exist_ok=True)
sf.write(args.out, audio, model.config.sampling_rate)
print("saved", args.out, "@", model.config.sampling_rate, "Hz")
