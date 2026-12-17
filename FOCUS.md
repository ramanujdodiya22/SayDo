# SayDo Flow 2

Try **Capture a thought → Use example → Save & find tasks**. Check the two suggested tasks, choose a time or skip an action. Try Review later, close the app and resume from Home. Add the tasks and open the linked note. Tap the task name in the note to start or edit it. Completing it updates the same task everywhere.

Use the wave to dictate. Hold it for the original command menu and continuous Talk. Select Try for 2 minutes or skip the timer. Use Draft here to save your first line, Pause here to add a restart cue, and Check the finish before marking the task done. The timer only updates inside the app. More options includes a ten-minute reminder that depends on notification access. Park a thought in focus mode to return to it from Home later. Existing Notes, sharing, links and photo capture remain available.

The new Home path saves locally first and offers optional AI extraction through your configured provider. English rules recognize selected action verbs, checklists and simple dates. Check the preview, especially names and dates. Notes saved through the older Notes and Share flows may use the configured provider automatically. Do not use sensitive content for testing. Speech may send audio to your phone's speech service. The prototype has a separate app ID, a disposable debug key, and no beta updater. It does not import earlier data. A later CI build with a different debug key will not install over this test package.

## Build

The project uses the same project.b64 archive as the beta. In a fresh directory with JDK 17, Android SDK 35 and Gradle 8.11.1:

```sh
mkdir src
base64 -d project.b64 | tar xJ -C src
cd src
gradle --no-daemon :app:assembleDebug -PwithNano=false
```

Download SayDo-Flow from the Actions run and extract the APK. The test uses a disposable Android 14 emulator. Keep this workflow and application ID separate from main. No release or signing keys are used.
