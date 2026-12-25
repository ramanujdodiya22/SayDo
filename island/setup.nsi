!include "LogicLib.nsh"
Unicode True
Name "SayDo"
OutFile "SayDo-Setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\SayDo"
Icon "src-tauri\icons\icon.ico"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
Section
 StrCpy $1 0
 wait_exit:
 System::Call 'kernel32::OpenMutexW(i 0x100000,i 0,w "Local\SayDoDesktopPrototype")p.r0'
 ${If} $0 != 0
  System::Call 'kernel32::CloseHandle(p r0)'
  IntOp $1 $1 + 1
  Sleep 200
  IntCmp $1 15 0 wait_exit 0
  MessageBox MB_OK "Quit SayDo from the tray, then run setup again."
  Abort
 ${EndIf}
 SetOutPath "$INSTDIR"
 File "src-tauri\target\release\saydo.exe"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateShortcut "$SMPROGRAMS\SayDo.lnk" "$INSTDIR\saydo.exe"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SayDoIsland" "DisplayName" "SayDo Windows"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SayDoIsland" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "SayDoIsland"
 StrCmp $0 "" +2
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "SayDoIsland" '"$INSTDIR\saydo.exe"'
 Exec '"$INSTDIR\saydo.exe"'
SectionEnd
Section "Uninstall"
 Delete "$SMPROGRAMS\SayDo.lnk"
 DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SayDoIsland"
 DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "SayDoIsland"
 Delete "$INSTDIR\saydo.exe"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
SectionEnd
