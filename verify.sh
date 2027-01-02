set -ex
adb shell wm size 1080x1920
adb shell wm density 420
adb install "$1.apk"
pkg=com.saydo.motionrn
if [ "$1" = Flutter ]; then pkg=com.saydo.motionflutter; fi
adb shell monkey -p "$pkg" 1
sleep 6
for i in today spaces money; do
  adb exec-out screencap -p > "$i.png"
  adb shell pidof "$pkg" || { adb logcat -b crash -d; exit 1; }
  case "$i" in
    today) adb shell input tap 130 1400 ;;
    spaces) adb shell input tap 250 1130 ;;
    money) adb shell input tap 880 815 ;;
  esac
  sleep 1
  adb exec-out screencap -p > "$i-action.png"
  if [ "$i" = today ]; then x=410; else x=890; fi
  adb shell input tap "$x" 1805
  sleep 2
done
adb shell input tap 660 1805
sleep 2
adb exec-out screencap -p > capture.png
adb shell pidof "$pkg"
