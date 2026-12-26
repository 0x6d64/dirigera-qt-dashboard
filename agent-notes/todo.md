# Open topics

Working backlog for the Dirigera Qt dashboard. It started from the initial repo
review and the `dirigera` 1.6.1 / Python 3.12 migration and now also holds the
later reviews, owner requests and feature work. Plans for the items live in
`implementation-plan.md`.

**Priority:** `A` = blocker (crash, broken core flow, security) · `B` = should fix
soon (correctness, maintainability) · `C` = nice to have.
**Effort:** `S` = under 1 h · `M` = 1–4 h · `L` = more than a day.
**IDs:** every task has a unique `t-<number>` ID. IDs are never reused; new tasks
take the next free number (see `AGENTS.md`).

## Correctness & runtime bugs

- [x] **t-1 [A·S]** Fix on/off toggle logic: `state == Qt.CheckState.Checked` compares `int` to an enum and is always `False` in PyQt6 6.12 (verified), so any toggle sends "off" — devices can never be switched on from the UI *(dashboard.py:404,461)*. Use the `toggled(bool)` signal or `Qt.CheckState(state)`.
- [x] **t-2 [A·S]** Fix `light.is_on` → `light.attributes.is_on` *(dashboard.py:403)* — raising `AttributeError` blocks every light widget.
- [x] **t-3 [A·S]** Fix `outlet.is_on` → `outlet.attributes.is_on` *(dashboard.py:460)* — same crash for outlets.
- [x] **t-4 [A·S]** Fix room lookup: `device.room` is a pydantic `Room`, not a dict, so `room.get("name")` raises *(dashboard.py:559)*. Use `device.room.name` and fall back to "Unknown Room" when `room is None`.
- [x] **t-5 [B·S]** Restore UI state when a command fails — checkboxes/sliders keep the new value after a failed PATCH *(dashboard.py:494–540)*. Reload the device or revert the control on error.
- [x] **t-6 [B·S]** `Hub()` construction never contacts the hub, so a wrong IP/token still shows "Connected" and only fails at refresh *(dashboard.py:282–303)*. Do a lightweight authenticated probe (e.g. `GET /home`) during connect.
- [x] **t-7 [B·S]** A failed Refresh leaves the dashboard blank because the lists are cleared before fetching *(dashboard.py:310–313)*. Build the new widgets first, then swap them in.
- [x] **t-8 [C·S]** Render scene icons as readable values instead of `Icon.SCENES_…` enum reprs *(dashboard.py:480)*, or drop the icon label.
- [x] **t-9 [C·S]** Rename `DiscoveryThread.finished` — it shadows the built-in `QThread.finished` signal *(dashboard.py:41)*.
- [x] **t-10 [C·S]** Remove the unused `device_widgets` registry or use it to update widgets in place instead of rebuilding *(dashboard.py:133,336)*.

## dirigera 1.6.1 migration follow-ups

- [x] **t-11 [A·S]** Fix `generate_token.py`: `dirigera.create_token()` does not exist (also not in 1.2.x) *(generate_token.py:32)*. Use the `dirigera.hub.auth` flow (`send_challenge` + `get_token`) or call the library's `generate-token` console script. Update README usage accordingly.
- [x] **t-12 [C·S]** Add blind up/down/stop controls using the new `BlindsStateEnum` / `Blind.set_state()`. *(superseded by t-45 for the card design; implemented there, capability guard fixed and verified offscreen)*
- [x] **t-14 [C·M]** Add light color temperature / color controls (`set_color_temperature`, `set_light_color`). *(control logic; visual polish in t-42 and t-45)*
- [x] **t-15 [C·L]** Expose adaptive light profiles via `hub.get_adaptive_profiles()` and `activate_adaptive_profile()`. *(done on `feat/adaptive-profiles`: a picker on each light card and a delayed refresh show what the hub applied; "Off" as a command followed in t-95; checked on the real hub by the owner, 2026-12-26)*
- [x] **t-16 [C·L]** Replace manual Refresh with live updates using `Hub.create_event_listener()` (websocket). *(done on `feat/live-events`: events prompt one coalesced refresh, the poll is the fallback; checked on the real hub by the owner, 2026-12-26)*

## UI responsiveness

