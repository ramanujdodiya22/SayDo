# SayDo Island 0.5 for Windows x64

Quit the older app from its tray first. Keep the earlier ZIP. Launch saydo.exe on Windows with Microsoft Edge WebView2 installed. The program shares the Windows user’s DPAPI-protected state.dat and desktop.dat in %LOCALAPPDATA%/SayDoDesktop. Back up that folder before testing. The older version cannot display the new timer or card order.

Hover or click to open. Pin to keep it open. Escape collapses it. Right-click the tray icon to quit. Ctrl+Alt+Space adds a task, Ctrl+Alt+N skips a track, Ctrl+Alt+T toggles the timer. Timers and alerts need the app running. The notepad stays on this PC. Event entries are dated SayDo tasks. Use a test list for first pairing. Only send a personal invite to your own PC. Pairing shares existing local tasks. A personal invite grants access to the whole space, even though this client only stores tasks. The client only publishes task changes. Concurrent edits can remain pending.

Clipboard history is optional, session-only text and can contain sensitive data. File drops store paths, not file contents. Lyrics lookup shares the track and artist with LRCLIB. Translation sends text to MyMemory on demand. Agents displays the previous optional SayDoAgent.exe bridge’s local status file.

Build with npm install and npm run build, then cargo build --release from src-tauri with the Windows icon generated as in the workflow.
