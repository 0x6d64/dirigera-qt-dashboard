# Requirements

All requirements get a unique identifier `req-<number>`. Numbers are never
reused.

## Explicit

- **req-13** — The dashboard must refresh device state automatically; a manual
  Refresh click must not be the only way displayed values update. *(user,
  2026-11-15; t-56, implemented)*
- **req-15** — The air purifier card must let the user set the fan speed: off,
  auto, or a fixed level. *(user, 2026-11-21; t-80, implemented)*
- **req-16** — The air purifier's PM2.5 reading must be displayed. *(user,
  2026-11-21; t-81, implemented by t-69)*
- **req-17** — *Dropped (2026-11-21, user decision).* Historical air quality
  readings should be shown if the hub provides them. The hub serves none and the
  owner chose not to record readings in the app. *(t-82, dropped)*
- **req-18** — The Energy tab must offer the metering plugs' reset of
  accumulated usage. *(user, 2026-11-21; t-83, implemented)*
- **req-19** — Metering plugs must show the cost of their usage, from a
  configurable price per kWh and currency; when unset the defaults are Romanian
  prices (RON). *(user, 2026-11-21; t-84, implemented)*
- **req-20** — The air purifier card must show the filter's health and when the
  filter needs changing. *(user, 2026-11-21; t-85, implemented)*
- **req-21** — The dashboard must not show or control the air purifier's child
  lock, although the hub exposes it (`childLock`). *(user, 2026-11-21; decision,
  no task)*
- **req-22** — The dashboard can show each room in the colour the user chose in
  the IKEA app, with a toggle between colour mode and the current black and
  white (neutral) look. *(user, 2026-11-21; t-86, implemented)*
- **req-27** — When `config.ini` holds the hub's IP and token, the dashboard
  connects on start without a click. *(user, 2026-12-26; t-102)*
- **req-28** — The connection form offers "Remember this hub", ticked by
  default. When ticked, the IP and token are saved to `config.ini`, and only
  after a successful connect. *(user, 2026-12-26; t-103)*

## Inferred

Derived from the backlog (`agent-notes/todo.md`), code review, and work done
during implementation. Each entry cites its origin.

- **req-1** — The app must report "Connected" only after the credentials have
  been verified with a live hub call; constructing the `Hub` object alone
  proves nothing (it never contacts the hub). *(t-6, implemented)*
- **req-2** — A failed refresh must keep the current dashboard view; layouts
  may only be cleared and rebuilt after devices and scenes have both been
  fetched successfully. *(t-7, implemented)*
- **req-3** — After a failed device command, the affected control
  (switch/slider) must be resynchronized with the device's actual state so
  the UI reflects reality, not the intended value. *(t-5, implemented;
  wording updated after the t-45 card refactor replaced checkboxes with
  switches)*
- **req-4** — Blocking network I/O must run in a worker thread, never on the
  GUI thread. *(t-17 for connect and refresh, t-57 for device commands,
  implemented; also stated as a rule in `AGENTS.md`)*
- **req-5** — Hub discovery must not depend solely on a static MAC OUI list;
  hubs must be identified by their unauthenticated API response, with the OUI
  list kept only as a fallback. *(t-20, implemented)*
- **req-6** — Slider-based controls must not send one hub command per tick;
  commands must be debounced or sent on release, and every user input path
  (drag, track click, arrow/Page keys, mouse wheel on a focused slider) must
  send its value. The wheel changes a slider only while it has focus; over an
  unfocused slider it scrolls the page. *(t-18, t-100, implemented:
  `LabeledSlider.committed` fires on release after a drag and after a 300 ms
  pause for every other change)*
- **req-7** — *Obsolete (2026-11-21, user decision).* The hub token must not be
  stored in plaintext as the primary mechanism. Dropped: a gitignored
  `config.ini` is accepted for this single-user desktop tool. *(t-29, obsolete)*
- **req-8** — Saved credentials must resolve relative to the script/home
  directory, not the current working directory, so launching from elsewhere
  does not silently lose them. *(t-28, implemented)*
- **req-9** — Verification must be possible without a real hub: offscreen
  smoke tests (`QT_QPA_PLATFORM=offscreen`, stub client subclassing
  `AbstractSmartHomeHub`). *(established during t-1…t-10 execution)*
- **req-10** — Discovery must cover all local subnets, not just the first
  /24 of a large network. *(t-21, implemented)*
- **req-11** — Only one discovery scan may run at a time, and the progress
  dialog's Cancel button must actually stop the scan. *(t-25, implemented)*
- **req-12** — Token generation must use the auth flow that actually exists
  in the installed `dirigera` version (currently the `dirigera.hub.auth`
  challenge flow). *(t-11, implemented)*
- **req-14** — Closing the window while hub calls are in flight must not
  crash or lose the call; the app may finish them before it exits, but no
  running worker thread may be destroyed. Once a close is pending no new
  refresh, timer or worker starts, and the window closes when the last worker
  ends. *(t-61, t-96, implemented)*
- **req-23** — A change made outside the dashboard must show on the cards within
  about two seconds while the hub's event socket is up, and the dashboard must
  keep working by polling when it is not. Events only prompt a refresh; their
  shapes are not relied on. *(t-16, implemented)*
- **req-24** — A light's adaptive profile is shown as text on its card;
  refreshes and resyncs never send a profile command, and after a profile
  change, or a manual brightness, warmth or colour change on a light that
  follows a profile, the card is updated from the hub once the hub has applied
  it (a delayed refresh). "Off" ends adaptive mode, and only on the user's
  explicit choice: it sends the active profile's id with `active: false`;
  refreshes and resyncs never send a profile command. *(t-15, t-95,
  implemented)*
- **req-25** — A card runs one device command at a time. While a command runs
  the card shows "Sending…" and its controls are disabled, also across
  refreshes; a second command on that card is ignored and the control snaps
  back to the device's real value. *(t-97, implemented)*
- **req-26** — A card offers the controls its device currently supports: when
  the device's control shape (type, `can_receive`, level, colour-temperature
  bounds, blind state, adaptive support) changes, the card is rebuilt, not
  only updated. *(t-98, implemented)*
