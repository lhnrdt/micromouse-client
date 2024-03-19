
from enum import Enum


class Variable:

    # enum for the types of variables
    class PICSize(Enum):
        INT = 2
        FLOAT = 4
        DOUBLE = 4
        CHAR = 1

    def __init__(self, type: PICSize):
        self.type = type
        self.value = 0

    def __repr__(self) -> str:
        return f"{self.type} Variable"
