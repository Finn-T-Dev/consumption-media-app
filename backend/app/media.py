"""The kinds of media that can be reviewed, and what each is rated on.

To support another kind, start by adding a MediaType and its categories here. The other
steps are in docs/architecture.md, under "Adding another media type".
"""

from dataclasses import dataclass
from enum import StrEnum


class MediaType(StrEnum):
    GAME = "game"
    MOVIE = "movie"


@dataclass(frozen=True)
class Category:
    key: str  # stored in the database, so never rename one that has been used
    label: str


# Every media type has this one: it's what average user scores are based on.
OVERALL = Category("overall", "Overall")

CATEGORIES: dict[MediaType, list[Category]] = {
    MediaType.GAME: [
        Category("gameplay", "Gameplay"),
        Category("systems_design", "Systems Design"),
        Category("audio", "Audio/Sound Design"),
        Category("graphics", "Graphics/Art Direction"),
        OVERALL,
    ],
    MediaType.MOVIE: [
        Category("cinematography", "Cinematography"),
        Category("plot", "Plot/Narrative"),
        Category("dialogue", "Character Dialogue/Writing"),
        Category("enjoyment", "Enjoyability/Fun Factor"),
        OVERALL,
    ],
}
