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
    IsObjectInRange: sensor
        Indicates if an object is predefined warning zone. 0 = No. 1 = Yes. 2 = NA

        Unit: None
    ObjectDirection: sensor
        Indicates the direction of detected object relative to the vehicle. 0 = Standstill. 1 = Toward. 2 = Away. 3 = NA

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new RightSide model."""
        super().__init__(parent)
        self.name = name

        self.IsObjectInRange = DataPointUint8("IsObjectInRange", self)
        self.ObjectDirection = DataPointUint8("ObjectDirection", self)
