#!/usr/bin/env python3

"""Emergency model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    Model,
)

from vehicle.Connectivity.Emergency.MediaUpload import MediaUpload
from vehicle.Connectivity.Emergency.Notify import Notify


class Emergency(Model):
    """Emergency model.

    Attributes
    ----------
    MediaUpload: branch
        The media upload service for emergency.

        Unit: None
    Notify: branch
        The Notify service for emergency contact

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new Emergency model."""
        super().__init__(parent)
        self.name = name

        self.MediaUpload = MediaUpload("MediaUpload", self)
        self.Notify = Notify("Notify", self)