- [x] **t-17 [B·M]** Move `connect_to_hub()` and `refresh_devices()` network I/O off the GUI thread *(dashboard.py:282-358)*. Use a worker `QThread` and disable buttons while loading. *(done: `ConnectWorker` / `RefreshWorker`; widgets are only touched in GUI-thread slots; `closeEvent` waits for a running worker)*
- [x] **t-18 [B·S]** Debounce slider commands: `valueChanged` currently fires one PATCH per tick *(dashboard.py:424,446)*. Send on `sliderReleased` or via a short `QTimer`. *(done: `LabeledSlider.committed` fires on release after a drag and after a 300 ms pause for track clicks, keys and wheel, which were previously never sent; unchanged values are not resent)*
- [x] **t-19 [C·S]** Preserve scroll position and avoid a full widget rebuild on Refresh.
- [x] **t-56 [A·S]** Auto refresh: nothing refreshes on a schedule, so values change only when the user presses Refresh — a light switched from the IKEA app or a wall switch stays wrong indefinitely, and the stale caption only appears after a *failed* refresh, so silently old data is never marked (`design-doc.md` §1 principle 1, §10.2). Add a `QTimer` calling `refresh_devices()` on a fixed interval (start with 30 s), paused while no hub is connected, while a fetch is already in flight (`_refresh_worker`), and while the window is minimised; show the interval and last-update time in the header or status line, and record the behaviour in `design-doc.md` §10.2. Distinct from t-16 (websocket push), which is unprioritised and which §10.3.1 says the design must not depend on. A poll triggers the full rebuild, so scroll position and in-progress slider drags are lost — either land t-19 first or skip the rebuild when the fetched data is unchanged.
- [x] **t-79 [B·S]** Refresh after a scene activation: activating a scene changes devices, but the Rooms view shows the old values until the next 30 s poll (user feedback, 2026-11-21).

## Network discovery

- [x] **t-20 [B·M]** Make discovery less dependent on MAC OUI guessing — `54:EF:44` is generic Espressif and the list can go stale *(network_discovery.py:13)*. Prefer an API probe or mDNS/SSDP, keeping OUI as a fallback.
- [x] **t-21 [B·S]** Fix large-subnet scanning: for networks > 512 addresses only the first /24 is scanned *(network_discovery.py:108–111)*. Iterate all /24s with a total cap.
- [x] **t-22 [C·S]** Make worker count and per-IP timeout configurable, and add a user-visible scan scope.
- [x] **t-23 [C·S]** Avoid scanning VPN/virtual interfaces, or let the user pick the interface.
- [x] **t-24 [C·S]** Deduplicate scanned networks — multiple interfaces can report the same subnet and double the scan time *(network_discovery.py:24–41)*.
- [x] **t-25 [B·S]** Fix discovery UX: the progress dialog's Cancel button does nothing, and clicking Discover again spawns a second concurrent scan *(dashboard.py:237–253)*. Disable the button during the scan and wire Cancel to stop the thread. *(2026-11-21 review: Cancel now calls `QThread.terminate()`, which is unsafe for a thread running Python and leaves the scan's pool threads running — replace it with a cooperative stop flag checked by `discover_dirigera_hubs`)*

## Error handling & configuration

- [x] **t-26 [B·M]** Replace broad `except Exception` blocks with specific handling plus logging *(dashboard.py:48,151,298,355,501–539)*. Discovery failures are currently swallowed and appear as "no hubs found". *(done: workers log and keep one thread-boundary catch-all each; discovery failures show "Discovery failed: …"; a failing probe no longer aborts the scan)*
- [x] **t-27 [B·S]** Surface `config.ini` parse/read errors instead of ignoring them silently *(dashboard.py:137–152)*.
- [x] **t-28 [B·S]** Resolve `config.ini` relative to the script/home directory instead of the current working directory *(dashboard.py:139)* — launching from elsewhere silently loses saved credentials.
- [x] **t-29 [B·M]** *(obsolete 2026-11-21: user decided plaintext `config.ini` is acceptable; req-7 withdrawn)* Stop storing the bearer token in plaintext `config.ini`; support an environment variable or OS keyring, with `config.ini` as fallback.
- [x] **t-30 [C·S]** Validate the IP address format before attempting a connection *(dashboard.py:282)*. *(done: `connect_to_hub` checks with `ipaddress.ip_address()`)*

## Review fixes (2026-11-21)

Found in the 2026-11-21 repo review and fixed on `improve-ui` the same day.

