import logging

import pytest


@pytest.fixture(autouse=True, scope="session")
def keep_test_errors_out_of_the_log_file():
    """errors.log is for the real site."""
    logger = logging.getLogger("django")
    for handler in list(logger.handlers):
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)
