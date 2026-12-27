# Endar Spire art direction

**Target** — Keep KOTOR 1's Republic vessel recognisable through its proportions, painted shapes, colour relationships, light and pace. Resolve the things the original suggested in paint and a handful of polygons. Spend as much care on the uninterrupted curve of a wall as on the hardware at its end.

Use [the lighting and detail study](REFERENCE-STUDY.md) when drawing technical lessons from other productions. Author every new asset here. The original game determines the ship's design and era.

## What the player knows

The [Command Module dialogue and sequence](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Command_Module) place the opening aboard a Republic ship under Sith attack above Taris. Trask identifies himself as the player's bunk mate on the opposite shift. The player wakes, gets equipped and learns to use the party and doors on the way to the bridge. The [Starboard Section sequence](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Starboard_Section) ends with Carth and the one remaining usable escape pod. Check the corresponding game dialogue, trigger states and cameras for the scene being authored. These guides locate events and dialogue. Resolve appearance from the game.

This is both a working ship and a tutorial. The player must distinguish a usable container from a locker face and a route forward from a sealed door. Trace the ordinary shift first, then identify what the attack interrupted. Keep quiet stretches between incidents. A damaged hatch should agree with the actual state of that hatch. A bright diagnostic beside the last pod must never suggest a second usable pod.

