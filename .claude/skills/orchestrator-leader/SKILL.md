---
name: orchestrator-leader
description: Use this skill to make videos with audio, music and captions
---

Use one directory per video, `d:\tribal-ai\videos\<slug>\`, at the project root. Pass absolute paths to the brew scripts. Never write output into a skill folder.

Keep only the deliverables at the top of the folder:

- `final.mp4`: the final cut (one per language when there are several, e.g. `final_te.mp4`)
- `info.md`: title, description, length and script

Put every other file in `d:\tribal-ai\videos\<slug>\work\`: the video-only render, narration, music, captions, scripts, text parts, logs and stills. For example, pass `--out d:\tribal-ai\videos\<slug>\work\narration.wav` for narration and `--out-dir d:\tribal-ai\videos\<slug>\work` for music.

From the user's material and preferences, produce:

1. Title
2. Description for the video
3. Length
4. Script (captions)
5. Video, with `brew-video`
6. Narration, with `brew-audio`
7. Music, with `brew-music`
8. Final cut: combine video, narration, music and captions with ffmpeg

## Preferences

Keep this section up to date with what the user likes. Save tool-specific preferences in that brew skill instead.

The channel is Jain Dharohar, a Hindi Jain-heritage channel. `channel.md` beside this file has the figures, look and sound; read it before planning a video.

- Format: YouTube Shorts, 9:16, 70 to 140 s (sweet spot 110 to 140 s). A narrated history short unless the user asks for a bhajan.
- Script: shuddh Hindi in Devanagari, about 145 words a minute (about 270 words for 2 minutes). Follow the pattern in `channel.md`: hook question, place, story with numbers and dates, "लेकिन ... अभी बाकी है" turn, payoff, comment CTA.
- Hook: tie the subject to something famous (a landmark, a festival, Mahabharat, Kashi) and reveal its lesser-known Jain story. Time festival videos to the festival.
- Hedge every legend or uncertain date: "जैन परंपरा के अनुसार", "मान्यता है", "कहा जाता है". Never state a legend as fact.
- CTA: end with "क्या आपने ... के दर्शन किए हैं? कमेंट में जरूर बताइए" or "जय जिनेंद्र कमेंट में जरूर लिखें".
- Title: Hinglish or Hindi, curiosity words (Rahasya, Adbhut Kahani, Bahut Kam Log Jaante Hain), one or two emojis (🙏 🪔 ❤️ ✨), and `#jainism` plus a place hashtag in the title.
- Description: an opening question, 3 to 5 short lines (Hinglish or Hindi), an "इस वीडियो में जानिए:" list with 📍 or 🔸 bullets, "Jai Jinendra! 🙏", then hashtags (#jainism #jaintemple #jaijinendra #<place> #<state>). In `info.md` also list tags: the place name in several spellings (pawapuri, pavapuri, pabapuri).
- Captions: no running subtitles on narrated shorts. Show only headline banners (see `brew-video`).
- Mix: narration on top and clear. Music very low, about 20 dB under the voice, or none.
