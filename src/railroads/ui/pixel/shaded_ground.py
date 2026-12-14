"""A pixel world's ground as the graphics card draws it (railroads.ui.pixel.ground_shader), with
what stands on it (railroads.ui.pixel.stand_shader), for any view of the world: the map in play
and the layout behind the main menu alike."""

import numpy as np
from imgui_bundle import hello_imgui, imgui

from railroads.sim.grids import FloatArray
from railroads.ui.iso_camera import IsoCamera, Vec2
from railroads.ui.pixel.gl_util import free_textures
from railroads.ui.pixel.ground_shader import (
    GroundShader,
    Screen,
    View,
    cell_info,
    screen_of,
    view_of,
)
from railroads.ui.pixel.sheet import SpriteSheet
from railroads.ui.pixel.stand_shader import StandShader
from railroads.ui.pixel.world import PixelWorld


class ShadedGround:
    def __init__(self, world: PixelWorld) -> None:
        self.world = world
        self.shader: GroundShader | None = None
        # The shaders standing what stands on the map over that ground, made with it.
        self.stand: StandShader | None = None
        self._tried = False
        # The picture of the ground last drawn and the rectangle of the screen it fills.
        self._drawn: tuple[int, Vec2, Vec2] | None = None

    def made(self) -> GroundShader | None:
        """The ground shader, made the first time it is wanted in a real window."""
        if not self._tried:
            self._tried = True
            if hello_imgui.is_using_hello_imgui():
                world = self.world
                self.shader = GroundShader.make(
                    world.projection,
                    world.tile_map.grid.shape,
                    world.ground.shading,
                    world.elevation.heights,
                )
                self.stand = StandShader.make(self.shader, SpriteSheet.load_bytes)
        return self.shader

    def draw(
        self,
        draw_list: imgui.ImDrawList,
        camera: IsoCamera,
        center: Vec2,
        top_left: Vec2,
        bottom_right: Vec2,
        colors_version: int,
    ) -> bool:
        """Draws the ground in the rectangle with the shader, if it runs here, taking up the
        cells' colours again whenever `colors_version` changes; returns whether it did."""
        shader = self.made()
        self._drawn = None
        if shader is None:
            return False
        world = self.world
        if shader.cells_version != colors_version:
            ground = world.ground
            info = cell_info(
                ground.biomes,
                world.tile_map.deposits,
                ground.hills,
                ground.mountains,
                ground.streams,
            )
            shader.set_cells(info, colors_version)
        if shader.surfaces_version != colors_version:
            shader.set_surfaces(world.ground, colors_version)
        elevation = world.elevation
        grades = elevation.grades
        if shader.bed_version != grades:
            levelled = elevation.settled_since(shader.bed_version)
            shader.set_bed(elevation.bed, grades, elevation.terraces, elevation.hills, levelled)
        view, screen = self.view(camera, center, top_left, bottom_right)
        texture = shader.picture(view, screen, blend=True)
        draw_list.add_image(imgui.ImTextureRef(texture), top_left, bottom_right)
        self._drawn = texture, top_left, bottom_right
        free_textures()
        return True

    def draw_again(self, draw_list: imgui.ImDrawList, shapes: FloatArray) -> None:
        """Draws what the ground just drawn shows within these four-sided shapes on the screen, a
        row of corners each, over what was drawn since, if the shader drew it."""
        if self._drawn is None:
            return
        texture, top_left, bottom_right = self._drawn
        shares = (shapes - top_left) / np.subtract(bottom_right, top_left)
        ref = imgui.ImTextureRef(texture)
        draw_list.push_clip_rect(top_left, bottom_right, True)
        for corners, uvs in zip(shapes.tolist(), shares.tolist(), strict=True):
            draw_list.add_image_quad(ref, *corners, *uvs)
        draw_list.pop_clip_rect()

    def view(
        self, camera: IsoCamera, center: Vec2, top_left: Vec2, bottom_right: Vec2
    ) -> tuple[View, Screen]:
        """The art pixels of the world showing in the rectangle, and where they go on screen."""
        camera_pixel = self.world.projection.to_pixels(camera.center_x, camera.center_y)
        scale = camera.pixel_scale
        origin = (
            round(center[0] - float(camera_pixel[0]) * scale),
            round(center[1] - float(camera_pixel[1]) * scale),
        )
        size = (bottom_right[0] - top_left[0], bottom_right[1] - top_left[1])
        density = max(1, round(imgui.get_io().display_framebuffer_scale.x))
        return view_of(origin, scale, top_left, size), screen_of(
            origin, scale, top_left, size, density
        )
