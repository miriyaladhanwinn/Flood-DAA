"""Vector labels via the Cairo library that Manim uses. No TeX required."""
import cairo
import numpy as np
from manim import VMobject


def label(text, x, y, size, color, bold=True, align="center", width=13.1):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)
    ctx = cairo.Context(surface)
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(100)
    ctx.move_to(0, 0)
    ctx.text_path(str(text))
    points = []
    for kind, args in ctx.copy_path():
        xy = [np.array([u, -v, 0.0]) for u, v in zip(args[::2], args[1::2])]
        if kind == 0:
            first = prev = xy[0]
        elif kind == 2:
            points.extend([prev] + xy)
            prev = xy[-1]
        else:
            end = xy[0] if kind == 1 else first
            points.extend([prev, prev, end, end])
            prev = end
    out = VMobject(stroke_width=0, fill_color=color, fill_opacity=1)
    out.set_points(np.array(points) * (size / 100))
    if out.width > width:
        out.scale_to_fit_width(width)
    return out.move_to([x + (out.width/2 if align == "left" else 0), y, 0])
