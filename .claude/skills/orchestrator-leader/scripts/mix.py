"""Final cut: silent video + narration (on top, clear) + music bed about 20 dB under the voice.

  python mix.py <work> --music <work>/music/bed.wav --music-fade-out <start of the CTA line> --out <video>/final.mp4
  (reads <work>/video.mp4 and <work>/narration.wav; the length comes from <work>/plan.json)

Voice: 70 Hz high-pass, 2.5:1 compression from -24 dB, a limiter at -4 dBFS so the loudness step stays a
plain gain, then two-pass loudnorm to -16 LUFS. Music: 45 Hz high-pass and 3 kHz low-pass (warm, out of the
voice's way), 2.5 s fade in, fade out from the CTA line to the end, two-pass loudnorm to -36 LUFS (20 LU under
the voice). Mix: two-pass loudnorm to -14 LUFS / -1 dBTP (YouTube plays at -14), AAC 256k 48 kHz stereo,
video stream copied. The Shravanabelagola mix measured -14.0 LUFS, -2.4 dBTP, voice LRA 1.7 LU.
loudnorm's TP must lie in -9..0, so the music uses -9.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def run(args):
    p = subprocess.run([FF, "-hide_banner", "-y", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise SystemExit(p.stderr[-3000:])
    return p.stderr


def measure(inp, pre, target, tp, lra=11):
    """First loudnorm pass: returns the measured values as a dict."""
    err = run(["-i", str(inp), "-af", f"{pre}loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json", "-f", "null", "-"])
    return json.loads(re.findall(r"\{[^{}]+\}", err)[-1])


def loudnorm(inp, out, pre, target, tp, lra=11, extra=""):
    m = measure(inp, pre, target, tp, lra)
    ln = (f"loudnorm=I={target}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["-i", str(inp), "-af", f"{pre}{ln}{extra},aresample=48000", "-ar", "48000", "-c:a", "pcm_f32le", str(out)])
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("--video", help="default <work>/video.mp4")
    ap.add_argument("--narration", help="default <work>/narration.wav")
    ap.add_argument("--music", help="no music if left out (the channel's top shorts have none)")
    ap.add_argument("--music-db", type=float, default=-20.0, help="music level relative to the voice, in LU")
    ap.add_argument("--music-fade-out", type=float, help="when the music starts fading (s); default: start of the line before the last")
    ap.add_argument("--music-lowpass", type=float, default=3000, help="keep the bed warm and out of the voice's range")
    ap.add_argument("--duration", type=float, help="default: the plan's duration")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    args.video = args.video or str(args.work / "video.mp4")
    args.narration = args.narration or str(args.work / "narration.wav")
    dur = args.duration or json.loads((args.work / "plan.json").read_text(encoding="utf-8"))["duration"]
    work = args.work / "mixwork"
    work.mkdir(exist_ok=True)

    voice = work / "voice.wav"
    # gentle compression, then a limiter so the loudness step can stay a plain (linear) gain
    loudnorm(args.narration, voice, "highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=5:release=150:makeup=2,"
             "alimiter=limit=0.63:attack=2:release=60:level=false,", -16, -2.0, extra=",aformat=channel_layouts=stereo")
    inputs = ["-i", str(voice)]
    graph = "[0:a]apad,atrim=0:{d}[v]".format(d=dur)
    if args.music:
        music = work / "music.wav"
        fo = args.music_fade_out
        tpath = args.work / "timings.json"
        if fo is None and tpath.exists():  # start fading under the closing question (the line before the sign-off)
            tm = json.loads(tpath.read_text(encoding="utf-8"))
            fo = tm[-2]["start"] - 0.1 if len(tm) > 1 else dur - 6
        fo = dur - 6 if fo is None else fo
        pre = (f"atrim=0:{dur},asetpts=N/SR/TB,highpass=f=45,lowpass=f={args.music_lowpass:.0f},"
               f"afade=t=in:st=0:d=2.5,afade=t=out:st={fo:.2f}:d={max(1.0, dur - fo - 0.3):.2f},")
        loudnorm(args.music, music, pre, -16 + args.music_db, -9.0, lra=20, extra=",aformat=channel_layouts=stereo")
        inputs += ["-i", str(music)]
        graph += ";[1:a]apad,atrim=0:{d}[m];[v][m]amix=inputs=2:normalize=0:duration=first[mix]".format(d=dur)
    else:
        graph += ";[v]anull[mix]"
    mixed = work / "mix.wav"
    run([*inputs, "-filter_complex", graph, "-map", "[mix]", "-ar", "48000", "-c:a", "pcm_f32le", str(mixed)])
    final_audio = work / "final_audio.wav"
    m = loudnorm(mixed, final_audio, "", -14, -1.0)
    run(["-i", args.video, "-i", str(final_audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{dur:.3f}", "-movflags", "+faststart", args.out])
    out_m = measure(final_audio, "", -14, -1.0)
    print(f"saved {args.out}; mix before norm {m['input_i']} LUFS, final {out_m['input_i']} LUFS, TP {out_m['input_tp']} dBTP")


if __name__ == "__main__":
    main()
