from __future__ import annotations

from dataclasses import dataclass, field

from calendar_agent.models import ParsedEvent


@dataclass
class ConversationTurn:
    role: str
    content: str


@dataclass
class ConversationState:
    original_input: str
    turns: list[ConversationTurn] = field(default_factory=list)
    last_event: ParsedEvent | None = None

    def add_user(self, content: str) -> None:
        self.turns.append(ConversationTurn(role="user", content=content))

    def add_agent(self, content: str) -> None:
        self.turns.append(ConversationTurn(role="agent", content=content))

    def transcript(self) -> str:
        if not self.turns:
            return ""
        return "\n".join(f"{turn.role}: {turn.content}" for turn in self.turns)
