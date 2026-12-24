"""Editable, silent Manim Community Edition smoke scene. No LaTeX required."""

import json
from pathlib import Path

from manim import BLUE_D, GOLD_D, LEFT, RIGHT, UP, Circle, Dot, Line, Scene, linear


class SmokeScene(Scene):
    def construct(self):
        settings = json.loads((Path(__file__).parent / "video-config.json").read_text())
        self.camera.background_color = "#F5F2EA"
        start = LEFT * 4
        end = RIGHT * 4
        track = Line(start, end, color="#A0A8B0", stroke_width=3)
        source = Circle(radius=0.4, color=BLUE_D, stroke_width=5).move_to(start)
        target = Circle(radius=0.4, color=GOLD_D, stroke_width=5).move_to(end)
        moving = Dot(start, radius=0.16, color=BLUE_D)
        guide = Line(start + UP * 1.3, end + UP * 1.3, color="#D8D5CD", stroke_width=2)
        self.add(track, source, target, moving, guide)
        # One play spans precisely the configured duration. No extra wait or
        # title animation adds unaccounted frames; ffprobe checks the result.
        self.play(
            moving.animate.move_to(end).set_color(GOLD_D),
            run_time=settings["frames"] / settings["fps"],
            rate_func=linear,
        )

# For task scenes, edit geometry and animation here. Text can use a font
# registered from public/fonts/NotoSansSC-Regular.otf; MathTex/Tex additionally
# require a separate LaTeX installation and are not needed by this smoke.
