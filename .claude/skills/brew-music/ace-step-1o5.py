"""Generate instrumental background music with ACE-Step 1.5."""
import argparse
from pathlib import Path

from acestep.handler import AceStepHandler
from acestep.inference import GenerationConfig, GenerationParams, generate_music
from acestep.llm_inference import LLMHandler

HERE = Path(__file__).resolve().parent

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("caption", help="style of music to generate")
parser.add_argument("--duration", type=float, default=60, help="seconds")
parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--out-dir", type=Path, required=True, help="folder for the wav, e.g. <project>/videos/<slug>")
args = parser.parse_args()

dit_handler = AceStepHandler()
status, ok = dit_handler.initialize_service(
    project_root=str(HERE / "ACE-Step-1.5"), config_path="acestep-v15-turbo", device="auto"
)
if not ok:
    raise SystemExit(status)

params = GenerationParams(
    caption=args.caption,
    instrumental=True,
    duration=args.duration,
    seed=args.seed,
    # The language model is not loaded: instrumental music from a caption does without it.
    thinking=False,
    use_cot_metas=False,
    use_cot_caption=False,
    use_cot_language=False,
)
config = GenerationConfig(batch_size=1, use_random_seed=False, audio_format="wav")

result = generate_music(dit_handler, LLMHandler(), params, config, save_dir=str(args.out_dir.resolve()))
if not result.success:
    raise SystemExit(result.error)
print(result.audios[0]["path"])
