# Required checks

Do every check in this list before you call a room or an area finished. Write down the result of each check. If a check was not done, write "not checked" and the reason. Never leave it out of the report.

Run the game with `--headless`, so that no window opens on the user's desktop. Run only one game at a time.

## Holes and gaps

The user looks for holes, see-through gaps and unnatural black areas. Find them first.

- Send rays from the player's height in all directions, in every room, through the original's meshes and through the new ones. The new room must be closed wherever the original is closed.
- Look at every new object from below, from above, from behind and along its surface.
- Look at every join between a new part and an original part, and at the border between two rooms.
- Check that every black area is a real shadow or a real opening. Missing faces, faces that point the wrong way and a bake without light also look black.

## Pictures before and after

- Take each picture twice, with the same camera, lens, size and graphics settings. The first shows the original and the second shows the remaster. The original always comes first or stands on the left.
- Take the pictures from the player's camera height. Add a view in the opposite direction and a close view along the surface.
- Run `tools/remaster/loaded.sh`. It must name every room that you changed and no file that is left out. If the game leaves out a room file, the picture shows the original room.
- Look at every picture yourself. A clean log does not mean that the room looks right.
- Compare the result with the [quality standard](quality-standard.md).

These commands take the same picture of the original and of the remaster. The profile loads the mod.

```sh
tools/remaster/shoot.sh end_m01aa original '15.36 18.29 .23 89 1 65'
tools/remaster/shoot.sh end_m01aa /path/to/profile.toml '15.36 18.29 .23 89 1 65'
```

Take every picture of the original in Classic lighting. Only Classic lighting uses the light textures of the game. In the other modes an unchanged room is often flat and white, and colours that match it are wrong. `shoot.sh` does this by itself for `original`.

The six camera numbers are x, y, z, the direction, the tilt and the width of the view. Write the cameras of each place into its brief in `docs/remaster/`, and use the same cameras for the whole job.

## Graphics settings

Look at the same views with each of these settings.

- Enhanced lighting with ray tracing.
- Enhanced Lightmaps (`LIGHTING=baked`).
- Enhanced lighting without ray tracing (`KJK_PREVIEW_RT=off`).
- Classic lighting. It must show the original room.
- The user's own settings, with FSR or DLSS if they use it.

`KJK_AA=off` also turns ray tracing off. Remember this when you compare two pictures.

## Dark places

- A cave, a crypt or an unlit corridor must have really dark areas and strong shadows. A dark place that is grey everywhere looks old.
- The player must still see the way out, enemies and objects that can be used.
- Compare the darkest and brightest areas with the original's.

## Moving parts

- Open and close every door, footlocker, locker and hatch in the running game. Do this from both sides of a door.
- The movable part must be the only thing that moves. The room behind it must be closed.
- Check that the player can still use the object and that its contents can be taken.
- Every movable part keeps the original's node, name and animation.

## Movement

- Walk through the room in both directions with the normal camera. Stop, wait and turn around.
- Look for flicker, for edges that crawl, for detail that appears suddenly and for shadows that jump.
- Check conversations that take place in the room, because their cameras stand elsewhere.

## Frame time

- Measure at least three places in the area. One of them must be the place with the most detail in view.
- Let the picture settle for 200 frames. Then measure 400 frames without taking pictures. Set `KJK_GPU_TIMES=1`.
- Measure the original in the same places.
- The target is an average of 16.7 milliseconds with no hitches at 1600 by 900 on the user's computer. That is 60 frames per second.
- Write down the graphics time as well. A game that is held at 60 frames per second can hide a slow room.
- Write down the memory of the game and of the graphics card.

```sh
KJK_GPU_TIMES=1 python3 -B tools/remaster/preview.py target/release/kjk --profile=/path/to/profile.toml module k1 danm13 \
  --lighting enhanced --headless --size 1600x900 \
  --cmds 'camera 153 76 13.7 0 2 65; wait 200f; dump start; wait 400f; dump measure; quit'
```

## Independent review

The person or agent who built a room does not notice its faults anymore. Someone else must look at it.

1. Collect the pictures before and after, the closest trailer picture and the list of things that must survive.
2. Give them to a reviewer who has not worked on the room. Do not tell the reviewer what you think of the result.
3. Ask which game and place the pictures show. Ask for the three largest faults, with the name of the picture for each. Ask for a decision, which is keep or revise.
4. Check each fault in the game. Fix the real ones and take the pictures again.

The reviewer can be the user or a new agent that has none of your conversation. Ask the user before you start an agent. If nobody has reviewed the room, write "not reviewed" in the report.

## The report

The report to the user holds these things.

- The pictures before and after, with their full paths.
- The result of each check above.
- The largest fault that is left.
- Your decision, which is keep, revise or not verified. The user's decision counts more than yours.
