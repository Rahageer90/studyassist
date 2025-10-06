"""
Base service class for StudyAssist services.
"""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..config import Settings

logger = logging.getLogger(__name__)


class BaseService:
    """Base class for all services."""

    def __init__(self, settings: "Settings"):
        self.settings = settings
        self.logger = logging.getLogger(self.__class__.__name__)
