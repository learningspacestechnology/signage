# What display devices call

Reference for the endpoints a display device uses. You need this when debugging a
screen that isn't behaving, or when checking what a device is actually being
served — you can request any of these yourself while signed in.

All of them are subject to IP access control, except that a signed-in staff
session bypasses it. See [Commissioning a display](help:device-commissioning).

## Content screens

| Endpoint | Returns |
|---|---|
| `/screen/` | The player page for whichever screen matches the caller's address |
| `/screen/<id>` | The player page for one specific screen |
| `/playlist/<id>` | A playlist played directly, ignoring schedules |
| `/api/screen/` | The same as `/screen/`, as data |
| `/api/screen/<id>` | One screen's current playlist, as data |
| `/api/playlist/<id>` | One playlist, as data |
| `/api/unconfigured` | The "not configured" response for an unrecognised device |

The `/screen/` and `/api/screen/` forms are how a device identifies *itself* —
it doesn't need to know its own ID, only its address, which the request carries
anyway.

`/playlist/<id>` is the one behind **View on site** on a playlist. It's the
quickest way to check a playlist's ordering and timings without involving a
schedule.

## The heartbeat

| Endpoint | Returns |
|---|---|
| `/meta`, `/api/meta` | Current state for the calling device |
| `/api/meta/<id>` | Current state for one specific screen |

This is the most important endpoint to understand. Devices poll it once a
minute, and it returns the playlist currently in force and when that playlist
was last changed. The device compares that timestamp with what it already has and
reloads only when something has actually changed.

The timestamp covers more than the playlist itself. It is the newest change
across the playlist, the playlist's interspersed playlist, the screen's own
interspersed playlist, and the screen record itself — otherwise editing a logo
playlist, which is a separate record, would never reach any device. The same
value is reported by `/api/screen/<id>`, and the two must agree exactly: the
player compares them as plain strings, so any difference makes it re-fetch on
every poll.

Because the screen record counts, **any** saved change to a screen moves the
timestamp — including changes that don't affect what plays, such as a rename or
an IP correction. That display reloads and starts its playlist again from the
first item. Polling itself does not: writing `last seen` is deliberately kept
off this timestamp, or every display would restart once a minute.

**Polling this is what sets `last seen`.** A screen is **Online** if it has
polled within the last {{ config.SCREEN_OFFLINE_AFTER }} — several polls' worth,
so one that arrives late or is lost changes nothing. Nothing else updates
that timestamp — not the screen page, not `/api/screen`, not `/playlist/<id>`.
Only the heartbeat.

Since a screen with no schedule yet is still polling perfectly happily, it is
stamped too, and reads online rather than dark while it waits to be configured.
What it is *told* is unchanged: an unconfigured response.

Consequences worth remembering:

- A screen that is not online is not polling. The content configuration is
  irrelevant to that symptom.
- A screen that is online but showing stale content *is* polling, so look at what
  the endpoint returns rather than at the network.
- Opening a screen's URL in your own browser makes it poll, and therefore marks
  that screen as seen. Don't be surprised when a screen you were investigating
  goes green.

### The `room` object

The response also carries a `room` object naming where the screen is — the room,
its building and campus, its status, capacity, `active` (whether the room is
open today), coordinates, and a `support` block (service provider, VoIP
number) — or `null` for a screen with no room set. `active` is always `true` or
`false`; every other value inside it is independently nullable, and in practice
many are: the source data is sparse. A screen with no schedule still reports
its room.

**No display uses any of this yet.** It is sent so a future player build can show
where it is standing, or offer wayfinding, without needing a server change first.
Do not go hunting for an on-screen feature; there is none.

It cannot disturb anything either: it is a new key alongside the existing ones,
it does not appear in `/api/screen`, and it has no effect on
`playlist_last_updated`. Assigning a room does move that timestamp, but only
because saving the screen record does — the same as a rename.

See [The estate directory](help:estate-directory) for where the room data comes
from.

## Reachability, the other signal

The heartbeat answers one question — *is the player polling?* — and on its own it
cannot tell a device that is switched off from one that is powered up with a dead
browser. Both simply stop polling.

