<#
Creates a "Dirigera Dashboard" shortcut that starts the app without a console
window and shows assets\icon.ico. Run from anywhere:

    powershell -ExecutionPolicy Bypass -File tools\create_shortcut.ps1
    powershell -ExecutionPolicy Bypass -File tools\create_shortcut.ps1 -Folder "C:\Some\Folder"

One shortcut goes on the Desktop (or into -Folder) and one into the Start menu
(or into -StartMenu). Both carry the app's taskbar ID, so Windows treats the
running window and a pinned shortcut as the same app. They point at this clone's
.venv (run `uv sync` first) and hold absolute paths, so create them again after
moving the repository. Unpin an older pin before pinning again.
#>
param(
    [string]$Folder = [Environment]::GetFolderPath("Desktop"),
    [string]$StartMenu = [Environment]::GetFolderPath("Programs")
)
$ErrorActionPreference = "Stop"

# Must equal APP_ID in main.py (tests/test_app_icon.py checks it).
$appId = "dirigera-qt-dashboard"

# WScript.Shell cannot set the taskbar ID; it takes the shell property store.
Add-Type @'
using System;
using System.Runtime.InteropServices;

public static class ShortcutAppId
{
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    struct PropertyKey { public Guid fmtid; public uint pid; }

    [StructLayout(LayoutKind.Sequential)]
    struct PropVariant { public ushort vt; ushort r1, r2, r3; public IntPtr value; IntPtr extra; }

    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")]
    [InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPropertyStore
    {
        void GetCount(out uint count);
        void GetAt(uint index, out PropertyKey key);
        void GetValue(ref PropertyKey key, out PropVariant value);
        void SetValue(ref PropertyKey key, ref PropVariant value);
        void Commit();
    }

    [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
    static extern void SHGetPropertyStoreFromParsingName(
        string path, IntPtr bindContext, int flags, ref Guid iid,
        [MarshalAs(UnmanagedType.Interface)] out IPropertyStore store);

    public static void Set(string path, string appId)
    {
        Guid iid = typeof(IPropertyStore).GUID;
        IPropertyStore store;
        SHGetPropertyStoreFromParsingName(path, IntPtr.Zero, 2 /* read-write */, ref iid, out store);
        PropertyKey key = new PropertyKey();  // System.AppUserModel.ID
        key.fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3");
        key.pid = 5;
        PropVariant value = new PropVariant();
        value.vt = 31;  // VT_LPWSTR
        value.value = Marshal.StringToCoTaskMemUni(appId);
        try
        {
            store.SetValue(ref key, ref value);
            store.Commit();
        }
        finally
        {
            Marshal.FreeCoTaskMem(value.value);
            Marshal.ReleaseComObject(store);
        }
    }
}
'@

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $python)) {
    Write-Error "Missing $python. Run 'uv sync' in $root first."
    exit 1
}

$shell = New-Object -ComObject WScript.Shell
foreach ($dir in $Folder, $StartMenu) {
    $link = Join-Path (Resolve-Path $dir) "Dirigera Dashboard.lnk"
    $shortcut = $shell.CreateShortcut($link)
    $shortcut.TargetPath = $python
    $shortcut.Arguments = "main.py"
    $shortcut.WorkingDirectory = $root
    $shortcut.IconLocation = (Join-Path $root "assets\icon.ico") + ",0"
    $shortcut.Description = "IKEA DIRIGERA dashboard"
    $shortcut.Save()
    [ShortcutAppId]::Set($link, $appId)
    Write-Output "Created $link"
}
