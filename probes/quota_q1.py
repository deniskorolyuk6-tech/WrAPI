#!/usr/bin/env python3
"""QUOTA-Q1 probe and CACHE-T1 stub for gigachat_web.

Schedule: each hour at XX:10 plus or minus 3 minutes at random.
One ask, prompt «Привет!», to profile A (127.0.0.1:8788) and
profile B (127.0.0.1:8789). One journal line per ask:
run-id, timestamp, profile, http, error_code, text length.
Each line is appended to /var/log/quota-q1/probe.log and duplicated
to stdout. The run-id is created once at process start.

CACHE-T1 wants yandexgpt-lite once an hour with one verbatim prompt,
and once every 4 hours a variant (ё vs е, or a word reorder), then
sha256 of the texts. WrAPI has no yandexgpt-lite call path: this
script does not invent one. It logs the missing piece and skips
the Yandex call.

Tokens stay in the environment files. This script never prints them.
Do not run this against live services until the owner says GO probe.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta

PROMPT = "Привет!"
DRIVER = "gigachat"
TIMEOUT_S = 90  # wrapi serve default WRAPI_TIMEOUT; JSON must be an int
ASK_PATH = "/v1/ask"
JOURNAL_PATH = "/var/log/quota-q1/probe.log"
# Created once when the process starts; every journal line carries it.
RUN_ID = uuid.uuid4().hex

PROFILE_A = {
    "id": "A",
    "base": "http://127.0.0.1:8788",
    "env_file": "/etc/wrapi-web-giga.env",
}
PROFILE_B = {
    "id": "B",
    "base": "http://127.0.0.1:8789",
    "env_file": "/etc/wrapi-web-giga-probe.env",
}

# CACHE-T1: yandexgpt-lite is not a WrAPI driver. drivers/ has alice
# (alice.yandex.ru), not a YandexGPT completion client.
CACHE_T1_MISSING = (
    "CACHE-T1 missing piece: yandexgpt-lite call path is not in WrAPI "
    "(no completion client, no model id, no API host). "
    "Hourly verbatim call and 4-hour variant sha256 are not executed."
)


def journal(line: str) -> None:
    text = f"{RUN_ID}\t{line}"
    sys.stdout.write(text + "\n")
    sys.stdout.flush()
    try:
        with open(JOURNAL_PATH, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    except OSError as exc:
        sys.stderr.write(f"quota_q1.py journal file: {exc}\n")
        sys.stderr.flush()


def now_stamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def token_from_env_file(path: str) -> str:
    """Read WRAPI_TOKEN from an EnvironmentFile. Never log the value."""
    try:
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                if key.strip() == "WRAPI_TOKEN":
                    return value.strip().strip("'").strip('"')
    except OSError:
        return ""
    return ""


def error_code_from_body(http: int, body: str) -> str:
    """WrAPI native errors are {\"error\": \"...\"} and sometimes \"code\".

    There is no error_code field in internal/server/server.go.
    """
    if http == 200:
        return ""
    try:
        data = json.loads(body) if body else {}
    except json.JSONDecodeError:
        return str(http) if http else "network"
    if not isinstance(data, dict):
        return str(http) if http else "network"
    code = data.get("code")
    if isinstance(code, str) and code:
        return code
    err = data.get("error")
    if isinstance(err, str) and err:
        return err
    if isinstance(err, dict):
        nested = err.get("code")
        if nested not in (None, ""):
            return str(nested)
        msg = err.get("message")
        if isinstance(msg, str) and msg:
            return msg
    return str(http) if http else "network"


def text_length(http: int, body: str) -> int:
    if http != 200:
        return 0
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return 0
    if not isinstance(data, dict):
        return 0
    answer = data.get("answer")
    if isinstance(answer, str):
        return len(answer)
    return 0


def ask(base: str, token: str) -> tuple[int, str]:
    payload = {
        "prompt": PROMPT,
        "driver": DRIVER,
        "timeout_s": int(TIMEOUT_S),
        "ephemeral": True,
    }
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(
        base.rstrip("/") + ASK_PATH,
        data=raw,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S + 15) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as exc:
        return 0, str(exc.reason)


def probe_profile(profile: dict[str, str]) -> None:
    token = token_from_env_file(profile["env_file"])
    if not token:
        journal(f"{now_stamp()}\t{profile['id']}\t0\tmissing_token\t0")
        return
    http, body = ask(profile["base"], token)
    code = error_code_from_body(http, body).replace("\t", " ").replace("\n", " ")
    journal(
        f"{now_stamp()}\t{profile['id']}\t{http}\t{code}\t{text_length(http, body)}"
    )


def next_slot(now: datetime) -> datetime:
    """XX:10 ± 3 minutes, random, in the local zone of `now`."""
    minute = 10 + random.randint(-3, 3)
    slot = now.replace(minute=minute, second=0, microsecond=0)
    if slot <= now:
        slot = slot + timedelta(hours=1)
        minute = 10 + random.randint(-3, 3)
        slot = slot.replace(minute=minute, second=0, microsecond=0)
    return slot


def cache_t1_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cache_t1_tick(hour_index: int) -> None:
    """CACHE-T1 schedule only. No yandexgpt-lite HTTP is sent."""
    journal(f"{now_stamp()} CACHE-T1 skip hourly verbatim: {CACHE_T1_MISSING}")
    if hour_index % 4 == 0:
        journal(
            f"{now_stamp()} CACHE-T1 skip 4h variant: {CACHE_T1_MISSING}"
        )


def run_hour(hour_index: int) -> None:
    probe_profile(PROFILE_A)
    probe_profile(PROFILE_B)
    cache_t1_tick(hour_index)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["--help"] or args == ["-h"]:
        sys.stdout.write(__doc__ or "")
        return 0
    if os.environ.get("QUOTA_Q1_ALLOW") != "1":
        journal(
            "quota_q1.py refuses to call wrapi until QUOTA_Q1_ALLOW=1 "
            "(owner GO probe)."
        )
        return 2
    journal(CACHE_T1_MISSING)
    hour_index = 0
    while True:
        slot = next_slot(datetime.now().astimezone())
        delay = (slot - datetime.now().astimezone()).total_seconds()
        if delay > 0:
            time.sleep(delay)
        run_hour(hour_index)
        hour_index += 1


if __name__ == "__main__":
    raise SystemExit(main())
