#!/usr/bin/env python3
"""Generate the bundled time-announcement voice pack with Qwen3-TTS Base.

Optional: the bundled pack in voices/warm is already complete. Use this
script only to regenerate it or to build another voice pack from a
reference recording you have the rights to use.

Requirements (not needed at runtime):
    pip install qwen-tts torch numpy
    A local Qwen3-TTS-12Hz-0.6B-Base model directory.

Example:
    python tools/generate_voices.py --model-dir <path-to-base-model> --output voices/warm

The script reads 24 hours x four announcement minutes = 96 WAV clips named
HHMM.wav, 24 kHz mono 16-bit PCM, leading/trailing silence trimmed, RMS
normalized to -20 dBFS with a -1.5 dBFS peak ceiling, plus manifest.json.
Existing clips listed in manifest.json are skipped, so the run can resume.
"""
import argparse
import hashlib
import json
import os
import time
import wave

# Avoid numba cache issues when librosa is imported through qwen-tts.
os.environ.setdefault("NUMBA_DISABLE_JIT", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import numpy as np
import torch
from qwen_tts import Qwen3TTSModel

CN_DIGITS = "零一二三四五六七八九"
TARGET_RMS_DB = -20.0
CEILING_DB = -1.5


def cn_number(n: int) -> str:
    if n < 10:
        return CN_DIGITS[n]
    if n < 20:
        return "十" + (CN_DIGITS[n % 10] if n % 10 else "")
    tens, ones = divmod(n, 10)
    return CN_DIGITS[tens] + "十" + (CN_DIGITS[ones] if ones else "")


def period_name(hour: int) -> str:
    if hour < 6:
        return "凌晨"
    if hour < 9:
        return "早上"
    if hour < 12:
        return "上午"
    if hour == 12:
        return "中午"
    if hour < 18:
        return "下午"
    return "晚上"


def sentence(hour: int, minute: int) -> str:
    hour_text = "零" if hour == 0 else cn_number(hour if hour <= 12 else hour - 12)
    minute_text = {0: "整", 15: "十五分", 30: "三十分", 45: "四十五分"}.get(
        minute, cn_number(minute) + "分")
    return f"现在是{period_name(hour)}{hour_text}点{minute_text}。"


def read_wav(path: str):
    """Read a PCM WAV through the standard library, ready for voice cloning."""
    with wave.open(path, "rb") as f:
        sample_rate = int(f.getframerate())
        channels = int(f.getnchannels())
        width = int(f.getsampwidth())
        raw = f.readframes(f.getnframes())
    if width != 2:
        raise ValueError("reference WAV must be 16-bit PCM")
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, sample_rate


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
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Generate a time-announcement voice pack by cloning a reference voice.")
    parser.add_argument("--model-dir", required=True, help="Qwen3-TTS Base model directory")
    parser.add_argument("--output", default=os.path.join(root, "voices", "warm"))
    parser.add_argument("--reference", default=None, help="reference WAV; defaults to <output>/reference.wav")
    parser.add_argument("--ref-text", default=None, help="transcript of the reference; defaults to voice.json")
    parser.add_argument("--minutes", default="0,15,30,45")
    args = parser.parse_args()

    reference = args.reference or os.path.join(args.output, "reference.wav")
    ref_text = args.ref_text
    if not ref_text:
        voice_meta = os.path.join(args.output, "voice.json")
        if os.path.exists(voice_meta):
            with open(voice_meta, encoding="utf-8") as f:
                ref_text = json.load(f).get("reference_text")
    if not ref_text:
        parser.error("--ref-text is required (or provide voice.json with reference_text)")

    minutes = tuple(int(v) for v in args.minutes.split(",") if v.strip())
    voice_name = os.path.basename(os.path.normpath(args.output))
    os.makedirs(args.output, exist_ok=True)
    manifest_path = os.path.join(args.output, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)

    ref_audio, ref_sr = read_wav(reference)
    with open(reference, "rb") as f:
        ref_sha = hashlib.sha256(f.read()).hexdigest()

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print("loading model ...", flush=True)
    model = Qwen3TTSModel.from_pretrained(args.model_dir, device_map=device, dtype=torch.bfloat16)
    prompt = model.create_voice_clone_prompt(ref_audio=(ref_audio, ref_sr), ref_text=ref_text)

    for hour in range(24):
        for minute in minutes:
            name = f"{hour:02d}{minute:02d}.wav"
            path = os.path.join(args.output, name)
            text = sentence(hour, minute)
            if os.path.exists(path) and name in manifest:
                continue
            started = time.perf_counter()
            wavs, sample_rate = model.generate_voice_clone(
                text=text, language="Chinese", voice_clone_prompt=prompt,
                non_streaming_mode=True,
            )
            w = wavs[0]
            if hasattr(w, "detach"):
                w = w.detach().float().cpu().numpy()
            x = normalize(np.asarray(w, dtype=np.float32).reshape(-1), int(sample_rate))
            save_wav(path, x, int(sample_rate))
            with open(path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            manifest[name] = {
                "text": text,
                "voice": voice_name,
                "sample_rate": int(sample_rate),
                "duration": round(x.size / sample_rate, 3),
                "sha256": digest,
                "reference_sha256": ref_sha,
            }
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
            print(f"{name} {text} {x.size / sample_rate:.2f}s "
                  f"({time.perf_counter() - started:.1f}s)", flush=True)

    print("done:", len(manifest), "clips", flush=True)


if __name__ == "__main__":
    main()
