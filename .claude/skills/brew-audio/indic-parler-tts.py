import torch, soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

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

prompt = "ज़िंदगी की असली ख़ूबसूरती अक्सर छोटे-छोटे पलों में छिपी होती है। सुबह की पहली किरण जब खिड़की से झाँकती है, चाय की प्याली से उठती भाप में घुली हल्की-सी ख़ुशबू, किसी अपने की बेवजह आई एक मुस्कान"
description = "A female speaker delivers a calm, clear, lovely Hindi narration at a moderate pace with very clean audio."

d = desc_tok(description, return_tensors="pt").to(device)
p = tok(prompt, return_tensors="pt").to(device)

with torch.inference_mode():
    out = model.generate(
        input_ids=d.input_ids, attention_mask=d.attention_mask,
        prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask,
    )

# soundfile needs float32 numpy; the model output may be bfloat16/float16.
audio = out.float().cpu().numpy().squeeze()
sf.write("out.wav", audio, model.config.sampling_rate)
print("saved out.wav @", model.config.sampling_rate, "Hz")
