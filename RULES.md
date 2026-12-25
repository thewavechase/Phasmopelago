# Phasmophobia (Manual) — Customizable Edition

Game ID: Phasmophobia (Manual)
Default player slot: PhasmoPlayer (change this in Options Creator)

## New seed defaults
- Starting map: Random Small (one free map, the rest randomized).
- Equipment randomization: Optional equipment only.
- Victory difficulty: Nightmare.
- Maps required for victory: 17.
- Restricted maps: enabled.
- Ghost discovery, media, perfect investigation, optional objective, and cursed object checks: enabled.
- Ghost Goo is harmless filler. No equipment mastery or Training checks.

## Change your options
Install this APWorld and restart Archipelago Launcher. Open Options Creator, select Phasmophobia (Manual), set your player name and options, then export the YAML into the host's Players folder. The included YAML has all defaults explicitly set; use it instead if you want the default experience. Generate a new multiworld after making changes.

Starting map:
- Random Small: one of the nine previous small-map candidates (6 Tanglewood Drive, 42 Edgefield Road, 10 Ridgeview Court, Nell's Diner, Grafton Farmhouse, 13 Willow Street, Point Hope Restricted, Prison Restricted, Camp Woodwind). Disabled restricted maps are excluded.
- Random Any: one of the enabled maps, including larger maps.
- Tanglewood: always start on 6 Tanglewood Drive.

Equipment randomization:
- Off: every equipment type is free; no equipment unlock items are randomized.
- Optional (default): the 8 starter gear types are always free. The 14 optional gear types each have an unlock.
- All: all 22 equipment types are unlock items. Three randomly chosen starter tools are given immediately so you can begin investigating; other gear is randomized. If you turn off enough check groups that there is not room for all the unlocks, extra gear is granted at the start rather than removed. Any starter gear still locked must wait for its unlock. Ghost identification using ghost behavior is always allowed.
- Starter gear: EMF Reader, Spirit Box, UV Light, Thermometer, Video Camera, D.O.T.S. Projector, Ghost Writing Book, Flashlight.
- Optional gear: Photo Camera, Sound Recorder, Motion Sensor, Sound Sensor, Parabolic Microphone, Crucifix, Salt, Tripod, Head Gear, Firelight, Igniter, Incense, Sanity Medication, Dowsing Rods.
- Unlocking a piece of gear permits every tier your Phasmophobia account normally allows. No AP tier upgrades. The normal shop prices, account level requirements and map unlocks still apply.
- Do not bring or use equipment locked by your AP settings, including equipment supplied by a teammate for your checks. Do not play on AP-locked maps for checks.

## Location checks
- Base checks on every enabled map: identify the ghost correctly and survive; collect the bone.
- Optional objective checks: complete one optional objective; complete all three optional objectives. The actual objectives vary; if they require locked equipment, reroll or wait for the gear. 
- Media checks: capture three unique videos (Video Camera), photograph the ghost (Photo Camera), record two unique sounds (Sound Recorder). Each requires the respective equipment if it is randomized.
- Perfect Investigation: earn the actual Perfect Investigation bonus; requires Photo Camera, Sound Recorder and Video Camera if randomized.
- Ghost Discovery: correctly identify each of the 30 ghost types once, on any AP-unlocked map. Verify the ghost on the results screen; survival is not required.
- Cursed Objects: personally use each of the seven cursed possessions once on any unlocked map: Haunted Mirror, Music Box, Ouija Board, Summoning Circle, Tarot Cards, Voodoo Doll and Monkey Paw. Actual use is required, not simply seeing, picking up or photographing it. The Summoning Circle also requires the Igniter unlock when randomized. Survival is not required. If your victory difficulty is Insanity, play another normal difficulty for cursed object checks since they do not spawn on default Insanity.
- Ghost Discovery and Cursed Objects are global one-time checks, not repeated on every map. All non-victory checks can be completed on any normal difficulty.
- Multiple checks can be earned in the same investigation. Do not claim unearned checks. Default total: 190 checks, including 173 randomized checks and 17 fixed map-win trophy checks (plus the final victory button).

## Victory: Master Investigator
- Select Amateur, Intermediate, Professional, Nightmare or Insanity. For each map win, correctly identify the ghost and survive/extract on that exact actual difficulty. Optional objectives and a perfect investigation are NOT required.
- Claim the matching map's Win on [Difficulty] check. It grants that map's fixed Map Victory Trophy rather than a random reward.
- You can choose 1–17 distinct map wins. With restricted maps off, four variants and their associated access items/checks/trophies are removed. The required win count is capped at 13 when restricted maps are off, so victory is never impossible because of that option.
- Default victory requires all 17 map trophies on Nightmare. Other check groups give items for the multiworld; they are not directly required for victory.
- Claim Master Investigator after earning the required number of trophies. The Manual client cannot read actual Phasmophobia contract results or enforce honest play; record real completed investigations only.

## Installation / new seed
1. Close Archipelago Launcher and replace the previous phasmophobia_manual.apworld in custom_worlds. Remove any older copy of this integration (manual_phasmophobia_chase.apworld, if present). Keep the exact filename phasmophobia_manual.apworld; it matches the package folder.
2. Open Launcher. Use Options Creator to choose Phasmophobia (Manual) and export your own YAML, or use Phasmophobia_Manual.yaml in the Players folder.
3. Generate a NEW multiworld with the freshly exported YAML. Do not reuse old seeds when switching APWorld versions or settings.
4. Host the generated room. On its room page, download the patch file (.apmanual) for your Phasmophobia slot.
5. Drag the .apmanual file into the Archipelago Launcher window to install the Manual Client. Follow any installation prompts, close the Launcher completely, and relaunch it so the client appears.
6. Open the dedicated Phasmophobia (Manual) launcher entry and enter the server and your chosen slot name. If opening a .apmanual file launches a different Manual Client version, use the dedicated launcher entry.
7. Use the received Map Access item to find your starting map. Check your chosen equipment setting before investigating.

## Validation
The bundle passes the original Manual data validator, Python syntax checks and independent tests of item pools, starting equipment, check availability, gear requirements and trophy logic for all 2,880 combinations of the starting-map, equipment, difficulty, restricted-map and five check-group options, with every possible requested map total. Testing used the bundled rule functions with a stand-in Archipelago runtime. The author has also successfully played the customized APWorld in Archipelago; additional versions and multiplayer configurations have not been comprehensively tested.

Official Manual options documentation:
https://github.com/ManualForArchipelago/Manual/blob/main/docs/syntax/options.md
