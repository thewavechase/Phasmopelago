# Phasmophobia Archipelago (Manual)

**An unofficial Phasmophobia APWorld for the Archipelago multiworld randomizer.** Unlock investigation maps and equipment, identify ghost types, use cursed possessions, and send checks to friends playing other Archipelago games. Play solo or as part of a multiworld, with customizable difficulty and victory settings.

> This is a **Manual** integration, not an in-game mod. Checks and unlock restrictions are tracked by the Manual client and followed by the player. It does not read or modify Phasmophobia's game files.

## Download — v1.7.3

- **[Download phasmophobia_manual.apworld](./phasmophobia_manual.apworld?raw=true)** — ready-to-install integration.
- [Example player YAML](./Phasmophobia_Manual.yaml?raw=true) — optional; all default settings are included.
- [Full rules and gameplay guide](./RULES.md).
- [Release history](./CHANGELOG.md).
- [Complete source and build package (ZIP)](./Phasmophobia_Archipelago_GitHub_Release.zip?raw=true).

## Installation

1. Install [Archipelago](https://archipelago.gg/) on your computer.
2. Download the APWorld above. In the Archipelago Launcher, choose **Install APWorld**, select the downloaded file, and restart the launcher. Alternatively, place the file in the installation's `custom_worlds` folder. **Keep its exact filename**, `phasmophobia_manual.apworld`.
3. Open **Options Creator** in the Launcher. Choose **Phasmophobia (Manual)**, set your player slot name, customize any options, and export your YAML. If using the example YAML, change its slot name before generating.
4. Put the YAML in the host's `Players` folder, alongside other players' YAMLs if playing a multiworld. Generate locally with Archipelago's **Generate** tool, then host the generated room.
5. On the hosted room page, download the **patch file (`.apmanual`)** for your Phasmophobia player slot.
6. Drag and drop the downloaded `.apmanual` file into the **Archipelago Launcher** window to install the Manual Client. Follow any installation prompts, then close the Launcher completely and relaunch it so the client appears.
7. Open the dedicated **Phasmophobia (Manual)** client from the Launcher. Enter the server address, port, and your slot name; the exact game ID is `Phasmophobia (Manual)`.
8. Check your starting inventory for your maps, then complete real investigations and claim their earned checks.

If replacing an older APWorld, remove the earlier copy first. Start a **new** seed if changing APWorld versions or options. Due to the custom game ID, use the bundled dedicated client rather than another Manual world's client.

## Default settings (v1.7.3)

| Option | Default |
| --- | --- |
| Starting map selection | Random Small |
| Starting map count | 2 |
| Random map pool size | 10 |
| Equipment randomization | Optional equipment only |
| Starting optional equipment | 3 |
| Victory goal | Map Wins |
| Victory difficulty | Nightmare |
| Distinct maps required | 6 |
| Progressive difficulty | Disabled |
| Phasmocoin Shop | Enabled |
| Souls required (when selected) | 15 |
| Extra Souls (Souls mode only) | 10 |
| Restricted map variants | Enabled |
| Ghost discovery, media, optional objectives, cursed objects | Enabled |
| Teammate-dependent media | Disabled |
| Perfect investigations | Disabled |

All settings are adjustable in Options Creator. Choose 1–17 eligible maps, 1–5 starting maps, and 0–14 optional starting tools. The map pool is selected randomly; out-of-pool maps and their checks are absent. Restricted maps can be removed, capping the pool at 13. Choose either of two goal modes:

- **Map Wins** — win on distinct maps at the selected difficulty (default: six Nightmare wins).
- **Souls** — receive the configured number of randomized Soul items (default 15), including any required Souls reserved for the shop. **Extra Souls** (0–50, default 10) replaces spare filler coins with optional copies of Soul, allowing a default win with any 15 of 25 Souls when the pool has space. They all share the same item name and ID; only the optional copies are classified as filler so they may appear in RNG checks. The goal and required shop coin budget remain unchanged.

**Progressive Difficulty** is optional: begin at Amateur and unlock Intermediate, Professional, Nightmare and Insanity with successive Progressive Difficulty items. When disabled, all normal difficulties are available as usual.

**Phasmocoin Shop:** trade Phasmocoin for visible, randomly selected permanent unlocks, with one-time purchase receipts recorded on the server. It is open from the start with no progression milestone. Default prices: maps 6, equipment 4, Souls 8, difficulty 6 and other-player items 4. Up to 3 larger maps and 4 later optional equipment listings; in multiplayer, up to 2 of the regular listings instead roll other players' real items through Archipelago's main fill (configurable 0–3). The generator prioritizes these multiplayer listings before Souls, equipment and maps when allocating the safe shop budget. The shop shows their recipient and sends each purchase to its owner; a local filler coin is a free fallback if necessary. Souls and Progressive Difficulty are occasional extra offers when their options are enabled. Purchases can be mandatory. Generation reserves sufficient affordable currency outside RNG checks and reduces the number of offers when necessary. v1.7.2 balances the default prices between earlier expensive stock and v1.7.1’s lower prices, retaining wider shop stock while keeping purchases meaningful. Customized prices are respected. Use the updated example YAML or re-export/reset the affected price options; an existing YAML with old prices will keep those prices. Solo generation now reserves a randomized, accessible route to the required shop coins before normal restrictive fill. This fixes intermittent solo fill failures without granting free items or changing the stock, price or victory goal. Multiplayer placement is unchanged. See [the rules](./RULES.md#phasmocoin-shop).

No equipment mastery or AP tier upgrades are required. Use any tier already available to your account once its equipment type is unlocked.

## What are the checks?

With default settings the world contains **117 regular checks**, plus up to seven shop purchases:

| Category | Checks |
| --- | ---: |
| Correct identification and survival / collect the bone | 20 |
| Optional objectives (one and all three) | 20 |
| Photos, videos and sound recordings | 30 |
| Perfect investigations | 0 |
| Ghost discoveries | 30 |
| Cursed possession use | 7 |
| Nightmare map wins (fixed trophies) | 10 |
| **Total** | **117** |

The world contains 8 non-starting map access items, 11 non-starting optional equipment unlocks and 88 Phasmocoin before allocating stock. Two maps and three optional tools are precollected. Six distinct map trophies unlock Master Investigator. The shop can add up to seven regular purchase checks; fixed stocked items are removed from the shuffled pool and multiplayer listings are ordinary randomized AP locations, adding up to seven Phasmocoin (up to 95 in total). Stock size varies by seed; ordinary check count stays 117.

**RNG-dependent checks are optional bonuses:** all 37 Ghost Discoveries/Cursed Objects and any rolled rare or specific-ghost media tasks use Archipelago’s excluded-location rules. They can award optional extra Souls, spare Phasmocoin or other filler/traps, but never required progression or useful items for any player. This excludes required Soul copies and the coins needed to afford the shop. No exact ghost or cursed possession roll is required for victory. These protections are automatic and do not require YAML changes. With default settings, at least 50 ordinary locations remain eligible for shuffled progression; safe shop stock may therefore be smaller depending on the media rolls.

**Randomized media objectives:** every enabled map rolls one named photo, video and sound task at seed generation. Capture each specified subject once and verify it in the in-game Media journal. Example: Photograph EMF Level 5, Capture thrown object, Record paranormal scream. All required equipment is accounted for, and map-specific props only appear in their allowed maps. Common media is weighted more often and at least one of each map's three tasks is broadly achievable. The optional teammate-death photo/video rolls are disabled by default; seasonal and custom-only captures are excluded. See the [media catalog](./MEDIA_CATALOG.md) for every supported subject and requirement.

All-three optional objective checks and perfect investigation checks require the equipment used by the optional objective pool when randomized. The one-objective check remains accessible with map access alone.

### Cursed possessions

Use each cursed possession at least once on any unlocked map: Haunted Mirror, Music Box, Ouija Board, Summoning Circle, Tarot Cards, Voodoo Doll and Monkey Paw. The Summoning Circle requires the igniter when equipment is randomized. You do not have to survive the contract for these checks. 

## How to play fairly

- Restrict yourself to the maps and equipment enabled by your AP inventory.
- The starter evidence gear is available in the default mode. Optional gear becomes available when its item is received.
- Check off locations only after completing the relevant action or confirming the contract results. Wins require correct identification and survival on the selected difficulty.
- Phasmocoin can be spent in the dedicated shop tab, and Phasmophobia's own account level, money and equipment tiers still apply.
- DeathLink is not offered.

See [RULES.md](./RULES.md) for the complete rules.

## Compatibility, feedback and contributing

This is a community project. The author has successfully played an earlier APWorld. v1.7.3 passes static validation, 1,876 stand-in option/seed regression tests and separate client tests. A separate harness runs the actual Archipelago restrictive-fill and CollectionState engine against the generated Manual rules: 200 default solo Souls seeds, 180 varied solo seeds, and 160 representative 2–5-player multiworld seeds passed after the hotfix. Full Launcher output generation and live Phasmophobia playtesting remain recommended. If you encounter a problem, open a GitHub issue with your Archipelago version, selected options, and any relevant error logs (remove private server details first).

The APWorld is built from the included Python package and JSON data; no Phasmophobia executable or game assets are distributed. Download and extract the complete source ZIP above. From its extracted project folder, rebuild locally with Python 3.10+:

```bash
python build_apworld.py
```

The resulting `phasmophobia_manual.apworld` can be installed directly. Run `python test_phasmo_options.py` for the independent regression harness. With Archipelago's source and dependencies on PYTHONPATH, run `python test_solo_fill.py` to exercise native restrictive fill. Use the source to review or contribute to the integration.

## Credits and license

- **thewavechase** — Phasmophobia Manual design, configuration and player testing.
- **ChatGPT (OpenAI)** — AI assistance with APWorld implementation, logic, configuration, debugging, and documentation. The project was directed and playtested by thewavechase.
- **[Manual for Archipelago](https://github.com/ManualForArchipelago/Manual)** — original MIT-licensed APWorld template and Manual client; thanks to Fuzzy and all Manual contributors.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago)** — multiworld randomizer framework.
- **Kinetic Games** — developer of Phasmophobia.

Source and modifications are distributed under the [MIT License](./LICENSE). Phasmophobia and its associated marks belong to their respective owners. This is an unofficial fan integration, not affiliated with or endorsed by Kinetic Games, Archipelago or Manual for Archipelago.
