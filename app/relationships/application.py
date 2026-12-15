import traceback
from typing import Protocol

from ..ai.ports import DateIdeaGenerator, TextDrafter
from ..shared.application import UnitOfWork
from .domain import NoteType, RelationshipNote


class RelationshipRepository(Protocol):
    def add(self, note_type: NoteType, title: str) -> RelationshipNote: ...

    def list_all(self) -> list[RelationshipNote]: ...


class Relationships:
    def __init__(self, repository: RelationshipRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    def create_from_inbox(self, note_type: str, title: str) -> RelationshipNote:
        return self._repository.add(NoteType(note_type), title)

    async def generate_date_ideas(self, generator: DateIdeaGenerator) -> dict:
        notes = self._repository.list_all()
        if not notes:
            preferences_text = (
                "No specific preferences recorded yet. Generate 3 universally appealing, "
                "thoughtful weekend date ideas."
            )
        else:
            preferences_text = "\n".join(
                f"- [{note.type.value}] {note.title}: {note.details or ''}" for note in notes
            )

        try:
            result = await generator.generate_date_ideas(preferences_text)
            print(f"AI Result: {result}")
            if "ideas" not in result:
                print(f"ERROR: Missing 'ideas' key in result: {result}")
                raise _DateIdeaResponseError("500: AI returned invalid format")
            for idea in result["ideas"]:
                if not all(key in idea for key in ["title", "description", "vibe"]):
                    print(f"ERROR: Idea missing required fields: {idea}")
                    raise _DateIdeaResponseError("500: AI returned incomplete date ideas")
            return result
        except Exception as error:
            print(f"Date generation failed: {type(error).__name__}: {str(error)}")
            traceback.print_exc()
            raise DateIdeaGenerationError(
                f"Failed to generate date ideas: {str(error)}"
            ) from error

    async def draft_text(self, vibe: str, drafter: TextDrafter) -> str:
        notes = self._repository.list_all()
        if not notes:
            context = "She loves spending quality time together and appreciates thoughtful gestures."
        else:
            context = "\n".join(f"- {note.title}" for note in notes)
        try:
            return await drafter.draft_proactive_text(vibe=vibe, context=context)
        except Exception as error:
            print(f"Text drafting failed: {error}")
            raise


class _DateIdeaResponseError(Exception):
    pass


class DateIdeaGenerationError(Exception):
    pass
