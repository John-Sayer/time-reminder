# time-reminder

English | [简体中文](README.zh.md)

A standalone, lightweight Windows quarter-hour time reminder with a bundled Chinese voice pack. It works out of the box with no extra software or third-party Python packages.

## Features

- Announces the current time in a complete Chinese sentence at `:00`, `:15`, `:30`, and `:45` (for example, "现在是上午九点十五分。").
- Includes a 96-clip offline Chinese voice pack (`voices/warm/`), ready to use immediately after download.
- Falls back automatically to Windows built-in speech (SAPI) if a clip is missing or cannot be played.
- Supports custom announcement minutes, quiet hours (default `23:00–07:00`), custom voice packs, and custom log paths.
- Requires only Windows and Python 3.9 or newer (standard library only at runtime).

## Quick start

Requirements: Windows and Python 3.9 or newer.

1. Download and extract the latest archive from the [Releases](https://github.com/John-Sayer/time-reminder/releases) page, or clone this repository.
2. Run in the background (no console window):

```bash
pythonw time_reminder.pyw
```

To run in a console and view live logs instead:

```bash
python time_reminder.pyw
```

Default log file: `%LOCALAPPDATA%\time-reminder\time_reminder.log`.

## Configuration

Override defaults with environment variables:

| Variable | Default | Description |
|---|---|---|
| `TIME_REMINDER_VOICE` | `warm` | Voice pack name under `voices\<voice>\` |
| `TIME_REMINDER_VOICE_DIR` | `voices\<voice>\` | Custom voice pack directory path |
| `TIME_REMINDER_MINUTES` | `0,15,30,45` | Comma-separated minutes to announce |
| `TIME_REMINDER_QUIET_START` | `23` | Quiet hours start hour (inclusive, 0–23) |
| `TIME_REMINDER_QUIET_END` | `7` | Quiet hours end hour (exclusive, 0–23) |
| `TIME_REMINDER_LOG` | `%LOCALAPPDATA%\time-reminder\time_reminder.log` | Custom log file path |

## Auto-start

No installer or startup script is bundled. To start automatically at sign-in, place a shortcut to `time_reminder.pyw` in `shell:startup` or create a Windows Task Scheduler task.

## Bundled voice pack

The default voice pack in `voices/warm/` contains 96 clips (`HHMM.wav`) synthesized from a text description without using any preset speaker. See [docs/VOICE.md](docs/VOICE.md) for the voice profile, provenance, and regeneration instructions.

## Scope

This tool announces the time at fixed minutes within each hour. It does not schedule one-off alarms or timers.

## License

[Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for third-party model and system component notices.
