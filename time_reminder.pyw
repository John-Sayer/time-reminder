r"""
整点/一刻/半点/三刻报时提醒 —— 内置语音包版

默认播放随工具分发的整句语音包：
    voices\<音色>\HHMM.wav（例如 voices\warm\0900.wav）
语音包缺失或播放失败时，回退到 Windows 内置 SAPI 朗读当前时间。

- 每到 :00 / :15 / :30 / :45 播报一次当前时间
- 静默时段默认 23:00-07:00（可改 QUIET_START / QUIET_END）
- 日志：%LOCALAPPDATA%\time-reminder\time_reminder.log（可用 TIME_REMINDER_LOG 覆盖）
依赖：仅 Python 标准库（winsound、subprocess）
"""
import datetime
import os
import subprocess
import time
import winsound

# ====== 可配置项（也可以用环境变量覆盖） ======
REPORT_MINUTES = {0, 15, 30, 45}   # 报时点：整点/一刻/半点/三刻
if os.environ.get("TIME_REMINDER_MINUTES"):
    REPORT_MINUTES = {int(x) for x in os.environ["TIME_REMINDER_MINUTES"].split(",") if x.strip().isdigit()}
QUIET_START = int(os.environ.get("TIME_REMINDER_QUIET_START", "23"))  # 静默开始小时（含）
QUIET_END = int(os.environ.get("TIME_REMINDER_QUIET_END", "7"))       # 静默结束小时（不含）
VOICE = os.environ.get("TIME_REMINDER_VOICE", "warm")
# 内置语音包目录：默认是脚本旁的 voices\<音色>\，可用 TIME_REMINDER_VOICE_DIR 覆盖
VOICE_DIR = os.environ.get("TIME_REMINDER_VOICE_DIR") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "voices", VOICE)
LOG_PATH = os.environ.get("TIME_REMINDER_LOG") or os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "time-reminder", "time_reminder.log"
)
# ======================

_CN_DIGITS = "零一二三四五六七八九"


def cn_number(n: int) -> str:
    """0-59 的中文读法。"""
    if n < 10:
        return _CN_DIGITS[n]
    if n < 20:
        return "十" + (_CN_DIGITS[n % 10] if n % 10 else "")
    tens, ones = divmod(n, 10)
    return _CN_DIGITS[tens] + "十" + (_CN_DIGITS[ones] if ones else "")


def period_name(hour: int) -> str:
    if hour < 6:    return "凌晨"
    if hour < 9:    return "早上"
    if hour < 12:   return "上午"
    if hour == 12:  return "中午"
    if hour < 18:   return "下午"
    return "晚上"


def hour_name(hour: int) -> str:
    return "零" if hour == 0 else cn_number(hour if hour <= 12 else hour - 12)


def minute_name(minute: int) -> str:
    return {0: "整", 15: "十五分", 30: "三十分", 45: "四十五分"}.get(
        minute, cn_number(minute) + "分")


def sentence(hour: int, minute: int) -> str:
    return f"现在是{period_name(hour)}{hour_name(hour)}点{minute_name(minute)}。"


def log(msg: str):
    line = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    try:
        log_dir = os.path.dirname(os.path.abspath(LOG_PATH))
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    print(line, flush=True)


def play(path: str) -> bool:
    """同步播放一个 wav 片段；返回是否成功。"""
    if not os.path.exists(path):
        log(f"音效缺失: {path}")
        return False
    try:
        winsound.PlaySound(path, winsound.SND_FILENAME)   # 同步，保证顺序
        return True
    except Exception as e:
        log(f"播放失败 {os.path.basename(path)}: {e}")
        return False


def bundled_path(hour: int, minute: int) -> str:
    return os.path.join(VOICE_DIR, f"{hour:02d}{minute:02d}.wav")


def speak_sapi(text: str) -> bool:
    """最后回退：用 Windows 内置 SAPI 朗读。"""
    script = ("Add-Type -AssemblyName System.Speech; "
              "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$s.Speak($env:TIME_REMINDER_TEXT)")
    env = dict(os.environ, TIME_REMINDER_TEXT=text)
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            env=env, timeout=30, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return True
    except Exception as e:
        log(f"系统语音朗读失败: {e}")
        return False


def report(hour: int, minute: int):
    """优先内置语音包，缺失或播放失败时回退到系统语音。"""
    path = bundled_path(hour, minute)
    if os.path.exists(path) and play(path):
        return
    speak_sapi(sentence(hour, minute))


def in_quiet_hours(hour: int) -> bool:
    if QUIET_START > QUIET_END:      # 跨午夜，如 23-7
        return hour >= QUIET_START or hour < QUIET_END
    return QUIET_START <= hour < QUIET_END


def main():
    log("=" * 40)
    log(f"报时提醒启动；音色={VOICE}；语音包目录={VOICE_DIR}；报时点={sorted(REPORT_MINUTES)}；"
        f"静默={QUIET_START}:00-{QUIET_END}:00")
    if not os.path.isdir(VOICE_DIR):
        log(f"提示：未找到内置语音包 {VOICE_DIR}，将回退到 Windows SAPI 朗读")
    last_fired_key = None
    while True:
        now = datetime.datetime.now()
        key = now.strftime("%Y-%m-%d %H:%M")
        minute = now.minute
        should = minute in REPORT_MINUTES and key != last_fired_key
        if should:
            if in_quiet_hours(now.hour):
                log(f"静默时段，跳过报时 {now:%H:%M}")
            else:
                label = {0: "整点", 15: "一刻", 30: "半点", 45: "三刻"}.get(minute, "报时")
                log(f"触发报时 [{label}]: {now:%H:%M}")
                report(now.hour, now.minute)
            last_fired_key = key
        time.sleep(20)   # 每 20 秒检查一次，确保不漏刻


if __name__ == "__main__":
    main()
