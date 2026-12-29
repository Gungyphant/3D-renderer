import ctypes
from abc import ABC, abstractmethod
from functools import cache, cached_property
from math import tan
from typing import Sequence, overload

import PIL.Image
import PIL.ImageDraw
import cv2
import numpy as np

from src.utils import Number
from src.vectors import PositionVector, Vector3D as Vector

PillowColour = float | tuple[int, ...] | str  # Valid for ImageDraw.point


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

    def __eq__(self,
               value: object,
               /) -> bool:
        return isinstance(value, Thing) and value.thing_id == self.thing_id

    def __hash__(self) -> int:
        return self.thing_id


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
                 things_in_world: Sequence[Thing] | None = None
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
        half_width = self.camera_depth * tan(self.horizontal_fov / 2)
        half_height = self.camera_depth * tan(self.vertical_fov / 2)

        return (
            self.frame_centre + Vector(0,  half_width,  half_height),
            self.frame_centre + Vector(0, -half_width,  half_height),
            self.frame_centre + Vector(0, -half_width, -half_height),
            self.frame_centre + Vector(0,  half_width, -half_height)
        )

    image: PIL.Image.Image
    draw: PIL.ImageDraw.ImageDraw

    def render(self,
               world: World
               ) -> PIL.Image.Image:
        """Render a world with this camera

        :param world: The world to render
        :return: The rendered image
        """
        self.image = PIL.Image.new("RGB", (self.width, self.height), "white")
        self.draw = PIL.ImageDraw.Draw(self.image)
        for thing in world.things_in_world:
            if isinstance(thing, Drawable):
                thing.render(self)
        return self.image


