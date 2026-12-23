import ctypes
from abc import ABC, abstractmethod
from functools import cache, cached_property
from math import tan

import PIL.Image

from src.utils import Number
from src.vectors import PositionVector, Vector3D as Vector

PillowColour = float | tuple[int, ...] | list[int]  # Valid for putpixel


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
    width: int
    height: int

    horizontal_fov: Number  # deg
    vertical_fov: Number  # deg

    frame_centre: PositionVector
    camera_depth: Number
    camera_to_frame_vector: Vector
    camera_point: PositionVector

    # TODO: currently these are ignored and the camera is treated as facing +x. These cases are marked with `TODO: rotation`
    pitch: Number
    yaw: Number
    roll: Number

    frame: PIL.Image.Image

    def __init__(self,
                 position: PositionVector,
                 fov: Number,
                 width: int | None = None,
                 height: int | None = None,
                 pitch: Number = 0,
                 yaw: Number = 0,
                 roll: Number = 0,
                 camera_depth: Number = 1  # TODO: tune the default camera_depth
                 ) -> None:
        """

        :param position: The centre of the camera's frame
        :param fov: The (horizontal) FOV of the camera, in degrees
        :param width: The width of the generated image, in pixels. If both `width` and `height` are None, they default
                      to the dimensions of the main monitor
        :param height: The height of the generated image, in pixels. If both `width` and `height` are None, they default
                       to the dimensions of the main monitor
        :param pitch: The pitch (rotation up and down) of the camera
        :param yaw: The yaw (rotation around) of the camera
        :param roll: The roll (rotation sideways) of the camera
        :param camera_depth: The distance between the camera's 'sensor' and `position`
        """
        self.width = MONITOR_WIDTH if width is None else width
        self.height = MONITOR_HEIGHT if height is None else height

        self.horizontal_fov = fov
        self.vertical_fov = fov * (self.height / self.width)

        self.frame_centre = position
        self.camera_depth = camera_depth
        self.camera_to_frame_vector = PositionVector(camera_depth, 0, 0)  # TODO: rotation
        self.camera_point = PositionVector(*(x - y for (x, y) in zip(self.frame_centre, self.camera_to_frame_vector)))

        self.pitch = pitch
        self.yaw = yaw
        self.roll = roll

        self.frame = PIL.Image.new("RGB", (self.width, self.height), "white")

    @cached_property
    def plane_equation(self) -> tuple[Number, Number, Number, Number]:
        """Get the terms of the cartesian equation of the plane of the camera frame

        :return: The x-, y-, and z- coefficients of the plane's cartesian equation, then the constant term.
                 If `a`, `b`, `c`, `d` are the return values, the plane's cartesian equation is `ax + by + cz + d = 0`
        """
        return *self.camera_to_frame_vector, -(self.frame_centre * self.camera_to_frame_vector)

    @cached_property
    def plane_bounds(self) -> tuple[PositionVector, PositionVector, PositionVector, PositionVector]:
        """Get the bounds of the plane of the camera's frame

        :return: The top-left, top-right, bottom-right, and bottom-left corners of the plane
        """
        # TODO: rotation
        half_width = self.camera_depth * tan(self.horizontal_fov)
        half_height = self.camera_depth * tan(self.vertical_fov)

        return (
            self.frame_centre + Vector(0,  half_width,  half_height),
            self.frame_centre + Vector(0, -half_width,  half_height),
            self.frame_centre + Vector(0, -half_width, -half_height),
            self.frame_centre + Vector(0,  half_width, -half_height)
        )



class Point(Drawable):
    """A class for a point in 3D space"""

    position: PositionVector
    colour: PillowColour

    def __init__(self,
                 position: PositionVector,
                 colour: PillowColour) -> None:
        """

        :param position: The 3D position of the point
        :param colour: The colour of the point
        """
        self.position = position
        self.colour = colour
        super().__init__()

    @cache
    def get_2d_pos(self,
                   camera: Camera
                   ) -> tuple[int, int]:
        """Get the 2D coordinates of this Point when projected onto a camera's frame

        :param camera: The camera whose frame this Point will be projected onto
        :return: The 2D coordinates, as an x-y tuple, of the projection of this Point onto
        """

    def render(self,
               camera: Camera
               ) -> None:
        camera.frame.putpixel(self.get_2d_pos(camera), self.colour)


class Vertex(Drawable):
    """A class for a vertex in 3D space"""


class Face(Drawable):
    """A class for a face in 3D space"""


class Shape(Drawable):
    """A class for a shape in 3D space"""
