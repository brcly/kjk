"""Export an evaluated Blender collection to KJK room assembly data."""
import sys
from pathlib import Path

import bpy
import numpy as np


def sample_panels(mesh, corners, triangles, station=False, spacing=None, tapers=False):
    """Add interior samples to large planar quads for KJK's per-vertex light bake.
    Only parallelograms are sampled, unless `tapers` adds the other flat quads."""
    regular = []
    panels = set()
    for tri in triangles:
        face = mesh.polygons[tri.polygon_index]
        if face.loop_total != 4 or face.area < .009:
            regular.append(tri.loops[:])
            continue
        # Preserve Blender triangulation on curved or skewed faces.
        a, b, c, d = corners[list(face.loop_indices)]
        flat = tapers and abs(np.dot(np.cross((b-a)[:3], (c-a)[:3]), (d-a)[:3])) < 1e-6
        if np.linalg.norm((a+c-b-d)[:3]) > .00001 and not flat:
            regular.append(tri.loops[:])
            continue
        panels.add(face.index)
    if regular:
        yield corners[regular]
    for index in sorted(panels):
        a, b, c, d = corners[list(mesh.polygons[index].loop_indices)]
        # Faceplates carry very small contact shadows. Hidden backs, narrow
        # bevels and light housings can use a coarser grid.
        step = .125
        if spacing is not None:
            step = spacing
        elif station and mesh.polygons[index].area > .06:
            step = .04
        elif a[4] > .5 and mesh.polygons[index].area > .06:
            step = .04 if min(a[1], b[1], c[1], d[1]) > .185 else .085
        # Opposite sides differ only on a tapered panel. Use the longer one.
        w, h = [int(np.ceil(max(np.linalg.norm(p[:3]), np.linalg.norm(q[:3]))/step - 1e-4))+1
                if flat else int(np.ceil(np.linalg.norm(p[:3])/step))+1
                for p, q in ((b-a, c-d), (d-a, c-b))]
        u = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
        v = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        grid = (a*(1-u)+b*u)*(1-v) + (d*(1-u)+c*u)*v
        normal = grid[..., 3:6]
        normal /= np.maximum(1e-8, np.linalg.norm(normal, axis=2, keepdims=True))
        i = np.arange(h*w).reshape(h, w)[:-1, :-1].reshape(-1, 1)
        yield grid.reshape(-1, 8)[i + [0, 1, w+1, 0, w+1, w]].reshape(-1, 3, 8)


def export(path, collection='Bedding', *, panel_spacing=None, tapers=False):
    # A furniture file may keep each prop in its own local scene.
    group = bpy.data.collections[collection]
    if group not in bpy.context.scene.collection.children_recursive:
        bpy.context.window.scene = next(s for s in bpy.data.scenes
                                        if group in s.collection.children_recursive)
    graph = bpy.context.evaluated_depsgraph_get()
    if collection == 'Lining':
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from cabin_layout import check_instruments
        check_instruments(group, graph)
    blocks = {}
    for obj in group.all_objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            if not mesh.uv_layers.active:
                raise ValueError(f'Missing UVs on {obj.name}')
            uv = mesh.uv_layers.active.data
            transform = evaluated.matrix_world
            basis = transform.to_3x3()
            normal = basis.inverted().transposed()
            mirrored = basis.determinant() < 0
            # Keep attributes per corner, including UV seams and split normals.
            corners = np.array([
                (*(transform @ mesh.vertices[loop.vertex_index].co),
                 *(normal @ mesh.corner_normals[loop.index].vector).normalized(),
                 *uv[loop.index].uv)
                for loop in mesh.loops
            ], dtype=np.float32)
            groups = {}
            for tri in mesh.loop_triangles:
                groups.setdefault(tri.material_index, []).append(tri)
            for slot, tris in groups.items():
                name = evaluated.material_slots[slot].material.name
                if panel_spacing is not None or collection in ('Headwall', 'Stations'):
                    faces = np.concatenate(list(sample_panels(
                        mesh, corners, tris, collection == 'Stations', panel_spacing, tapers)))
                else:
                    faces = corners[[tri.loops[:] for tri in tris]]
                blocks.setdefault(name, []).append(faces[:, ::-1] if mirrored else faces)
        finally:
            evaluated.to_mesh_clear()
    if not blocks:
        raise ValueError(f'No renderable meshes in {collection}')
    surfaces = {name: np.concatenate(parts) for name, parts in blocks.items()}
    if collection in ('Collar', 'PassageCabinSeal', 'PassageJunctionSeal', 'PassageBulkhead', 'PassageTransferSeal',
                      'BridgeJamb', 'PodSeal'):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from cabin_layout import check_hatch_lenses
        check_hatch_lenses(collection, surfaces)
    if collection in ('CommandWings', 'CommandGallery'):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from bridge_roof import check_chart_lights, check_headers
        if collection == 'CommandWings':
            check_headers(surfaces)
        else:
            check_chart_lights(surfaces)
    if collection in ('CommandCheek', 'GalleryCheek'):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from bridge_aperture import check_arch_lights
        check_arch_lights(collection, surfaces)
    if collection in ('WatchFlight', 'WatchWings', 'WatchGallery'):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from bridge_aperture import check_desk_lamps, check_pilot_lights
        check_desk_lamps(collection, surfaces)
        if collection == 'WatchFlight':
            check_pilot_lights(surfaces)
    if collection in ('CommandWing', 'CommandBank', 'CommandBow'):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from bridge_aperture import check_reveal
        check_reveal(collection, surfaces)
    with path.open('wb') as stream:
        np.savez_compressed(stream, **surfaces)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    export(Path(args[0]), *args[1:])
