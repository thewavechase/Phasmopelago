# Changelog

## 2.0.2 — Map-size filters

- New independent Exclude large maps and Exclude medium maps toggles in the APWorld and Journal YAML Editor. Both default off.
- Excluded maps never appear in starting choices, generated checks, access items, shop listings, media rolls or victory trophies. Restricted variants keep their own map sizes. The map pool and victory target cap automatically.
- Existing seeds and IDs remain compatible. Use the new APWorld and generate a new seed to apply these filters.

## 2.0.1 — Journal hotfix

- Submit the all-three optional objectives check on an unlocked map once earned, even if not all possible objective equipment is unlocked. The logical reachability calculation remains unchanged.
- Other check restrictions, locked maps, pending receipts, and duplicate checks remain enforced. No APWorld or YAML update, seed regeneration, or server restart is required.

## 2.0.0 — Phasmopelago and the Journal

- Rebrand to Phasmopelago, with the creator-supplied logo and a portable, standalone Windows x64 Journal. The APWorld filename and internal game ID are unchanged.
- Integrated investigation checklist, equipment/truck inventory, visible actual Phasmocoin shop items, hints, chronological multiworld activity console with chat/commands, and persistent YAML editor.
- Optional paper dimming, black activity log, independent log text size, confirmations, adjustable truck equipment icons (72 px default), resizable/detachable docks and Reset Layout.
- Both Shop shortcuts display the affordable listing count. A Go back to Journal button returns from the shop.
- New seed defaults: progressive difficulty enabled; five distinct perfect Nightmare Map Wins; starting media equipment preserved. Unused local filler shop slots are removed from new seeds; no Phasmocoin can be purchased. Existing protocol IDs are retained.
- Legacy compatible rooms remain playable. Install this release's APWorld for new seeds; the Journal is a separate companion program.

## 1.9.0 — Maintenance and release validation

- No gameplay, default, balance, location, or item data changes. Keeps data version 14 and seed slot format compatible.
- Split Phasmophobia-specific map, equipment, media, victory, requirement, stock, affordability, wallet and client presentation code into focused modules; retain compatibility exports and the Manual framework.
- Share trophy requirement logic between client and generator; reuse requirement extraction across the gear and shop planners.
- Remove unused example RPG/fishing rules and sample options. Isolate shop UI and receipt handling from the inherited Manual client.
- Protect all 59 item and 1,348 location IDs with a release baseline. Add a modern APWorld version manifest, deterministic archives, canonical documentation sync, and 80 v1.8.0 seed-plan snapshots.
- Organize tests and scripts; add automated GitHub Actions validation pinned to Archipelago 0.6.8 and an opt-in full Generate.py smoke test.
- 2,116 logic cases, 720 isolated native-fill cases, client/receipt/widget tests, and archive integrity/reproducibility passed locally. Full launcher smoke and live Kivy rendering were not run in this environment.

## 1.8.0 — Perfect Map Wins and starting media equipment

- Require the in-game Perfect Investigation bonus on the same contract as the chosen Map Wins difficulty (enabled by default). All necessary randomized objective/media gear must be unlocked in both generator and client logic. No new trophies or location IDs; Souls is unaffected by the victory requirement.
- Guarantee Photo Camera and Sound Recorder from the start (enabled by default), in addition to random optional starting gear. Both are removed from the shuffled pool exactly once.
- Preserve previous seed behavior for tracker replay. Keep the separate ordinary Perfect Investigation checks off by default.
- Extend the solo reachable-route safeguard to sparse ordinary-check pools with Perfect Investigation checks but no optional-objective or media checks, even without shop stock.
- Verified 2,116 option/seed configurations, client regressions, and 720 isolated native AP restrictive-fill tests; no failures. The two new options still need live playtesting.

## 1.7.3 — Solo shop fill hotfix

