# SayDo full redesign: the plan

Goal: every screen of SayDo rebuilt in Jetpack Compose in the chosen look, with iPhone-quality motion and type, so that nothing needs a redesign again. Work happens on the `redesign` branch; `main` keeps the working app until this is finished and checked.

Design board: https://claude.ai/artifact/FpTYRBMofoKv75MQQGSFr2 ("SayDo, the Flighty way"). Flighty is the inspiration, not a template.

## What is already done (branch `redesign`)

- Compose added (BOM 2025.05.01, Kotlin compose plugin 2.2.21, activity-compose 1.10.1). `MainActivity` is a `ComponentActivity`.
- `Fl.kt`: colours, line icons (Lucide paths), `Pill`, `Flip` tile, `BottomBar`.
- `TodayUi.kt` + `TodayHero.kt`: Today in Compose (route picture, live Up next card, departures-board list, swipe, search, focus pill). It is drawn over the old layout in `MainActivity`, whose logic it still calls. Next step: move that logic into a `TodayViewModel`-style class and delete the old layout.
- `NewTodoActivity.kt`: new to-do as a boarding pass that fills in live as you type.
- `MoneyActivity.kt`: Money in Compose (purple month, flip total, typing line, pay/split pills, category question, splits, entries). Old screen kept as `MoneyClassicActivity` for categories, bill photo, export, search. Next step: move those into Compose and delete the old screen.
- Old screens recoloured to the new palette (values-night = dark, values-appliance = light) and bold sans titles, so they match until rebuilt.

## Rules for the rebuild

- Keep every data and logic file as it is: `Task`, `TaskStore`, `Expenses`, `Notes`/`NoteStore`, `Focus`, `Life`/`LifeStore`, `Alarms`, `Reminders`, `Assistant`, `AiClient`, `Route`, `Commands`, `QuickParse`, `Relay`, `Sync`, `Backup`, `Secure`. Only the screens change.
- One `@Composable` screen per file under `ui/`, one shared design system (`ui/theme`), no Material components on screen (foundation + our own pieces), no grey dialogs, no dropdowns.
- Every screen in light and dark. Every change that alters data shows a banner with Undo.
- Each screen must reach parity with the old one before the old one is deleted: list its features first (the feature lists below), tick them off.
- Phrase tests (`PhraseTest.kt`) must keep passing.

## Type

