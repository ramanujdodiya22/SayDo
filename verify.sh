set -ex
adb shell wm size 1080x2160
adb shell wm density 420
adb install "$1.apk"
pkg=com.saydo.motionrn
if [ "$1" = Flutter ]; then pkg=com.saydo.motionflutter; fi
adb shell monkey -p "$pkg" 1
sleep 6
for i in today spaces money; do
  adb exec-out screencap -p > "$i.png"
  adb shell pidof "$pkg" || { adb logcat -b crash -d; exit 1; }
  if [ "$i" = today ]; then x=410; else x=915; fi
  adb shell input tap "$x" 1930
  sleep 2
done
