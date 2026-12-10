' CyberEye - lancement silencieux (aucune fenetre de console).
' Double-cliquez sur ce fichier, ou placez un raccourci dans shell:startup.
Option Explicit

Dim fso, sh, base, script
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

base = fso.GetParentFolderName(WScript.ScriptFullName)
script = fso.BuildPath(base, "CyberEye.py")
sh.CurrentDirectory = base

On Error Resume Next
sh.Run "pythonw.exe """ & script & """ --mode wallpaper", 0, False
If Err.Number <> 0 Then
    Err.Clear
    sh.Run "python.exe """ & script & """ --mode wallpaper", 1, False
End If
If Err.Number <> 0 Then
    MsgBox "Impossible de lancer CyberEye." & vbCrLf & vbCrLf & _
           "Verifiez que Python est installe et que INSTALL.bat a bien ete execute.", _
           vbExclamation, "CyberEye"
End If
On Error GoTo 0