class Point(Drawable):
    """A class for a point in 3D space"""

    position: PositionVector
    colour: PillowColour

    def __init__(self,
                 position: PositionVector | tuple[Number, Number, Number],
                 colour: PillowColour) -> None:
        """

        :param position: The 3D position of the point
        :param colour: The colour of the point
        """
        if isinstance(position, PositionVector):
            self.position = position
        else:
            self.position = PositionVector(*position)
        self.colour = colour
        super().__init__()

    @cache
    def get_2d_pos(self,
                   camera: Camera
                   ) -> tuple[Number, Number]:
        """Get the 2D coordinates of this Point when projected onto a camera's frame. Note that, as in the pillow
        system, (0, 0) is the top-left corner)

        :param camera: The camera whose frame this Point will be projected onto
        :return: The 2D coordinates, as an x-y tuple, of the projection of this Point onto
        """
        top_left, top_right, bottom_right, bottom_left = camera.plane_bounds
        # The camera's plane can be represented as the top-left corner plus a multiple of the
        #  vector (top left -> top right) plus a multiple of the vector (top left -> bottom left).
        # For all valid points, the coefficients are in [0, 1], so they can be multiplied by the width and height of the
        #  camera
        # The 3D point at which this point, P, is projected onto the plane can be found by finding where the vector qP
        #  intersects the plane, where q is the position of the camera's 'sensor'

        # Writing the line qP and the frame plane as vector equations gives 3 simultaneous equations; these can be
        #  solved by matrix inversion to give equations in the form lambda = beta / alpha, mu = gamma / alpha, and
        #  omega = delta / alpha, where mu and omega are the coefficients of the x' vector and y' vector respectively
        a, b, c = camera.camera_point
        D, E, F = self.position
        g, h, v_3 = top_left
        J, K, V_1 = top_right
        M, N, V_2 = bottom_left

        # https://www.wolframalpha.com/input?i2d=true&i=Power%5B%7B%7B-%5C%2840%29D-a%5C%2841%29%2C%5C%2840%29J-g%5C%2841%29%2C%5C%2840%29M-g%5C%2841%29%7D%2C%7B-%5C%2840%29E-b%5C%2841%29%2C%5C%2840%29K-h%5C%2841%29%2C%5C%2840%29N-h%5C%2841%29%7D%2C%7B-%5C%2840%29F-c%5C%2841%29%2C%5C%2840%29Subscript%5BV%2C1%5D-Subscript%5Bv%2C3%5D%5C%2841%29%2C%5C%2840%29Subscript%5BV%2C2%5D-Subscript%5Bv%2C3%5D%5C%2841%29%7D%7D%2C-1%5D*%7B%7Ba-g%7D%2C%7Bb-h%7D%2C%7Bc-Subscript%5Bv%2C3%5D%7D%7D&assumption=%7B%22C%22%2C+%22v%22%7D+-%3E+%7B%22Variable%22%2C+%22dflt%22%7D&assumption=%7B%22C%22%2C+%22V%22%7D+-%3E+%7B%22Variable%22%7D&assumption=%22UnitClash%22+-%3E+%7B%22V%22%2C+%7B%22Volts%22%2C+%22dflt%22%7D%7D
        # alpha = V_1 * ((a - D) * (h - N) + b * (M - g) + E * (g - M)) + v_3 * (-(a - D) * (K - N) + b * (J - M) + E * (M - J)) - a * h * V_2 + a * K * V_2 + b * g * V_2 - b * J * V_2 + c * g * K - c * g * N - c * h * J + c * h * M + c * J * N - c * K * M + D * h * V_2 - D * K * V_2 - F * g * K + F * g * N

        # Determined via determine Point.get_2d_pos_equations.py

        # alpha = D*K*V_2 - D*K*v_3 - D*N*V_1 + D*N*v_3 + D*V_1*h - D*V_2*h - E*J*V_2 + E*J*v_3 + E*M*V_1 - E*M*v_3 - E*V_1*g + E*V_2*g + F*J*N - F*J*h - F*K*M + F*K*g + F*M*h - F*N*g - J*N*c + J*V_2*b - J*b*v_3 + J*c*h + K*M*c - K*V_2*a + K*a*v_3 - K*c*g - M*V_1*b + M*b*v_3 - M*c*h + N*V_1*a - N*a*v_3 + N*c*g - V_1*a*h + V_1*b*g + V_2*a*h - V_2*b*g
        one_over_alpha = 1/(D*K*V_2 - D*K*v_3 - D*N*V_1 + D*N*v_3 + D*V_1*h - D*V_2*h - E*J*V_2 + E*J*v_3 + E*M*V_1 - E*M*v_3 - E*V_1*g + E*V_2*g + F*J*N - F*J*h - F*K*M + F*K*g + F*M*h - F*N*g - J*N*c + J*V_2*b - J*b*v_3 + J*c*h + K*M*c - K*V_2*a + K*a*v_3 - K*c*g - M*V_1*b + M*b*v_3 - M*c*h + N*V_1*a - N*a*v_3 + N*c*g - V_1*a*h + V_1*b*g + V_2*a*h - V_2*b*g)
        # mu =   (-(a - g)*(E*V_2 - E*v_3 - F*N + F*h + N*c - V_2*b + b*v_3 - c*h) + (b - h)*(D*V_2 - D*v_3 - F*M + F*g + M*c - V_2*a + a*v_3 - c*g) - (c - v_3)*(D*N - D*h - E*M + E*g + M*b - N*a + a*h - b*g))/alpha
        # omega = ((a - g)*(E*V_1 - E*v_3 - F*K + F*h + K*c - V_1*b + b*v_3 - c*h) - (b - h)*(D*V_1 - D*v_3 - F*J + F*g + J*c - V_1*a + a*v_3 - c*g) + (c - v_3)*(D*K - D*h - E*J + E*g + J*b - K*a + a*h - b*g))/alpha

        # Simplified by https://www.desmos.com/calculator/rqnre9cbwr
        # a_minus_g_over_alpha = (a - g) / alpha
        # b_minus_h_over_alpha = (b - h) / alpha
        # c_minus_v_3_over_alpha = (c - v_3) / alpha

        a_minus_g_over_alpha = (a - g) * one_over_alpha
        b_minus_h_over_alpha = (b - h) * one_over_alpha
        c_minus_v_3_over_alpha = (c - v_3) * one_over_alpha

        b_minus_E = b - E
        F_minus_c = F - c
        a_minus_D = a - D

        # part_one = a_minus_g_over_alpha * (v_3 * b_minus_E + h * F_minus_c)
        # part_two = b_minus_h_over_alpha * (v_3 * a_minus_D + g * F_minus_c)
        # part_three = c_minus_v_3_over_alpha * (h * a_minus_D - g * b_minus_E)
        #
        # mu    = - part_one + a_minus_g_over_alpha * (V_2 * b_minus_E + N * F_minus_c) + part_two - b_minus_h_over_alpha * (V_2 * a_minus_D + M * F_minus_c) - part_three - c_minus_v_3_over_alpha * (-N * a_minus_D + M * b_minus_E)
        # omega =   part_one - a_minus_g_over_alpha * (V_1 * b_minus_E + K * F_minus_c) - part_two + b_minus_h_over_alpha * (V_1 * a_minus_D + J * F_minus_c) + part_three + c_minus_v_3_over_alpha * (-K * a_minus_D + J * b_minus_E)

        # mu    =  shared + a_minus_g_over_alpha * (V_2 * b_minus_E + N * F_minus_c) - b_minus_h_over_alpha * (V_2 * a_minus_D + M * F_minus_c) - c_minus_v_3_over_alpha * (-N * a_minus_D + M * b_minus_E)
        # omega = -shared - a_minus_g_over_alpha * (V_1 * b_minus_E + K * F_minus_c) + b_minus_h_over_alpha * (V_1 * a_minus_D + J * F_minus_c) + c_minus_v_3_over_alpha * (-K * a_minus_D + J * b_minus_E)

      # mu    =  shared + a_minus_g_over_alpha * V_2 * b_minus_E + a_minus_g_over_alpha * N * F_minus_c - b_minus_h_over_alpha * V_2 * a_minus_D - b_minus_h_over_alpha * M * F_minus_c + c_minus_v_3_over_alpha * N * a_minus_D - c_minus_v_3_over_alpha * M * b_minus_E
      # omega = -shared - a_minus_g_over_alpha * V_1 * b_minus_E - a_minus_g_over_alpha * K * F_minus_c + b_minus_h_over_alpha * V_1 * a_minus_D + b_minus_h_over_alpha * J * F_minus_c - c_minus_v_3_over_alpha * K * a_minus_D + c_minus_v_3_over_alpha * J * b_minus_E

        a_minus_g_over_alpha_times_b_minus_E = a_minus_g_over_alpha * b_minus_E
        a_minus_g_over_alpha_times_F_minus_c = a_minus_g_over_alpha * F_minus_c

        b_minus_h_over_alpha_times_a_minus_D = b_minus_h_over_alpha * a_minus_D
        b_minus_h_over_alpha_times_F_minus_c = b_minus_h_over_alpha * F_minus_c

        c_minus_v_3_over_alpha_times_a_minus_D = c_minus_v_3_over_alpha * a_minus_D
        c_minus_v_3_over_alpha_times_b_minus_E = c_minus_v_3_over_alpha * b_minus_E

        # shared = -a_minus_g_over_alpha * (v_3 * b_minus_E + h * F_minus_c) + b_minus_h_over_alpha * (v_3 * a_minus_D + g * F_minus_c) - c_minus_v_3_over_alpha * (h * a_minus_D - g * b_minus_E)
        shared =        - a_minus_g_over_alpha_times_b_minus_E * v_3 - a_minus_g_over_alpha_times_F_minus_c * h + b_minus_h_over_alpha_times_a_minus_D * v_3 + b_minus_h_over_alpha_times_F_minus_c * g - c_minus_v_3_over_alpha_times_a_minus_D * h + c_minus_v_3_over_alpha_times_b_minus_E * g

        mu    =  shared + a_minus_g_over_alpha_times_b_minus_E * V_2 + a_minus_g_over_alpha_times_F_minus_c * N - b_minus_h_over_alpha_times_a_minus_D * V_2 - b_minus_h_over_alpha_times_F_minus_c * M + c_minus_v_3_over_alpha_times_a_minus_D * N - c_minus_v_3_over_alpha_times_b_minus_E * M
        omega = -shared - a_minus_g_over_alpha_times_b_minus_E * V_1 - a_minus_g_over_alpha_times_F_minus_c * K + b_minus_h_over_alpha_times_a_minus_D * V_1 + b_minus_h_over_alpha_times_F_minus_c * J - c_minus_v_3_over_alpha_times_a_minus_D * K + c_minus_v_3_over_alpha_times_b_minus_E * J

        return mu * camera.width, omega * camera.height

    def render(self,
               camera: Camera
               ) -> None:
        # try:
        camera.draw.point(self.get_2d_pos(camera), fill=self.colour)
        # except IndexError:
        #     # Offscreen; just ignore it
        #     pass


