# Phasmopelago (Phasmophobia Manual) — v2.0.2

Game ID: `Phasmophobia (Manual)`. This is an unofficial Manual integration, not an in-game mod. The player earns checks in Phasmophobia and records them in Phasmopelago Journal or the bundled Manual client.

## Recommended defaults

- Starting map selection: Random Small.
- Starting map count: 2.
- Map pool size: 10 randomly selected maps, including the starting maps.
- Restricted variants: enabled. Large and medium map exclusions: disabled.
- Equipment randomization: Optional equipment only; Photo Camera, Sound Recorder and 3 other random optional tools start unlocked.
- Victory goal: Map Wins; earn the Perfect Investigation bonus on 5 distinct maps on Nightmare.
- Ghost discovery, media, optional-objective and cursed-object checks: enabled.
- Ordinary Perfect Investigation checks: disabled (independent of the perfect Map Wins requirement).
- Phasmocoin Shop enabled; Progressive Difficulty unlocks enabled. DeathLink is not offered.

## Configure a new seed

Install the APWorld, restart Archipelago Launcher, then use the Phasmopelago Journal YAML Editor or open Options Creator and choose Phasmophobia (Manual). Export your YAML into the host's Players folder, or use the bundled example YAML with your player name. Settings are fixed at generation; generate a new seed to change them. Journal-only updates do not require a new seed.

### Maps

- **Starting map count (1–5):** how many distinct map access items you start with. Capped at the size of the map pool.
- **Map pool size (1–17):** how many distinct maps are randomly selected for the entire seed, including the starting maps. The maps outside the pool have no access items, per-map checks, or map-win trophies. The requested pool is capped at the eligible map count after all three filters are applied.
- **Starting map:** Random Small chooses starting maps from the small-map candidates; Random Any uses any eligible map; Tanglewood guarantees 6 Tanglewood Drive and chooses any additional starting maps from the remaining small-map candidates. Excluded sizes and disabled restricted variants are never selected.
- **Exclude large maps (off by default):** remove full-size Brownstone High School and Sunny Meadows.
- **Exclude medium maps (off by default):** remove Point Hope, Brownstone High School Restricted, Bleasdale Farmhouse, Sunny Meadows Restricted, Prison and Maple Lodge Campsite.
- Enable both for small-map-only pools (9 eligible maps, or 7 with restricted variants disabled). The options also exclude their access items, checks, shop offers and victory trophies. The required map-win count is capped to the generated map count.
- Small-map candidates: 6 Tanglewood Drive, 42 Edgefield Road, 10 Ridgeview Court, Nell's Diner, Grafton Farmhouse, 13 Willow Street, Point Hope Restricted, Prison Restricted, Camp Woodwind.
- The map pool is selected once per slot at generation. Received Map Access items tell you which maps you may play; the pool is not a list of free maps.

### Equipment

- **Off:** all equipment is available; no equipment unlock items are randomized.
- **Optional (default):** the eight starter gear types are always available; optional gear types are shuffled.
- **All:** all 22 equipment types are randomized; three random evidence tools are granted immediately so you can investigate.
- **Starting optional equipment (0–14):** additionally grant this many distinct random optional equipment unlocks in either randomized mode. Ignored when equipment randomization is Off.
- **Start with Photo Camera and Sound Recorder (enabled):** grant both unlocks in addition to the chosen count of other random optional tools, capped at the available equipment. No duplicate items are shuffled or sold. Ignored when equipment randomization is Off.
- If too few check groups are enabled to hold all unlocks, the remaining overflow is granted at the start (rather than discarded). In unusually tight setups, a small number of necessary objective tools also start unlocked to ensure a path through the available checks.
- Starter gear: EMF Reader, Spirit Box, UV Light, Thermometer, Video Camera, D.O.T.S. Projector, Ghost Writing Book, Flashlight.
- Optional gear: Photo Camera, Sound Recorder, Motion Sensor, Sound Sensor, Parabolic Microphone, Crucifix, Salt, Tripod, Head Gear, Firelight, Igniter, Incense, Sanity Medication, Dowsing Rods.
- Unlocking a piece of gear permits every tier your Phasmophobia account normally allows. The normal shop prices, account levels and map unlocks still apply.
- Do not bring or use AP-locked gear (including gear supplied by teammates for your checks). Do not play AP-locked or out-of-pool maps for checks. Behavioral ghost identification is allowed even without evidence gear.

