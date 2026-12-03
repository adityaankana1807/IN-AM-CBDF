"""English + Indic language detection and forensic glossary normalization."""

from __future__ import annotations

import re
from dataclasses import dataclass

from langdetect import DetectorFactory, detect_langs

from src.multilingual.indic_lexicon import (
    ENGLISH_PLUS_INDIC,
    INDIC_FORENSIC_LEXICON,
    INDIC_SCRIPT_RANGES,
    LANG_ALIASES,
)

DetectorFactory.seed = 0

# Strong Roman-Indic cues (avoid generic English cyber terms like otp/password/account)
ROMAN_INDIC_HINTS = re.compile(
    r"\b(hai|hain|kya|nahi|nahin|mat|karo|karunga|bhejo|batao|paise|paisa|"
    r"dhamki|dhoka|dhokhadhadi|maar|dunga|jaldi|warna|abhi|"
    r"mosadi|panam|anuppu|dabbu|pampu|taka|pathao|humki|fasavanuk|moklo|"
    r"kaluhisi|ayakku)\b",
    re.I,
)


@dataclass
class LanguageResult:
    language: str
    confidence: float
    script_family: str
    translated_text: str
    glossary_hits: list[str]
    is_code_mixed: bool


class LanguageService:
    """Focused on English and Indic languages for Indian cyber/forensic triage."""

    supported = ENGLISH_PLUS_INDIC

    def _script_vote(self, text: str) -> tuple[str | None, float]:
        counts: dict[str, int] = {}
        for ch in text:
            cp = ord(ch)
            for lang, ranges in INDIC_SCRIPT_RANGES.items():
                if any(start <= cp <= end for start, end in ranges):
                    counts[lang] = counts.get(lang, 0) + 1
        if not counts:
            return None, 0.0
        lang, n = max(counts.items(), key=lambda x: x[1])
        # Devanagari shared by hi/mr — prefer hi unless Marathi glossary dominates later
        conf = min(0.99, n / max(len(text), 1) * 4)
        return lang, conf

    def _normalize_code(self, code: str) -> str:
        return LANG_ALIASES.get(code, code if code in self.supported else "en")

    def detect(self, text: str) -> tuple[str, float, str]:
        text = (text or "").strip()
        if not text:
            return "en", 0.0, "latin"

        script_lang, script_conf = self._script_vote(text)
        ascii_ratio = sum(1 for c in text if ord(c) < 128) / max(len(text), 1)

        try:
            langs = detect_langs(text)
            raw = langs[0].lang
            conf = float(langs[0].prob)
            detected = self._normalize_code(raw)
        except Exception:
            detected, conf = "en", 0.0

        # Prefer script evidence for Indic native text
        if script_lang and script_conf >= 0.15:
            # Disambiguate Devanagari hi vs mr using lexicon presence
            if script_lang == "hi":
                mr_hits = sum(1 for k in INDIC_FORENSIC_LEXICON["mr"] if k in text)
                hi_hits = sum(1 for k in INDIC_FORENSIC_LEXICON["hi"] if k in text)
                script_lang = "mr" if mr_hits > hi_hits else "hi"
            return script_lang, max(script_conf, conf), "indic"

        if detected not in self.supported:
            # Romanized Indic heuristics
            if ascii_ratio > 0.85 and ROMAN_INDIC_HINTS.search(text):
                return "hi", max(conf, 0.55), "roman_indic"
            return "en", conf, "latin"

        family = "indic" if detected != "en" else "latin"
        if detected == "en" and ROMAN_INDIC_HINTS.search(text):
            return "hi", max(conf, 0.5), "roman_indic"
        return detected, conf, family

    def translate_forensic(self, text: str, source_lang: str | None = None) -> LanguageResult:
        if source_lang:
            lang = self._normalize_code(source_lang)
            conf = 1.0
            family = "indic" if lang != "en" else "latin"
        else:
            lang, conf, family = self.detect(text)

        if lang == "en" and family == "latin":
            # Still scan Hinglish lexicon lightly
            glossary = INDIC_FORENSIC_LEXICON.get("hi", {})
            translated = text
            hits: list[str] = []
            for src, dst in sorted(glossary.items(), key=lambda x: len(x[0]), reverse=True):
                if src.isascii() and re.search(rf"\b{re.escape(src)}\b", translated, flags=re.I):
                    translated = re.sub(rf"\b{re.escape(src)}\b", dst, translated, flags=re.I)
                    hits.append(f"{src}→{dst}")
            return LanguageResult(
                language="en",
                confidence=conf,
                script_family=family if not hits else "roman_indic",
                translated_text=translated if not hits else f"[lang=en+hinglish] {translated}",
                glossary_hits=hits,
                is_code_mixed=bool(hits),
            )

        glossary = INDIC_FORENSIC_LEXICON.get(lang, {})
        # Also merge Hindi roman forms for code-mixed social text
        if lang != "hi":
            merged = dict(INDIC_FORENSIC_LEXICON.get("hi", {}))
            merged.update(glossary)
            glossary = merged

        translated = text
        hits = []
        for src, dst in sorted(glossary.items(), key=lambda x: len(x[0]), reverse=True):
            if src in translated:
                translated = translated.replace(src, dst)
                hits.append(f"{src}→{dst}")
            elif src.isascii() and re.search(rf"\b{re.escape(src)}\b", translated, flags=re.I):
                translated = re.sub(rf"\b{re.escape(src)}\b", dst, translated, flags=re.I)
                hits.append(f"{src}→{dst}")

        is_mixed = bool(hits) and any(ord(c) < 128 and c.isalpha() for c in text) and any(
            ord(c) > 127 for c in text
        )
        flags = []
        if is_mixed or family == "roman_indic":
            flags.append("code-mixed")
        if not hits:
            flags.append("glossary-partial")
        flag_str = (";" + ";".join(flags)) if flags else ""
        prefix = f"[lang={lang}{flag_str}]"
        out = f"{prefix} {translated if hits else text}"
        return LanguageResult(
            language=lang,
            confidence=conf,
            script_family=family,
            translated_text=out,
            glossary_hits=hits,
            is_code_mixed=is_mixed or family == "roman_indic",
        )

    def normalize_batch(self, texts: list[str]) -> list[LanguageResult]:
        return [self.translate_forensic(t) for t in texts]
