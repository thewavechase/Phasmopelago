# Phasmopelago Journal — 2.0.2

A standalone companion for Phasmophobia (Manual) Archipelago. This is the official Phasmopelago 2.0 release, based on the tested Alpha 12 Journal and Alpha 11 APWorld. It includes a Go back to Journal button in the shop. Existing v1.9-compatible rooms can connect without a new seed; generate on v2.0.2 to use the new large/medium map filters in the YAML Editor.

The historical development notes below document earlier preview builds, not the current release behavior.

## Quick start (Windows)

1. Extract the portable Windows ZIP and launch Phasmopelago Journal.exe. Python is embedded in the program; Microsoft Edge WebView2 is normally already installed on Windows 11.
2. Enter the room's numeric port (for example, 12345), your exact case-sensitive player slot name, and the room password only if required. A numeric port uses the official Archipelago host automatically. Full custom server addresses are also accepted; use an explicit ws:// URL for a self-hosted server without TLS.
3. Once connected and synchronized, the Journal opens automatically. Use the connection indicator to disconnect or reconnect.

For source-based browser use only, install requirements-journal.txt with Python and run launch_journal.py (or Start_Journal.bat on Windows). This runs an authenticated loopback-only server. The printed local URL is private. No hosting account is needed.

## Alpha 12 — responsive layout and activity console

- Both inner dividers redistribute docked panel width without moving or resizing the native window. All visible panels fill the window; the navigation stays visible. Very narrow browser windows stack the panels rather than overflowing.
- Reset Layout in Settings restores only panel proportions; other preferences and saved YAML are retained. Truck icon default is 72 px.
- Ghost Discoveries and Cursed Objects are adjacent, with two compact ghost columns and no nested checklist scroll.
- Optional black activity console, independently adjustable log text size, and a live-room chat/command input. All use the existing authenticated room session; commands remain server-authorized.
- The shop is accessible from the truck coin box and the Journal section controls, both showing the number of affordable listings; detached truck and Journal windows open the shop in the main window.
- No APWorld replacement or seed regeneration is needed for this client-only update.

## Alpha 11 — layout, options and shop cleanup (in development)

- Resize all three docked panels independently. Equipment icon size is adjustable in Settings. Map and discovery lists no longer have internal scroll containers; ghost checks display in two side-by-side columns (one on very narrow screens).
- Unselected unlocked maps with an accessible check are tinted blue; selected unlocked maps remain green, locked maps remain red. Difficulty icons use white skulls on black.
- Hint points are visible in the truck above Remaining Equipment. The native browser confirmation is replaced with a parchment dialog that honors confirmation preferences and dark mode.
- The YAML editor automatically saves the latest valid document on the computer, including imported values; Reset defaults restores the new defaults. Progressive Difficulty is enabled by default, and Map Wins requires five perfect Nightmare investigations.
- Temporary filler for unused multiworld shop slots is removed from the generated location and item pool before progression balancing; no Phasmocoin listings survive in new seeds. Old rooms retain their original checks.
- The supplied final Phasmopelago emblem is used unchanged in the interface and as the Windows application icon. The application and APWorld are preview builds until explicitly published.

## Alpha 10 — streamlined live connection

- Player-facing demo and reroll controls, demo launcher, and public demo endpoints are removed. Simulated fixtures remain internal to automated testing to validate both victory modes and the native window.
- The connection form now accepts just a room port, automatically using the official archipelago.gg host. Existing full host:port and explicit ws:// or wss:// addresses remain supported. The player's slot name and optional password are still required by the applicable server.
- The Alpha 9 fixes for local filler shop coins and the truck illustration are included.

## Alpha 9 — truck inventory and shop fallback repair

- The truck illustration now references the packaged WebP file, and its layout has a reserved aspect ratio so the unlocked equipment remains visible. The Windows packaged startup test waits for the image and inventory icons to render.
- Local Phasmocoin fallback placements in randomized multiworld shop slots are hidden and cannot be purchased. Only the actual zero-cost, local, non-advancement fallback placements are collected automatically at inventory synchronization through ordinary Archipelago location checks and server receipts, once per location. No currency is fabricated or spent. Foreign rewards remain visible and purchasable. Existing v1.9 seeds and protocol IDs are unchanged.

## Alpha 8 — Windows startup repair

