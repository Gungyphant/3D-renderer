import ctypes
from abc import ABC, abstractmethod
from fractions import Fraction

Number = int | float | Fraction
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


class Drawable(Thing, ABC):
    """An abstract base class for any Thing that can be drawn onto a camera"""

    @abstractmethod
    def render(self,
               camera: Camera
               ) -> None:
        """Draw this onto a camera

        :param camera: The camera onto which to draw
        """


class World:
    """A class that stores a collection of Things which exist in the same coordinate space. A Thing may exist in
    multiple worlds
    """
    _things_in_world: dict[int, Thing]

    def __init__(self,
                 things_in_world: list[Thing] | None = None
                 ) -> None:
        """

        :param things_in_world: The Things in the World at its creation. If None, the World begins empty
        """
        if things_in_world is None:
            self._things_in_world = {}
        else:
            self._things_in_world = {n.thing_id: n for n in things_in_world}

    @property
    def things_in_world(self) -> list[Thing]:
        return list(self._things_in_world.values())

    def add(self,
            thing: Thing
            ) -> None:
        """Add a Thing to the World

        :param thing: The Thing to add
        """
        self._things_in_world[thing.thing_id] = thing

    def remove(self,
               thing_id: int
               ) -> None:
        """Remove a thing from the World

        :param thing_id: The id of the Thing to remove
        """
        self._things_in_world.pop(thing_id)


_user32 = ctypes.windll.user32
_user32.SetProcessDPIAware()
MONITOR_WIDTH = _user32.GetSystemMetrics(0)
MONITOR_HEIGHT = _user32.GetSystemMetrics(1)


class Camera:
    """A class that allows for the rendering of Drawables"""
    horizontal_fov: Number
    vertical_fov: Number
    width: int
    height: int

    position: Coordinate
    pitch: Number
    yaw: Number
    roll: Number

    depth: Number  # The distance between the camera and its view frame

    def __init__(self,
                 position: Coordinate,
                 fov: Number,
                 width: int | None = None,
                 height: int | None = None,
                 pitch: Number = 0,
                 yaw: Number = 0,
                 roll: Number = 0,
                 camera_depth: Number = 1
                 ) -> None:  # TODO: tune the default camera_depth
        """

        :param position: The position of the camera's frame
        :param fov: The (horizontal) FOV of the camera
        :param width: The width of the generated image, in pixels. If both `width` and `height` are None, they default
                      to the dimensions of the main monitor
        :param height: The height of the generated image, in pixels. If both `width` and `height` are None, they default
                       to the dimensions of the main monitor
        :param pitch: The pitch (rotation up and down) of the camera
        :param yaw: The yaw (rotation around) of the camera
        :param roll: The roll (rotation sideways) of the camera
        """
        self.horizontal_fov = fov
        self.width = MONITOR_WIDTH if width is None else width
        self.height = MONITOR_HEIGHT if height is None else height
        self.vertical_fov = fov * (self.height / self.width)

        self.position = position
        self.pitch = pitch
        self.yaw = yaw
        self.roll = roll


class Point(Drawable):
    """A class for a point in 3D space"""


class Vertex(Drawable):
    """A class for a vertex in 3D space"""


class Face(Drawable):
    """A class for a face in 3D space"""


class Shape(Drawable):
    """A class for a shape in 3D space"""
