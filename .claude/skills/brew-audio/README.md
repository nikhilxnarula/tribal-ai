Indic Parler-TTS is a free text-to-speech model from AI4Bharat, hosted on Hugging Face, that speaks 20+ Indian languages and lets you control the voice with a text description.
**Allows Commercial Use**

## Setup Instructions
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install -r requirments.txt

## Hugging face token
1. Login or signup to huggingface.co
2. Agree and accept on https://huggingface.co/ai4bharat/indic-parler-tts
3. Go to https://huggingface.co/settings/tokens, create a token with the Read role, and copy it.
4. Run `hf auth login' in terminal, don't add token a git credential

## Generate the audio
python indic-parler-tts.py