- A single packaged executable now embeds the native DLLs rather than distributing them as separate Internet-downloaded files. No Python installation or neighboring _internal folder is needed.
- The build tests real CLR initialization, WinForms/WebView2 assemblies, a native Journal window, and a JavaScript bridge round trip.
- The ZIP is unsigned. If Windows marks the trusted download as blocked, use the ZIP Properties Unblock option before extracting; do not change general Windows security settings. Startup errors now distinguish a .NET bridge failure from a missing WebView2 runtime.

## Alpha 7 — standalone desktop preview

- Phasmopelago Journal is the new application name. The original Phasmophobia (Manual) game identifier, location/item IDs, YAML options, and v1.9 APWorld are unchanged. The GitHub main release and branding are left alone until the official rebrand.
- Windows x64 native application with the original interface hosted in Edge WebView2. The portable package includes the Python interpreter and dependencies; the player does not need to install Python or open a browser. Windows 11 usually already has WebView2 Runtime; install the official Microsoft runtime only if missing.
- Native detached Journal, truck and activity windows use one local authenticated backend; the main window closes all detached windows when it exits. Import and export YAML via native file dialogs. The browser preview continues to work.
- Resize the truck at its left edge and activity at its right edge. Outer-window expansion is applied on release; the Journal keeps its measured width. If the display prevents further native expansion, horizontal scrolling maintains the content width. The truck image and cargo scale as the inventory gets larger.
- Shop listing types now say Location, Equipment, Soul, Difficulty, Multiworld, or Item. The standalone transparent Phasmocoin replaces the old dark-background sprite. The art assets are packaged as efficient WebP images; original images are preserved in Alpha 6/source art.
- Victory requests standard Archipelago release after sending the goal status in manual-release rooms; auto-release rooms handle it automatically, and disabled-release rooms remain under host control. The demo releases all remaining checks and grants the simulated rewards. Released shop listings do not spend coins during the active session; on reconnect the server provides checked locations but not a permanent distinction between purchased and released stock.
- The native wrapper, release permissions and frozen-package smoke test are included. Alpha 7 originally used one-directory packaging; Alpha 8 supersedes it with a single executable. A Windows GUI launch and real room playtest are still necessary before stable release. This unsigned preview is not an installer.

### Build on Windows (developers only)

Install Python 3.12 x64, open the source folder, and run `Build_Desktop_Windows.bat`. The generated ZIP is placed in `dist`. The Windows CI workflow builds and tests the executable; tagged stable release assets are published after the world and desktop validation passes. Players use the compiled ZIP and do not need these developer dependencies.

## Alpha 6 changes (historical)

- **Resizable panels:** drag the inner edge of either side margin to adjust its width and the Journal width; keyboard arrows also work when a resize grip is focused. Widths are remembered in local settings. On narrow displays, the side margins remain expandable bottom panels.
- **Pop-out windows:** use the pop-out controls on the Journal, Truck inventory or Activity log. All windows share the same authenticated local Python session; they do not open additional Archipelago connections. Use Dock back in a pop-out or the main window, or close the pop-out, to restore it. Pop-outs must be opened deliberately on each launch because browsers restrict automatic pop-ups. Window movement/resizing is controlled by your browser and operating system.
- **Remaining Equipment:** compact attached inventory panel with locked equipment and locked difficulty tiers. Hover an icon for its name and request a hint with its Hint button. It stays with the truck window rather than opening its own window. The Journal has an attached fallback when the truck is hidden; locked map details have their own hint button.
- **Hints:** a live request sends the standard server command for the exact locked item. The server determines hint costs and results; Progressive Difficulty can yield hints for multiple copies. Requests are confirmed, short-term duplicates are blocked across windows, and demo hints reveal only existing simulated placements. Hint messages and command results appear in Activity log. The YAML editor remains a player-options editor; no unsupported hint-cost field is inserted into player YAML.
- **Activity:** chronological order (newest at the bottom), autoscroll if already at the bottom, game-scoped item flags for colored item names, and distinct event styling. Existing All Players / My Activity filters remain.
- **Shop:** shorter header, no redundant open badge or local-recipient labels; Phasmocoin artwork for balance and prices, consistent icon dimensions, dark Archipelago icon background.
- **Dark mode:** optional dimmed parchment, off by default. The Soul count in the truck is hidden for map-win seeds.
- **Artwork:** new original dark motion sensor, three-green-lens D.O.T.S. projector, blue infrared thermometer, orange-screen spirit box and lit open igniter.
- No new APWorld or player option changes, no new runtime dependencies.

