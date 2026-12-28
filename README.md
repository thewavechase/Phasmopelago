# Phasmopelago — Phasmophobia Archipelago (Manual)

<p align="center"><img src="phasmophobia_manual/journal/static/art/phasmopelago.webp" width="200" alt="Phasmopelago logo"></p>

**An unofficial Phasmophobia APWorld for the Archipelago multiworld randomizer.** Unlock investigation maps and equipment, identify ghost types, use cursed possessions, and send checks to friends playing other Archipelago games. Play solo or as part of a multiworld, with customizable difficulty and victory settings.

> This is a **Manual** integration, not an in-game mod. Checks and unlock restrictions are tracked in Phasmopelago Journal (or the bundled Manual client) and followed by the player. It does not read or modify Phasmophobia's game files.

## Download — v2.0.0

**[Phasmopelago v2.0.0 release](https://github.com/thewavechase/Phasmopelago/releases/tag/v2.0.0)**

- **[Phasmopelago Journal — Windows x64](https://github.com/thewavechase/Phasmopelago/releases/download/v2.0.0/Phasmopelago_Journal_v2.0.0_Windows_x64.zip)** — portable companion app, no Python installation required.
- **[phasmophobia_manual.apworld](https://github.com/thewavechase/Phasmopelago/releases/download/v2.0.0/phasmophobia_manual.apworld)** — Archipelago world for generating seeds.
- [Example player YAML](./Phasmophobia_Manual.yaml?raw=true) — optional; the Journal includes an options editor.
- [Full rules and gameplay guide](./RULES.md) · [Changelog](./CHANGELOG.md) · [Journal guide and developer notes](./JOURNAL_PREVIEW.md).

## Installation

1. Install [Archipelago](https://archipelago.gg/) on your computer.
2. Download the APWorld above. In the Archipelago Launcher choose **Install APWorld**, select the file, and restart the launcher. Or put it in the installation's `custom_worlds` folder. Keep the exact filename `phasmophobia_manual.apworld`.
3. Download and extract the Journal ZIP, then run **Phasmopelago Journal.exe**. The Windows x64 build includes Python and app dependencies and uses Microsoft Edge WebView2 (normally included with Windows 11). It is unsigned.
4. Open **YAML Editor** in the Journal or **Options Creator** in the Launcher. Choose the player slot name and options for **Phasmophobia (Manual)**, then export the YAML.
5. Place the player YAML in the host's `Players` folder, alongside the other players' YAMLs. Generate locally with Archipelago's **Generate** tool.
6. Host the generated ZIP using Archipelago's web host or locally with `ArchipelagoServer.exe`.
7. Open the Journal and enter the hosted room's port, your exact case-sensitive slot name and an optional room password. For a local host, enter `localhost:38281` (or the actual local server port). Start completing real investigations and submit checks as you earn them.

### Journal features

- Investigation checklist, randomized media objectives, ghost and cursed-object discoveries, and map-win confirmation.
- Truck inventory with equipment images, Phasmocoin, current difficulty, Souls when applicable, and hints for locked upgrades.
- Resizable and detachable panels; optional black activity log, adjustable log text and live chat/commands.
- Always-open Phasmocoin shop with visible items and recipients, an affordable-listing count, and a **Go back to Journal** button.
- Built-in YAML option editor, import/export, local preference persistence, and optional confirmation prompts.

The bundled Archipelago Manual client remains available as an alternative. On a web-hosted room, download your slot's `.apmanual` file, open it in the Archipelago Launcher, and connect using the dedicated **Phasmophobia (Manual)** client.

**Compatibility:** the project is now named Phasmopelago; the internal AP game ID, YAML key and APWorld filename have not changed. Existing compatible rooms can use the Journal without regenerating. Use the v2.0 APWorld to generate new seeds with the new defaults and cleaner shop.

## Default settings (v2.0)

| Option | Default |
| --- | --- |
| Starting map selection | Random Small |
| Starting map count | 2 |
| Random map pool size | 10 |
| Equipment randomization | Optional equipment only |
| Starting optional equipment | 3 |
| Start with Photo Camera and Sound Recorder | Enabled |
| Victory goal | Map Wins |
| Victory difficulty | Nightmare |
| Require Perfect Investigation for Map Wins | Enabled |
| Distinct maps required | 5 |
| Progressive difficulty | Enabled |
| Phasmocoin Shop | Enabled |
| Souls required (when selected) | 15 |
| Extra Souls (Souls mode only) | 10 |
| Restricted map variants | Enabled |
| Ghost discovery, media, optional objectives, cursed objects | Enabled |
| Teammate-dependent media | Disabled |
| Perfect investigations | Disabled |

All settings are adjustable in Options Creator. Choose 1–17 eligible maps, 1–5 starting maps, and 0–14 optional starting tools. The map pool is selected randomly; out-of-pool maps and their checks are absent. Restricted maps can be removed, capping the pool at 13. Choose either of two goal modes:

- **Map Wins** — win on distinct maps at the selected difficulty (default: five perfect Nightmare investigations).
- **Souls** — receive the configured number of randomized Soul items (default 15), including any required Souls reserved for the shop. **Extra Souls** (0–50, default 10) replaces spare filler coins with optional copies of Soul, allowing a default win with any 15 of 25 Souls when the pool has space. They all share the same item name and ID; only the optional copies are classified as filler so they may appear in RNG checks. The goal and required shop coin budget remain unchanged.

**Perfect Map Wins:** the required victory difficulty and the actual Perfect Investigation bonus must be achieved during the same contract. This requirement can be toggled separately from regular Perfect Investigation checks, which remain disabled by default. All randomized equipment required for a perfect investigation is accounted for by the generator and client. The dedicated client displays the selected goal; the existing map victory check names and IDs are retained.

**Start with Photo Camera and Sound Recorder:** both unlocks are guaranteed in addition to the selected random optional starting tools (limited to the remaining equipment). They are not duplicated in the shuffled pool or shop. Disable the setting to shuffle them as before.

**Progressive Difficulty** is enabled by default: begin at Amateur and unlock Intermediate, Professional, Nightmare and Insanity with successive Progressive Difficulty items. When disabled, all normal difficulties are available as usual.

**Phasmocoin Shop:** trade Phasmocoin for visible, randomly selected permanent unlocks, with one-time purchase receipts recorded on the server. It is open from the start with no progression milestone. Default prices: maps 6, equipment 4, Souls 8, difficulty 6 and other-player items 4. Up to 3 larger maps and 4 later optional equipment listings; in multiplayer, up to 2 of the regular listings instead roll other players' real items through Archipelago's main fill (configurable 0–3). The generator prioritizes these multiplayer listings before Souls, equipment and maps when allocating the safe shop budget. The shop shows their recipient and sends each purchase to its owner; unused listings are removed before the seed is output. Phasmocoin is never a shop reward. Souls and Progressive Difficulty are occasional extra offers when their options are enabled. Purchases can be mandatory. Generation reserves sufficient affordable currency outside RNG checks and reduces the number of offers when necessary. v1.7.2 balances the default prices between earlier expensive stock and v1.7.1’s lower prices, retaining wider shop stock while keeping purchases meaningful. Customized prices are respected. Use the updated example YAML or re-export/reset the affected price options; an existing YAML with old prices will keep those prices. Solo generation now reserves a randomized, accessible route to the required shop coins before normal restrictive fill. This fixes intermittent solo fill failures without granting free items or changing the stock, price or victory goal. Multiplayer placement continues to use Archipelago’s normal fill. See [the rules](./RULES.md#phasmocoin-shop).

No equipment mastery or AP tier upgrades are required. Use any tier already available to your account once its equipment type is unlocked.

## What are the checks?

With default settings the world contains **117 regular checks**, plus up to eight shop purchases (including a possible Progressive Difficulty offer):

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

The world contains 8 non-starting map access items, 9 non-starting optional equipment unlocks, 4 progressive difficulty unlocks and 86 Phasmocoin before allocating stock. Two maps, Photo Camera, Sound Recorder and three other optional tools are precollected. Five distinct map trophies unlock Master Investigator. The shop can add up to seven regular purchase checks; fixed stocked items are removed from the shuffled pool and multiplayer listings are ordinary randomized AP locations, plus a possible Progressive Difficulty listing, adding up to eight Phasmocoin (up to 94 in total). Stock size varies by seed; ordinary check count stays 117.

**RNG-dependent checks are optional bonuses:** all 37 Ghost Discoveries/Cursed Objects and any rolled rare or specific-ghost media tasks use Archipelago’s excluded-location rules. They can award optional extra Souls, spare Phasmocoin or other filler/traps, but never required progression or useful items for any player. This excludes required Soul copies and the coins needed to afford the shop. No exact ghost or cursed possession roll is required for victory. These protections are automatic and do not require YAML changes. With default settings, at least 50 ordinary locations remain eligible for shuffled progression; safe shop stock may therefore be smaller depending on the media rolls.

**Randomized media objectives:** every enabled map rolls one named photo, video and sound task at seed generation. Capture each specified subject once and verify it in the in-game Media journal. Example: Photograph EMF Level 5, Capture thrown object, Record paranormal scream. All required equipment is accounted for, and map-specific props only appear in their allowed maps. Common media is weighted more often and at least one of each map's three tasks is broadly achievable. The optional teammate-death photo/video rolls are disabled by default; seasonal and custom-only captures are excluded. See the [media catalog](./MEDIA_CATALOG.md) for every supported subject and requirement.

All-three optional objective checks and perfect investigation checks require the equipment used by the optional objective pool when randomized. The one-objective check remains accessible with map access alone.

### Cursed possessions

Use each cursed possession at least once on any unlocked map: Haunted Mirror, Music Box, Ouija Board, Summoning Circle, Tarot Cards, Voodoo Doll and Monkey Paw. The Summoning Circle requires the igniter when equipment is randomized. You do not have to survive the contract for these checks. 

## How to play fairly

- Restrict yourself to the maps and equipment enabled by your AP inventory.
- The starter evidence gear is available in the default mode. Optional gear becomes available when its item is received.
- Check off locations only after completing the relevant action or confirming the contract results. Wins require correct identification and survival on the selected difficulty, plus the Perfect Investigation bonus on the same contract when required.
- Phasmocoin can be spent in the Journal shop, and Phasmophobia's own account level, money and equipment tiers still apply.
- DeathLink is not offered.

See [RULES.md](./RULES.md) for the complete rules.

## Compatibility, feedback and contributing

This is a community project. The author successfully completed a full four-player v1.7.3 multiworld with Phasmophobia, PEAK, Noita and Autopelago. Version 2.0 preserves all 59 item IDs and 1,348 location IDs. The automated validation workflow checks deterministic generation, varied options, native restrictive fill using Archipelago 0.6.8, the client and wallet, and the packaged Windows Journal. Full Launcher output generation and live Phasmophobia playtesting with this release remain recommended. If you encounter a problem, open a GitHub issue with your Archipelago version, selected options, and any relevant error logs (remove private server details first).

The APWorld is built from the included Python package and JSON data; no Phasmophobia executable or game assets are distributed. Download and extract the source ZIP from the release page. From its extracted project folder, rebuild locally with Python 3.10+:

```bash
python build_apworld.py
```

The resulting `phasmophobia_manual.apworld` can be installed directly. See [DEVELOPMENT.md](./DEVELOPMENT.md) for module structure, compatibility guards, deterministic builds, tests, and the GitHub Actions workflow.

## Credits and license

- **thewavechase** — Phasmophobia Manual design, configuration and player testing.
- **ChatGPT (OpenAI)** — AI assistance with APWorld implementation, logic, configuration, debugging, and documentation. The project was directed and playtested by thewavechase.
- **[Manual for Archipelago](https://github.com/ManualForArchipelago/Manual)** — original MIT-licensed APWorld template and Manual client; thanks to Fuzzy and all Manual contributors.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago)** — multiworld randomizer framework.
- **Kinetic Games** — developer of Phasmophobia.

Source and modifications are distributed under the [MIT License](./LICENSE). Phasmophobia and its associated marks belong to their respective owners. This is an unofficial fan integration, not affiliated with or endorsed by Kinetic Games, Archipelago or Manual for Archipelago.
