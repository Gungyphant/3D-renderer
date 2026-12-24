from typing import TypeVar

from src.utils import Number


T = TypeVar("T")


class Vector3D:
    i: Number
    j: Number
    k: Number

    def __init__(self, i: Number, j: Number, k: Number):
        self.i = i
        self.j = j
        self.k = k

    def __str__(self) -> str:
        result = ""
        if self.i:
            result += f"{self.i}i"
        if self.j:
            result += f"{"+" if self.j > 0 else "-"}{abs(self.j)}j"
        if self.k:
            result += f"{"+" if self.k > 0 else "-"}{abs(self.k)}j"
        return result

    def __repr__(self) -> str:
        return f"{type(self).__name__}({", ".join(map(str, self))})"

    def __iter__(self):
        yield self.i
        yield self.j
        yield self.k

    def __add__(self: T, other: Vector3D) -> T:
        return type(self)(self.i + other.i, self.j + other.j, self.k + other.k)
        # return type(self)(*(map(lambda x: x[0] + x[1], zip(self, other))))

    def __sub__(self: T, other: Vector3D) -> T:
        return type(self)(self.i - other.i, self.j - other.j, self.k - other.k)
        # return type(self)(*(map(lambda x: x[0] - x[1], zip(self, other))))

    def __mul__(self, other: Vector3D) -> Number:  # dot product
        return self.i * other.i + self.j * other.j + self.k * other.k
        # return sum(map(lambda x: x[0] * x[1], zip(self, other)))


class PositionVector(Vector3D):
    def __str__(self) -> str:
        return f"({", ".join(map(str, self))})"
