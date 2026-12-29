# 内置语音记录

[English](VOICE.md) | 简体中文

报时程序只带一套语音包，放在 `voices/warm/`。本文记录音色参数、生成方法和重新生成的方法。

## 音色参数

| 项目 | 内容 |
|---|---|
| 名称 | `warm` |
| 描述 | `温暖、柔和的中文女声，语气亲切自然，语速适中，吐字清晰。` |
| 参考文本 | `现在是上午九点整。` |
| 参考音 | `voices/warm/reference.wav` |
| 语音文件 | 96 条 `HHMM.wav`，24 kHz 单声道 16 位 PCM |
| 参数文件 | `voices/warm/voice.json` |
| 语音清单 | `voices/warm/manifest.json` |

## 生成方法

1. 参考音 `reference.wav` 由 Qwen3-TTS-12Hz-1.7B-VoiceDesign（Apache License 2.0，Qwen 团队）按上面的描述和参考文本生成，语言为中文。这里放的是其中一次随机采样结果，没有固定种子。
2. 96 条报时语音由 Qwen3-TTS-12Hz-0.6B-Base（Apache License 2.0，Qwen 团队）以声音克隆模式生成，参考音及其逐字稿作为提示。
3. 每条语音都裁掉首尾静音，两端各做 5 ms 淡入淡出，RMS 归一到 -20 dBFS、峰值不超过 -1.5 dBFS，保存为 24 kHz 单声道 16 位 PCM。
4. 没有使用 CustomVoice 模型的任何预设音色。

## 许可与来源

两个 Qwen3-TTS 模型都声明 Apache License 2.0。参考音是按文字描述合成的声音，不是具名预设音色，也不是用户录音。完整许可见模型仓库：

- https://github.com/QwenLM/Qwen3-TTS
- https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
- https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base

## 重新生成

`qwen-tts`、`torch`、`numpy` 只在生成时需要。模型目录换成本机路径即可：

```bash
python tools/design_voice.py --model-dir <VoiceDesign 模型目录> \
    --instruct "温暖、柔和的中文女声，语气亲切自然，语速适中，吐字清晰。" \
    --text "现在是上午九点整。" --output voices/warm/reference.wav
python tools/generate_voices.py --model-dir <Base 模型目录> --output voices/warm
```

`design_voice.py` 每次都会按描述生成一把新的随机音色；要保留当前这把声音，请保留仓库里的 `reference.wav`。克隆步骤会跳过 `manifest.json` 中已有的语音，可以断点续跑。
