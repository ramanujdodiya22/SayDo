SayDo Desktop | Windows prototype

Extract the whole ZIP into a writable folder. Install Python 3.12 for Windows
with the launcher and Tcl/Tk. Double-click Start.cmd. First run downloads
cryptography and pywin32 from PyPI into a private virtual environment.
There is no bundled EXE. Windows performance and live pairing are unverified.

Hover at the top centre. Type a task and press Enter. Click its circle to
complete it or its title to rename it. Open switches to Done. Click the
clock to start or stop a local 25-minute focus timer. Click the top title
to pin, Escape to collapse, or the three dots to quit.

First pairing
Back up SayDo on Android. Start with a disposable shared project containing
one task. Keep SayDo open. Click Pair phone and paste its SAYDO1 invite
code privately. Treat the invite as a password. A personal invite gives the
desktop access to the entire encrypted space, including non-task data.
Only tasks are kept from received snapshots. Local practice tasks must be
archived via the menu before pairing. They are never uploaded automatically.

After pairing, edits are sent via ntfy.sh using the phone's AES-GCM format.
The relay sees the topic, timing and message sizes. The desktop polls every
30 seconds and after edits. No desktop full snapshots are sent. If waiting,
use Request fresh phone copy with SayDo open. An entirely empty phone space
may not respond until it contains data. Recurring tasks are phone-only for
editing. Simultaneous changes may still race. Review conflicts in the menu
to discard a queued desktop edit. Compare both devices before relying on it.

State and archived copies, including pairing keys, are protected with Windows
DPAPI under %LOCALAPPDATA%\SayDoDesktop. Archive disconnects this PC locally.
It does not revoke an invite. Quit before removing files. Removing that
folder permanently deletes local data and unsent changes.

Run tests with .venv\Scripts\python.exe -m unittest -v in this folder.
