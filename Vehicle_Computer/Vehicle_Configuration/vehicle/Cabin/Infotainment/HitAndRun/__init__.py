#!/usr/bin/env python3

"""HitAndRun model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    DataPointUint8,
    Model,
)


class HitAndRun(Model):
    """HitAndRun model.

    Attributes
    ----------
    Activate: actuator
        Enable or Disable Hit and Run application. 0 = Off. 1 = On. 2 = NA

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new HitAndRun model."""
        super().__init__(parent)
        self.name = name

        self.Activate = DataPointUint8("Activate", self)
