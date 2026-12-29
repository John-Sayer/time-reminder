# time-reminder（报时提醒）

[English](README.md) | 简体中文

独立、轻量的 Windows 刻钟报时工具，自带完整中文语音包。下载后开箱即用，不依赖其他软件或第三方 Python 包。

## 功能特点

- 每到 `:00`、`:15`、`:30`、`:45` 用完整中文整句播报当前时间（例如“现在是上午九点十五分。”）。
- 自带 96 条离线中文语音（`voices/warm/`），解压即可直接报时，无需安装任何外部语音组件。
- 语音文件缺失或播放失败时，自动回退到 Windows 内置语音（SAPI）朗读。
- 支持自定义报时分钟、静默时段（默认 `23:00–07:00`）、自定义语音包和日志路径。
- 仅需 Windows 与 Python 3.9 及以上版本，运行时只用标准库。

## 快速开始

环境要求：Windows、Python 3.9 或更高版本。

1. 从 [Releases](https://github.com/John-Sayer/time-reminder/releases) 页面下载最新压缩包并解压，或直接克隆本仓库。
2. 后台静默运行（不弹控制台窗口）：

```bash
pythonw time_reminder.pyw
```

如需在控制台实时查看日志，改用前台运行：

```bash
python time_reminder.pyw
```

默认日志文件：`%LOCALAPPDATA%\time-reminder\time_reminder.log`。

## 环境变量配置

可通过环境变量覆盖默认设置：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `TIME_REMINDER_VOICE` | `warm` | 音色名，对应 `voices\<音色>\` |
| `TIME_REMINDER_VOICE_DIR` | `voices\<音色>\` | 自定义语音包目录，覆盖默认音色目录 |
| `TIME_REMINDER_MINUTES` | `0,15,30,45` | 报时分钟列表，英文逗号分隔 |
| `TIME_REMINDER_QUIET_START` | `23` | 静默开始小时（含，0–23） |
| `TIME_REMINDER_QUIET_END` | `7` | 静默结束小时（不含，0–23） |
| `TIME_REMINDER_LOG` | `%LOCALAPPDATA%\time-reminder\time_reminder.log` | 自定义日志文件路径 |

## 开机自启

仓库不附安装程序或自启脚本。如需登录自动运行，可将 `time_reminder.pyw` 的快捷方式放入 `shell:startup`，或在 Windows 任务计划程序中新建登录触发任务。

## 内置语音包

默认语音包位于 `voices/warm/`，包含 96 条按文字描述合成的报时语音（`HHMM.wav`），未使用任何预设音色。音色参数、来源许可与重新生成步骤见 [docs/VOICE.zh.md](docs/VOICE.zh.md)。

## 适用范围

本工具按小时内固定分钟自动报时，不提供任意时刻的单次闹钟或倒计时功能。

## 许可

[Apache License 2.0](LICENSE)。第三方模型与系统组件说明见 [NOTICE](NOTICE)。
