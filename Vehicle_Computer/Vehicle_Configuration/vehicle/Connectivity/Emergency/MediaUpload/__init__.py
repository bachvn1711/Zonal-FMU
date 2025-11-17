#!/usr/bin/env python3

"""MediaUpload model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    DataPointUint8,
    Model,
)


class MediaUpload(Model):
    """MediaUpload model.

    Attributes
    ----------
    SetStage: actuator
        Control and status of upload progress. 0 = Ready. 1 = Start. 2 = Busy. 3 = NA

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new MediaUpload model."""
        super().__init__(parent)
        self.name = name

        self.SetStage = DataPointUint8("SetStage", self)
