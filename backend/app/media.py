"""The kinds of media that can be reviewed, and what each is rated on.

To support films, say: add a MediaType, list its categories here, and add a provider.
"""

from dataclasses import dataclass
from enum import StrEnum


class MediaType(StrEnum):
    GAME = "game"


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
}