So there is a second, entirely independent signal: the system pings screens that
have stopped reporting. The two together give the three states in the admin, and
the gap between them is the diagnosis.

| `last seen` | Ping since then | Status | Reading |
|---|---|---|---|
| Within {{ config.SCREEN_OFFLINE_AFTER }} | — | **Online** | Nothing to do |
| Older | answers | **Needs attention** | Box is alive, its software isn't |
| Older | no answer | **Offline** | Device or network |
| Older | not asked yet | **Offline** | Probing is off or hasn't reached it, so nothing distinguishes the two above |

Reachability is described in full on
[Screen reachability checks](help:screen-reachability). The important thing here
is that it never writes `last seen` — the two signals are stored separately and
combined only when the status is worked out, so a ping can never make a screen
look like it is reporting when it isn't.

## Screens with a ticker

When a screen has a ticker enabled and a non-empty message, the response points
the device at a wrapper page instead of the playlist directly. The wrapper embeds
the normal player and draws the scrolling bar over or beside it, and polls the
same heartbeat endpoint so the message can be changed without touching the
device.

So a screen with a ticker serves a different page shape from one without. If you
are comparing two screens' responses and they look structurally different, check
whether one has a ticker.

## Room displays

| Endpoint | Returns |
|---|---|
| `/event_schedules/` | Routes the caller to its own room, building or group |
| `/event_schedules/<building>/<room>` | One room's screen, Standard layout |
| `/event_schedules/<building>/<room>/screen` | One room's screen, Screen layout |
| `/event_schedules/<building>/<room>/tablet` | One room's screen, Tablet layout |
| `/event_schedules/<building>` | A building grid |
| `/event_schedules/<building>/foyer` | A building foyer list |
| `/event_schedules/<building>/group/<id>` | A room group grid |
| `/event_schedules/<building>/group/<id>/foyer` | A room group foyer list |
| `/event_schedules/<building>/<room>/LED` | `AVAILABLE`, `WARNING` or `BUSY` as plain text |
| `/event_schedules/<building>/<room>/book` | Creates an ad-hoc booking |
| `/event_schedules/diagnostic` | Browser capability report |

`/event_schedules/` with nothing after it is the address you configure on a room
display: it resolves the caller's IP to a room, building or group and redirects
to that target's **Default display** — grid or foyer for a building or group,
Standard, Screen or Tablet for a room. That's why registering the IP is the whole
of the configuration. The device then refreshes the address it was redirected to,
so a changed layout only reaches it when it next loads the entry point.

Room screens poll a state endpoint roughly every ten seconds and reload when
bookings change, which is why a new booking appears on the screen within seconds
rather than waiting for the next calendar pull.

Add `?compact=1` to a Standard room screen's address to force the compact layout
on old hardware. The Screen and Tablet layouts have no compact variant.

## Clock

| Endpoint | Returns |
|---|---|
| `/clock` | A full-screen University-branded clock: time with seconds, weekday and date |

A page to point a display at directly when all it needs to show is the time.
It has no screen, schedule or playlist behind it, and it doesn't poll the
heartbeat, so a device showing only the clock never reports as **Online** — see
[The heartbeat](#the-heartbeat).

It is open to the same callers as every other endpoint here: a device whose
address is registered on a screen or on a room, building or group, or a
signed-in staff session.

The time shown is the server's, in {{ config.TIME_ZONE }}, not the device's.
Display hardware is often left with a drifting clock or the wrong time zone, so
the page measures the difference from the server when it loads and corrects for
it. It reloads itself once a day to measure again, and only after checking the
server is answering, so a network outage leaves the clock running rather than
an error page.

## Media

Uploaded files are served through the application rather than straight off disk,
so the same access rules apply to them as to the pages that use them. Requests
for paths outside the media directory are rejected.

## What to check when a screen misbehaves

1. Request `/api/meta/<id>` for the screen. Does it name the playlist you expect?
2. If not, the problem is the schedule, not the device.
3. If it does, request `/api/screen/<id>` and check the content list.
4. If that's right too, the problem is at the device — browser, network, or
   cache.
