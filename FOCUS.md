# SayDo Focus

This Android prototype installs as **SayDo Focus** alongside SayDo Beta. The two apps keep separate data. No personal tasks or keys are bundled.

## Try it

Open the branch's Actions run and download **SayDo-Focus** from Artifacts. Extract the ZIP and open SayDo-Focus.apk on an Android 8 or newer test phone. This is a debug build signed with a temporary key. Keep the existing beta installed. Later prototype builds signed by different temporary keys may require removing only the prototype and its test data.

1. Tap **Try a practice task** on an empty Home screen.
2. Choose **Help me start** and **Make it smaller**. Return to the step and tap **Step done**.
3. Leave a note, close the app and reopen it. Tap **Continue**. Check that the second step and your note are present.
4. Finish the last step and try **Undo**.
5. Tap the wave for continuous speech. Hold it for typing or scanning. Try “Call Mom tomorrow at 6 PM”. Simple commands use the existing local parser. For more complex tasks configure your provider in Settings. With no AI provider, unparsed thoughts become a single unscheduled to-do.

The first step suggestions for “Make it smaller” use local rules. **Suggest steps with AI** uses the configured provider. The default CI build omits optional Nano support and includes OCR. Voice recognition depends on your chosen speech service. Cloud parsing may send task titles, notes, dates, people or other context to your provider. Use sample data for testing.

## Build from source

Unpack the same archive format used by the beta. From the repository root with JDK 17, Gradle 8.11.1 and Android SDK 35 installed, run the following commands.

```sh
mkdir -p src
base64 -d project.b64 | tar xJ -C src
cd src
gradle --no-daemon :app:assembleDebug -PwithNano=false
```

The APK is in `app/build/outputs/apk/debug/app-debug.apk`. The automated emulator exercise is in `ci/focus_smoke.py` inside the archive. It expects a fresh test emulator with an APK named SayDo-Focus.apk in the working directory.

This branch is for testing only. Its build workflow never publishes a release. Keep its workflow and application ID separate from main.
