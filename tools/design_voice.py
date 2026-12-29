#!/usr/bin/env python3
"""Design a synthetic reference voice with Qwen3-TTS VoiceDesign.

Optional: the bundled reference in voices/warm/reference.wav is already
included. Use this script to create another reference voice from a text
description.

Requirements (not needed at runtime):
    pip install qwen-tts torch numpy
    A local Qwen3-TTS-12Hz-1.7B-VoiceDesign model directory.

Example:
    python tools/design_voice.py --model-dir <path-to-voicedesign-model> \
        --instruct "温暖、柔和的中文女声，语气亲切自然，语速适中，吐字清晰。" \
        --text "现在是上午九点整。" --output voices/warm/reference.wav

The output is 24 kHz mono 16-bit PCM, trimmed and RMS-normalized. The
VoiceDesign sampler is random: each run creates a new voice in the
requested direction. Pass --seed to make a run reproducible on the same
model and library versions.
"""
import argparse
import os
import wave

os.environ.setdefault("NUMBA_DISABLE_JIT", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import numpy as np
import torch
from qwen_tts import Qwen3TTSModel

TARGET_RMS_DB = -20.0
CEILING_DB = -1.5


def normalize(x: np.ndarray, sample_rate: int) -> np.ndarray:
    peak = float(np.abs(x).max())
    if peak < 1e-4:
        raise ValueError("no audible signal")
    index = np.flatnonzero(np.abs(x) > peak * 0.001)
    margin = int(sample_rate * 0.005)
    x = x[max(0, index[0] - margin): min(x.size, index[-1] + margin + 1)].copy()
    fade = min(int(sample_rate * 0.005), x.size // 8)
    if fade > 1:
        x[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        x[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    rms = float(np.sqrt(np.mean(np.square(x))))
    gain = 10 ** (TARGET_RMS_DB / 20) / max(rms, 1e-9)
    gain = min(gain, 10 ** (CEILING_DB / 20) / max(float(np.abs(x).max()), 1e-9))
    x = x * gain
    if float(np.abs(x).max()) >= 1.0 or not np.isfinite(x).all():
        raise ValueError("normalized audio is out of range")
    return x


def save_wav(path: str, samples: np.ndarray, sample_rate: int) -> None:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(int(sample_rate))
        f.writeframes(pcm.tobytes())


def main() -> None:
    parser = argparse.ArgumentParser(description="Design a synthetic reference voice from a text description.")
    parser.add_argument("--model-dir", required=True, help="Qwen3-TTS VoiceDesign model directory")
    parser.add_argument("--instruct", required=True, help="voice description")
    parser.add_argument("--text", required=True, help="text to speak in the reference clip")
    parser.add_argument("--language", default="Chinese")
    parser.add_argument("--output", required=True, help="output WAV path")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    if args.seed is not None:
        torch.manual_seed(args.seed)
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print("loading model ...", flush=True)
    model = Qwen3TTSModel.from_pretrained(args.model_dir, device_map=device, dtype=torch.bfloat16)
    wavs, sample_rate = model.generate_voice_design(
        text=args.text, instruct=args.instruct, language=args.language,
    )
    w = wavs[0]
    if hasattr(w, "detach"):
        w = w.detach().float().cpu().numpy()
    x = normalize(np.asarray(w, dtype=np.float32).reshape(-1), int(sample_rate))
    save_wav(args.output, x, int(sample_rate))
    print("saved", args.output, "duration", round(x.size / sample_rate, 2), "s", flush=True)


if __name__ == "__main__":
    main()
