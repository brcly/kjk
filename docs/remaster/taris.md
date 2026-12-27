# Taris before the bombardment

**Visual research for the Endar Spire. Contains spoilers for Taris and its aftermath.** The orbital material (`tools/remaster/orbit.py` on `kotor-remaster`) applies this study to the view through the bridge windows.

From the bridge, **let the player see the daylight that so many people on Taris never see**. A pale, luminous world turns behind the cockpit. A ragged blue-green feature interrupts the light and tapers into the night. The cities appear through the atmosphere in small patches. The battle is close to the ship. The people on the world below still expect to see tomorrow.

## Whose Taris?

Use the **original KOTOR** during the Jedi Civil War, [3,956 BBY](https://www.starwars.com/news/classic-star-wars-games). The opening crawl identifies Taris as the Outer Rim world below the battle. For the view through the glass, the original bridge wins on position, value, colour and movement. Use the films to understand different scales, the city to understand the people, and other stories to fill gaps.

This is the [Legends continuity](https://www.starwars.com/news/the-legendary-star-wars-expanded-universe-turns-a-new-page). The earlier events of John Jackson Miller's comics and the retrospective passages of *The Old Republic* (SWTOR) are useful with dates attached. The [overgrown ruins and resettlement](https://www.swtor.com/info/media/trailers/returning-to-taris/) in SWTOR come roughly three centuries **after** the scene we are making.

The references below give English PC resource names and text IDs for local checks. StrategyWiki links are dialogue transcripts or scene guides. Jedipedia links reproduce SWTOR codex entries. Visual observations come from the local K1 films, game models and KJK with the remaster off. Interpretations and art choices are identified separately.

## Why a city grew here

**Trade built up the city.** A junction of hyperspace routes in the Ojoster sector brought people and wealth to Taris. The builders kept adding storeys. KOTOR's loading hints describe a century of prosperity and a capital spreading across most of the world. Better routes eventually took business elsewhere. Later [Republic histories](https://swtor.jedipedia.net/en/cdx/republic-reconstruction) liken its former prestige to Coruscant. By the game’s opening, Taris still has the scale of its boom, but the resources to maintain it are unevenly distributed. See `loadscreenhints.2da` story rows 2–3, English `dialog.tlk` 38118–38119, and the [SWTOR pre-bombardment codex](https://swtor.jedipedia.net/en/cdx/taris-pre-bombardment).

**It was a city-world with seas.** The galaxy map calls the terrain a worldwide cityscape (`planetary.2da` row 1, text 38686). [Carth](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Taris) describes a planet of towers. [Rukil](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Undercity) says they had run out of land to farm and depended on kelp and sea life. He recounts how pollution poisoned the oceans about a century earlier. Food hoarding and starvation led to revolt. Districts were lost or abandoned. The victors sent prisoners and families below. These accounts agree on the scale of development. They leave the percentage of water, its colour and the shape of any coastline open. See `tar02_carth022` 21538–21541 and `tar04_rukil` 25492–25498.

**The skyline had to work.** Later accounts identify [industrial pollution](https://swtor.jedipedia.net/en/cdx/environment-of-taris), [water and waste plants](https://swtor.jedipedia.net/en/cdx/brell-sediment), a [skyway serving a power district](https://swtor.jedipedia.net/en/cdx/tularan-marsh) and [massive plates supporting skyscrapers](https://swtor.jedipedia.net/en/cdx/sinking-city). The [Transport Station Five entry](https://swtor.jedipedia.net/en/cdx/transport-station-five) adds passenger and freight trams, scheduled speeders and a station serving the growing nonhuman population of the Lower City. Keep destinations at the ends of bridges and connect the public entrances to lifts. Allow for the weight, power and deliveries behind that frontage. None of these accounts explains the green on the globe.

**Speeders flew over the city.** In the original game, Canderous has "an air speeder nearby" for the trip to Davik's estate, and `tar_m02ab` and `tar_m02ac` play a sound named "Air Traffic". Wookieepedia names Taris among the congested worlds where [most civilian craft kept to strict lanes](https://starwars.fandom.com/wiki/Airspeeder/Legends). It also describes [swoops and airspeeders between the towers](https://starwars.fandom.com/wiki/Taris/Legends), in the Middle City. The Transport Station Five entry above says that speeders "ran on schedule". The air buses outside the apartment are our own invention. The closest match is a "Taris Jedi shuttlebus" in the vehicle list of [issue 0 of the comic](https://starwars.fandom.com/wiki/Knights_of_the_Old_Republic_0). The Sith quarantine stops ships from leaving the planet. No source found says that it stopped speeders inside the city.

**The blockade reaches the counter.** A [game guide’s world profile](https://www.gamebanshee.com/starwarskotor/worlds/taris.php) lists food and raw material imports and Tarisian ale as an export. The game shows the pressure better than the list. A woman in the Upper City notes that stranded visitors have packed a cantina (5454). A patron complains the price of a local drink has risen (23550). A card seller below cannot replenish stock (24568). Some businesses will be busy and short of supplies at the same time. Rukil is describing the loss of local food production. His account alone cannot reconstruct off-world supply.

**The frontier mattered.** Miller relates the earlier [Mandalorian threat](https://farawaypress.com/comics/starwarsknightsoftheoldrepublic/starwarsknightsoftheoldrepublic8/) to Taris's position near Mandalore and describes the gap between [Highport's reputation and street crime](https://farawaypress.com/comics/starwarsknightsoftheoldrepublic/starwarsknightsoftheoldrepublic1/). The trade decline, civil war, Mandalorian conflict and Sith occupation are different events. The lack of maintenance was already old when the Spire arrived.

## What happens here

The [Endar Spire](https://swtor.jedipedia.net/en/cdx/endar-spire) carries Bastila. Her Battle Meditation can influence armies. Trask reports an ambush and Carth suspects the Sith knew she was aboard. After the escape, the blockade and martial law turn a city of billions into a search area. Only later, when the search is taking too long, [Malak orders the bombardment](https://swtor.jedipedia.net/en/cdx/malaks-attack) to prevent her escape. Check `end_trask01` 10313, 10317, `tar02_carth022` 21507, 21511–21512, 21520, 21524, and `STUNT_03a/m40ab_c01` 35603–35604. The camera on the Spire precedes the order. Leave the civilian world intact.

**Separate the three views of the world.** KOTOR’s planetary journal (`global.jrl` 32971–32973) distinguishes the inhabited, unequal city under quarantine from the dust and rubble left after the bombardment. The surviving foundations and wet, overgrown ruins we visit in [SWTOR](https://www.swtor.com/holonet/planets/taris) are a third stage. The soft layer in the opening film predates those impacts. Its appearance is a good reference for haze. Its composition is unknown.

**Reading of the level design.** Players first see one luminous disc, then have to negotiate access to every layer of it. The search for the pods takes them past guarded lifts (`tar02_sithguard` 22075–22083, journal 33035). [Gadon's bargain](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Hidden_Bek_Base) sends them through the sewers for a stolen part and back up to race for Bastila's freedom. The blockade makes [Davik's ship](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Davik%27s_Estate) a way out. The later attack destroys a place where the player now knows individual people. [Juhani](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Juhani) remembers discrimination and still grieves for home. This is an interpretation of what the sequence achieves. [Casey Hudson](https://gizmodo.com/star-wars-knights-old-republic-bioware-interview-20th-1850633925) describes the creative freedom to put whole worlds at risk. He does not give a geographic key to the artwork.

## A visual section through the city

| Original K1 location | What to carry forward |
| --- | --- |
| Upper City North and South · `tar_m02ab`, `tar_m02ac` | Follow the rounded, split crowns and bands of small windows in the escape film. Dusky apricot light catches lavender-grey cladding. Cool shadows separate overlapping towers. Leave long views and clear paths between districts. |
| Hideout and South Apartments · `tar_m02af`, `tar_m02aa` | Carth and Kadir identify an abandoned flat (21505–21506, 21676–21677). [Larrim](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/South_Apartments) describes a whole aging block and restrictions on nonhuman tenants (35813–35818). Preserve the grace of the original building. Show the difference between neglect in an empty unit and improvised upkeep in a lived-in one. |
| Lower City · `tar_m03aa`, `tar_m03ae`, `tar_m11aa` | The underside of a transport network. Gang boundaries, workshops and civilian routines share the same space. A resident misses a family visit (24011), a trader cannot restock (24568), and Gadon needs a stolen engine part (26747–26754). Keep these places usable. |
| Undercity · `tar_m04aa` | [Shaleena](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Undercity) dreams of sunlight and stars (25598). A small occupied settlement exists in the shelter of huge foundations. The rakghoul disease has been a danger for generations (`tar02_zelka021` 22390). Light belongs to gates, tended spaces and people. Distinguish an inhabited village from the dangerous area outside it. |
| Sewer works · `tar_m05aa`, `tar_m05ab` | Gendar describes two approaches (40768). Water handling, maintenance paths and old machinery explain why the passages exist. Distinguish failing pipes from intentional damage. The [Promised Land story](https://swtor.jedipedia.net/en/cdx/the-promised-ones) belongs below the city. Keep its later history out of the opening. |

### What survives the descent

The [April 2002 *Official Xbox Magazine* cover feature](https://device.report/m/b9fd6739be06f5b19aa3fe8540a5e0563e1f0cf5e244b6b6bba523676010eba5.pdf#page=14) already draws attention to the mix of domes and spires in a Taris illustration. It is a preview. The strongest test is to follow one shape in the finished game.

* At about 00:14 in `01c.bik`, dark ribs fan out from a smaller arch over the tall curved crowns. A thin line of lit windows wraps their base. Nearby structures catch warm light along one side. Distant ones lose contrast.
* Both north and south public ways reuse the fan of ribs, arched bases and horizontal lights. One view looks across open air to the next bridge. Another has the line of sight cut off by the roof beneath it. Keep those shifts of depth. A broad structural rhythm does more for recognition than scattering identical tiny windows.
* In the first low pass in `01a.bik`, many towers become a fine irregular skyline behind cloud. On the full globe from the bridge, group their value and colour into a few interruptions in the haze. At that distance a visible parade of individual spires would make the planet feel small.

The response to distance is an art choice informed by the shots. [KOTOR concept director John Gallagher](https://mobilesyrup.com/2023/07/13/star-wars-knights-of-the-old-republic-20th-anniversary-canadian-developers-interview/) discusses setting boundaries for the team’s world design. I found no statement from a developer explaining this planet’s colour or stripe.

## Reading the original shots

The English PC movies are identified by `movies.2da`. Times are approximate and start at the first frame of each file. Each angle answers a different question.

| Source | What it shows | How to use it |
| --- | --- | --- |
| `01a.bik` · Intro · 01:35–01:54 | A luminous blue-white horizon, soft warm reflection, flecks of vertical skyline emerging through streaks of pale cloud. | This is the best close orbital reference for suggesting habitation at a distance. |
| `end_m01aa` · `m01aa_07b` · `cylinder02` · `lhr_planet` | Ivory, pale yellow-green, subdued teal and a nearly black night. An irregular angular band runs a little below centre in the zero-time view and fades to a few cool glints. | Primary reference. Check the image through the moving window. The displayed face is horizontally reversed relative to the texture at zero. |
| `01c.bik` · Escape Pod · 00:01–00:03 and 00:13–00:16 | A soft cream-to-green crescent gives way to a warm, hazy skyline of curved towers. | Connect the view above to the first sight of the towers. |
| `03.bik` · The Leviathan · 00:02–00:03, `05.bik` · The Leviathan in Position · 00:12–00:14, `stuntroom40d` · `stunt_taris` | A cool rim, dark patchwork with occasional straight edges and the familiar pale day side. | Let some relief read as manufactured through haze. |
| `06a.bik` · Taris Destroyed · 00:09–00:14 and `05_1c.bik` · Escaping Taris · 00:18–00:21 | The later onslaught, including red impacts against a familiar skyline. | Useful for continuity. Save the fires for the event that causes them. |

### What the stripe means

A second K1 representation, `planet_01` with `gui_taris_1`, gives Taris a broken dark stripe even on a warmer gold map. The corresponding map models for Tatooine and Manaan (`planet_03`, `planet_05`) look quite different. Yet the space backdrop models `m12ab_01a`, `m12ad_01a` and `m12af_01a` have very similar band shapes in different colours. Inspect the models directly with `kjk view k1 MODEL`. A resource bearing a planet's name does not establish which scenes shipped with it visible.

**How closely the backgrounds match.** This goes beyond all three bodies being round. I compared a patch across the band well inside the lit hemisphere, avoiding silhouettes and stars. Fine variations in `lsp_planettari01` correlate at 0.91 with `lsp_planettat01` and 0.89 with `lsp_planetman01`. Moving the comparison patch sideways by six pixels drops both correlations below 0.02. Dantooine (`lsp_planetdant01`) scores about 0.02 at the original coordinates. This supports shared art in the space backgrounds. It says nothing about shared geology.

To repeat the measurement on the original 512 × 512 textures decoded upright, take x = 96–207, y = 224–311 inclusive with the origin at the top left. Average the three RGB channels per pixel. Take signed differences between adjacent pixels along each axis, then concatenate the two sets. Compute Pearson correlation between the resulting sequences. For the shift control, use x = 96–201 on Taris and 102–207 on the other world. Use the map models as a separate visual check.

**Treat the shape as a recognition cue.** An [archived fan explanation](https://wikipedia.classicistranieri.com/en/articles/l/i/s/List_of_Star_Wars_planets_%28T-V%29_b9a6.html) suggests an ocean. KOTOR gives us firm evidence of seas, but no geographic key tying one to the stripe. I found no primary source identifying the band as an ocean, trench, city belt, pollution front or battle scar. Showing some broken rectilinear detail through scattered cloud can suggest a built world without assigning a geographic label. The warmer map and shared backgrounds are secondary to the particular lighting of the bridge.

## Taris through the bridge windows

The first pass assumed that the blue-green feature was water and lit its edges like a coastline. That moved the strongest area of colour above the middle of the disc and covered the dark side in gold lights. At the pilot's seat this also changed the part of the world visible above the amber consoles.

The new material (`tools/remaster/orbit.py` on `kotor-remaster`) places the mark below centre. A narrow trail of cool glints disappears into shadow. On the day side, a broken front of high cloud partly hides pale, stepped districts. The city and the band have separate shapes. The band can reveal some districts without dictating the layout of the whole city.

* Districts (`tools/remaster/orbit.py` on `kotor-remaster`) use local alignments, terraces and links between centres. They stand for changes in the light across many blocks. The projection compresses them at the horizon.
* Clouds (`tools/remaster/orbit.py` on `kotor-remaster`) stretch into thin, curved fronts. A slight offset between the cloud and its shadow gives a sense of altitude. Both layers turn with the planet.
* The bake flattens these layers into the existing 2048 × 2048 RGB `orb_taris.tga`. Only `m01aa_07b` in `end_m01aa` binds it, in place of `lhr_planet`. The original animated model still carries the planet and the battle. There is no new shader, draw or runtime texture slot.

### Repeat the comparison

Use the exterior camera at the end of this page with both launches at 1600 × 900, enhanced lighting, TAA, PBR and full SSR. Coordinates below are zero-based, with the top left as the origin and the far edges excluded. The samples are means of the rendered RGB values. These help diagnose large shifts in colour and placement. Judge the result through the glass.

| Check at 0 s | Original OFF | Remaster ON |
| --- | --- | --- |
| Daylight, (880, 210) to (960, 290) | `#DCDACE` | `#DCDACD` |
| Haze, (850, 310) to (940, 410) | `#CBD5B8` | `#CCD4B6` |
| Broken band, (900, 520) to (1050, 565) | `#5F9196` | `#5A8B94` |
| Night, (565, 315) to (685, 595) | `#010302` | `#000101` |
| Strongest blue relative to red | row 549 | row 535 |

For the last row, average blue minus red over columns 900–1049 in each row. Smooth with a centred 30-row box and find the peak in rows 300–589. Before this pass the peak was at 386 and the daylight patch averaged `#767F76`. Lighting affects this measurement. For example, the original peak under classic lighting was at 528.

### Art checks

1. **Match the large shapes first.** Preserve the disc's projected centre, diameter, soft fall into shadow, bright area, blue-green band and the way its narrow end trails into darkness. Keep the ship's existing motion. Check with the image reduced until surface texture disappears.
2. **Use detail to explain depth.** Let pale cloud veil some small, irregular groups of built forms. Keep atmospheric softness between the eye and the city. The original suggests scale with long quiet areas beside dense ones. Avoid global grids, readable towers on the full disc, hard neon edges and a second light source across the night.
3. **Protect the shot.** From the crew's seats, the amber consoles and moving battle need to remain legible. Keep the sky, battle timing, cockpit, characters and UI fixed while reviewing the planet. Evaluate the private `orb_taris` finish independently. Keep original game assets out of the deliverable.
4. **Validate in motion.** Use the orbital review (`tools/remaster/reviews/orbit.toml` on `kotor-remaster`) and ship workflow (`tools/remaster/SHIP.md` on `kotor-remaster`). Compare original OFF first, then remaster ON at the same camera, lighting, resolution and frozen time. Check pilot at 0 s, outlook at 2.5 s, limb at 7 s and bow at 32 s. Resume motion with `anim run`, check fighters crossing the limb, then toggle in place. A texture preview alone cannot sign this off.

For an unobstructed diagnostic in `end_m01aa`, use `anim 0; camera 34.12 172 1.19 101 0 70`. This view is outside the hull. Keep it separate from the pilot's view. For matched motion, set the camera, let it settle at `anim 0`, then use `record orbit 0 4.5 60` in each launch. Simply resuming the clock after loading can leave the two flybys out of sync.

The review covered twelve matched positions or times at 900p under both lighting modes and again at 2160p with enhanced lighting. The moving comparison covers the bridge, the forward pane and the exterior. The scripted live switches used KJK's film clock. A separate third-person check on the bridge confirmed that only one graphics layer was visible at a time.

### Cost on the bridge

Four fresh launches per configuration, 1920 × 1080, RTX 4070 Ti SUPER, Vulkan, enhanced lighting, PBR, full SSR and TAA. Use the [walking test](../../tools/remaster/walk.py) in third person at `32.94,151.95,0,90` in `end_m01aa`, with live toggling disabled. Wait 153 frames before the 600-frame measurement. The input starts with 1.6 seconds idle followed by walking forward, back, left and right for 1.6 seconds each, repeated twice.

| Environment | Frame p95 ms | Frame p99 ms | Opaque draws, mean | Opaque GPU ms, mean | Process MiB | GPU MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Original OFF | 17.95–18.18 | 18.60–19.14 | 79.4 | 1.42–1.73 | 1619–1649 | 815–817 |
| Remaster ON | 17.86–18.08 | 18.45–19.24 | 120.5–120.9 | 2.42–3.13 | 3174–3644 | 1511–1577 |

Ranges cover the four launches. GPU memory uses the median of seven late per-process samples. No measured frame exceeded 33.4 ms. These figures include the entire room. With the previous planet and the rest of the remaster active, mean opaque draws were 120.5–120.7 and GPU memory was 1509–1575 MiB. The revised pack changes one texture of equal size. The frame cap, small differences in the walking paths and a single GPU limit conclusions about performance elsewhere.