## Location checks

- On each generated map: correctly identify the ghost and survive; collect the bone.
- Optional objectives: complete one optional objective; complete **all three** optional objectives in the same contract. The one-objective check remains available with map access because some objectives require no equipment. For all-three checks, Archipelago conservatively requires every type of equipment used by the objective pool: EMF Reader, Video Camera, Photo Camera, Sound Recorder, Motion Sensor, Parabolic Microphone, Crucifix, Firelight, Igniter and Incense, when the type is randomized. This avoids relying on a lucky objective roll for required progression. The Journal lets you claim this check early on an unlocked map if all three objectives were actually completed with permitted equipment. You may still have to wait for suitable ghost behavior or normal account access to tools.
- **Media:** each generated map rolls exactly one specific photograph, one video capture and one sound recording. Capture the named subject once on that map and verify the corresponding entry in the contract's Media journal. A repeat of that subject cannot grant an additional AP check. The three tasks are fixed at seed generation, not rerolled on each investigation. Each requires its matching media tool and, where necessary, the equipment to create the evidence (e.g., an EMF Reader for EMF Level 5, or a Crucifix for a burning crucifix). No extra required media counts of three videos or two sounds apply.
- **Media selection:** the catalog includes 24 photo types, 27 video types and 18 sound types, including optional teammate-death photo/video captures. Common, broadly achievable subjects have three times the roll weight of RNG-dependent subjects, and at least one of the three tasks per map is broadly achievable without rolling a particular ghost or cursed possession. Map-specific props are restricted to conservatively verified maps. Teammate-death captures are off by default; enable **Include teammate-dependent media** only if playing actual Phasmophobia co-op. Seasonal-only and custom-mode-only captures (including igniting the chapel crucifix) are not in the normal-contract pool. See MEDIA_CATALOG.md in the source for the complete list, sources, requirements and map restrictions.
- Perfect Investigation: earn the actual in-game Perfect Investigation bonus. This requires access to the objective gear above as well as all required media equipment. Off by default; enable for a completionist run.
- Ghost Discovery: correctly identify each of the 30 ghost types once, on any unlocked map. Confirm the results screen; survival is not required. This check group remains available regardless of the selected goal, but only awards non-progression filler (including optional extra Souls) or traps.
- Cursed Objects: personally use each of the seven cursed possessions once on any unlocked map: Haunted Mirror, Music Box, Ouija Board, Summoning Circle, Tarot Cards, Voodoo Doll and Monkey Paw. Summoning Circle also requires Igniter when randomized. Survival is not required. Play another normal difficulty if your selected victory difficulty does not spawn cursed objects.
- **RNG protection:** all 30 Ghost Discoveries, seven Cursed Object checks, and rolled RNG-dependent media objectives are automatically excluded from progression placement using Archipelago’s native exclusion rules. They remain claimable when earned, but cannot contain progression or useful items for any player, including maps, equipment, the required progression copies of Souls, difficulty unlocks or the coins required for shop stock. Extra Souls (if enabled), spare Phasmocoin and other players’ filler/traps can still appear. Neither goal nor any required purchase depends on these checks.
- Ghost Discovery and Cursed Object checks are global one-time checks. All non-victory checks may use any available normal difficulty (subject to Progressive Difficulty if enabled). Multiple different checks may be earned in the same contract.

## Progressive difficulty (optional)

With this toggle enabled, start at Amateur. Four copies of Progressive Difficulty are shuffled into the item pool (overflow tiers may be precollected in tiny pools).

| Items received | Highest unlocked difficulty |
| --- | --- |
| 0 | Amateur |
| 1 | Intermediate |
| 2 | Professional |
| 3 | Nightmare |
| 4 or more | Insanity |

