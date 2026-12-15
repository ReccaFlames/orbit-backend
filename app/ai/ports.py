from typing import Any, Protocol


class BrainDumpParser(Protocol):
    async def process_brain_dump(self, raw_text: str) -> dict[str, Any]: ...


class DateIdeaGenerator(Protocol):
    async def generate_date_ideas(self, preferences_text: str) -> dict[str, Any]: ...


class TextDrafter(Protocol):
    async def draft_proactive_text(self, vibe: str, context: str) -> str: ...


class SocraticHintGenerator(Protocol):
    async def generate_socratic_hint(self, problem_description: str) -> str: ...
