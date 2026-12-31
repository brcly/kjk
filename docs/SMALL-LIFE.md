# Small life in open areas

An open area can have seeds that drift in the wind, swarms of midges, butterflies, flocks of birds high in the sky, and insects that glow at night. The table `[small_life]` in the area's look file (`looks/<module>.toml`) turns them on. An area without the table draws none.

Everything here is drawn only for the view. The game's rules never read it. Classic lighting never shows it.

The crate `game_small_life` gives each seed, insect and butterfly a home on the ground when the area loads. The homes lie in square fields 20 metres wide. A field farther than 75 metres from the camera is hidden. The shader `small_life.wesl` works out where each one is from its home and the clock, so nothing moves on the processor.

In a picture higher than 900 pixels the glow of the insects grows with the picture, so it stays visible in 4K.

Seeds, midges and butterflies are out by day. The glowing insects come out as night falls, but not where a mood of the sky file lies over the place. An area whose sky has no day keeps the ones of its fixed hour.

## `[small_life]`

| Key | Default | What it sets |
|---|---|---|
| `ground` | none | The textures on which homes may lie, as a list of names. |
| `seeds` | 0.12 | The seeds for each square metre of that ground. |
| `midges` | 0.003 | The swarms for each square metre. |
| `butterflies` | 0.012 | The butterflies for each square metre. |
| `glow` | 0.05 | The glowing insects for each square metre. |
| `flocks` | 2 | The flocks of birds over the whole area, from 0 to 12. Each has 26 birds. |
| `leaves` | 0 | The dead leaves for each square metre, up to 8. They blow only where a mood of the sky file lies over the place. |
| `seed_colour`, `midge_colour`, `wing_colour`, `wing_colour_2`, `glow_colour`, `leaf_colour` | see the code | The colours, three linear numbers from 0 to 1. |
| `glow_strength` | 1 | How bright the glow is. |

## Limits

The small life takes the light of the suns and of the sky at the area's hour. It does not know whether it stands in the shade. The butterflies therefore take a middle light that suits both.

`KJK_SMALL_LIFE=off` hides it, so a benchmark can measure what it costs. At 2560×1440 on an RTX 4070 Ti SUPER it costs about 0.6 ms in the Matale grounds.
