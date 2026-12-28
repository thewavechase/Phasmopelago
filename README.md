# Phasmopelago — Phasmophobia Archipelago (Manual)

<p align="center"><img src="phasmophobia_manual/journal/static/art/phasmopelago.webp" width="200" alt="Phasmopelago logo"></p>

**An unofficial Phasmophobia APWorld for the Archipelago multiworld randomizer.** Unlock investigation maps and equipment, identify ghost types, use cursed possessions, and send checks to friends playing other Archipelago games. Play solo or as part of a multiworld, with customizable difficulty and victory settings.

> This is a **Manual** integration, not an in-game mod. Checks and unlock restrictions are tracked in Phasmopelago Journal (or the bundled Manual client) and followed by the player. It does not read or modify Phasmophobia's game files.

## Download — v2.0.2

**[Phasmopelago v2.0.2 release](https://github.com/thewavechase/Phasmopelago/releases/tag/v2.0.2)**

- **[Phasmopelago Journal — Windows x64 (recommended)](https://github.com/thewavechase/Phasmopelago/releases/download/v2.0.2/Phasmopelago_Journal_v2.0.2_Windows_x64.zip)** — portable companion app, no Python installation required.
- **[phasmophobia_manual.apworld](https://github.com/thewavechase/Phasmopelago/releases/download/v2.0.2/phasmophobia_manual.apworld)** — Archipelago world for generating seeds.
- [Example player YAML](./Phasmophobia_Manual.yaml?raw=true) — optional; the Journal includes an options editor.
- [Full rules and gameplay guide](./RULES.md) · [Changelog](./CHANGELOG.md) · [Journal guide and developer notes](./JOURNAL_PREVIEW.md).

**New in v2.0.2:** independently exclude large and medium maps in the YAML Editor or Options Creator. Both exclusions are off by default. Enable both for small-map-only runs, then generate a new seed using the updated APWorld.

## Installation

**Recommended: use Phasmopelago Journal** to manage your entire Phasmophobia Archipelago run. The standalone Windows app includes the checklist, inventory, shop, activity log and YAML editor — no separate Manual client or Python installation is needed.

1. Install [Archipelago](https://archipelago.gg/) on your computer.
2. Download the APWorld above. In the Archipelago Launcher choose **Install APWorld**, select the file, and restart the launcher. Or put it in the installation's `custom_worlds` folder. Keep the exact filename `phasmophobia_manual.apworld`.
3. Download and extract the Journal ZIP, then run **Phasmopelago Journal.exe**. The Windows x64 build includes Python and app dependencies and uses Microsoft Edge WebView2 (normally included with Windows 11). It is unsigned.
4. Open the Journal's **YAML Editor** (recommended). Choose your player slot name and options, then export the YAML. The Archipelago Options Creator for **Phasmophobia (Manual)** is also supported.
5. Place the player YAML in the host's `Players` folder, alongside the other players' YAMLs. Generate locally with Archipelago's **Generate** tool.
6. Host the generated ZIP using Archipelago's web host or locally with `ArchipelagoServer.exe`.
7. Open the Journal and enter the hosted room's port, your exact case-sensitive slot name and an optional room password. For a local host, enter `localhost:38281` (or the actual local server port). Start completing real investigations and submit checks as you earn them.

### Journal features

- Investigation checklist, randomized media objectives, ghost and cursed-object discoveries, and map-win confirmation.
- Truck inventory with equipment images, Phasmocoin, current difficulty, Souls when applicable, and hints for locked upgrades.
- Resizable and detachable panels; optional black activity log, adjustable log text and live chat/commands.
- **Phasmocoin Shop** — spend coins on randomized map, equipment, difficulty and Soul unlocks, or buy items for other players in your multiworld. Open from the start.
- Built-in YAML option editor, import/export, local preference persistence, and optional confirmation prompts.

The bundled Archipelago Manual client remains available as an alternative. On a web-hosted room, download your slot's `.apmanual` file, open it in the Archipelago Launcher, and connect using the dedicated **Phasmophobia (Manual)** client.

**Compatibility:** the project is now named Phasmopelago; the internal AP game ID, YAML key and APWorld filename have not changed. Existing compatible rooms can use the Journal without regenerating. Use the v2.0.2 APWorld to generate new seeds with the map-size exclusions.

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
| Exclude large maps | Disabled |
| Exclude medium maps | Disabled |
| Ghost discovery, media, optional objectives, cursed objects | Enabled |
| Teammate-dependent media | Disabled |
| Perfect investigations | Disabled |

All settings are adjustable in the Journal's YAML Editor or Archipelago Options Creator. Choose 1–17 eligible maps, 1–5 starting maps, and 0–14 optional starting tools. The map pool is selected randomly; out-of-pool maps and their checks are absent. The requested pool size is automatically capped at the eligible map count.

- **Exclude large maps:** remove full-size Brownstone High School and Sunny Meadows.
- **Exclude medium maps:** remove Point Hope, Brownstone High School Restricted, Bleasdale Farmhouse, Sunny Meadows Restricted, Prison and Maple Lodge Campsite.
- With both enabled, only the nine small maps remain, or seven if restricted variants are disabled too.

Choose either of two goal modes:

- **Map Wins** — win on distinct maps at the selected difficulty (default: five perfect Nightmare investigations).
- **Souls** — receive the configured number of randomized Soul items (default 15), including any required Souls reserved for the shop. **Extra Souls** (0–50, default 10) replaces spare filler coins with optional copies of Soul, allowing a default win with any 15 of 25 Souls when the pool has space. They all share the same item name and ID; only the optional copies are classified as filler so they may appear in RNG checks. The goal and required shop coin budget remain unchanged.

**Perfect Map Wins:** the required victory difficulty and the actual Perfect Investigation bonus must be achieved during the same contract. This requirement can be toggled separately from regular Perfect Investigation checks, which remain disabled by default. All randomized equipment required for a perfect investigation is accounted for by the generator and client. The dedicated client displays the selected goal; the existing map victory check names and IDs are retained.

**Start with Photo Camera and Sound Recorder:** both unlocks are guaranteed in addition to the selected random optional starting tools (limited to the remaining equipment). They are not duplicated in the shuffled pool or shop. Disable the setting to shuffle them as before.

**Progressive Difficulty** is enabled by default: begin at Amateur and unlock Intermediate, Professional, Nightmare and Insanity with successive Progressive Difficulty items. When disabled, all normal difficulties are available as usual.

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

For generation, all-three optional objective checks and perfect investigation checks require the equipment used by the optional objective pool when randomized. The Journal allows the all-three check on an unlocked map as soon as all three objectives are actually completed with permitted gear. The one-objective check remains accessible with map access alone.

### Cursed possessions

Use each cursed possession at least once on any unlocked map: Haunted Mirror, Music Box, Ouija Board, Summoning Circle, Tarot Cards, Voodoo Doll and Monkey Paw. The Summoning Circle requires the igniter when equipment is randomized. You do not have to survive the contract for these checks. 

## How to play fairly

- Restrict yourself to the maps and equipment enabled by your AP inventory.
- The starter evidence gear is available in the default mode. Optional gear becomes available when its item is received.
- Check off locations only after completing the relevant action or confirming the contract results. Wins require correct identification and survival on the selected difficulty, plus the Perfect Investigation bonus on the same contract when required.
- Phasmocoin can be spent in the Journal shop, and Phasmophobia's own account level, money and equipment tiers still apply.
- DeathLink is not offered.

See [RULES.md](./RULES.md) for the complete rules.

For source builds and testing, see the [development guide](./DEVELOPMENT.md).

## Credits and license

- **thewavechase** — Phasmophobia Manual design, configuration and player testing.
- **ChatGPT (OpenAI)** — AI assistance with APWorld implementation, logic, configuration, debugging, and documentation. The project was directed and playtested by thewavechase.
- **[Manual for Archipelago](https://github.com/ManualForArchipelago/Manual)** — original MIT-licensed APWorld template and Manual client; thanks to Fuzzy and all Manual contributors.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago)** — multiworld randomizer framework.
- **Kinetic Games** — developer of Phasmophobia.

Source and modifications are distributed under the [MIT License](./LICENSE). Phasmophobia and its associated marks belong to their respective owners. This is an unofficial fan integration, not affiliated with or endorsed by Kinetic Games, Archipelago or Manual for Archipelago.