You may investigate at your highest unlocked difficulty or any lower one. Custom difficulties and challenge modes are not eligible. Map-win trophy checks require the configured victory difficulty to be unlocked as well as the map itself. When the toggle is off, all normal difficulties are available as usual, subject to your game account's unlocks. The Shop tab displays your highest unlocked difficulty even when the shop is disabled.

## Victory: Master Investigator

Choose one of two goals in Options Creator.

1. **Map Wins (default):** correctly identify the ghost and survive/extract on the exact selected difficulty on the configured number of distinct generated maps. Claim that map's Win on [Difficulty] check. Each distinct map can grant one fixed victory trophy; repeat wins do not count. Maps required for victory is 1–17, capped at the actual map pool size. Default: five distinct perfect Nightmare investigations. Only this mode generates the map-win trophies.
2. **Souls:** collect the configured number of Soul items (1–50, default 15) through the randomized multiworld, including any Souls reserved for the shop. The required progression copies are split between randomized checks and any stocked Souls. For example, if the target is 15 and two Souls are stocked, 13 required copies are shuffled and two are reserved for purchase. Extra Souls can let the player skip some of those required copies in actual play. There are no map-win trophies in this mode. If the selected map/check options have too few reliable (non-RNG) placements for the requested target, the target is reduced to a feasible number; the client shows the actual goal. The victory difficulty option does not apply to Souls.

**Extra Souls (0–50, default 10):** adds optional copies of the same Soul item when playing Souls mode. For example, 15 required and 10 extra means 25 Souls in the pool and a 15-Soul victory goal. Every copy displays as Soul and counts equally in the dedicated client. The extra copies are internally classified as filler, so they can be shuffled into ghost discoveries, cursed possessions, ordinary checks or other players' worlds. AP logic still proves that the 15 required copies can be found without any RNG checks. No new checks are added; extra Souls replace spare Phasmocoin only, after reserving the complete shop budget and fallback coins. One spare coin is retained when available. Extra count is reduced automatically if the pool is too small and is ignored in Map Wins mode. Set extra_souls to 0 to retain the earlier behavior. The required target is not increased by this option.

The older Ghost Discoveries and Successful Investigations victory modes have been removed. Ordinary ghost discovery checks remain available.

Choose Amateur, Intermediate, Professional, Nightmare or Insanity as the required difficulty for Map Wins. **Require Perfect Investigation for Map Wins (enabled by default)** additionally requires the actual in-game Perfect Investigation bonus in the same contract as the correct ghost, survival and selected difficulty. Randomized objective and media equipment must be unlocked before claiming the trophy. The ordinary Perfect Investigation check toggle is independent; leave it disabled if you do not want separate randomized checks. The existing Win on [Difficulty] location names remain stable. If this victory requirement is disabled, a normal successful investigation on the selected difficulty counts. Neither the difficulty nor perfect-investigation victory requirement applies to Souls.

After receiving enough trophies or Souls, claim Master Investigator. The dedicated client displays the actual goal and progress and only enables victory when enough items have arrived.

## Phasmocoin Shop

Ghost Goo is now named **Phasmocoin**. Receive one coin per coin item sent by the multiworld, then spend your balance in the dedicated client's **Phasmocoin Shop** tab. All offers display their exact names and prices before purchase. Stock is randomly selected once at seed generation, not rerolled or hidden.

| Offer | Default price | Maximum initial stock |
| --- | ---: | ---: |
| Map Access | 6 | Up to 3 |
| Equipment | 4 | Up to 4, reduced for multiworld listings |
| Other-player item | 4 | Up to 3 (default 2 in multiplayer) |
| Soul | 8 | Up to 2, Souls mode only |
| Progressive Difficulty | 6 | Up to 1, when enabled |

