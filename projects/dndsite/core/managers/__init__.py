# Lazy import to avoid circular dependency issues with pytest-django
def get_session_manager():
    """Get SessionManager class"""
    try:
        from .SessionManager import SessionManager as SM
        return SM
    except ImportError:
        raise

__all__ = ['get_session_manager']
