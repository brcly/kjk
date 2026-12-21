"""Authoring helper for whole stationary mesh replacements, in room-local metres."""

import json


class Job:
    def __init__(
        self,
        survey,
        module,
        room,
        prefix,
        cuts,
        low,
        high,
        probe,
        fill,
        *,
        style='republic',
        light_profile=None,
        beacon=None,
    ):
        module_data = json.loads(survey.read_bytes())['facts']['room_survey']
        if module_data['module'] != module:
            raise ValueError(f'Expected {module}')
        matches = [r for r in module_data['rooms'] if r['room'] == room]
        if len(matches) != 1:
            raise ValueError(f'Expected one {room} in the survey')
        model = matches[0]
        self.config = dict(
            module=module,
            room=room,
            origin=model['position'],
            prefix=prefix,
            style=style,
            service_wear=True,
            low=low,
            high=high,
            probe=probe,
            fill=fill,
        )
        if light_profile is not None:
            self.config['light_profile'] = light_profile
        self.cuts = {}
        for name in cuts:
            matches = [m for m in model['meshes'] if m['node'] == name]
            if len(matches) != 1 or not matches[0]['static_candidate'] or name in self.cuts:
                raise ValueError(f'Expected one stationary mesh {name} in {room}')
            mesh = matches[0]
            if any(
                a < x or b > y for a, b, x, y in zip(mesh['low'], mesh['high'], low, high, strict=True)
            ):
                raise ValueError(f'Cut box misses {name}')
            self.cuts[name] = mesh['triangles']
        self.beacon = beacon
        self.clearance = {}
        self.parts = []
        self.fixtures = []
        self.reflections = {}

    def put(self, asset, x, y, yaw=0, scale=1, z=0, *, radius=0, grade=0):
        part = dict(file=asset + '.npz', offset=[round(x, 5), round(y, 5), z], yaw=yaw)
        if scale != 1:
            part['length_scale'] = round(scale, 8)
        if radius:
            part['radius'] = radius
        if grade:
            part['grade'] = grade
        self.parts.append(part)

    def write(self, path):
        def table(stream, fields):
            for key, value in fields.items():
                print(f'{key} = {json.dumps(value, allow_nan=False)}', file=stream)

        with path.open('x') as out:
            table(out, self.config)
            if self.reflections:
                print('\n[reflections]', file=out)
                table(out, self.reflections)
            if self.beacon:
                print('\n[beacon]', file=out)
                table(out, self.beacon)
            if self.clearance:
                print('\n[clearance]', file=out)
                table(out, self.clearance)
            print('\n[cuts]', file=out)
            table(out, self.cuts)
            for item in self.fixtures:
                print('\n[[fixtures]]', file=out)
                table(out, item)
            for part in self.parts:
                print('\n[[parts]]', file=out)
                table(out, part)
