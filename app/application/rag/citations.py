"""Label passages given to the model and check the labels it cites."""

import re
from dataclasses import dataclass, field

from app.domain.dtos.retrieval import RetrievedPassage

# [S1], [S1, S2] and the 【S1】 brackets some models prefer.
_GROUP = re.compile(r"[ \t]*[\[【]\s*(S\d{1,4}(?:\s*[,;]\s*S\d{1,4})*)\s*[\]】]")


@dataclass
class SourceCollector:
    """Passages shown to the model during one turn, numbered across searches."""

    passages: list[RetrievedPassage] = field(default_factory=list)

    def label(self, passage: RetrievedPassage) -> str:
        for number, known in enumerate(self.passages, start=1):
            if known.chunk_id == passage.chunk_id:
                return f"S{number}"
        self.passages.append(passage)
        return f"S{len(self.passages)}"


def resolve_citations(text: str, sources: SourceCollector) -> tuple[str, list[RetrievedPassage]]:
    """Return the reply with its citations renumbered [S1], [S2], ... in order of
    appearance, and the cited passages in that order. Labels that don't match
    a passage the model was actually given are removed."""
    cited: list[int] = []

    def replace(match: re.Match[str]) -> str:
        markers = []
        for label in re.findall(r"\d+", match.group(1)):
            number = int(label)
            if not 1 <= number <= len(sources.passages):
                continue
            if number not in cited:
                cited.append(number)
            marker = f"[S{cited.index(number) + 1}]"
            if marker not in markers:
                markers.append(marker)
        if not markers:
            return ""
        space = " " if match.group(0)[0] in " \t" else ""
        return space + "".join(markers)

    resolved = _GROUP.sub(replace, text)
    return resolved, [sources.passages[number - 1] for number in cited]


def strip_citations(text: str) -> str:
    """Remove markers from earlier replies: their numbers mean nothing in a new
    turn, and the model would otherwise copy them."""
    return _GROUP.sub("", text)
