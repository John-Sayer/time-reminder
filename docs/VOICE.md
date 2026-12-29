# Bundled voice

English | [简体中文](VOICE.zh.md)

The reminder ships one voice pack in `voices/warm/`. This document records
the voice profile, the generation method and how to regenerate it.

## Profile

| Field | Value |
|---|---|
| Name | `warm` |
| Description | `温暖、柔和的中文女声，语气亲切自然，语速适中，吐字清晰。` |
| Reference text | `现在是上午九点整。` |
| Reference audio | `voices/warm/reference.wav` |
| Clips | 96 WAV files `HHMM.wav`, 24 kHz mono 16-bit PCM |
| Parameters | `voices/warm/voice.json` |
| Clip manifest | `voices/warm/manifest.json` |

## Method

1. `reference.wav` was generated with Qwen3-TTS-12Hz-1.7B-VoiceDesign
   (Apache License 2.0, Qwen team) from the description and reference text
   above, language Chinese. The shipped clip is one sampling result with no
   fixed seed.
2. The 96 announcement clips were generated with Qwen3-TTS-12Hz-0.6B-Base
   (Apache License 2.0, Qwen team) in voice-clone (in-context learning) mode,
   using `reference.wav` and its transcript as the prompt.
3. Each clip was trimmed of leading and trailing silence, faded for 5 ms at
   both ends, RMS-normalized to -20 dBFS with a -1.5 dBFS peak ceiling, and
   saved as 24 kHz mono 16-bit PCM.
4. No preset speaker from the CustomVoice model is used.

## License and provenance

Both Qwen3-TTS models declare the Apache License 2.0. The reference voice is
synthesized from a text description; no named preset speaker or user recording
is used. See the model repositories for the license texts:

- https://github.com/QwenLM/Qwen3-TTS
- https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
- https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base

## Regenerate

`qwen-tts`, `torch` and `numpy` are needed only for generation. Use local model
directories:

```bash
python tools/design_voice.py --model-dir <path-to-voicedesign-model> \
    --instruct "温暖、柔和的中文女声，语气亲切自然，语速适中，吐字清晰。" \
    --text "现在是上午九点整。" --output voices/warm/reference.wav
python tools/generate_voices.py --model-dir <path-to-base-model> --output voices/warm
```

`design_voice.py` creates a new random voice in the requested direction on
each run. Keep the shipped `reference.wav` to keep this exact voice. The clone
step skips clips already listed in `manifest.json`, so it can resume.