In a [2002 developer discussion](https://www.theforce.net/videogames/kotor_dev.asp), BioWare described the influence of the earlier comics and the films. The team had room to invent a distinct Republic. The strongest evidence of how they used that freedom is the finished room.

## Read the original image

Start in `end_m01aa`, crew quarters `m01aa_01a`. Inspect the matching off/on views in the checkout's `tools/remaster/reviews/endar-spire.toml` and `first-corridor.toml`. These names identify inspection poses. Check the wake-up sequence and actual third-person route separately.

| View | Protect in the original | Improve within those limits | Revise if |
| --- | --- | --- | --- |
| Quarters towards the bunks | Cool shadow across the broad deck, paired low bunks, stepped banks of light either side of the central column, long ceiling panels | Give the beds weight, keep the column slim and show panel returns through soft contact shadows | A luminous ceiling grid, new floor markings or bright warm fill draw attention before the bunks |
| Seating towards the instruments | Two separated blue arcs, the gap between them, dark windows, small warm instrument clusters | Compress cloth at seams, fit the base, recess glass over the original readouts | Heavy segmented shells, black edging or oversize screens compete with the blue silhouette |
| Footlocker and exit | Path along the windows, alternating dark apertures and wine-coloured structure, pale capsule hatch with an asymmetric sweep | Fit sill, seal, hatch travel and usable container at original scale | A new trim band redraws the hatch, a prop hides the approach or the wall treatment suggests another usable locker |
| First corridor and repair bay | Curved pale hull, deep burgundy band, cool horizontal lighting, window cadence and a local interruption near the droid | Inset the diffuser, follow the original seams and expose services behind a damaged section that could close again | Pipes project through an intact wall, every bay looks damaged, or a brighter fixture than the destination pulls the player off course |
| Crossing and approach | Long pale curves, dark central walking surface, narrow edge grates, intervals of light and shadow framing the encounter | Retain the relief of the original deck motifs and give the grates real depth. Let a small moving highlight describe the surface | Repeated black-edged covers impose a new pattern, or a pair of continuous reflected streaks dominates the aisle |

Treat these as view-specific observations and checks. Compare painted surfaces under the same light. A blue cast across the berth and a paler crossing can belong to the same ship. Check individual bays before extending the pattern. Preserve distinctions between the command and escape decks.

## How to use the supplied lounge and corridor concept

The useful qualities are the long curved surfaces, muted red framing against pale paint, blue upholstery, warm instruments, local light falloff, shallow seams and small highlights where parts meet. The eye reads the architecture before it picks out a fastener. Apply those qualities within the original camera and colour relationships.

The generated “bridge lounge” caption cannot establish a room's function. The paired seats in the opening quarters belong to a berth compartment. Preserve its bunks, footlocker and wake-up staging. Check the actual horizon and orbital view before placing a planet, the deck before extending a grate, and the script before adding sparks. The concept's warmer exposure is a suggestion for local illumination. Retain the cool cabin shadows.

## Example decisions before editing

- **Cabin seating.** Keep the split between the blue arcs and the bright L at each end recognisable from the bunks. At arm’s length the cushions need rolled fronts, a soft waist and compression where they meet. Check the continuous curve from the sill to the backrest against the windows in silhouette.
- **Cabin ceiling.** Count the actual recessed faces in K1’s `m01aa_01a` mesh `object54` and check their sockets in `object3258`. The camera looking along the aisle shows three. Looking up at the complete ceiling reveals four, split 1–2–1 between bays. Preserve the diagonal pair, the two instrument patterns, the empty panels above the desks and the broad bevels that catch the wall light. Their exact function is unknown.
- **Ceiling finish.** The original shows two stacked outlines, a stepped return and mottled blue-grey paint beside the middle instruments. We interpret the strongest outlines as service covers. Their actual purpose is unknown. Seat the faces 6 mm into the liner and keep the finer score lines in the paint. Check `stamp` and `etch` for grain, `lip`, `return` and `edge` for a continuous joint from opposing angles, then `along` for balance. Let the instruments read first.
- **Cabin walls.** In `reviews/quarters-walls.toml`, read the three paired windows in `port` and the four upper locker fronts in `cabinets`. Follow the narrow band beneath them in `pipes` and `opposite`. The varied widths and clusters of collars suggest small pipes. The nine runs and short cross connections are inferred. Check the two rows of shallow pressings above each locker pair in `along`. Keep the bundle continuous across the cabinet seams, recessed between slim rails, with the pressed maroon strip and pale sloping panels still distinct below. Check both ends at an angle.
- **Cabin arches.** In `reviews/quarters-arches.toml`, count the three burgundy spans from `desks` and `bunks`. The last one frames the computers in `aft`. Follow the pale waist stripes and five lit uprights down to their feet. The sixth side ends over the hatch, clear of the door. In `first`, `middle`, `last` and `glance`, check for a recessed, unlit lens with three narrow cross joints. The five longitudinal flutes are an interpretation of the source texture. Preserve the contrast between glass reflecting the cabin and lamps emitting light.
- **Lower lockers.** In `reviews/quarters-lockers.toml`, use `centre` to count four pale doors behind the freestanding chest. Use `forward`, `reverse` and `low` to see how far the doors recede beneath the waist rail, then sweep forward to the perforated ledge. The dark dividers and sheltered light should make the depth visible from the aisle. Check the different bunk vents in `bunk` and the shallower return in `other`. Preserve the space behind the chest when testing the lid.
- **Quarters deck.** In `reviews/quarters-deck.toml`, follow the faint circular pressings across the blue steel in `wake`. Keep the smaller repeat beyond the burgundy strip in `band`. At floor level the slots should read more strongly than the worn die lines. Count six pale clipped panels along the windows and keep the opposite walk plain. Check where the grating meets the locker bases and the hatch from both directions.
- **Quarters workstations.** In `reviews/quarters-stations.toml`, check `wake` and `front` for two small amber displays against the pale centre panel, with three blue chairs and a clear gap between desks. In `lights` and `lamps`, count four tubes above each counter and two below. Preserve the way the instrument cases overlap the upper banks. Follow each curved worktop into the wall in `plan` and `return`, then check the knee space from `underside`.
- **Off-watch cabin.** Use `reviews/quarters-watch.toml`. Sight along the five upright lamps in `grazing` and `reverse`. A broad painted return must stand proud of the visible glass. Keep the dark arch crowns distinct from the lit uprights. Match the bent seat back, open waist, diagonal brace and two feet of `plc_chair2` in `chair` and `pedestal`. Check both pillows, the rumpled fabric and the common controls from `bunks`, `head` and `bedside`. Preserve the narrow luminous spine and four tubes over each bed. Open the locker and pass through the door in both directions.
- **Cabin hatchway.** Check `reviews/quarters-hatch.toml` from both compartments. Look along the shut door from `reveal` and `hallside`. Each curved inner jamb has three close panes, a dark spacer above and below, and one outer pane beyond each spacer. The pale lip on the wall stays unlit. Confirm the fixed lights face across the opening and that the channel meets the sill and header. Check movement in both directions.
- **Corridor deck.** In the inspected crossing, reflected ceiling lines compete with the distant hatch. Test the lamp contribution and roughness separately at unchanged exposure. Preserve the original darker walking surface, shallow pattern and narrow grates. Check the encounter while moving and at rest. A glossy highlight should follow the viewpoint without drawing a new lane.
- **Interrupted watch.** Trask describes opposite shifts. Keep the two beds ready for use. The existing cards and headset are possible personal effects. Avoid implying the occupants have already met or played together. Remove a clue if it contradicts the introduction or suggests a false interaction.

These are review findings and proposed tests. Recheck the current build before implementation. Use the original for every comparison.

## What outside references can teach

Consult production accounts only for a specific construction problem. [BioWare's shipbuilding process](https://www.swtor.com/info/news/studio-insider-starship-creation/) suggests checking door and camera clearance at blockout. [The Mantis rebuild](https://timaustinw.artstation.com/projects/n0vqQe) illustrates reuse and refinement. [The Acolyte production interview](https://arstechnica.com/culture/2024/06/star-wars-behind-the-scenes-creating-the-unique-aesthetic-of-the-acolyte/) gives a way to think about who commissioned a vessel. Let KOTOR decide proportions, saturation, edge treatment, technology, wear and light.

## Review the crew quarters

Read the light from both ends. The slatted banks and short upright lamps should draw the eye past a quiet blue aisle. Keep the crowns of the arches unlit. Check for a pool of soft light below each berth, cooler light on the lockers and warm accents confined to the small instruments. At the exit, preserve the lit and shaded sides of the pale hatch, the maroon corners and the short cyan panes inside the passage. Look across the doorway to check where the light originates.

Let the cabin face of the hatch pick up the same cool light as the locker enamel. Keep the corridor face pale under its own fixtures. This is a deliberate lighting choice. The original colour difference alone cannot establish what caused it. Check the doorway from the aisle, at arm's length and in motion from both sides. The light should stay in the throat as the panels slide. Look for a clear amber control, depth in the burgundy paint and a darker band of deck between the berth reflections.

Start with one player observation, such as “the ceiling feels too orderly”. Use the [source and review procedure](../../skills/kjk-graphics-remaster/references/original-first.md#from-a-short-request-to-a-verified-edit) to turn it into a small set of checks. The artist collects the evidence and controls the scope. A screenshot is useful when several places fit the description.

For the ceiling, compare `along`, `plan`, then `middle`. The first view checks what the player remembers. The other two reveal occluded equipment and which way it faces. Inspect the `rib` view for depth and the two room views for visual balance. Reuse the existing review runner with the isolated game profile, a staged bundle and a fresh local output directory.

```sh
python3 tools/remaster/review.py --plan tools/remaster/reviews/quarters-ceiling.toml \
    --binary target/release/kjk --bundle "$BUNDLE" --out "$REVIEW_DIR"
```

The Blender export check covers new `Lining` exports. A previously cached `Lining.npz` bypasses it. Regenerate that collection after changing placement, shape or control details. Keep the measured locations in `cabin_layout.py` fixed while improving surface treatment.

| Camera in KJK | First read | Inspect at full size |
|---|---|---|
| `17.58 16.73 -.025 149 -11 60` | Windows and painted ribs frame the route past the footlocker | Check the blue lock plate, lid travel, grate and the aisle beside it |
| `15.56 24.81 .26 -90 -5 52` | Twin bunks flank the central column | The divider lamp and controls remain visible from both sides. Check that both light skirts meet their respective plinths |
| `15.5 20.76 -.06 0 1 56` | Offset red curve identifies the exit | The curved stripe follows the moving leaf. Check the fixed lights, door travel and threshold from both sides |
| `15.36 18.29 .23 89 1 57` | Blue seating and warm watch instruments | Blue skirts follow the cushions. The bright end panels frame the seats, with a clear path between them |
| `16.593 25.196 -.075 65.36 -73.2 40` | A game was interrupted | Legible signed cards and opposing orientations, no floating corners or surface shimmer |

Compare matched original and remaster captures with the same lighting preset. Check the toggle during movement and examine moving parts separately. The function of the controls between the beds is unknown. Preserve their layout without inventing a scripted state.

**The question for this review** — Cover the captions and ignore the props. Can someone who knows KOTOR pick this ship from the window rhythm, central column, exit and seating alone? If the answer is uncertain, revisit the large forms and light distribution before spending another pass on accessories.
