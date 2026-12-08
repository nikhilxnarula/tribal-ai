from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music

dit_handler = AceStepHandler()
llm_handler = LLMHandler()
dit_handler.initialize_service(project_root="/path/to/ACE-Step-1.5",
                               config_path="acestep-v15-turbo", device="cuda")
llm_handler.initialize(checkpoint_dir="/path/to/checkpoints",
                       lm_model_path="acestep-5Hz-lm-0.6B", backend="vllm", device="cuda")

params = GenerationParams(
    caption="calm pop music with soft piano and strings",
    instrumental=True,
    duration=60,
    seed=42,
)
config = GenerationConfig(batch_size=1, use_random_seed=False, audio_format="wav")

result = generate_music(dit_handler, llm_handler, params, config, save_dir="./output")
print(result.audios[0]["path"] if result.success else result.error)