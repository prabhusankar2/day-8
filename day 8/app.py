#!/usr/bin/env python3
"""Weather Agent: Open-Meteo -> Groq -> Gmail, on a schedule.

Install:
    pip install requests

Run:
    python app.py

Required secrets (environment variables, or entered at runtime):
    GROQ_API_KEY
    GMAIL_ADDRESS
    GMAIL_APP_PASSWORD
    MAIL_TO

For Gmail, use a Google App Password (not your normal Gmail password).
"""

import getpass
import html
import json
import os
import smtplib
import ssl
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import requests


# ---------------- SETTINGS: EDIT THESE ----------------

LATITUDE = 11.016800
LONGITUDE = 76.955800
PLACE_NAME = ""  # Optional: set a place name, or leave empty for reverse lookup.

TZ = timezone(timedelta(hours=5, minutes=30), "IST")

PREPARE_SECONDS = 90
LATE_LIMIT_SECONDS = 600

PREFERRED_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

# ------------------------------------------------------

GROQ_API_BASE = "https://api.groq.com/openai/v1"
NOT_CHAT = ("whisper", "orpheus", "guard", "tts", "compound", "embed")
USER_AGENT = {"User-Agent": "personal-weather-agent/1.0"}

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Heavy drizzle",
    56: "Freezing drizzle",
    57: "Freezing drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    66: "Freezing rain",
    67: "Freezing rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Light showers",
    81: "Showers",
    82: "Violent showers",
    85: "Snow showers",
    86: "Snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Thunderstorm with hail",
}

secrets = {}


def log(message):
    """Print a timestamped log message."""
    print(f"[{datetime.now(TZ):%H:%M:%S}] {message}", flush=True)


def secret(name, prompt, hidden=False):