- [x] **t-57 [A·M]** Device commands (toggle, brightness, blind position and state) and the reload after a failure ran on the GUI thread and froze the window for up to the 10 s hub timeout (`req-4`; t-17 had only moved connect and refresh). *(done: `CommandWorker`; the card shows "Sending…" meanwhile)*
- [x] **t-58 [B·S]** A card's chip and footer did not follow a successful command: after switching a light on the chip still said "Off" until the next refresh. *(done: `DeviceCard.sync_from_device()` after every command)*
- [x] **t-59 [B·S]** Non-dimmable lights got a brightness slider at an invented 50 %: `light_level` is an Optional pydantic field, so `hasattr()` was always true. *(done)*
- [x] **t-60 [B·S]** The "Low battery" chip never appeared: the chip refresh in `DeviceCard.__init__` overwrote what the footer update had set. *(done: the battery check lives in `_update_status_chip`)*
- [x] **t-61 [A·S]** Closing the window during a hub call aborted the process: `closeEvent` waited 2 s per worker against a 10 s timeout, nothing checked `requestInterruption()`, and the discovery thread was not waited for (`req-14`). *(done: the window hides and the close completes once the last worker finishes)*
- [x] **t-62 [B·S]** Every finished discovery ran the cancel handler, because `QProgressDialog.close()` emits `canceled`; it called `terminate()` on the returning thread. *(done)*
- [x] **t-63 [C·S]** A refresh during scene activation dropped the "Activated"/"Failed" line, because the tile was looked up by object identity. *(done: matched by scene id)*
- [x] **t-64 [C·S]** Rooms were grouped by name (two rooms with the same name merged) and sorted case-sensitively; the fallback label was "Unknown Room". *(done)*
- [x] **t-65 [C·S]** Remove dead dashboard code: `DEFAULT_BRIGHTNESS`, `VIEW_*`, `handle_manual_ip`, `get_device_name`, `toggle_light`, `toggle_outlet`. *(done)*

## Design conformance gaps (deferred 2026-11-21)

Found by comparing the implementation with `doc/design-doc.md` in the 2026-11-21 review. Deliberately deferred: the design topic is revisited as a whole later, and several items need a decision in the doc first.

- [x] **t-66 [B·M]** Replace modal `QMessageBox` errors for routine failures (device commands, refresh) with inline status (§8.14, §10.1). Coordinate with t-56, which must not raise a dialog every poll. *(done: commands, refresh, connection and discovery report inline; only `HubSelectionDialog` is modal)*
- [x] **t-67 [B·S]** Truncate long device names with an ellipsis and tooltip; today a long name widens the card or clips (§8.1 rule 2, acceptance item 6).
- [x] **t-68 [B·S]** Offline footer should read "Last seen <relative time>" from `device.last_seen`, not "Device unreachable" (§8.1 state 2).
- [x] **t-69 [B·M]** Give the remaining device types real state instead of an empty card with an invented "Ready" chip: environment, motion, open/close, water, occupancy and light sensors, air purifiers, controllers (§8.5, principle 1). Add the missing types to the card sort map (§8.1 rule 3).
- [x] **t-70 [C·S]** Chip text rules: no percentage in blind chips, sentence case, and no raw `device_type` captions such as "Open close sensor" (§8.2, acceptance item 4).
- [x] **t-71 [C·S]** Scene tiles should use a 240 px minimum column width, not the 280 px card width (§8.10.1); give `CardGrid` a configurable minimum.
- [x] **t-72 [C·S]** Window defaults: 1080 × 700 default, 640 × 480 minimum, no extra tab-layout margins outside the spacing scale (§4.1, §4.4). Related to t-54.
- [x] **t-73 [C·S]** Refresh button shows "Refreshing…" while running (§10.2.1); first-load skeleton (§8.13).
- [x] **t-74 [C·M]** Keyboard and accessibility: arrow keys in the segmented control, fixed width for metric values, accessible names on blind buttons and sliders, reduced-motion setting (§10.4.5, §10.5, §12.3). *(done; the reduced-motion setting was dropped by the owner on 2026-11-21, §14 item 7)*
- [x] **t-75 [C·S]** Outlets with metering show their energy footer in the Rooms view, as electrical sensors do.
- [x] **t-76 [C·S]** Fix the design doc itself. Done on `docs/design-doc-cleanup`: missing-doc references, stale `[open]`/`[verified]` tags, §5.2 pairings (now owned by the contrast test), chip radius vs height. Window size was fixed by t-72 and polling added by t-56; the "Dirigera" app title moved to `design-doc.md` §14 item 1 (app name, open).
- [x] **t-77 [C·S]** Decide whether "automatic scenes" exist: the library's `SceneType` has no automatic type, so §8.10.5 and §9.3 cannot be built as written. *(decided 2026-11-21: automatic = any scene type other than `userScene`; hidden behind a toggle, implemented by t-90)*
- [ ] **t-78 [C·S]** *(deferred indefinitely 2026-11-21: no real blind available; the card keeps 100 = "Open")* Verify on a real blind whether level 100 means open or closed; the card labels the slider "Open" and the chip says "Open" at 100 (§8.1).

