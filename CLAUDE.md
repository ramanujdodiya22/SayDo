# SayDo: how to work on this project

SayDo is Ramanuj's personal AI to-do app for Android (native Kotlin, no AndroidX). It's also his APM portfolio project.
He talks in plain words and doesn't use GitHub himself: Claude edits, pushes, builds on GitHub Actions and sends him the APK.

## The most important rule: think wide, then recommend

When Ramanuj asks for a feature or reports a bug, do not build only the literal request.

1. **Think it through first.** List the realistic ways he will use it: the inputs he'll try, the edge cases, what happens later (editing, undo, moving, deleting, searching, backups, dark mode), and how it connects to the rest of SayDo (AI box, talk mode, Notes, widgets, Share/selection menu).
   Example: "add an expense for another date" means a date strip *and* a calendar *and* typing "yesterday / on 12 dec / last friday" in the line *and* changing an entry's date *and* adding to a day by tapping its heading.
2. **Build the complete version of what he asked for.** Everything he would obviously expect, so he never has to come back and ask for the next obvious piece.
3. **Then recommend the bigger extras as a short numbered list for him to approve.** These are new features (budgets, categories, charts, auto-capture…), each with one line on why it helps. Don't build those without his yes.
4. **Bugs:** fix the cause, then check for the same bug anywhere else in the app (other screens, other input paths, light and dark), and say what else you checked.

## Every feature must be connected everywhere

A new kind of thing (notes, expenses, bookmarks…) is not done until it works from every way in. Check each one:

- [ ] **Centre AI box**: phone-side reader (`Route.kt` / `Commands.kt`) for the obvious phrases, *and* the AI reply format + rules in `AiClient.systemPrompt` for everything else
- [ ] **Talk mode** (uses the same Assistant; per-line Undo must cover the new thing)
- [ ] **"Here's what I'll do" preview sheet** shows it with the right label (not "NEW TO-DO")
- [ ] **Undo** removes it
- [ ] **Share menu and text selection** (`SendActivity`)
- [ ] **Search**, **backups** (`Backup.kt`), **sync** (`Relay.items()/write()`), **widgets**, **light and dark**
- [ ] **Phrase tests** (`app/src/test/.../PhraseTest.kt`): add real sentences for the new thing *and* sentences that must NOT become it. CI runs these before every build; a failure stops the build.

The "Note : Paul Graham's essays became a to-do" bug happened because Notes was built as a screen but never connected to the AI box. Don't repeat it.

## Standing preferences

- App layout (7.1): bottom bar Today · Projects · capture · Notes · Money. Things set up once (routines and alarms, goals, Focus timer, progress, sync, settings) live on the "You" page behind the initials. Today has a one-tap Focus pill.
- Focus timer: no ready-made labels; time is plain "Focus" unless he adds a label. Four faces (ring, disk, flip, big numbers) chosen in settings or by tapping the timer.

- **Look (chosen 19 Dec 2026): "SayDo, the Flighty way"**, design board https://claude.ai/artifact/FpTYRBMofoKv75MQQGSFr2. Moving the whole app to Jetpack Compose in stages (1: Today, New to-do, Money; 2: Focus, Notes, Projects; 3: routines, settings, the rest); the "no AndroidX" rule ends with that move. Flighty is inspiration, not a copy: big bold numbers, a live "Up next" card with a coloured status strip, flip digits, departures-board lists, mono for times, one blue (#0A84FF) main action, full-screen colour per screen (navy Today, sky New to-do, purple Money, red Focus) — he accepted colour washes here, overriding the old "no gradients" rule. Per screen: Today keeps the day-as-a-route picture, New to-do keeps the boarding pass, Focus keeps the departures board, Money has no passport extras. He rejected Material design and the plain iPhone style.
- **Full redesign in progress on branch `redesign`:** follow `REDESIGN.md` (every screen, design system, iPhone-style motion, Inter instead of SF Pro). Ship one APK when every screen is done.
- Everything in 1–2 taps. No dropdowns: use pills. No grey Android dialogs: use `Sheets` (bottom sheets). Show results with `Banner` (with Undo where it changes data).
- Calm, premium, minimal; nothing that looks "vibe coded". No sparkle icons, no emoji as icons (use the Lucide line icons in `res/drawable/ic_*.xml`).
- Design: oil-ui look (serif titles, hairline-separated rows in one surface card, flat accent, no gradients or glow) with the awesome-ux-skills behaviour (show what the AI understood, ask when unsure, Undo everywhere, one suggestion at a time).
- Every screen must work in **Minimal light and Minimal dark**. A selected option must be obvious: solid ink pill with ✓; unselected = thin outline. Colours show as small dots, never as the only signal.
- Simple, clear explanations in replies; no jargon.
- Dropped on purpose: PostHog analytics, 7-day feedback, Reddit link, spoken replies in talk mode.
- Data lives on the phone (JSON files in app storage) and must be included in `Backup.kt`.
- **Sync** (his choice: no accounts): `Relay.kt` pairs phones and shares lists with a QR/invite code; changes are AES-encrypted and pass through the public ntfy.sh relay (live while open, every 15 min in the background, catch-up after 12 h). `Sync.kt` is the optional Google Drive copy. Any new store must be added to `Relay.items()`/`write()` and `Sync.localState()`, or it won't sync. Alarms stay per phone on purpose.

## Building and shipping

- The repo holds `project.b64` (xz-compressed tar of the Android project, base64) and `.github/workflows/`.
- Working copy of the project: `/home/claude/SayDo` (recreate by decoding `project.b64` if missing).
  `tr -d ' \r\n' < project.b64 | base64 -d | tar xJ -C /home/claude/SayDo`
- Pack: `cd /home/claude/SayDo && tar --exclude=.github --exclude=gradlew --exclude=gradlew.bat --exclude=gradle -cf - . | xz -9e | base64 -w 100 > project.b64`, copy into the repo, commit, push.
- Every push builds a signed release APK (`build.yml`) published as release `build-N` with asset `SayDo.apk`.
  Download with the REST API (GraphQL is blocked here): `gh api repos/ramanujdodiya22/SayDo/releases/tags/build-N`, then
  `gh api -H "Accept: application/octet-stream" repos/ramanujdodiya22/SayDo/releases/assets/<id> > SayDo.apk`.
- Bump `versionCode` / `versionName` in `app/build.gradle.kts` for every build he'll install.
- Signing uses the GitHub secrets `SAYDO_KEYSTORE_B64` and `SAYDO_KEY_PASSWORD`. Never put the keystore or password in the repo. The log should say "Signed with your permanent SayDo key".
- Screenshots: `shots.yml` (run with `gh api -X POST repos/ramanujdodiya22/SayDo/actions/workflows/shots.yml/dispatches -f ref=main`) builds a debug APK, runs `ci/shots.sh` on an emulator with demo data (debug-only `Demo.kt`, `demo_open` extras in `MainActivity`) and publishes `shots.zip` as release `shots-N`. It takes ~15 min for everything; for a quick check pass only the screens you changed, e.g. `-f 'inputs[screens]=home,expenses,new-todo' -f 'inputs[themes]=light'` (names as in `ci/shots.sh`), which takes a few minutes. Skip it if he says so.
- Before pushing, compile-check locally if the toolchain exists (`/tmp/tc/kotlinc` with `android.jar`, generated `R.kt`).
