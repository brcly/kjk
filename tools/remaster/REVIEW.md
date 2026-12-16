# Endar Spire gameplay review · crew quarters

**Decision** — Keep the cabin as the visual reference for Republic interiors. The static workflow is ready for a second authoring trial. Campaign-scale performance and interaction sign-off remain open.

## Gameplay findings

| View | What held up | Follow-up |
| --- | --- | --- |
| Scripted wake-up | The paired bunks, rib rhythm and backlit instrument wall remain recognizable. At the face close-up the head rests against the pillow. | Review the full sit-up and foot contact with other body sizes. |
| Bunk aisle | The player reaches the centre console between the two raised beds. Bedding, metal and luminous diffusers remain distinct while approaching. | Watch the player's silhouette against the pale slats. Preserve the quiet floor around the actor. |
| Footlocker | The low box remains in the original approach path. The player can reach the wall side. The lower shell reads darker against the new floor. | Weakest gameplay cue. Test a restrained edge highlight or slightly brighter latch from the tutorial angle before adding any detail. |
| Watch stations | The desk light draws attention beyond the curved seats. Seats retain their outline and the path stays legible. | Check companion turns around both ends of the banquette. |
| Pressure hatch | The red sweep, round opening and paired rim lights signal the way out. No obvious new obstruction in the approach. | The filmed approach ends at the closed hatch. Verify the full sweep, interaction range and rear view separately. |

These were scripted movement inputs driving the third-person player in an isolated view. The walk fixture bypassed the area entry script to keep the opening from taking over the camera. The scripted opening used a separate view with normal entry. Stills were selected from settled poses. A repeat of the same timed inputs can give slight camera and actor timing differences. No character, UI, collision, quest or installation edits were needed for the remaster.

For reproduction use `play --stage end_m01aa --camera third --lighting enhanced --headless --size 1600x900`, a matching playable state and `--at` from the table. Use `--moves '2s;2.4s w walk;1s;1.8s s walk;3s'` with the forward duration below, plus `--cmds 'wait 62f; film 7s walk 60fps; dump end; quit'`. The baseline comes first. The 25-second comparison trims 45 warm-up frames per shot. It has no audio.

| Shot | Starting XYZ and yaw | Forward |
| --- | --- | --- |
| Bunk aisle | `15.56,23.7,-1.27,270` | 2.4 s |
| Footlocker | `15.5,21.1,-1.27,180` | 1.6 s |
| Watch stations | `15.45,19.65,-1.27,90` | 3.5 s |
| Pressure hatch | `14.9,21.25,-1.27,0` | 2.6 s |

## Cost on one machine

K1, release launcher, Vulkan RTX 4070 Ti SUPER, Enhanced lighting, TAA, full SSR, PBR, 1920 × 1080. Separate launches without live switching. Two forward/back/strafe walks per mode, 602 measured frames per run after warm-up. Each pair uses the same inputs. The harness paced close to 60 fps. Times are milliseconds. Memory is the process footprint reported by KJK, not a VRAM measurement.

| Run | Median | p95 | p99 | Max | Hitches | Mean opaque GPU | Mean opaque draws | Footprint MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original off 1 | 16.71 | 17.36 | 18.01 | 19.21 | 0 | 0.87 | 50.7 | 1,659 |
| Remaster on 1 | 16.70 | 17.38 | 18.08 | 45.29 | 1 | 2.31 | 71.5 | 3,536 |
| Original off 2 | 16.70 | 17.29 | 17.82 | 36.43 | 1 | 1.22 | 50.7 | 1,576 |
| Remaster on 2 | 16.71 | 17.31 | 18.02 | 18.80 | 0 | 2.29 | 71.5 | 3,571 |

The repeatable cost here was roughly 1.9–2.0 GB additional process memory and about 21 extra opaque draws. One hitch occurred in each mode across the two runs. No uncapped throughput, cold load, peak VRAM, live-switch memory or lower-spec result yet. The full cabin bake used 2,238,894 triangles including bake inputs, 52 materials and a roughly 197 MiB JSON manifest. Bake triangles are not drawn triangles. Profile decoded mesh copies, generated maps and residency separately. Test shared maps, lower tessellation on hidden faces, levels of detail and unloading before multiplying this budget across a module.

## Transfer and safety checks

- Rebuilding from the same exports with the shared style and importer matched the existing complete cabin output byte for byte. Regenerating the Blender collar, windows and lining with shared fittings matched positions and normals exactly. Maximum UV delta was below 0.000001.
- The second-room trial replaced one eight-triangle light strip with four placements of one new test fixture using a distinct resource prefix. It loaded alongside the cabin in one isolated K1 module. A deliberately incorrect expected count restored that strip to stock while the cabin remained remastered. This tests the pipeline only. The neighbouring hall has no finished art pass.
- The shared service port and air return also baked together from standalone Blender exports. Duplicate room, duplicate node and out-of-bounds placement checks rejected invalid inputs.
- Both uncached `endar_spire` route reruns met 55/55 goals with zero blocked. Both reported one missing script. An earlier invocation exited with code 139 after printing success. The paired reruns exited normally. Cause unconfirmed. This is a simulation check. A four-second viewer recording with both manifests loaded showed the cabin switching off, on, off and on again in one session. This exercised timed cues. A manual F10 press, full interaction travel and all quest states remain outside this check.

See [the production procedure](PRODUCTION.md) for the transfer workflow and review template.