## Typing, tests & CI

- [x] **t-31 [B·S]** Fix the remaining `mypy` errors: `pyqtSignal(list)` stub call *(dashboard.py:41)* and missing `None` guards in `clear_layout` *(dashboard.py:542–547)*. *(done: typed the signal with the same `# type: ignore[call-arg]` used by the other signals; `clear_layout` now takes `Optional[QLayoutItem]` into account and annotates its return; `mypy` was clean; `uv run mypy .` shows the current state)*
- [x] **t-32 [B·M]** Add a small test suite (also adds `pytest` to the dev group): discovery helpers (`is_ikea_device`, network parsing with mocked `netifaces`) and mocked-hub smoke tests for `refresh_devices`.
- [x] **t-33 [B·S]** Add CI (GitHub Actions) running `ruff check`, `black --check`, `mypy` and `pytest` on Python 3.12.
- [x] **t-34 [C·M]** Enable `check_untyped_defs` and annotate the GUI methods so mypy actually checks their bodies.
- [x] **t-55 [B·M]** Create a small smoke test suite: port the ad-hoc offscreen scripts written during the design work (`t-1`, `t-2`, `t-12`, `t-17`, `t-46`, `t-47`, `t-48`, `t-49`) into `pytest` under `tests/`, with a shared `QT_QPA_PLATFORM=offscreen` `QApplication` fixture, silent `QMessageBox` stub, and the worker `settle()` helper. Complements t-32 (which adds `pytest` and covers discovery helpers plus `refresh_devices`) rather than replacing it: this one keeps the widget/state assertions that already exist as throwaway scripts. Depends on t-32 for the dev-dependency and layout; feeds t-33.

## Repository & documentation

- [x] **t-35 [B·S]** Get `refactor` merged: `master` is still at the initial commit while all work lives on `refactor`. *(done: `master` merged `rc1` as `4031d1e`, so all work through the design-doc backlog is on `master`; later work happens on plan branches that are merged back into `master`, see `AGENTS.md`)*
- [x] **t-36 [C·S]** Update README: `netifaces2` requirement, Python 3.12/uv setup, and known discovery limitations. *(token-generation docs were updated in t-11; this covers the remaining gaps)*
- [x] **t-37 [C·S]** Add a `[project.scripts]` entry point (e.g. `dirigera-dashboard = "main:main"`) so the app can be launched without `python main.py`.
- [x] **t-38 [C·M]** Add package metadata (license expression, classifiers, keywords) to `pyproject.toml`.
- [x] **t-39 [C·S]** Document the security model in the README: the hub uses a self-signed certificate and the `dirigera` library disables TLS verification, so the token should be treated as a network secret.

## Feature requests (2026-11-21)

Stated by the user; recorded, not yet planned.