- Fixes seed-dependent solo restrictive-fill failures (including default Souls mode) caused by the whole-shop currency threshold and dependent map/equipment unlocks.
- After AP plando and early-item distribution, the solo fill hook reserves a seed-randomized, actually reachable route to the full shop budget using existing progression items and existing reliable checks. All remaining items use the normal AP fill.
- No starting items, extra currency, shop price/stock changes, goal changes or item/location ID changes. Multiplayer placement is unchanged.
- Native AP restrictive-fill regression reproduced 5 failures in 30 baseline default solo Souls seeds; the fixed route passed 200 default solo Souls seeds and 180 varied solo seeds with the real AP Fill and CollectionState engine in an isolated harness. 160 representative 2–5-player native-fill tests also passed with two or three configured multiworld offers. Full Launcher generation should still be playtested.
- Existing YAMLs remain compatible; regenerate failed seeds with the new APWorld.

## 1.7.2 — Refined shop prices

- Adjusts default prices to Map 6, Equipment 4, Soul 8, Progressive Difficulty 6, and Multiworld Item 4 Phasmocoin.
- Keeps v1.7.1’s multiplayer-first stock selection, ordinary progression restrictions, and full-budget affordability proof. Smaller shops remain legal.
- The change avoids making purchases too inexpensive while retaining both or all three configured multiplayer listings in the tested default two- through five-player Soul seeds.
- Customized YAML prices remain respected; use the new values when generating a new seed.

## 1.7.1 — Shop balance hotfix

- Lowers default prices: Map 5, Equipment 3, Soul 6, Progressive Difficulty 5, Multiworld Item 3 Phasmocoin. Customized prices are still respected.
- Prioritizes configured multiworld listings when allocating the safe shop budget, followed by special unlocks, optional equipment and larger maps. A Soul no longer crowds out affordable multiworld slots.
- Retains the full-stock budget and RNG-protection checks, real shop rewards, and fallback behavior. Default two-player Souls seeds tested with 5–7 offers and both configured multiworld listings. Targeted 3–5 player simulations also kept all requested two or three multiworld listings, with 5–7 total offers.
- Existing YAMLs that explicitly list the old prices must be updated to use the new defaults. New seed required.

## 1.7.0 — Randomized media objectives

- Every enabled map rolls exactly one specific photo, video and sound capture at generation; only one recorded subject of each type is needed.
- Catalog of 69 media subjects, including the opt-in teammate-death captures, with map-specific eligibility and evidence equipment requirements.
- Rare, ghost-specific and cursed-possession media stay filler-only (including extra Soul copies); ordinary captures can hold progression. Common captures are weighted 3:1 and each map gets at least one common task.
- Exact rolls persist for tracker replay. Earlier names and existing item/location IDs are preserved; old tracker replays keep their original generic media checks.
- New seed required. Seasonal and custom-mode-only media are intentionally omitted.

## 1.6.0 — Extra Souls

- Adds Extra Souls (0–50, default 10), effective only in Souls mode.
- Extra copies have the same Soul name and ID and count equally in the client, but are classified as filler so RNG checks may reward them; required Soul copies remain protected.
- Extra Souls replace spare Phasmocoin after reserving the complete shop budget and fallback coins. The goal target, shop prices and stock selection stay unchanged. Tight pools safely cap extra copies.
- Native AP progression logic still proves victory without collecting RNG checks or extra copies.
- New seed required; prior tracker replays keep their original item pool.

## 1.5.0 — Optional RNG checks

- All 30 ghost discoveries and seven cursed possession checks remain playable but use native AP exclusion rules and a hard progression/useful item restriction, for every recipient.
- Required shop currency, Souls, map and equipment unlocks, difficulty upgrades and foreign progression go elsewhere; spare Phasmocoin and foreign filler/traps may still be awarded.
- Shop affordability, logical starting equipment, Soul capacity and small-pool overflow now reserve non-RNG placement space. Existing default prices, options and victory modes are unchanged.
- Validated 1,612 varied configurations with a progression route that does not collect RNG checks.
- New seed required. Old room tracker replays retain their earlier check rules.

## 1.4.0 — Always-open multiplayer shop

