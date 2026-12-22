from abc import ABC, abstractmethod
from decimal import Decimal
from fractions import Fraction

Number = int | float | Decimal | Fraction
Coordinate = tuple[Number, Number, Number]  # (x, y, z)


class Thing(ABC):
    """An abstract base class for things which exists in 3D space
    The attribute `thing_id` is used to uniquely determine a Thing, and the same thing_id cannot be shared between
    Things
    """
    thing_id: int

    _next_thing_id: int = 0

    def __init__(self) -> None:
        self.thing_id = Thing._next_thing_id
        Thing._next_thing_id += 1


class Drawable(ABC, Thing):
    """An abstract base class for any Thing that can be drawn onto a camera"""
    @abstractmethod
    def render(self, camera: Camera) -> None:
        """Draw this onto a camera

        :param camera: The camera onto which to draw
        """


class World:
    """A class that stores a collection of Things which exist in the same coordinate space. A Thing may exist in
    multiple worlds
    """


class Camera:
    """A class that allows for the rendering of Drawables"""


class Point(Drawable):
    """A class for a point in 3D space"""


class Vertex(Drawable):
    """A class for a vertex in 3D space"""


class Face(Drawable):
    """A class for a face in 3D space"""


class Shape(Drawable):
    """A class for a shape in 3D space"""
