#!/usr/bin/env python3

"""Camera model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    Model,
)

from vehicle.Exterior.Camera.Front import Front
from vehicle.Exterior.Camera.LeftSide import LeftSide
from vehicle.Exterior.Camera.Rear import Rear
from vehicle.Exterior.Camera.RightSide import RightSide


class Camera(Model):
    """Camera model.

    Attributes
    ----------
    Front: branch
        All cameras.

        Unit: None
    LeftSide: branch
        All cameras.

        Unit: None
    Rear: branch
        All cameras.

        Unit: None
    RightSide: branch
        All cameras.

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new Camera model."""
        super().__init__(parent)
        self.name = name

        self.Front = Front("Front", self)
        self.LeftSide = LeftSide("LeftSide", self)
        self.Rear = Rear("Rear", self)
        self.RightSide = RightSide("RightSide", self)
