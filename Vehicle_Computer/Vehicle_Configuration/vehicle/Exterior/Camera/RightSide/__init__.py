#!/usr/bin/env python3

"""RightSide model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    DataPointUint8,
    Model,
)


class RightSide(Model):
    """RightSide model.

    Attributes
    ----------
    Activate: actuator
        Control exterior camera to wake-up and capture. 0 = Off. 1 = Low Rate Capture. 2 = Full Rate Capture. 3 = NA

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new RightSide model."""
        super().__init__(parent)
        self.name = name

        self.Activate = DataPointUint8("Activate", self)
