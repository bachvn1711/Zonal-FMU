#!/usr/bin/env python3

"""CrashOutput model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    DataPointUint8,
    Model,
)


class CrashOutput(Model):
    """CrashOutput model.

    Attributes
    ----------
    DetectionCrashType: sensor
        Detected crash, proprietary signals mapping.

        Unit: None
    InjectionCrashType: actuator
        For simulation crash only, proprietary signals mapping.

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new CrashOutput model."""
        super().__init__(parent)
        self.name = name

        self.DetectionCrashType = DataPointUint8("DetectionCrashType", self)
        self.InjectionCrashType = DataPointUint8("InjectionCrashType", self)
