from __future__ import annotations

from typing import Any

from src.agents.base import BaseAgent
from src.multilingual.language_service import LanguageService


class LanguageAgent(BaseAgent):
    name = "LanguageAgent"
    role = "english_indic_normalizer"

    def __init__(self) -> None:
        self.service = LanguageService()

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        texts: list[str] = context.get("texts", [])
        results = self.service.normalize_batch(texts)
        normalized = [r.translated_text for r in results]
        languages = sorted({r.language for r in results})
        code_mixed = sum(1 for r in results if r.is_code_mixed)
        msg = self.message(
            "Normalized English + Indic evidence "
            f"(langs={', '.join(languages) or 'n/a'}; code-mixed={code_mixed}/{len(texts)}).",
            {
                "languages": languages,
                "supported_policy": self.service.supported,
                "details": [
                    {
                        "language": r.language,
                        "confidence": r.confidence,
                        "script_family": r.script_family,
                        "is_code_mixed": r.is_code_mixed,
                        "glossary_hits": r.glossary_hits,
                        "translated_text": r.translated_text,
                    }
                    for r in results
                ],
            },
        )
        return {
            "normalized_texts": normalized,
            "detected_languages": languages,
            "language_details": msg.payload["details"],
            "agent_messages": [msg],
        }
