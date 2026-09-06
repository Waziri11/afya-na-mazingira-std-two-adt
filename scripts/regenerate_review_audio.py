#!/usr/bin/env python3
"""Regenerate Swahili audio affected by the August 2026 editorial review."""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, "/tmp/afya-gtts")
from gtts import gTTS

from sw_audio_normalizer import normalize_for_speech


ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("sw", "sw-TZ")

IDS = {
    "pg001_im001",
    "pg002_n0006", "pg002_n0007",
    "pg004_n0003", "pg004_n0006",
    "pg007_n0003", "pg007_n0008",
    "pg008_im002",
    "pg009_im002", "pg009_n0010",
    "pg010_n0002", "pg010_n0004", "pg010_n0005", "pg010_im002",
    "pg013_im002", "pg013_n0004",
    "pg014_n0004", "pg014_im002",
    "pg018_im002", "pg018_im003", "pg018_im005", "pg018_im006", "pg018_im007",
    "pg019_n0004", "pg019_n0006",
    "pg021_n0016",
    "pg022_im003", "pg022_im004",
    "pg023_im002", "pg023_im003", "pg023_im004", "pg023_im005", "pg023_im006", "pg023_im007",
    "pg024_n0003",
    "pg029_n0002", "pg029_n0003", "pg029_n0004", "pg029_n0005", "pg029_n0006",
    "pg029_n0013", "pg029_n0015", "pg029_n0017",
    "pg035_n0032",
}

CONTENTS_SPEECH = {
    "pg003_n0006": "ukurasa wa nne",
    "pg003_n0009": "ukurasa wa sita",
    "pg003_n0012": "ukurasa wa kwanza",
    "pg003_n0015": "ukurasa wa kwanza",
    "pg003_n0018": "ukurasa wa kumi",
    "pg003_n0021": "ukurasa wa kumi",
    "pg003_n0024": "ukurasa wa ishirini",
    "pg003_n0027": "ukurasa wa ishirini",
}


def spoken_form(text_id: str, text: str) -> str:
    if text_id in CONTENTS_SPEECH:
        return CONTENTS_SPEECH[text_id]
    spoken = normalize_for_speech(text)
    substitutions = (
        (r"\bTEHAMA\b", "Teknolojia ya Habari na Mawasiliano"),
        (r"\bTET\b", "Taasisi ya Elimu Tanzania"),
        (r"\bUDSM\b", "Chuo Kikuu cha Dar es Salaam"),
        (r"\bDUCE\b", "Chuo Kikuu Kishiriki cha Elimu Dar es Salaam"),
        (r"\bSUA\b", "Chuo Kikuu cha Kilimo Sokoine"),
        (r"\bSQA\b", "Idara ya Uthibiti Ubora wa Shule"),
        (r"\bISBN\b", "namba ya kimataifa ya kitabu"),
        (r"S\.\s*L\.\s*P\.", "Sanduku la Posta"),
        (r"\b1\s*[-–]\s*5\b", "moja hadi tano"),
        (r"\b1\s*[-–]\s*6\b", "moja hadi sita"),
    )
    for pattern, replacement in substitutions:
        spoken = re.sub(pattern, replacement, spoken, flags=re.IGNORECASE)
    spoken = spoken.replace("/", " au ")
    return re.sub(r"\s+", " ", spoken).strip()


def main() -> None:
    texts = json.loads((ROOT / "content/i18n/sw/texts.json").read_text(encoding="utf-8"))
    ids = set(IDS) | set(CONTENTS_SPEECH)
    ids.update(text_id for text_id, text in texts.items() if "TEHAMA" in text)
    missing = sorted(ids - texts.keys())
    if missing:
        raise RuntimeError(f"Missing text IDs: {missing}")

    manifests = {}
    for language in LANGUAGES:
        path = ROOT / "content" / "i18n" / language / "audios.json"
        manifests[language] = json.loads(path.read_text(encoding="utf-8"))

    generated = 0
    for text_id in sorted(ids):
        filename = f"{text_id}.mp3"
        destination = ROOT / "content/i18n/sw/audio" / filename
        gTTS(text=spoken_form(text_id, texts[text_id]), lang="sw", slow=False).save(str(destination))
        shutil.copy2(destination, ROOT / "content/i18n/sw-TZ/audio" / filename)
        for language in LANGUAGES:
            manifests[language][text_id] = filename
        generated += 1

    for language in LANGUAGES:
        path = ROOT / "content" / "i18n" / language / "audios.json"
        path.write_text(json.dumps(manifests[language], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Regenerated {generated} reviewed Swahili audio clips for both languages.")


if __name__ == "__main__":
    main()
