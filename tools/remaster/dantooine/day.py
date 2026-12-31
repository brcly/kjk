"""Writes the moments that an area's light is baked for (`kjk detail-bake --day`).

  day.py <sky file> <day.toml>

A sky file without a [day] has one moment, its own sun. With a [day] the sun and the moon are baked at the
hours below. Between two of them the game mixes their light."""
import math, sys, tomllib

SUN = 6.2, 8.5, 12.0, 15.4, 17.06, 18.1
MOON = 20.5, 1.5


def turned(toward, pole, hours):
    """`toward` after the sky has turned for `hours`, as `Day::turned` in the engine works it out."""
    length = math.hypot(*pole); k = [part / length for part in pole]; v = [part / math.hypot(*toward) for part in toward]
    angle = -hours / 24 * math.tau; c, s = math.cos(angle), math.sin(angle); along = sum(a * b for a, b in zip(v, k))
    cross = k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]
    return [round(v[i] * c + cross[i] * s + k[i] * along * (1 - c), 5) for i in range(3)]


def moments(sky):
    day = sky.get('day')
    if not day:
        return [('now', [(sun['toward'], sun['colour']) for sun in sky['sun']])]
    sun, made = sky['sun'][0], []
    for hour in SUN:
        made.append((f'sun-{round(hour * 100):04}', [(turned(sun['toward'], day['pole'], hour - day['drawn_at']), sun['colour'])]))
    if moon := day.get('moon'):
        body = sky['body'][moon.get('body', 1) - 1]
        for hour in MOON:
            made.append((f'moon-{round(hour * 100):04}', [(turned(body['toward'], day['pole'], hour - day['drawn_at']), moon['colour'])]))
    return made


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as file:
        made = moments(tomllib.load(file))
    with open(sys.argv[2], 'w') as out:
        for name, suns in made:
            out.write(f'[[moment]]\nname = "{name}"\n' + ''.join(f'[[moment.sun]]\ntoward = {list(way)}\ncolour = {colour}\n' for way, colour in suns))