- Shop is open from the beginning; all new listings are purchasable once affordable. No map or difficulty milestone.
- Reserve up to three existing regular shop listings for items of other players (default two in multiplayer, zero in solo). Exact item and recipient are visible. Normal AP fill handles cross-world placement. A harmless local filler coin is a free fallback.
- Adds configurable other-player item price and count; retains the regular seven-listing cap, actual local unlock items and late local map/equipment selection.
- Fixed check buttons and shop sends on set-based Archipelago clients with a separate deduplicated outbox. Server receipts confirm local and cross-player checks.
- Tight-pool affordability proof reserves slots for all remaining objective gear, including checks needing a stocked tool.
- New seed required for multiplayer shop changes.

## 1.3.1 — Client-only hotfix

- Fixed clicking normal Manual checks and shop buttons when Archipelago stores checked locations as a set. Generation data and IDs are unchanged; existing v1.3.0 rooms can continue using the hotfixed client.

## 1.3.0 — Unique late-game shop progression

- Stocked maps, equipment, Souls and progressive difficulty are the actual original items, not bonus copies. Each normal slot freed by a shop purchase adds one Phasmocoin.
- Shop stocks only non-small maps and later optional gear; small maps, starter gear, Photo Camera and Sound Recorder stay in normal progression.
- Purchases require an ordinary progression milestone, normally two additional map unlocks. One ordinary map key is requested as a local early item. Difficulty purchases require Professional first.
- Shop selection proves the full-stock coin budget and prior milestones are achievable without purchasing any of its stock; purchases can now be required.
- Preserves two victory goals, Nightmare default, configurable prices, optional difficulty and objective gating.
- Requires a new seed and the updated dedicated client.

## 1.2.0 — Phasmocoin Shop, Souls and difficulty unlocks

- Renamed Ghost Goo to Phasmocoin and added a visible, seed-randomized shop with permanent server-recorded purchases.
- Shop offers extra map and equipment unlocks, occasional Souls and Progressive Difficulty; costs are configurable.
- Removed the Ghost Discoveries and Successful Investigations victory goals while preserving ordinary ghost checks.
- Added Souls victory (1–50 items, default 15; adjusted in very small pools).
- Restored Nightmare as the default map-win difficulty; six distinct wins remain required.
- Optional four-item Progressive Difficulty track from Amateur to Insanity.
- Preserved objective equipment gating; strengthened tight-pool generation against circular gear dependencies.
- Verified affordability, purchase-free logic, stage gating, and wallet receipt accounting with the included regression harness.
- Requires new seed generation and the bundled dedicated client.

## 1.1.0 — Faster investigations and more victory goals

- Randomized map pool size and configurable 1–5 starting maps.
- Configurable 0–14 starting optional equipment unlocks.
- Three goal modes: distinct map wins, distinct ghost discoveries, and successful investigations (repeat maps allowed).
- All-three optional objective and perfect investigation checks now require the relevant randomized objective gear; existing one/all-three checks are retained.
- New defaults: 10-map pool, 2 starting maps, 3 starting optional tools, 6 distinct Professional map wins, perfect investigations off.
- 117 default checks (107 randomized and 10 fixed trophies); Ghost Goo remains the sole filler.
- Preserves removal of DeathLink and updates the client goal label and documentation.
- Requires new seed generation.

## 1.0.0 — Updated original release

- Removed DeathLink from the available options and sample YAML. New rooms no longer activate DeathLink.
- Updated the installation guide, project credits, and copyright notice.
- All other gameplay settings, checks, unlocks, and victory requirements are unchanged.
- Replace the APWorld and export a fresh YAML for new rooms.

### Original release features

- 17 map unlocks, including four restricted variants, with configurable starting maps.
- Three equipment modes: free equipment, optional unlocks, and all-gear unlocks.
- 190 default checks, including ghost discoveries, media, perfect investigations, optional objectives, seven cursed objects, and map victories.
- Five configurable victory difficulties and 1–17 distinct map wins.
- Native Options Creator settings, default Nightmare goal.
- Ghost Goo filler and no account-level equipment mastery requirements.
- Dedicated Phasmophobia (Manual) Launcher entry.
- Includes source code, sample YAML and documented gameplay rules.
