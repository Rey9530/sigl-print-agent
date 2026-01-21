' SIGL Print Agent - Run Hidden
' Este script ejecuta el agente sin mostrar ventana de consola

Set WshShell = CreateObject("WScript.Shell")
strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strPath
WshShell.Run chr(34) & strPath & "\run.bat" & chr(34), 0
Set WshShell = Nothing