## Alpha 5 changes (historical)

- Dedicated map-win confirmation checkbox on each map in the Map Wins goal, labelled with the exact seed difficulty and Perfect Investigation requirement (when enabled). It uses the actual existing victory contract, with its normal logic and receipt checks. Souls mode does not show map-win contracts.
- Demo room supports changing the goal or rerolling a practice seed. Rerolling resets practice progress, randomizes maps, starting equipment, media checks, rewards and shop listings, and never affects a live room. Fresh plans use the existing map and equipment logic and are tested for reachability. The initial launch retains the familiar showcase room.
- Bigger truck inventory and activity margins; optional hide-starter-equipment setting (off by default). The **Remaining Equipment** button opens a locked-gear view, with a Journal fallback when the truck is hidden.
- Map cards have locally bundled original location-inspired thumbnails; locked maps are tinted red. Restricted variants use representative location art, not extracted game screenshots.
- Activity log shows received, sent and other players' item transfers from the current live connection, with player aliases and game-specific item names. All Players / My Activity filters. A reconnect does not replay historical room activity.
- Four main tabs: Journal, Shop, YAML Editor and Settings. Removed duplicate top-right wallet, Equipment tab, Journal/Shop navigation symbols and redundant checklist/shop shortcuts. Retained Settings/YAML symbols and victory submission.
- Difficulty offers display a skull; foreign shop listings use the supplied Archipelago icon. RNG markers are no longer shown, but all existing RNG placement restrictions remain intact.
- YAML import accepts progression balancing aliases disabled, normal and extreme, normalized to their canonical numeric values 0, 50 and 99.
- No new Python dependencies and no changes to the existing APWorld.

## Alpha 4 changes (historical)

- Five tabs: **Journal**, **Equipment**, **Shop**, **YAML Editor**, and **Settings**. The Journal contains the objective and investigation checklists, ghost discoveries, and cursed objects. All equipment cards and progressive difficulty details have their own Equipment tab.
- Warm brown textured outer cover, beige journal-paper panels, and dark ink. Updated original equipment artwork: infrared Thermometer, black Motion Sensor, standing-microphone Sound Sensor, and orange Sanity Medication bottle.
- A persistent **Truck inventory** in the left margin shows received equipment, Phasmocoin balance, Souls, highest unlocked difficulty, and unlocked-map count. The right activity log continues updating across all tabs. On narrow screens, both margins become expandable bottom panels.
- Settings independently enable/disable confirmation for completing checks and buying shop items, and show/hide each margin. All four options are enabled by default and persist between browser sessions and launches. Restore defaults is available. The settings file is stored in `%APPDATA%\PhasmophobiaJournal\settings.json` on Windows, or `$XDG_CONFIG_HOME/phasmophobia-journal/settings.json` (default `~/.config`) on other platforms. No credentials are stored. Disabling confirmations does not bypass locked-check, wallet, receipt or victory validation. Victory submissions still require confirmation.
- No new Python dependencies, gameplay or APWorld changes.

## Alpha 3 changes (historical)

- Persistent activity dock in the right margin, updating independently of the Journal, Shop and YAML Editor. Small screens use an always-visible, expandable bottom dock.
- Original realistic illustrated equipment icons for all 22 equipment types, plus Souls and Phasmocoin. Known equipment shop offers also use these icons.
- Original photographic aged charcoal journal-paper texture on the application background and panels.
- Both PNG assets are included locally; no wiki hotlinks, extracted game artwork, or external asset requests. The companion remains an independent unofficial project.
- World generation, item IDs, settings, shop prices, and check rules are unchanged.

## Alpha 2 changes (historical)

- Only three main navigation tabs: **Journal**, **Shop**, and **YAML Editor**.
- The Journal contains the objective summary, map checklists, unlocked equipment, difficulty, ghost discoveries and cursed objects. Section shortcuts scroll within the same page; they are not separate tabs.
- Connection opens at startup, automatically returns to the Journal on successful sync, and reappears on disconnection. The demo opens directly to the Journal. YAML editing remains accessible even without a room.
- Larger typography, checkboxes, shop buttons and option controls, with an original dark investigative field-journal theme. The YAML editor's form and preview layout is retained.
- No changes to the randomizer's generation logic, options, ID tables, item pool, prices, or network check rules.

