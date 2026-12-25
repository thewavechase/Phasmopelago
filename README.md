# Phasmophobia Archipelago (Manual)

**An unofficial Phasmophobia APWorld for the Archipelago multiworld randomizer.** Unlock investigation maps and equipment, identify ghost types, use cursed possessions, and send checks to friends playing other Archipelago games. Play solo or as part of a multiworld, with customizable difficulty and victory settings.

> This is a **Manual** integration, not an in-game mod. Checks and unlock restrictions are tracked by the Manual client and followed by the player. It does not read or modify Phasmophobia's game files.

## Download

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
8. Check your starting inventory for your map, then complete real investigations and claim their earned checks.

If replacing an older APWorld, remove the earlier copy first. Start a **new** seed if changing APWorld versions or options. Due to the custom game ID, use the bundled dedicated client rather than another Manual world's client.

## Default settings

| Option | Default |
| --- | --- |
| Starting map | Random small map |
| Equipment randomization | Optional equipment only |
| Victory difficulty | Nightmare |
| Distinct maps required | 17 |
| Restricted map variants | Enabled |
| Ghost discovery checks | Enabled |
| Media checks | Enabled |
| Perfect investigations | Enabled |
| Optional objectives | Enabled |
| Cursed object checks | Enabled |
| DeathLink | Disabled |

All settings above can be adjusted in Options Creator; choose any victory difficulty from Amateur through Insanity and 1–17 enabled map wins. With restricted variants disabled, the maximum effective goal is 13 maps. **No equipment mastery or tier-upgrade checks are required.** Use any tier already available to your account once its equipment type is unlocked.

## What are the checks?

With default settings the world contains **190 regular checks**:

| Category | Checks |
| --- | ---: |
| Correct identification and survival / collect the bone | 34 |
| Optional objectives | 34 |
| Photos, videos and sound recordings | 51 |
| Perfect investigations | 17 |
| Ghost discoveries | 30 |
| Cursed possession use | 7 |
| Nightmare map wins (fixed trophies) | 17 |
| **Total** | **190** |

The randomized pool contains 16 locked map access items, 14 optional equipment unlocks, and 143 Ghost Goo filler items. One map is precollected at the start; each map win grants a fixed trophy. The final Master Investigator goal requires the configured number of distinct map trophies.

### Cursed possessions

Use each cursed possession at least once on any unlocked map: Haunted Mirror, Music Box, Ouija Board, Summoning Circle, Tarot Cards, Voodoo Doll and Monkey Paw. The Summoning Circle requires the igniter when equipment is randomized. You do not have to survive the contract for these checks. 

## How to play fairly

- Restrict yourself to the maps and equipment enabled by your AP inventory.
- The starter evidence gear is available in the default mode. Optional gear becomes available when its item is received.
- Check off locations only after completing the relevant action or confirming the contract results. Wins require correct identification and survival on the selected difficulty.
- Ghost Goo has no gameplay effect, and Phasmophobia's own account level, money and equipment tiers still apply.
- DeathLink is manual when enabled. Report deaths and honor received DeathLinks according to your room's rules.

See [RULES.md](./RULES.md) for the complete rules.

## Compatibility, feedback and contributing

This is a community project. The author has successfully played the customized APWorld; compatibility with every future Archipelago and Phasmophobia version is not guaranteed. If you encounter a problem, open a GitHub issue with your Archipelago version, selected options, and any relevant error logs (remove private server details first).

The APWorld is built from the included Python package and JSON data; no Phasmophobia executable or game assets are distributed. Download and extract the complete source ZIP above. From its extracted project folder, rebuild locally with Python 3.10+:

```bash
python build_apworld.py
```

The resulting `phasmophobia_manual.apworld` can be installed directly. Use the source to review or contribute to the integration.

## Credits and license

- **thewavechase** — Phasmophobia Manual design, configuration and player testing.
- **ChatGPT (OpenAI)** — AI assistance with APWorld implementation, logic, configuration, debugging, and documentation. The project was directed and playtested by thewavechase.
- **[Manual for Archipelago](https://github.com/ManualForArchipelago/Manual)** — original MIT-licensed APWorld template and Manual client; thanks to Fuzzy and all Manual contributors.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago)** — multiworld randomizer framework.
- **Kinetic Games** — developer of Phasmophobia.

Source and modifications are distributed under the [MIT License](./LICENSE). Phasmophobia and its associated marks belong to their respective owners. This is an unofficial fan integration, not affiliated with or endorsed by Kinetic Games, Archipelago or Manual for Archipelago.
