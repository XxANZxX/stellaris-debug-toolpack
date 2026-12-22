# Debug Toolpack (DTP) — a Game Master toolkit for Stellaris

**This mod was made entirely with AI.** Every script, interface element, texture and translation was written by an AI assistant, guided and tested in-game by the author.

DTP was built to make life easier for **game masters** running multiplayer Stellaris sessions: rule enforcement, announcements, fixing things after a desync or a mistake, and quick changes, all from one in-game window, without the console.

- Game version: **Stellaris 4.6.x** ("Corona Borealis")
- Languages: **English, Russian, Simplified Chinese**
- Current version: see `dtp_toolpack/descriptor.mod`

| Mod in this repository | Version | Steam Workshop |
|---|---|---|
| **Debug Toolpack (DTP)** | 12.10.1 | [3824814333](https://steamcommunity.com/sharedfiles/filedetails/?id=3824814333) |
| **UI Overhaul Dynamic patch** | 12.10.1 | [3825575176](https://steamcommunity.com/sharedfiles/filedetails/?id=3825575176) |
| **Ethics and Civics Classic patch** | 1.2.0 | [3861148420](https://steamcommunity.com/sharedfiles/filedetails/?id=3861148420) |

## Installation

1. Download this repository (Code → Download ZIP) and unpack it.
2. Copy the `dtp_toolpack` folder **and** the `dtp_toolpack.mod` file into
   `Documents/Paradox Interactive/Stellaris/mod/`.
3. Enable **Debug Toolpack (DTP)** in the Paradox launcher.

When updating, delete the old `dtp_toolpack` folder first, so no stale files remain.

**UI Overhaul Dynamic users:** also copy `dtp_toolpack_uiod` and `dtp_toolpack_uiod.mod`, and enable the patch *together with* the base mod, loaded after UIOD and DTP. Update the patch together with the base mod — without the current patch the editors do not appear under UIOD.

**Ethics and Civics Classic users:** also copy `dtp_toolpack_ecc` and `dtp_toolpack_ecc.mod`. The patch needs both DTP and the [original mod](https://steamcommunity.com/sharedfiles/filedetails/?id=1100284147), which is not included here.

Load order with everything enabled: Ethics and Civics Classic → UI Overhaul Dynamic → DTP → DTP patch for UI Overhaul Dynamic → DTP patch for Ethics and Civics Classic. In multiplayer everyone needs the same mods in the same order.

## Repository layout

| Folder | What it is |
|---|---|
| `dtp_toolpack/` | The mod itself — only the files the game loads (`common`, `events`, `gfx`, `interface`, `localisation`, `descriptor.mod`, `thumbnail.png`). |
| `dtp_toolpack_uiod/` | Patch for UI Overhaul Dynamic. |
| `dtp_toolpack_ecc/` | Patch for Ethics and Civics Classic. |
| `tools/` | Generator, build passes, validators and offline tests. Not needed to play. |
| `docs/` | Full user manual in Russian (`MANUAL_ru.md`) and notes on the UIOD patch. |

## Hyperlanes panel (12.10)

Next to the quick marks (**Alt+K**). Mark systems in the list, then:

| Row | Actions |
|---|---|
| Between the marked | link every two marked systems (2–10 marks) or remove the lanes between them (2–20) |
| Center | add or remove lanes between the top system of the list and all marked ones (1–19) |
| Each marked system | one lane to a nearby system, or remove all its lanes (1–20) |

**Undo the last change** puts the lanes back as they were. There is one undo per game, shared by all admins. The panel needs the same "Planets" right as the marks.

## Descriptions of everything (12.9)

- Tooltips of civics, traits, policies, armies, zones, modifiers, anomalies, resolutions and quick grants show what each thing gives: the description, bonuses, penalties and special effects in the game's own words.
- 12.9.3 repaired the header of the Fleets tab.

## Ethics and Civics Classic patch (1.2.0)

The civics, ethics, authorities and other content of Ethics and Civics Classic appear in the usual sections of the DTP editor, after the game's own, with tooltips in English, Russian and Chinese. If a government needs a certain ethic, the patch sets it first, and shows NOT DONE if the game still refuses.

The patch ships its own `interface/dtp_editor_windows.gui`, so rebuild it with `tools/make_ecc_patch.py` whenever that file of DTP changes.

## Quick grants, calculator, active bonuses (12.1–12.8.8)

- **Quick grants:** resources, monthly income and bonuses for many empires at once — players, AI, a federation or A's subjects — with a list of recipients to review before anything is granted. 511 effects, each with its own in-game icon.
- **Calculator:** amount and term are typed with on-screen digits or the keyboard (digits, Alt+digit, numpad minus, Backspace, Delete). Click the amount or the term field to choose what is typed. The term is 1–500 years or permanent; monthly income shows its total per year and for the whole term.
- **Active bonuses:** what was granted to whom; remove one effect, from one empire, or everything DTP granted.
- **Targets A and B**, group selection of recipients, **Planets A** and **Fleets A** lists to pick a world or fleet of empire A straight from the toolpack.
- **Relics and exhibits** tab, reworked leaders, technologies, traditions and edicts, more diplomacy and federation tools, game-master access rights and confirmations.
- **System marks:** red labels on the galaxy map are visible again (12.8.0); the experimental map pointer ("Map tool", 12.6) was removed.
- This repository holds the Standard window size (1280×900 and up); the UIOD patch is updated with every release.

## Stellaris 4.6, Ideology and absolute ethics (12.0)

- **Built on the Stellaris 4.6.0 game files.** The planet, fleet and starbase windows, the main interface, game rules and shared triggers are regenerated from 4.6 — the planet window's new ideology block is back.
- **Fixed:** MegaCorp-related buttons (4.6 renamed the scripted trigger `has_megacorp` to `has_megacorp_dlc`; the generator now picks it up from the game files).
- **New "Ideology" tab** in the Empire Editor (Willpower DLC), using the 4.6 effects `create_ideology`, `adopt_ideology`, `abandon_adopted_ideology`, `destroy_ideology`, `add_ideological_strength`, `reroll_tenets` and `declare_ideological_rival`: create an ideology (from A's ethics, of any of the 9 types, or with B's tenets), adopt B's, abandon, destroy, strength +100 … +5000 / −500, reroll tenets (all tiers or one), declare B an ideological rival. The game has no effect that adds a single tenet.
- **Absolute ethics** (3 points): a third column in "Ethics & authority"; authority changes swap absolute ethics too. The Game Master's closed ethic (1 point) is removed while an absolute ethic is set — together they exceeded the 3 points and the game rejected the government.
- **`inline_script` objects:** 4.6 declares some edicts, traits and starbase buildings through top-level `inline_script` blocks. `eddata.py` and `cwtcheck.py` now expand them like the game does, so they appear in the editor and in the reference check.
- **Faster editors:** every tab of both editors is its own event window (`interface/dtp_editor_windows.gui`, `interface/dtp_planet_windows.gui`); the game creates only one tab's buttons when it opens. Tabs are event options in the column on the left.
- **DTP strips on top:** the planet and fleet strips are placed at the end of their windows, so the game's side panels no longer cover them.
- Editor windows can be dragged only within the screen: tested in 12.0 — even an inner container with `respect_parent_boundaries = no` and its own background stays on screen inside an event window.
- **New checks** (run on every build): `tools/scopecheck.py` (scopes of every effect and trigger against the game's own `script_documentation`, 85,000 checks), `tools/deepcheck.py` (raw variables in tooltips, unset variables, flags, event targets, unused sprites, vanilla key collisions, multiplayer-unsafe triggers …), `tools/prune_unused.py` (removes unreferenced textures left over from older builds). `tools/i18n_gameloc.py` refreshes the game-localisation snapshots for a new game version.
- **UI Overhaul Dynamic patch** rebuilt for 12.0. Until UIOD itself is updated for 4.6, its planet window has no ideology block (`ideology_window` error in `error.log`) — that is UIOD's, not DTP's.

## Fleets & Armies, prebuilt designs, editors in their own windows (11.8–11.9)

- **New "Fleets & Armies" tab** in the Empire Editor: **37 ship types** with the game's icons — military, bioships (all growth stages), offspring, Ember, paladin, star-eater, science ships, constructors, colony ships, transports. Design of empire A by number or any, or a copy of recipient B's design; count 1–100; location (A's capital, planet P, fleet F's system, B's capital); admiral (the selected leader or a new level 1/5/10 one).
- **A red mark on a type** means empire A has no design of that type. In **force mode** the ship is still created: from another empire's design or, if nobody has the type, from a **DTP prebuilt design** (29 designs for 45 ship sizes, regular components; they never show up in empires' design lists). Bioships use the game's `growth_stages`.
- **Fleet F:** stance, cloaking, admiral, all ships → selected design, repair (hull, armor and shields), 50% damage, return from MIA, go home, lease for 1/5/10 years, permanent transfer to recipient B.
- **Armies:** 70 army types on planet P or straight into transports, of any species of the empire.
- Civilian ships (science, construction, colony) are created one per fleet, as the game requires.
- **FPS:** the Empire and Planet editors are now **separate event windows** (`interface/dtp_windows.gui`, events `dtp.1995` / `dtp.1996`) and cost nothing while closed — before, about 16,800 buttons in `maingui` were checked every frame. Close them with the **Close** button. These windows can't be dragged (the game does not move event windows).
- Planet strip: while the planet editor is open, **To editor** switches it to this planet, **»** reopens the window.
- Technologies: the red mark only shows on techs the game really won't give this empire. Leaders: an **Experience** row (+250 / +1000 / +5000 / +20,000). An opposite leader trait is removed automatically.
- Other game languages (German, French, Spanish, Polish, Portuguese, Japanese, Korean) show English text instead of raw keys.
- **Memory:** every DTP scripted effect and trigger has the `optimize_memory` tag (see `common/scripted_effects/99_advanced_documentation.txt` in the game): without it the game stores a copy of the body at every call site. Main menu: **~3.8 → ~3.1 GB** (with other mods installed). Set `DTP_NO_OPTMEM=1` when generating to build without it.
- **Testing:** `tools/cwtcheck.py` checks every reference against the CWTools rules for 4.5 (238,000 references, 0 errors); `tools/selftest.py` builds a separate in-game test mod (console: `event dtpst.1`) — 52 of 52 checks pass.
- **The UIOD patch changed** — update it together with the base mod.

## Leaders, Technologies and Edicts (11.7)

Three new tabs in the Empire & Species Editor (they work on empire A).

| Tab | What it does |
|---|---|
| Leaders | pick the next leader (by class), the ruler or the heir; level 1–10 and +1000 XP; age, immortality, aging; class and gender; rank (regular / renowned / legendary); unassign, remove from the council; random traits, remove negative / positive / all traits; create a new leader of any class and **any species of the empire** (the species picker of the species tabs is shared); give to recipient B; kill. Trait cards: official, scientist, commander, shared and negative — **763 traits** read from the game files with their icons and bonuses |
| Technologies | **679 technologies** by area, repeatable and special ones; research in bulk up to tier 1–5 per area or for all areas (only what the empire may get by the game's rules — `can_research_technology`; everything in force mode); finish current research, +25% / +50%; copy all technologies of recipient B |
| Edicts | **171 edicts**, campaigns, ambitions and sacrifices (grouped by file), enacted for free |

- The game has no effect that removes a researched technology or cancels an edict, so DTP can only add them.
- Leader trait icons in 4.x are drawn by the game in layers (a dark symbol on a coloured background); DTP cards for them have a light icon slot.
- Trait names that the game builds from leader-scoped scripted localisation (Backup Clone, Imperial Heir, Chosen, …) use their plain variant in the editor, so no "Wrong scope" errors appear.

## Memory (11.7.2–11.7.5)

Measured in the main menu (RTX 4060): vanilla 2.3 GB, DTP 11.6 ~3.7 GB, **DTP 11.7.5 ~3.5 GB** with the three new tabs; startup ~21 s.

Diagnostic builds (one part removed at a time) showed that almost all of DTP's memory is button effects (~650 MB), the conditions they use (~450 MB) and the dispatch events (~350 MB); interface files, textures and localisation cost almost nothing. Findings:

- **Scripted effects called from buttons are expensive per definition.** In 11.7.2 the optimizer turned 3,075 small repeated button stubs into shared scripted effects, which added ~1.5 GB. Unused definitions cost nothing (3,000 dummy effects or 5,000 dummy triggers: no change), and inlining shared trigger blocks made no difference. The optimizer no longer extracts the dispatch stub, and the generator warns if more than 50 shared effects appear.
- **Dispatch events:** the rights check, the target check and the result are now written once per event instead of in each of 5,815 actions (an action number range selects the code and the check; the body runs only when the check passes). Event scripts: 12 → 6.8 MB.
- **Card frames and marks** (green "has it" frame, red "forbidden" mark — about 4,500) are display-only elements with `alwaysTransparent`, the click goes to the card underneath; they no longer repeat the card's conditions and action.
- Identical actions share one action number.

## Compatibility and Stellaris 4.5.3 (11.6.1–11.6.6)

- Built on the **Stellaris 4.5.3** game files.
- **DTP no longer replaces any game script file as a whole.** It only redefines what it changes: 16 of ~218 game rules (`common/game_rules/zz_dtp_rules.txt`) and 16 of ~464 scripted triggers (`common/scripted_triggers/zz_dtp_game_triggers.txt`). The game uses the last loaded definition of a rule or trigger (tested in 4.5.3), so every other rule and trigger stays as the game or other mods define it. Earlier versions shipped whole 4.5.2 copies, which erased new 4.5.3 triggers (ethics attraction, multiple-star systems, Ocean Paradise) and undid 4.5.3 habitability fixes.
- **Better Colony Automation:** BCA redefines the top-left flag window, where the DTP icon used to live. The DTP icon and panel now live in the `maingui` window (`interface/dtp_planet_editor.gui`), so both mods work together without a patch.
- Localisation only uses characters that the game's own localisation uses for that language (the validator checks this); unknown characters caused "Failed conversion of utf8 string" in `error.log`.
- **File size:** an in-game test (4.5.3) showed that interface, event, scripted effect and trigger files of 3.6 MB are read completely. The old assumption of a ~1 MB per-file limit was wrong.

### Compatibility patch builder

The game cannot merge windows: when two mods redefine the same window, the definition from the file that is read last (by file name) wins. `tools/make_compat_patch.py` builds a patch for any set of interface mods: it finds which file of which mod defines each window DTP embeds into, embeds the DTP elements there and puts only the changed files into a small patch mod (load it last).

```
python3 tools/make_compat_patch.py --game <stellaris> [--base <UIOD folder>] <mod folder> [<mod folder> ...]
```

Mods are given in load order. `--base` marks mods whose windows are already covered by their own DTP patch (for example UIOD), so their files are not repeated. The UIOD patch is built with the same code (`tools/make_uiod_patch.py`). Tested against 14 interface mods (Gigastructures, Better Colony Automation, StellarisPlus, Celestial Arkships, SmolUI, UIOD Triple and others).

## Movable windows and bonus tooltips (11.6)

- Every DTP window can be dragged with the mouse, the same way as the game's own windows (`moveable = yes`, `respect_parent_boundaries = no`): the icon with the panel at the top left (by its plate), the strips in the planet, star, starbase and fleet windows (by their background). Since 11.9 the empire and planet editors are event windows and can't be dragged.
- Empire editor tooltips show what each item gives — species traits, civics (with their description), ethics, authorities, ascension perks and policies — using the game's own modifier names. The real localisation keys of game modifiers are listed in `tools/i18n/game_modloc_keys.json`, so no bonus name is left empty.
- Fixed empty bonus names in the planet editor's Modifiers tab.
- **The UIOD patch changed** — update it together with the base mod.

## Performance fix (11.5)

The game copies every scripted effect / trigger into **each place it is called**. DTP used to call the same shared logic (player index, targets, log, editor targets) from each of ~9,600 buttons, which added gigabytes of RAM and very long loading. Since 11.5:

- a button only stores its action number and fires a hidden event; the shared logic and every button's action are written **once** in those events (`events/dtp_dispatch_*.txt`, routed through `dtp.29999`);
- the open editor uses one shared target (`dtp_pv` planet, `dtp_ev` empire, `dtp_evs` species) instead of 16 per-player variants in every condition, so each editor is open for one player at a time;
- calls with constant parameters are turned into ready, parameter-free definitions; repeated condition blocks are moved into shared scripted triggers; long internal names are shortened (`tools/optimize.py`).

Nothing was removed — every feature works as before.

## Simplified Chinese (11.4)

The Chinese localisation is generated from the English texts by templates (`tools/i18n/zh_map.json`, numbers, `$keys$` and `[script]` are placeholders). Game terms (traits, civics, buildings, deposits) come from the game's own official translation.

## Planet & System Editor (11.3)

A separate window for **any** planet, not only your own. Open a planet or star window and press **Planet editor** on the Toolpack strip (the planet becomes selected), or use the Planet section of the panel.

| Tab | What it does |
|---|---|
| Planet type | 55 planet classes: habitable, special, uninhabitable |
| Size & colony | size, planetary ascension tier, colony for empire A, transfer to B, destroy the colony, terraforming, repair/demolish, deposits and features as a whole |
| Star & system | 27 star classes (the system mark is kept), mining and research stations, astral rift, random anomaly / dig site, survey |
| Deposits | 592 deposits: energy, minerals, food, special, blockers, orbital |
| Districts / District zones / Buildings | 147 districts, 143 zones (placed into a fitting district), 415 buildings by category; an **Add / Remove** switch at the bottom |
| Anomalies & dig sites | 326 anomaly categories (one anomaly per planet) and 123 dig sites |
| Designation | 101 colony designations |
| Planet features | 70 natural features |
| Population | any species of empire A (species picker shared with the empire editor), amount from the calculator; remove 10/25/50/100% |
| Modifiers | 36 Toolpack planet modifiers (strength/duration calculator) and 300 game bonuses and penalties with coloured tooltips |
| Hyperlanes | system 1 = the selected planet's system, system 2 = a remembered one: add/remove the lane between them, linked wormholes, isolate a system, lane to a nearby system, the neighbour list (remove a lane or make it system 2), lanes to/between/off the marked systems; close wormholes and gateways to everyone or to all but empire A (the game cannot delete them) |

- The requirements (`potential`, `allow`, `prerequisites`) of buildings, districts, zones, deposits and designations are read from the game files (`tools/pedata.py`). A red **!** means the game normally forbids it (force mode only), a green frame means the planet already has it.
- The game's always-present `maingui` window is moved from `main.gui` to `interface/dtp_planet_editor.gui`, where the DTP icon and panel live, so mods that replace `main.gui` do not touch it. Since 11.9 the editor itself is a separate event window (`interface/dtp_windows.gui`). The green frames and red marks are shared per grid slot (their logic is in the script files, not in the GUI file).
- The main panel's Planet and Buildings sections were merged into the editor.

## Empire & Species Editor (11.2)

A separate window that works like the game's empire designer, but for a game already in progress. Open it with **Open the empire & species editor** in the State section (or from the Modifiers section). It edits empire A.

| Tab | What it does |
|---|---|
| Ethics & authority | regular and fanatic ethics, gestalt consciousness, every authority. Switching to a hive mind or machine intelligence sets the ethic and trait and removes incompatible civics; if needed the empire gets a new organic or machine species with the same name and homeworld |
| Civics | every civic in the game: regular, megacorp, hive mind, machine, special |
| Traditions / Ascension perks / Policies | whole tradition trees, perks, an option for every policy |
| Species traits | every species trait: organic, robotic, ascension, habitability |
| Species rights | citizenship, living standard, military service, slavery, purge |
| Species portrait | the species class and every portrait of that class |
| Look & name | ship set, city style, random flag, empire name (32 presets) |
| Modifiers | 36 Toolpack modifiers and 24 game modifiers, with a strength/duration calculator (strength 1 = 1%, minus = penalty) |
| Leaders / Technologies / Edicts | see **11.7** above |

Traits, rights and portrait work on **any species of the empire**: a species picker (up to 40 species, 4 per page with arrows) sits at the top of these three tabs.

- The game's own rules are checked: ethic points, opposite ethics and the `potential`/`possible` requirements of civics, authorities, traits, perks, traditions and policies are read from the game files (`tools/eddata.py`).
- Anything the game normally forbids gets a red **!** and can only be set in **force mode**. A green frame means the empire already has it. Ethic points (3 total) are only enforced outside force mode.
- Icons are the game's own textures.
- Since 11.9 the editor is a separate event window (`interface/dtp_windows.gui`), like the planet editor.

## Getting HOST status

- **New game:** the first player empire (the host, player 0) automatically becomes the HOST.
- **Single player:** *Access* section → *Become HOST*.
- **Multiplayer:** *Request status (vote)* — every player gets a For/Against window.
- The HOST can transfer the status (the other player must accept), resign, and grant other players individual rights.
- Players without any rights do not see the DTP icon or panels — even before a HOST exists. In single player the panel is always visible.

## Game Master role

When an empire becomes HOST, it is offered the **Game Master role** (a window explains it; you can decline).

- The empire becomes a special "Game Master" country type (like a Fallen Empire) with a closed "Game Master" ethic.
- Sees the whole galaxy, every fleet and empire; contact with everyone. Intel, encryption and decryption 1000.
- Research and resources ×1000, storage +1,000,000, stability +50, no pop growth.
- Not accepted into the Galactic Community and does not trigger its formation, but can see its window.
- Nobody can declare war on the GM or close borders to it; the GM itself can do anything. No megacorp/syndicate branch offices on GM planets.
- You cannot play as a normal empire with this role. Drop it any time: *Access* → *Resign Game Master role*.

## Sections

| Section | What it does |
|---|---|
| Home | current target, quick actions, number input |
| Game Master | monsters, leaders, map tools, situations, crises (incl. Cetana and the Great Khan), announcements, balance packages, all technologies, player summary, session timer, Galactic Senate, Game Rules |
| Empire | pick empire A (changed) and recipient B (receives) |
| Systems | marking systems (see below) |
| Resources / Modifiers | stockpiles, monthly income; fleet modifiers (empire and planet modifiers are in the editors) |
| Planet | the **Planet & System Editor** |
| Fleet | repair, teleport, transfer, delete, **Fleet Builder** (type, count 1–100, spawn point); "+ N ships" button in the game's fleet window |
| State | the **Empire & Species Editor**, technologies, traditions and perks from B, edicts, cooldowns, force mode |
| Diplomacy | relations, trust, borders, truces, vassals, war, **White Peace A ↔ B** |
| Access | HOST status, player rights, Game Master role |
| Log | every action by every player, built-in self-tests |

## Systems: marks

- **Red markers** — every marked system gets a red "● MARKED" label on the galaxy map (visible to all players; can be switched off). Removing the mark removes the label.
- **Marker Ship** — a cloaked HOST ship (cloaking 1000) with extreme speed and an instant jump drive. Right-click any system on the galaxy map: every system it enters is marked. *REMOVES* mode clears marks the same way.
- **Navigator**, the DTP strips in planet / star / starbase / fleet windows (Alt+M), and bulk actions on all marked systems (claims, outposts, transfer, make ownerless, expand, clear).
- The strips also have **Select** (shows "✔ Selected" once chosen), **Planet editor** (planet strip), **Edit this empire** (makes the owner empire A) and **Give to this empire** (makes the owner recipient B).

## Game Rules (war ban)

- **Hard mode** — like the "Defensive Wars" policy: a banned empire cannot declare war at all (button greyed out, "GM War Ban" modifier).
- **Soft mode** — war is allowed but is a violation; the GM punishes or forgives.
- Galaxy-wide, personal or protective bans, with a term in years or indefinite, optionally covering AI empires.

## Interface

- Every section has a banner, button groups are framed, and most buttons have icons. Wherever the game has an icon (ethics, civics, authorities, traits, resources, game modifiers) its own texture is used (`interface/dtp_gameicons.gfx`); the rest are drawn by `tools/icons_dtp.py`.
- Text on icon buttons is shifted right with leading spaces so it never covers the icon (checked for both Russian and English).

## Building from source

The mod was generated by `tools/gen3.py` (Python 3 + Pillow). The generator reads files from your own Stellaris installation (`interface`, `common`, `gfx/map`), so they are not included here:

```
python3 tools/gen3.py <out_dir> <stellaris>/interface <stellaris>/common <stellaris>/gfx/map
python3 tools/validate2.py <out_dir> <script-docs-dir> <stellaris>/interface <stellaris>/common <stellaris>/localisation
```

Since 12.2 releases are built by passes applied to the previous build (`tools/quick_marks.py` … `tools/fix1210.py`); a full regeneration from scratch does not complete at the moment. The offline tests run against `dtp_toolpack/` by default:

```
for t in tools/test_*.py; do [ "$t" = tools/test_ecc.py ] || python3 "$t" || break; done
```

`tools/test_ecc.py` checks the Ethics and Civics Classic patch and needs the `common` folders of the game and of that mod: `python3 tools/test_ecc.py <game common> <mod common>`.

English texts come from `tools/i18n/en_map.json`, Chinese from `tools/i18n/zh_map.json` (the editor's texts are written in both languages in `tools/editor3.py`).
The editors are built by `tools/editor3.py` and `tools/planet3.py` (run from `gen3.py`) from the game data read by `tools/eddata.py` and `tools/pedata.py`. Button keys are shortened to hashes when the files are written, so the GUI files are smaller; button effects, scripted effects and triggers are split into parts of a few hundred KB.

## Reporting bugs

Please attach `game.log` and `error.log` from `Documents/Paradox Interactive/Stellaris/logs`, and your mod list.

## License

[MIT](LICENSE) — you are free to use, change and redistribute this mod. Pull requests and forks are welcome.

---

Stellaris is a trademark of Paradox Interactive. This is an unofficial fan mod. Some files are modified copies of game files (as usual for Stellaris mods) and require the game to be useful.