- [x] **t-80 [B·M]** Air purifier fan control (`req-15`): let the user pick off, auto, or a fixed speed level (1, 2, 3, 4, …) on the purifier card. Library 1.6.1: `set_fan_mode(FanModeEnum)` with `off`, `on`, `low`, `medium`, `high`, `auto`, and `set_motor_state(0..50)` documented as "0 == off, 1 == auto", which suggests fixed levels map to motor-state steps (for example 10/20/30/40/50); neither setter checks a capability. Real hub (STARKVIND, `doc/dirigera-api.md` §5 item 3): `fanModeSequence` is `lowMediumHighAuto` and `fanMode` `low` comes with `motorState` 20, so modes and fixed levels are motor-state steps of 10. Confirmed by writing to the purifier (2026-11-21): `motorState` 0 = off, 1 = auto, 10/20/30/40/50 = levels 1 to 5, and the hub sets `fanMode` itself; the card can offer Off, Auto, 1–5 and send only `motorState`. *(done 2026-11-21: the card has a Fan segment control (Off, Auto, 1 to 5); it selects from the device's `motor_state` and `fan_mode`, and resyncs after a failed command.)*
- [x] **t-81 [B·S]** Air purifier PM2.5 reading (`req-16`). *(already shown: t-69 added a PM2.5 metric from `current_p_m25` to the purifier card; the unit is undocumented in the library, so none is shown. The real STARKVIND reports `currentPM25` as a plain integer; the card also labels the reading with a band word, t-88)*
- [x] **t-82 [C·M]** Air quality history (`req-17`): the IKEA Android app shows historical readings for air quality sensors; find out whether the hub serves them. The `dirigera` library exposes no history (`doc/dirigera-api.md` §2.7), so any source is an undocumented hub route. Use the read-only tryout script `tools/hub_get.py` (prints the JSON of a `GET` route) on a real hub to look for candidate routes, and record findings in `doc/dirigera-api.md`. If the hub has no history, the app would have to sample readings itself (lost on exit unless stored). *(2026-11-21, real hub: no history found; `/home` has none and every guessed route returns 404, see `doc/dirigera-api.md` §5 item 5. Next step if wanted: capture the IKEA app's traffic to see whether its graphs come from the hub or IKEA's cloud; otherwise sample locally)* *(dropped 2026-11-21, owner decision: the hub serves no history and the app will not record readings itself; web search found no route either)*
- [x] **t-83 [C·M]** Reset accumulated energy on metering plugs from the Energy tab (`req-18`). The library reads `energy_consumed_at_last_reset` and `time_of_last_energy_reset` on outlets and electrical sensors but has no reset setter. Real hub (INSPELNING, `doc/dirigera-api.md` §5 item 2): `energyConsumedAtLastReset` is in `canReceive`, so the reset is a `PATCH /devices/{id}` of that attribute; confirmed 2026-11-21 with the owner's permission: sending `energyConsumedAtLastReset: 0` makes the hub copy the current total into it and set `timeOfLastEnergyReset` to now. Needs a confirmation, since the reset cannot be undone (originally planned as a modal; built as an inline two-step confirm instead, since `design-doc.md` §8.14 keeps the hub chooser as the only modal).
- [x] **t-84 [C·M]** Energy cost (`req-19`): show the cost of the accumulated usage on metering plugs. New `config.ini` items: price per kWh and currency unit (for example `[energy] price_per_kwh`, `currency`). Default and fallback when unset or invalid: Romania, 1.54 RON/kWh, the March 2026 residential price including network costs and taxes (globalpetrolprices.com; Eurostat H1 2026 gives 0.284 €/kWh, about 1.4 RON). The cost of the period since the last reset needs `energy_consumed_at_last_reset` (see t-83): usage since reset is `totalEnergyConsumed - energyConsumedAtLastReset` (real hub, §5 item 2).
- [x] **t-85 [B·S]** Air purifier filter health (`req-20`): show how much filter life is left and when it must be changed. Real hub (STARKVIND, `doc/dirigera-api.md` §5 item 3): `filterLifetime` and `filterElapsedTime` are minutes (259200 = 180 days), and `filterAlarmStatus` turns true once elapsed passes lifetime. Show remaining life (e.g. "Filter 40 % · change in 72 days") in the card footer or as a metric, and a warn chip "Change filter" while `filterAlarmStatus` is true (the purifier on the test hub is in that state now). *(done 2026-11-21: the footer shows "Filter 40 % · change in 72 days" or "Filter used up · change now", and the chip "Change filter" shows while the alarm is true.)*
- Not wanted: the air purifier's child lock (`childLock`) stays off the dashboard (`req-21`, owner decision 2026-11-21). Do not add a control or a status for it.
- [x] **t-86 [C·M]** Room colours (`req-22`): optionally tint each room's section (label, accent strip or card border) with the colour the user picked for the room in the IKEA app, plus a header toggle between colour mode and the current neutral black and white look (remember the choice, e.g. in `QSettings` or `config.ini`). The hub reports the colour as a name, not RGB: `/rooms` and `device.room.color` give values like `ikea_green_no_65` (seen on the real hub, `doc/dirigera-api.md` §2.2 row 5). Owner decision (2026-11-21): no exploration and no exact match needed; map the colour names to best-guess RGB values (the name says the hue, e.g. `ikea_green_no_65`), with a neutral fallback for unknown names. Constraints: colours must keep text contrast (WCAG 4.5:1, `tests/test_theme_contrast.py`) and must not replace the state colours (`design-doc.md` §5.3: one accent, never colour alone), so the room colour should mark the room, not the device state.

## From open-question decisions (2026-11-21)

- [x] **t-87 [C·S]** Energy totals (`design-doc.md` §14 item 5): show a total per room on the Energy tab and one home total. Coordinate with t-84 so the cost totals use the same sums.
- [x] **t-88 [C·S]** PM2.5 bands (`design-doc.md` §14 item 9): label PM2.5 readings on the purifier and air quality sensor cards as good (≤ 15), moderate (≤ 35) or poor (above), in µg/m³, using the existing ok/warn/error tones with the word always shown.
- [x] **t-89 [C·S]** Hide devices the hub flags `is_hidden` (`doc/dirigera-api.md` §2.2 row 6), like the IKEA app. None on the test hub are hidden today, so test it with stubs.
- [x] **t-90 [C·S]** Automatic scenes toggle (`design-doc.md` §8.10.5, §9.3, §14 item 3): hide scenes whose `type` is not `userScene` (the test hub has four `customScene` "Smart Notifications@…" entries, two with the same name) unless a "Show automatic scenes" toggle above the scene grid is on; off by default, choice remembered.

- [x] **t-91 [C·S]** Air purifier filter footer says how overdue the filter is (owner feedback 2026-11-21): past its lifetime, "Filter overdue by 65 days · change now" instead of "Filter used up · change now" (kept for under one day overdue). *(done on `fix/filter-overdue`)*

- [x] **t-92 [B·M]** Module refactor before the energy work (owner request 2026-11-21, after a structure review): `settings.py`, `rooms.py`, `workers.py`, shared `widgets/cardbase.py` for device and energy cards, shared power row and callback wiring in `widgets/card.py`. No behaviour change. Plan in `agent-notes/implementation-plan.md`.

- [x] **t-93 [C·S]** Metric unit and band note ("µg/m³ Good") sit directly after the number on its baseline instead of far right and at the top (owner feedback 2026-11-21); the value label no longer reserves a minimum width, so the unit shifts slightly when the digit count changes (`design-doc.md` §8.5, §6.1.3).

- [x] **t-94 [B·S]** Bug (owner report 2026-11-21): moving the brightness slider of an off light did nothing. Expected: the light switches on at the chosen level. Cause: the hub ignores a level sent to an off light (`doc/dirigera-api.md` §5 item 6). *(done on `fix/slider-while-off`: the command sends on, then the level)*

- [x] **t-95 [C·S]** Adaptive profile "Off" command: needs owner-approved write tests W1/W2 on the real hub (`doc/dirigera-api.md` §5 item 7), then plan commit 6 in "adaptive light profiles". Until then "Off" is shown as a state and is disabled while a profile is active. *(done 2026-11-22 on `feat/adaptive-off`: owner ran W2, the `active: false` payload with the profile id ends adaptive mode; "Off" is now selectable and sends it)*

## Design document implementation (v1.0)

Design tasks build on each other. Recommended order: t-40 → t-43/t-44 → t-41/t-42 → t-45 → t-46/t-47/t-48 → t-49/t-51/t-52 → t-50/t-53. Run t-17 before t-49.

- [x] **t-40 [B·M]** Theme & design tokens: implement a central `theme.py` module with all colour tokens and spacing constants (`design-doc.md` §4.4, §5), and a `generate_stylesheet()` helper that produces a QSS string from those tokens. All other design tasks depend on this landing first.
- [x] **t-41 [B·M]** Custom switch widget: implement animated `QAbstractButton` toggle (44×24 px, 18 px thumb, 120 ms out-cubic animation, `thumb` pyqtProperty, accessible name) to replace the existing `QCheckBox` in device cards (`design-doc.md` §8.3). Depends on t-40.
- [x] **t-42 [B·M]** Redesigned slider: styled `QSlider` subclass/wrapper with fixed 13 px label column, 6 px track, 18 px thumb, 24 px minimum height, right-aligned fixed-width value label; avoid `QSlider:disabled::sub-page` (`design-doc.md` §8.4, §13.2). Depends on t-40. Subsumes the visual half of t-18 (debounce stays in t-18).
- [x] **t-43 [B·S]** Status chip component: `QLabel` subclass rendering a fully rounded 20 px chip in `ok`, `warn`, `danger`, or `neutral` token variant, for use in card headers and the connection bar (`design-doc.md` §8.2). Depends on t-40.
- [x] **t-44 [B·S]** Metric display component: composite widget showing a 28 px semibold value with a secondary unit label (caption size, `text-2`) and a caption beneath, for use in electrical-sensor and energy cards (`design-doc.md` §8.5). Depends on t-40.
- [x] **t-45 [B·L]** Redesigned device card: `DeviceCard` widget with min 280 px width, 10 px radius, 1 px border, 16 px padding; card sections — header row (name truncated with tooltip + type caption + status chip), control zone, footer caption; stable card order within rooms (lights → outlets → blinds → sensors → remotes) (`design-doc.md` §8.1). Integrates t-41, t-42, t-43; also covers the visual half of t-12 (blind buttons) and t-13 (electrical sensor metrics, t-44). Depends on t-40, t-41, t-42, t-43, t-44.
- [x] **t-13 [C·M]** ~~Give new `ElectricalSensor` devices a real widget~~ — **absorbed into t-45**: the electrical-sensor card body (using t-44 metrics) is part of the t-45 `DeviceCard` refactor. Close this when t-45 is done.
- [x] **t-46 [B·M]** Responsive card grid & room sections: replace current `QVBoxLayout`-of-`QGroupBox` layout with a width-driven flow grid (min 280 px cards, 16 px gaps) inside a `QScrollArea`; room labels use 13 px medium `text-2`; grid reflows at 760 px and 640 px breakpoints (`design-doc.md` §4.3, §11). Depends on t-45. *(done: `widgets/grid.py` `FlowLayout`; verified 3/2/1 columns at 1080/760/640 px)*
- [x] **t-47 [B·M]** Header bar & segmented view switcher: replace the current `QGroupBox`-based connection panel with a 56 px header containing the app title, hub status chip (t-43), 260 px search field, segmented Rooms/Scenes/Energy switcher, and ghost-style Refresh button; connection inputs move to the not-connected block (t-48) (`design-doc.md` §4.2, §8.6, §8.7). Depends on t-40, t-43. *(done: `widgets/segments.py` control; inputs stay in a temporary row until t-48, Energy segment disabled until t-49; narrow-width reflow recorded as t-54)*
- [x] **t-48 [B·M]** Not-connected state & centered connection block: when no hub is connected, show a centred card (heading, IP field, token field, Discover and Connect buttons) instead of empty tabs; disable search and view switcher (`design-doc.md` §8.12, §9.1). Depends on t-47. *(done: `widgets/connection.py` in a `QStackedWidget`; stale-data caption on refresh failure; search stays inert until t-50)*
- [x] **t-49 [B·M]** Energy view: third segment tab grouping power-metered outlets and `ElectricalSensor` devices by room, using t-44 metric widgets for live W, V, A, and total kWh; "No energy data" footer for unmetered outlets (`design-doc.md` §3.1, §8.11, §9.4). Depends on t-44, t-47. Schedule after t-17 (needs off-thread refresh). *(done: `widgets/energy.py`; tab bar hidden so the segmented switcher is the only navigation; no totals until §9.4 is decided)*
- [x] **t-50 [C·M]** Search/filter: wire the header search field (t-47) to filter device cards and scene tiles in real-time as the user types; filtering is case-insensitive on device/scene name (`design-doc.md` §8.8). Depends on t-46, t-47. *(done: `filter_devices()` matches the full name case-insensitively across Rooms and Scenes, hides room sections with no matches, and re-applies the active query after a rebuild; `FlowLayout` now skips hidden cards so filtered grids close up; the field enables on connect and clears on disconnect)*
- [x] **t-51 [C·M]** Redesigned scene tiles: 240 px min-width scene cards with a glyph, name, and primary Activate button; show inline "Activated" text in `ok` colour for ~2 s after activation, then revert — no modal dialog (`design-doc.md` §8.10). Depends on t-40, t-43. *(done: `widgets/scene.py`; inline result line; activation runs in `SceneTriggerWorker` off the GUI thread; 2 s auto-revert via `QTimer`)*
- [x] **t-52 [C·M]** SVG icon system: `icons.py` module with inline SVG strings (monoline, 24 px grid, 1.5 px stroke, `currentColor`), loaded via `QSvgRenderer` and recoloured by substituting the token colour at load time (`design-doc.md` §7.3). Depends on t-40. *(done: `widgets/icons.py`; glyphs for all device categories, scene icons, status glyphs, and battery levels; `SCENE_ICONS` maps hub icon enums to glyph names)*
- [x] **t-53 [C·S]** Automated contrast tests: `pytest` test asserting all colour-token pairings in `theme.py` meet WCAG 4.5:1 for text and 3:1 for non-text indicators; run as part of CI (t-33) (`design-doc.md` §5.2). Depends on t-40, t-33. *(moved out of the design-doc plan on 2026-11-21; to be scheduled with the tests/CI plan for t-32, t-33, t-55)*
- [x] **t-54 [B·M]** Responsive header below 640 px: move the view switcher to a second header row so the window can reach the single-column breakpoint (`design-doc.md` §11 row 3). The fixed 56 px single-row header from t-47 sets a ~970 px minimum window width, which currently prevents t-46's 640 px reflow from being reached by resizing. Depends on t-47.

- [x] **t-96 [A·S]** Review fixes, quick: add `adaptive` to `py-modules` in `pyproject.toml` (the `dirigera-dashboard` script fails with ModuleNotFoundError) plus a CI import smoke test; closing the window must complete when a refresh is queued or a reset just ran; reset the data signature when a command finishes or fails so the next refresh redraws; `config.ini` values containing `%` must not crash (`ConfigParser(interpolation=None)`, also in `tools/hub_get.py`). Plan "review fixes". *(done on `fix/review-quick`)*
- [x] **t-97 [B·M]** Review fix, command handling: per-card count of running commands in `CardBase` so "Sending…" survives refreshes and two commands on one card cannot race; drop `EnergyCard._command_running`; "Last seen" must not freeze. Plan "review fixes". *(done on `fix/command-count`: a second command on a busy card is ignored and the control snaps back)*
- [x] **t-98 [B·M]** Review fix: rebuild a device card when its control shape changes (type, `can_receive` set, level present, adaptive support), so a light leaving an adaptive profile regains its warmth slider. Plan "review fixes". *(done on `fix/card-rebuild`)*
- [x] **t-99 [B·M]** Review fix, docs sweep: README (purifier, adaptive profiles, live updates, room colours, energy reset, blind buttons, screenshots), stale design-doc, dirigera-api, plan, todo and AGENTS.md notes. Plan "review fixes". *(done on `docs/review-sweep`; screenshots are left to the owner)*
- [x] **t-100 [C·S]** Mouse wheel on sliders changes the value only while the slider has focus (wheel over an unfocused slider scrolls the page); req-6 still holds. Plan "review fixes". *(done on `fix/review-quick`)*
- [ ] **t-101 [C·S]** Consider opening upstream PRs to the `dirigera` library for two gaps found here: a method to leave an adaptive profile (`PATCH` with `"active": false` and the profile id, verified on the real hub, `doc/dirigera-api.md` §2.5 and §5 item 7) and a `reset_energy_counter()` for metering outlets (`energyConsumedAtLastReset: 0`, verified twice, §5 item 2), each with a capability check, a test and a docs note. Check upstream issues first; no real IPs, tokens or IDs in the text; claim only what was measured (id-less leave payload untried). Energy reset first, leaving an adaptive profile is lower priority; whether the reset is offered on `ElectricalSensor` (GRILLPLATS) is deferred. Material in `doc/upstream-pr/`.

## Review findings and requests (2026-12-26)

From an Opus review of `master` (at `a47af1f`), a review of `AGENTS.md` and
owner requests. t-102 to t-109 are planned in `implementation-plan.md`; the rest
is backlog.

- [x] **t-102 [B·S]** Connect automatically on start when `config.ini` holds an IP and a token (`req-27`).
- [x] **t-103 [B·M]** "Remember this hub" checkbox, ticked by default: save the IP and token to `config.ini` after a successful connect (`req-28`).
- [x] **t-104 [A·M]** Closing the window can leave a hidden process running forever: a worker that ends during `closeEvent` loses its `finished` signal, and a command can start while the close is pending (`req-14`).
- [x] **t-105 [B·S]** A failing scene fetch (for example an unknown scene icon) throws away the fetched devices, so the whole refresh fails.
- [x] **t-106 [B·M]** A refresh that overlaps a command can show the old state after the command succeeded.
- [x] **t-107 [B·S]** Finished worker threads are never deleted and pile up while the app runs.
- [x] **t-108 [C·S]** Renames reach neither the energy cards nor the scene tiles (same for a changed scene icon).
- [x] **t-109 [C·S]** `generate_token.py` can crash on a non-UTF-8 output before it prints the token.
- [ ] **t-110 [C·M]** One device with unexpected data fails the whole refresh, and each refresh downloads `/devices` 12 times (`doc/dirigera-api.md` §1 finding 2). **Upstream only** (owner, 2026-12-26: no fork, no copy of library logic in the app): propose that `get_all_devices()` fetches once, and that a bad device or scene is skipped and reported instead of failing the call. Goes with t-101; upstream issues not yet searched for this.
- [ ] **t-111 [C·S]** Stopping the event listener runs on the GUI thread and can freeze a close for about 3 s.
- [ ] **t-112 [C·S]** A dead connection can still read "Live": the event listener has no ping timeout (found by reading only).
- [ ] **t-113 [C·S]** Keyboard focus is lost after every command because the controls are disabled while it is sent.
- [ ] **t-114 [C·M]** The hub or token cannot be changed without restarting; more relevant once t-102 connects by itself.
- [ ] **t-115 [C·M]** Move worker and close handling out of `dashboard.py`, and correct the README's "up to 10 seconds" for closing during an outage.
- [ ] **t-116 [C·S]** Optional `AGENTS.md` items: shorten the layout list, use Markdown links, clarify where plan status goes and that a plan may use several branches, exclude `hardware` tests from a plain `pytest`, close the effort-scale gap, remove duplicated rules.
- [ ] **t-117 [B·S]** `tools/hub_get.py` calls its output safe to share but redacts only `serialNumber`; also redact e-mail, coordinates, user names, Thread and Matter credentials (`doc/dirigera-api.md` §5).