- iPhone uses SF Pro, but Apple's licence only allows it on Apple platforms, so it cannot ship in an Android app. Use **Inter** (already bundled, designed for the same job) with SF-style settings: tight tracking on big sizes, `tnum` for numbers.
- Scale: Large title 34/41 bold −0.4 · Title 28 bold · Title 2 22 bold · Headline 17 semibold · Body 17 · Callout 16 · Subhead 15 · Footnote 13 · Caption 12 · Times and amounts in JetBrains Mono (bundle the font; don't rely on the system monospace).

## Colour

| Role | Dark | Light |
| --- | --- | --- |
| Background | #0B1526 | #F2F4F7 |
| Surface / sheet | #16181D | #FFFFFF |
| Text | #FFFFFF | #0B1526 |
| Secondary text | #9AA3B2 | #6B7789 |
| Hairline | #263042 | #E4E8EE |
| Main action | #0A84FF | #0A84FF |
| Good / live | #30D158 on #0F2E1B | #1F7A3A on #E8F7EC |
| Tag | #FFD60A, black text | same |
| Late / danger | #FF453A | #D92D20 |
| Screen moods | Today navy, New to-do sky (#E8F3FD → #A9D0F5), Money purple (#26105E → #0D0524), Focus red (#5A0A0A → #1E0202) | same moods |

## Motion (iPhone feel)

- Springs, not fixed curves: default `spring(dampingRatio = 0.85f, stiffness = 380f)`; bouncy for ticks and toggles `spring(0.6f, 500f)`; sheets `spring(0.9f, 300f)`.
- Press: scale to 0.97 on touch down, spring back. Haptic tick (`HapticFeedbackType`) on tick-off, swipe threshold, flip.
- Lists: items slide and fade in on first show (40 ms stagger, max 8), `animateItem()` for reorders and deletes.
- Ticking a to-do: circle fills with a bouncy spring, row strikes through, then slides into Done after 400 ms.
- Opening a to-do: shared-element transition from the row to the full screen (`SharedTransitionLayout`), swipe down to close.
- Large title collapses into the top bar on scroll (Today, Projects, Notes, Money).
- Sheets: drag handle, drag to dismiss with velocity, background dims to 40%.
- Flip digits: each changed digit flips top half then bottom half (180 ms + 180 ms).
- Respect "Remove animations" in system settings (`Settings.Global.ANIMATOR_DURATION_SCALE == 0`): no motion, same end states.

## Shared components (build these first, in `ui/components`)

Large title header with collapse · Pill and PillRow (wrapping) · Segmented control · Flip tile and FlipNumber · Status strip · Departures-board row (time · title · status) · Live card · Sheet (drag, dim, handle) · Action list sheet · Confirm sheet · Input sheet · Banner with Undo · Empty state · Section header · Switch (iOS style, green) · Stepper · Time picker as pills plus wheel · Date picker (month grid) · Search field · Bottom bar with capture button · Progress bar and ring · Chart (bars) · Avatar/initials · Colour dot picker · Swipe-to-act row · Context menu (long press, blurred background).

## Every screen and what it must keep

1. **Today** (done, finish): route, live card, board, filters Today/Tomorrow/All, focus pill, attention slot (slipped, update available, AI key, setup, swipe tip), search across everything, project view, Done today, swipe done/tomorrow, long-press menu (move, project, delete with Undo), sub-steps inline, greeting once a day, update prompt.
2. **Capture sheet** (centre button): text box with draft kept, mic, paste, suggestion chips, Talk / Photo / By hand, "Here's what I'll do" preview with correct labels per kind, ask-when-unsure choices, answers to questions.
3. **New to-do** (done): boarding pass; add custom time (wheel), custom reminder, people, location, notes.
4. **Edit to-do**: same ticket look as New to-do, plus done/undo, delete, duplicate, move project, steps edit and reorder, reminders list, repeat options, focus on this, history line ("added by Riya" in shared lists).
5. **Projects**: cards with colour dot, open/done, progress, next to-do; new/edit sheet (name, project or list, colour); share live with a code; delete with Undo; project screen (list view and checklist view).
6. **Notes**: All/Notes/Bookmarks, dump box with mic and camera, find in own words, "to sort" smart sorting, "Came back for you", groups/topics, tidy, note detail (edit, links, make a to-do), bookmarks with preview.
7. **Money** (done, finish): move categories breakdown chart, bill photo reading, search, export, recurring, edit an entry, date pills and calendar into Compose; delete `MoneyClassicActivity`.
8. **Focus**: idle (length 25/50/90/count up, label optional, sound, silence phone, start), running faces (ring, disk, flip, big numbers; the flip face is the departures board on red), done (note, break, keep going), sessions log, week chart, by label, settings (goal, keep screen on, screensaver), standby clock, lock-screen live update.
9. **You**: week stats, theme, rows to routines and alarms, goals, focus, progress, sync, Spotify, settings.
10. **Routines and alarms**: routines list, routine editor (steps, durations, colours), routine run timer, alarms list, alarm editor, alarm ringing screen, goals (habits) with daily counts.
11. **Progress / stats**: streaks, charts per week and month.
12. **Talk mode**: full-screen voice, lines with per-line Undo.
13. **Settings**: look, AI key and model, reminders defaults, calendar sync, backup and restore, sync between phones (pair with QR / code), Google Drive copy, about and update.
14. **Share and selection** (`SendActivity`): the sheet that appears from other apps.
15. **Setup / first run**: name, theme, AI key, permissions, sample.
16. **Widgets** (RemoteViews, can't be Compose; use Glance or restyle XML): Today list, next to-do, matrix, expenses, projects. Restyle to the new look in light and dark.
17. **Notifications**: reminders, daily summary, focus running (Android 16 live update), alarm full-screen.
18. **Quick settings tile**, app icon and splash.

## Process (suited to Claude Code on a computer)

1. Clone the repo, check out `redesign`, unpack `project.b64` into `SayDo/`.
2. Build locally: `./gradlew assembleDebug` (much faster than GitHub). Run on an emulator or phone; debug builds have demo data (`demo_open` extras in `MainActivity`, list in `ci/shots.sh`).
3. Per screen: list features from the old code → build the Compose screen → check light and dark on the emulator → delete the old screen and layout → commit.
4. Before shipping: run the phrase tests, open every screen in both themes, try every action once, check Undo everywhere, then pack `project.b64`, bump the version, push, and send the APK.
