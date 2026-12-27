from typing import Optional, TypeVar

from django.db.models import Model, QuerySet

T = TypeVar("T", bound=Model)


def find_by_id(queryset: QuerySet[T], object_id) -> Optional[T]:
    """Ids come from forms, JSON and the session: a wrong one means "not found", not a server error."""
    try:
        return queryset.filter(id=object_id).first()
    except (ValueError, TypeError, OverflowError):
        return None
