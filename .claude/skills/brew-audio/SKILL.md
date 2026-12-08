---
name: brew-audio
description: Use this skill to create narration audio for a script
---

Uses [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) from AI4Bharat: free, 20+ Indian languages, voice controlled by a text description, commercial use allowed.

## Setup (once)

From this directory:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install torch soundfile protobuf sentencepiece
pip install git+https://github.com/huggingface/parler-tts.git
```

The model is gated, so the user has to do this part:

1. Log in or sign up at huggingface.co.
2. Accept the terms at https://huggingface.co/ai4bharat/indic-parler-tts
3. Create a token with the Read role at https://huggingface.co/settings/tokens
4. Run `hf auth login` (don't add the token as a git credential).

## Generate

```powershell
.venv/Scripts/python.exe indic-parler-tts.py --text-file <script.txt> --description "<voice>" --out <narration.wav>
```

`--out` is required. Pass an absolute path in the project's `videos/<slug>/` folder, e.g. `d:\tribal-ai\videos\<slug>\narration.wav`.

Save the script file as UTF-8. Keep each file to a few sentences and generate long scripts in parts.

## Preferences

Keep this section up to date with what the user likes; pass the voice as `--description`.

- Voice: A female speaker delivers a calm, clear and lovely Hindi narration at a moderate pace with very clean audio.
