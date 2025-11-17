#!/usr/bin/env python3

"""LocalStorage model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    DataPointString,
    Model,
)


class LocalStorage(Model):
    """LocalStorage model.

    Attributes
    ----------
    WriteFileName: actuator
        Store a file with the given name.

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new LocalStorage model."""
        super().__init__(parent)
        self.name = name

        self.WriteFileName = DataPointString("WriteFileName", self)
