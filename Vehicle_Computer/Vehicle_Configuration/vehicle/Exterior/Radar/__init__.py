#!/usr/bin/env python3

"""Radar model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    Model,
)

from vehicle.Exterior.Radar.Front import Front
from vehicle.Exterior.Radar.LeftSide import LeftSide
from vehicle.Exterior.Radar.Rear import Rear
from vehicle.Exterior.Radar.RightSide import RightSide


class Radar(Model):
    """Radar model.

    Attributes
    ----------
    Front: branch
        All radars.

        Unit: None
    LeftSide: branch
        All radars.

        Unit: None
    Rear: branch
        All radars.

        Unit: None
    RightSide: branch
        All radars.

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new Radar model."""
        super().__init__(parent)
        self.name = name

        self.Front = Front("Front", self)
        self.LeftSide = LeftSide("LeftSide", self)
        self.Rear = Rear("Rear", self)
        self.RightSide = RightSide("RightSide", self)