Soul offers independently roll a 50% chance per available listing (0, 1 or 2). Progressive Difficulty has a 50% chance of appearing when enabled. The generation hook may reduce stock if there are too few reliably obtainable coins to afford all offers. The mid-range default v1.7.2 prices retain useful stock without making RNG checks mandatory or purchases overly cheap. Re-export or update old YAMLs if you want the new prices. The shop avoids starting map/equipment unlocks, small maps, starter equipment, Photo Camera and Sound Recorder. It stocks eligible larger maps and later optional equipment for your local unlocks. It never offers out-of-pool maps or free gear, and disables offers for already-owned equipment/maps or fully unlocked difficulty. Each listing can be bought once. Adjust prices (1–50 Phasmocoin) or disable the shop in Options Creator.

The shop is open immediately, with no map, objective-tool, Soul or difficulty milestone. Buy any visible offer when you have sufficient coins. A stocked Progressive Difficulty item unlocks the next difficulty even if you are still on Amateur. The original later-item selection rules for local maps and gear remain unchanged. One ordinary map key is still requested as a local early item when a shop is stocked and a non-shop map key exists.

**Multiworld listings:** in multiplayer, reserve 0–3 of the ordinary shop listings for randomized other-player items (default 2). These replace part of the four-equipment listing allowance rather than increasing the regular shop's seven-offer cap. Multiworld listings receive first priority when allocating the safe coin budget, followed by Souls/difficulty, equipment and maps, so a single expensive Soul cannot crowd them out. Adjust their price independently (default 4). Archipelago's generator can place an actual item from another player's game in these slots, respecting ordinary cross-world logic and placement restrictions. The shop displays the exact item and its recipient, and buying sends the reward to that recipient. A player may be offline when you purchase their item. If no compatible foreign item is placed, the unused listing and its temporary filler are removed before the seed is output. No Phasmocoin or local progression can be sold in these randomized slots. The listing count is the total per shop, not per other player. Two listings remain the default in a 3–5 player room; set it to three if desired. The number of actual foreign rewards and their distribution among players are not guaranteed for every seed, especially with locality constraints or tight check pools. No randomized foreign listings are added in solo play.

The client reserves the price, sends the corresponding one-time shop check to the Archipelago server, and the server sends the real item to its owner. Purchases persist across reconnects and client restarts, including purchases for other players. Use one dedicated client per slot. Never claim shop checks using another client or network tools; Manual integrations rely on honest play.

### Logic and item balance

The fixed shop listings contain the **actual** progression/useful items, removed from the normal item pool. Randomized other-player listings are ordinary Archipelago main-fill locations, so they also contain actual items rather than copies. There are no duplicate map or equipment unlocks. A stocked Soul is one of the configured required Souls and a stocked Progressive Difficulty item is one of the four difficulty upgrades. Purchases may now be required for victory and for ordinary checks. The number of ordinary checks is unchanged; each stocked listing adds one shop check and exactly one additional coin to the normal item pool whenever there is no tight-pool overflow.

The generator preserves real item classification and counts, and uses the full-stock coin budget as a conservative access rule. In the dedicated client you may buy an individual offer as soon as its actual price is affordable, regardless of prior unlocks. This allows any order without risking a coin-spending deadlock. Stock selection proves there are enough ordinary accessible checks for the entire shop budget independently of any fixed sold unlocks; it also reserves enough slots for remaining non-shop objective gear, including tools in bundles that require stocked gear. Randomized slots can contain foreign non-coin items. During fill, temporary local filler protects restrictive-locality setups; unused listings and their temporary filler are removed before progression balancing and output. The final access rules use the actual retained stock budget. AP's normal fill handles cross-player dependencies. The budget exclusively uses non-excluded ordinary checks and reserves at least one spare filler item for every excluded RNG check, including specific media objectives. If a combination cannot afford the stock safely, listings are reduced (or omitted entirely). Only enough coins to cover stock costs are treated as advancement for AP logic; spare coins are ordinary filler. Extra Souls can replace spare coins without changing the required coin supply, shop stock, or normal Soul progression count. Bought items satisfy the same progression rules as check rewards.

Use the dedicated client's Shop tab rather than marking purchase checks elsewhere. As with all Manual worlds, the local client's wallet is a trust-based restriction, not a server-enforced economic system.

## Default check and item totals

