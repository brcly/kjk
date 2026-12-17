"""Fit a single diffuser texture to the local axes of a lamp before beveling."""


def fit_lens(obj, along, across):
    # Section solids store positions relative to the part. The ends of the
    # filament should move with the sockets, independent of the room's UV grid.
    mesh = obj.data
    layer = mesh.uv_layers.active.data
    for channel, axis in enumerate((along, across)):
        values = [v.co[axis] for v in mesh.vertices]
        start = min(values)
        scale = 0.96 / (max(values) - start)
        for loop in mesh.loops:
            layer[loop.index].uv[channel] = 0.02 + (values[loop.vertex_index] - start) * scale


def ramp_light(section, path, half_width):
    """Continuous twin strips on a recessed seat following the casting's YZ contour."""

    def strip(label, mat, x, width, lo, hi, edge):
        outline = [(y, z + lo) for y, z in path] + [(y, z + hi) for y, z in reversed(path)]
        return section.profile(label, mat, outline, x - width / 2, x + width / 2, edge, across=True)

    strip('Socket', 'iron', 0, half_width * 2, -0.022, 0.017, 0.008)
    strip('Underlay', 'seal', 0, half_width * 1.79, 0.009, 0.023, 0.004)
    for sign in (-1, 1):
        strip('Rolled lip', 'rim', sign * half_width * 0.929, half_width * 0.099, 0.011, 0.036, 0.004)
        lens = strip('Lens', 'lens', sign * half_width * 0.394, half_width * 0.706, 0.019, 0.034, 0.004)
        fit_lens(lens, 1, 0)
    # An end cap covers each cut face of the extrusion.
    for i in (0, -1):
        y, z = path[i]
        section.box('End stop', 'alloy', 0, y, z + 0.013, half_width * 2 + 0.012, 0.037, 0.061, 0.006)
