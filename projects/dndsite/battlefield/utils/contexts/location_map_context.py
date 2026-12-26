
from dataclasses import asdict, dataclass, field
from typing import Optional

from django.db.models.query import QuerySet

from characters.models import CharacterPosition
from location.models import Location
from service.character_services import get_all_character_positions_in_location


@dataclass
class LocationMapContext:
    current_location: Optional[Location]
    rows_count: int
    cols_count: int
    character_positions: Optional[QuerySet[CharacterPosition]]
    
    rows_range: range = field(init=False)
    cols_range: range = field(init=False)

    def __post_init__(self):
        self.rows_range = range(self.rows_count)
        self.cols_range = range(self.cols_count)

    def to_dict(self):
        result = asdict(self)
        return result
    
    @classmethod
    def for_location(cls, location: Optional[Location]) -> "LocationMapContext":
        return cls(
            current_location=location,
            rows_count=location.rows_count if location else 0,
            cols_count=location.columns_count if location else 0,
            character_positions=get_all_character_positions_in_location(location)
        )