| Category | Checks |
| --- | ---: |
| Correct identification and survival / collect the bone | 20 |
| Optional objectives | 20 |
| Photos, videos and sound recordings | 30 |
| Perfect investigations | 0 |
| Ghost discoveries | 30 |
| Cursed object use | 7 |
| Nightmare map-win trophies | 10 |
| Ordinary checks | 117 |
| Shop purchase checks | Up to 7 |

With defaults, 107 ordinary checks are randomized and 10 map trophies are fixed. The world has 8 non-starting map unlocks, 9 non-starting optional equipment unlocks, 4 progressive difficulty unlocks and 86 ordinary filler slots before moving stock into the shop. Each item moved into the shop adds one Phasmocoin in its place; up to eight listings (including a possible progressive difficulty offer) yield up to 94 Phasmocoin. Total map and equipment unlock counts do not change. Stock size varies with the randomly selected maps, starting gear and safe budget. Of the 107 randomized checks, at least 37 are RNG-protected, plus any rare media rolls. At least one media check per map remains progression-eligible. Shop stock may be smaller depending on the media rolls, because no required currency is placed at RNG checks. Prices are configurable and stock is reduced if required for logic. Victory requires five distinct trophies, each earned with a Perfect Investigation on Nightmare by default.

## Install / generate

1. Close Archipelago Launcher and replace the old APWorld in custom_worlds, or use Install APWorld. Remove any duplicate/old Manual Phasmophobia APWorld. Keep the exact filename `phasmophobia_manual.apworld`.
2. Restart the Launcher, open Options Creator, select Phasmophobia (Manual), and export new player YAMLs.
3. Generate a NEW multiworld. Previously generated seeds must continue to use their original APWorld version.
4. Host the generated room, then open the dedicated Phasmophobia (Manual) Launcher entry and enter the server and your slot name.
5. Follow the received map/equipment unlocks and the displayed victory target.

## Validation

The release passes the bundled Manual static data validator, compilation, archive integrity checks, and an independent regression harness that exercises the actual hooks and Manual rule parser with stand-in Archipelago objects. Tests cover 1,876 varied option/seed combinations, both goals, all equipment modes, pool size clamping, starting-map selection/restore, fixed trophies, check toggles, objective gear gates, all-stock affordability, progressive difficulty, a complete progression route without collecting any RNG checks (including rare media), per-map media selection/restoration, required equipment and map restrictions, including sufficient non-RNG coins for all stocked items, open-shop rules, randomized cross-player location placement and fallback items, and shop wallet/receipt accounting, and 40 targeted two-player Soul seeds with the new defaults plus the previous prices, and 120 targeted 3–5 player configurations with two or three multiplayer listings. Separate client regression tests exercise the actual regular check button, /send, shop button, set-based queue, network packets, repeated clicks and cross-player receipt processing. Shop placement tests verify that each fixed local item leaves the shuffled pool, starting inventories do not contain shop copies, and all required/extra Soul copies and difficulty unlocks are accounted for exactly once. The generator never counts filler Soul copies toward its victory proof, while the client accepts any received copies toward the victory goal. The v1.7.3 solo hotfix also passed 200 default Souls seeds, 180 varied solo seeds, and 160 representative 2–5-player multiworld seeds using the actual AP restrictive-fill and CollectionState engine in an isolated harness, without requiring excluded RNG checks. v1.8.0 passes 2,116 option/seed tests and the client regressions, plus 200 default solo Souls, 160 default perfect Map Wins solo/multiworld, 240 varied solo and 120 varied representative multiworld perfect Map Wins native restrictive-fill harness tests. v1.9.0 preserves those rules and passes the same 2,116 option/seed and 720 native-fill cases against the 0.6.8 core; 80 deterministic seed plans, item pools, fixed placements and slots match the prior release. The new client panel test exercises widget creation and purchase dispatch headlessly, not an actual Kivy rendering session. Full Launcher generation and live Phasmophobia multiplayer with the refactored release should still be playtested.

Build from source: `python build_apworld.py`. Run tests without Archipelago installed: `python test_phasmo_options.py`.
