#!/usr/bin/env python3

"""Notify model."""

# pylint: disable=C0103,R0801,R0902,R0915,C0301,W0235


from velocitas_sdk.model import (
    DataPointString,
    Model,
)


class Notify(Model):
    """Notify model.

    Attributes
    ----------
    Email: actuator
        Notify a string to a predefined email

        Unit: None
    SMS: actuator
        Notify a string to a predefined phone number

        Unit: None
    """

    def __init__(self, name, parent):
        """Create a new Notify model."""
        super().__init__(parent)
        self.name = name

        self.Email = DataPointString("Email", self)
        self.SMS = DataPointString("SMS", self)