class Vertex(Drawable):
    """A class for a vertex in 3D space"""
    first_point: Point
    second_point: Point
    colour: PillowColour

    def __init__(self,
                 first_point: Point,
                 second_point: Point,
                 colour: PillowColour
                 ) -> None:
        """

        :param first_point: The start of the Vertex
        :param second_point: The end of the Vertex
        """
        self.first_point = first_point
        self.second_point = second_point
        self.colour = colour
        super().__init__()

    def render(self,
               camera: Camera
               ) -> None:
        camera.draw.line(
            [self.first_point.get_2d_pos(camera), self.second_point.get_2d_pos(camera)],
            fill=self.colour
        )

    @cached_property
    def points(self) -> set[Point]:
        return {self.first_point, self.second_point}


# noinspection overloads
class Face(Drawable):
    """A class for a face in 3D space"""
    points: list[Point]
    fill_colour: PillowColour
    edge_colour: PillowColour

    @overload
    def __init__(self,
                 points: list[Point],
                 colour: PillowColour
                 ) -> None:
        """

        :param points: The points that form the Face. Points which are adjacent in the provided Sequence share a vertex,
                       as are the first and last Point
        :param colour: The colour of the Face
        """

    @overload
    def __init__(self,
                 points: list[Point],
                 fill_colour: PillowColour,
                 edge_colour: PillowColour
                 ) -> None:
        """

        :param points: The points that form the Face. Points which are adjacent in the provided Sequence share a vertex,
                       as are the first and last Point
        :param fill_colour: The colour of the Face's fill
        :param edge_colour: The colour of the Face's edge
        """

    def __init__(self,
                 points: list[Point],
                 entire_colour_or_fill_colour: PillowColour,
                 edge_colour: PillowColour | None = None
                 ) -> None:
        self.points = points
        if edge_colour is None:
            # entire_colour_or_fill_colour is colour
            self.edge_colour = self.fill_colour = entire_colour_or_fill_colour
        else:
            # entire_colour_or_fill_colour is fill_colour
            self.fill_colour = entire_colour_or_fill_colour
            self.edge_colour = edge_colour
        super().__init__()

    @cached_property
    def vertices(self) -> set[Vertex]:
        result = set()
        for point, next_point in zip(self.points, self.points[1:]):
            result.add(Vertex(point, next_point, self.edge_colour))
        result.add(Vertex(self.points[-1], self.points[0], self.edge_colour))
        return result

    def render(self,
               camera: Camera
               ) -> None:
        camera.draw.polygon([x.get_2d_pos(camera) for x in self.points], fill=self.fill_colour, outline=self.edge_colour)


