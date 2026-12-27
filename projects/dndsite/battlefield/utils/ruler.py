def ruler(start_x: int, start_y: int, end_x: int, end_y: int) -> int:
    """Distance in cells, diagonal steps count as two."""
    return abs(start_x - end_x) + abs(start_y - end_y)
