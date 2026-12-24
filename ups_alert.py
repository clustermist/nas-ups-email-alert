#!/usr/bin/env python3
"""Poll a NUT server (UGREEN NAS) and email on power events.

Events: mains lost (OB), mains restored (OL), low battery (LB).
No third-party dependencies; speaks the NUT protocol over a socket.
"""
import os
import smtplib
import socket
import ssl
import time
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

NUT_HOST = os.environ.get("NUT_HOST", "127.0.0.1")
NUT_PORT = int(os.environ.get("NUT_PORT", "3493"))
UPS_NAME = os.environ.get("UPS_NAME", "ups")
NUT_USER = os.environ.get("NUT_USER", "nut")
NUT_PASSWORD = os.environ.get("NUT_PASSWORD", "nut")
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "10"))

SMTP_HOST = os.environ["SMTP_HOST"]
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
SMTP_USER = os.environ["SMTP_USER"]
SMTP_PASSWORD = os.environ["SMTP_PASSWORD"]  # app password / auth code
MAIL_FROM = os.environ.get("MAIL_FROM", SMTP_USER)
MAIL_TO = os.environ.get("MAIL_TO", "your-mailbox@example.com")


def nut_query():
    """Return dict of UPS variables from the NUT server."""
    with socket.create_connection((NUT_HOST, NUT_PORT), timeout=5) as s:
        f = s.makefile("rwb", buffering=0)

        def cmd(line):
            f.write((line + "\n").encode())
            return f.readline().decode(errors="replace").strip()

        if NUT_USER:
            cmd(f"USERNAME {NUT_USER}")
            cmd(f"PASSWORD {NUT_PASSWORD}")

        def list_var(name):
            f.write(f"LIST VAR {name}\n".encode())
            variables = {}
            while True:
                line = f.readline().decode(errors="replace").strip()
                if line.startswith("END LIST VAR"):
                    return variables
                if line.startswith("VAR "):
                    parts = line.split(" ", 3)
                    if len(parts) == 4:
                        variables[parts[2]] = parts[3].strip('"')
                elif line.startswith("ERR"):
                    raise RuntimeError(f"NUT error: {line}")

        global UPS_NAME
        try:
            variables = list_var(UPS_NAME)
        except RuntimeError as e:
            if "UNKNOWN-UPS" not in str(e):
                raise
            # Auto-detect: ask the server which UPS names it exports
            # (UGREEN NAS uses "ups0", Synology uses "ups", etc.)
            f.write(b"LIST UPS\n")
            detected = None
            while True:
                line = f.readline().decode(errors="replace").strip()
                if line.startswith("END LIST UPS"):
                    break
                if line.startswith("UPS "):
                    detected = line.split(" ")[1]
                elif line.startswith("ERR"):
                    raise RuntimeError(f"NUT error: {line}")
            if not detected:
                raise
            print(f"UPS_NAME {UPS_NAME!r} not found, using detected {detected!r}", flush=True)
            UPS_NAME = detected
            variables = list_var(UPS_NAME)
        cmd("LOGOUT")
        return variables


def send_mail(subject, body):
    msg = EmailMessage()
    msg["From"] = MAIL_FROM
    msg["To"] = MAIL_TO
    msg["Subject"] = subject
    msg.set_content(body)
    context = ssl.create_default_context()
    if SMTP_PORT == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=20) as server:
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.starttls(context=context)
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)


def describe(v):
    charge = v.get("battery.charge", "?")
    runtime = v.get("battery.runtime")
    runtime_text = f"{int(runtime) // 60} 分钟" if runtime and runtime.isdigit() else "未知"
    load = v.get("ups.load", "?")
    return f"UPS 电量 {charge}%，预计剩余供电 {runtime_text}，负载 {load}%。"


def main():
    print("ups-alert started (GHCR image)", flush=True)
    prev_tokens = None
    low_notified = False
    while True:
        try:
            v = nut_query()
            tokens = set(v.get("ups.status", "").split())
            tz_name = os.environ.get("TZ")
            # TZ env wins; otherwise use the container/host local timezone,
            # falling back to Asia/Shanghai (containers often default to UTC).
            tz = ZoneInfo(tz_name) if tz_name else datetime.now().astimezone().tzinfo
            if tz is not None and str(tz) == "UTC":
                tz = ZoneInfo("Asia/Shanghai")
            now = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")
            if prev_tokens is not None:
                if "OB" in tokens and "OB" not in prev_tokens:
                    send_mail(
                        "【断电告警】家里停电，NAS 已切换 UPS 供电",
                        f"{now} 检测到市电中断，绿联 NAS 正在使用 UPS 供电。\n{describe(v)}\n",
                    )
                    print(now, "sent power-lost mail", flush=True)
                if "OL" in tokens and "OB" in prev_tokens:
                    send_mail(
                        "【来电通知】市电已恢复",
                        f"{now} 市电恢复，NAS 已回到市电供电。\n{describe(v)}\n",
                    )
                    print(now, "sent power-restored mail", flush=True)
                    low_notified = False
                if "LB" in tokens and not low_notified:
                    send_mail(
                        "【紧急】UPS 电量低，NAS 即将关机",
                        f"{now} UPS 电量已低，NAS 可能很快自动关机。\n{describe(v)}\n",
                    )
                    print(now, "sent low-battery mail", flush=True)
                    low_notified = True
            prev_tokens = tokens
        except Exception as e:  # keep polling; NAS/network may be restarting
            print(f"poll failed: {e}", flush=True)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