class Shape(Drawable):
    """A class for a shape in 3D space"""
    faces: list[Face]

    def __init__(self,
                 faces: list[Face]
                 ) -> None:
        """

        :param faces: The faces that make up the Shape
        """
        self.faces = faces
        super().__init__()

    @cached_property
    def vertices(self) -> set[Vertex]:
        return {*face.vertices for face in self.faces}

    @cached_property
    def points(self) -> set[Point]:
        return {*face.points for face in self.faces}

    def render(self,
               camera: Camera
               ) -> None:
        for face in self.faces:
            face.render(camera)


if __name__ == "__main__":
    dimensions = (1000, 1000)
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    video = cv2.VideoWriter("../Output/test.mp4",fourcc, 2, dimensions)
    cam = Camera(PositionVector(0, 0, 0), 180, *dimensions)
    for frame, y in enumerate(range(-10, 10 + 1)):
        centre = PositionVector(3, y, 0)
        points = [Point(centre + PositionVector(-1, delta_j, delta_k), colour="black") for delta_j, delta_k in [(-1, -1), (-1, 1), (1, 1), (1, -1)]]
        face1 = Face(points, "grey", "black")
        points = [Point(centre + PositionVector(+1, delta_j, delta_k), colour="black") for delta_j, delta_k in [(-1, -1), (-1, 1), (1, 1), (1, -1)]]
        face2 = Face(points, "grey", "black")
        shape = Shape([face1, face2])

        world = World([shape])

        im = cam.render(world)
        im.save(f"../Output/Frame {frame:>02}.png")
        video.write(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR))

