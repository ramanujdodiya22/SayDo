# SayDo native preview for Windows x64

This is the first notch and music test. Keep your current SayDo installation. Quit it from the system tray to avoid overlapping windows, then run saydo-native.exe on Windows 11. No installation or administrator rights are needed. The executable is an unsigned test build.

- Hover at the top centre of the primary monitor. Move away to collapse. Pin to keep it open. The X collapses it.
- **Right-click anywhere on the notch to exit** or press Ctrl + Alt + Shift + Q. Start the previous SayDo normally to go back.
- Start playback in a Windows media session. The current player determines which transport and seek actions are enabled. With no session the panel shows a clock or playback guidance. Only the player view is included. There is no account, Android sync, LRCLIB lookup, task editing, installer or updater here.
- The app respects Windows client animation settings. Run with --still for instant transitions. SAYDO_GRACE_MS selects 200–300 ms (default 250). SAYDO_RENDERER accepts warp or hardware to force one renderer. Normally WARP is attempted first and hardware is the fallback.
- Check rapid reversals, corner click-through and all controls at different scale settings. Record your Windows version, DPI, monitor refresh rate and player. Do not send private invitations or task data.

Build on Windows with Rust MSVC 1.90 or later using cargo test --workspace and cargo build --release from native. See MIGRATION.md for the release gates. Smooth contributors' MIT license is included in LICENSE-MIT and available with --license.
