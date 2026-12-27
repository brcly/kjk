# The quality standard

The benchmark is the announcement trailer of the KOTOR Remake from December 2026. A finished place should look as if it could stand next to that trailer. The original game still decides what the place is. The trailer only decides how well it is made.

The kjk team's own Tatooine remaster is the second benchmark. The user named it on 27 December 2026 as the quality that this project wants. It is made with the same engine and the same method, so it shows what a remaster mod can reach.

## Where the pictures are

The trailer is on Saber Interactive's channel at https://www.youtube.com/watch?v=hSjKQdxYSFI. It says that all footage was captured in the engine from a build that is still in progress.

The pictures are stored in `context/remaster/benchmark/frames/` on the computer where the remaster is made. Git ignores that folder, because the pictures belong to someone else. If the folder is missing, take the pictures again at the times below, or ask the user for them.

| Picture | Time in seconds | What it is a benchmark for |
| --- | --- | --- |
| `enclave-front.jpg` | 79.6 | A stone building outdoors in low sunlight |
| `enclave-courtyard.jpg` | 57.4 | A courtyard with a large tree, climbing plants and shafts of sunlight |
| `grassland.jpg` | 65.4 | Grass, distant trees and haze |
| `grove.jpg` | 82.7 | A dark place with one strong colour |
| `council-dark.jpg` | 47.2 | A dark room that can still be read |
| `council-meditation.jpg` | 69.1 | A polished floor and soft light from above |
| `tatooine-arch.jpg` | 99.3 | Rock, sand and dust in hard sunlight |
| `ebon-hawk-dock.jpg` | 76.5 | A ship seen through dust |
| `endar-spire.jpg` | 25.4 | The hull of a large ship |
| `leviathan-hull.jpg` | 15.0 | Hull plates and machinery at close range |
| `ship-interior.jpg` | 37.7 | A small ship's room with warm and cool lamps |
| `corridor-sith.jpg` | 41.1 | A metal corridor with curved lamps |

Never import, trace or copy anything from these pictures. They show how much depth, light and care a place needs. They do not show which shapes or colours a place in KOTOR has. The Remake changes some designs. When the Remake and the original disagree, the original wins, unless the user asks for the Remake's version. The red fog in Juhani's grove is one such request.

The Tatooine pictures are in `context/remaster/benchmark/tatooine/` on the same computer. `sheet.jpg` shows the whole trailer, and `inside.jpg` shows five rooms. Use `inside.jpg` when you judge a room. These rooms have thick rounded beams, real grilles, shafts of light, cables and pipes, shelves with goods, strong lamps and dark corners.

Both trailers leave large parts of a room dark. In two rooms of the Remake, 26% and 36% of the picture is darker than a brightness of 0.1. In the five Tatooine rooms it is 28%, 30%, 16%, 18% and 7%. In the original crew quarters of the Endar Spire it is 4% to 6%.

## What the trailer does well

Compare each of these eight points with your own picture.

1. **Light has an order.** A few places are bright and large areas lie in soft shade. The eye finds the bright place first. The picture is not evenly lit.
2. **The air has depth.** Distant things lose contrast and take the colour of the light. Three or four layers of distance can be told apart.
3. **Plants have mass.** A tree has a full crown made of many leaves. Climbing plants hang over edges in thick bunches. Sunlight shines through single leaves.
4. **Surfaces are quiet from a distance.** Stone, paving and walls show large soft changes in tone. Small grain only appears close to the camera.
5. **Shapes are thick.** Edges are rounded, frames are deep and walls have visible thickness. Curved things look curved in their outline.
6. **Things touch the ground.** There are soft shadows where objects meet the floor. Leaves, dust and small stones collect in corners and along edges.
7. **Materials differ.** Polished stone reflects the light in soft patches. Cloth, bark, rough concrete and painted metal each answer the light in their own way.
8. **The sky belongs to the scene.** Clouds have clear shapes and take their colour from the sun. The light on the ground matches the sky.

## What a modern renderer cannot fix

Ray tracing does not make an old room look new. These faults make a place look old at any setting.

- A flat picture stands where a real shape should be.
- The outline shows straight segments where the object is round.
- One small texture repeats across a large floor or wall.
- The grain of a texture is equally strong near the camera and far away.
- Everything has the same brightness, so nothing lies in shadow.
- Leaves or grass look like separate dark specks and not like a plant.
- Objects float, or meet the floor without a shadow.

## Examples from this project

These examples are from the first version on the branch `kotor-remaster`. Its game build is `context/remaster/v1/kjk` on the computer where the remaster is made.

- **Passes.** The crew quarters of the Endar Spire. The user described the Endar Spire as a generational leap.
- **Fails.** The first version of the Crystal Cave. The user said that it seemed too bright for a dark cave and that the graphics looked very old. The light far from the crystals was about five times as strong as it is now.
- **Needs a new look.** Four Dantooine views were put next to the trailer on 27 December 2026.
  - The landing courtyard is brighter and more evenly lit than the Enclave in the trailer. Its paving, pebbles and grass have strong grain at every distance.
  - The tree in the round garden has a thin crown with separate leaves.
  - The grass is close to the trailer in colour. The land behind it has fewer layers of distance.
  - The Grove has the right colour, but its brightest parts are much darker than the trailer's. The trees do not stand out against the sky.

## How to compare

1. Choose the trailer picture that is closest in subject. Use two pictures if the place has two subjects.
2. Take a picture of your room at the height of the player's camera. Use a view that the player really sees.
3. Put both pictures side by side at the same size.
4. Go through the eight points. Write one sentence for each point about how your room compares.
5. Name the weakest point. Fix it, or tell the user why it stays.

You can also measure the share of dark, middle and bright areas in both pictures. Use the numbers only as a hint, because the two pictures never show the same view. The video is also compressed and partly out of focus, which hides fine grain.

A place passes when no point is clearly weaker than the trailer and all [checks](checks.md) are done. The user makes the final decision.