## What is implemented

- Dashboard: current seed goal, checked/accessible locations, unlocked maps, equipment, balance and activity.
- Investigations: the actual seed's enabled location IDs and randomized media tasks. Checked, pending and inaccessible states. Victory contracts explicitly show Perfect Investigation when required.
- Equipment and difficulty: actual received items with the free starting gear rules from the APWorld.
- Ghost discoveries and cursed objects: separate lists, search and completion filters; no visible RNG markers.
- Shop: actual offers, listed recipients, one-time purchases and receipt-based balance. Uses the v1.9 shared wallet and queue logic. Never creates extra copies.
- Connection: AP 0.6.8-style WebSocket protocol with data package compatibility checks and explicit reconnect. Check validation occurs on the Python backend. Only deliberately selected checks and purchases are sent; confirmations are enabled by default and can be turned off in Settings.
- YAML editor: controls generated from the APWorld's options JSON, canonical v1.9 defaults, ordinary single-player YAML import, validation, live preview, download and copy. Imported advanced fields are retained (comments are not). Weighted/random values for the edited options are deliberately rejected rather than rewritten. Editing YAML does not change an existing seed.

## Important alpha limitations

- The browser fallback remains a local web application. Alpha 7 adds a portable Windows desktop build, not a signed installer.
- Live connection, local/foreign shop receipts, hint commands and replies, reconnect, duplicate receipt handling, and victory packets have passed a local mock Archipelago WebSocket room test. They have **not** yet been tested with a real hosted multiworld.
- Browser assets passed JavaScript syntax checking and HTTP delivery tests. A dependency-free JavaScript state/markup test exercises navigation, startup and synchronized connection transitions, independent searches and filters, separate Shop/YAML views, and activity updates while each tab is open. The HTTP smoke test verifies all eleven locally served art assets, persistent preference validation, hint authorization and duplicate rejection, progression-balancing aliases and demo reroll. The frontend test covers the four main tabs, anchored remaining equipment, pop-out/dock state, resize widths, dark mode, map wins, activity order and filtering, and visibility/confirmation controls. The Alpha 6 Chromium launcher was found but its executable is missing, so the real-browser suite could not run here. Real desktop pop-outs, visual browser regression and manual Windows testing remain outstanding. The optional real-browser regression is provided in tests/journal_browser.py.
- The demo starts with a v1.9-inspired showcase; newly rerolled practice seeds are locally simulated using shared logic and a validated deterministic reward plan, not the native Archipelago generator. Example remote offers are fictional and do not contact other games.
- Do not run two purchase-capable clients for the same slot at the same time: the AP protocol does not provide an atomic shop wallet, and two simultaneous buyers could overspend. Reconnect using one client if a check remains pending.
- Live rooms do not currently support the general chat console, automatic reconnection, or notification sounds. The existing Manual client remains available.
- Nothing is published to GitHub in this preview.

## Development / verification

Run from this extracted directory:

```text
python -m tests.journal
python -m tests.journal_demo
python scripts/protocol_ids.py
node --check phasmophobia_manual/journal/static/app.js
python -m tests.journal_frontend_fixture > journal-test-state.json
node tests/journal_frontend.js journal-test-state.json
# Optional: requires Playwright and a working Chromium executable
python -m tests.journal_browser
```

The Journal implementation resides in `phasmophobia_manual/journal/`: shared catalog, session, activity name resolution, demo planning, YAML editor, HTTP bridge, and frontend static files. The Alpha 11 generator changes preserve existing game/item/location IDs but intentionally change defaults and remove unused shop slots in newly generated seeds. The repository's existing generation tests and release process remain available independently. Do not build or publish a 2.0 APWorld until the new client has been playtested and release integration is explicitly approved.

## Next milestones

1. Validate the UI on Windows with a real browser, including touch/mobile, accessibility, and search.
2. Test existing hosted solo and multiplayer seeds with foreign shop rewards, Perfect Investigation wins, Souls, and reconnect.
3. Add optional desktop/WebView wrapper, installer or launcher entry and polish; retain the legacy Manual client.
4. Review YAML option UX (presets, contextual dependencies, advanced weight editing).
5. Run the complete release regression suite and ship only after the maintainer approves.
