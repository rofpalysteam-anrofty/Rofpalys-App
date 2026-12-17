ROFPALYS FOR WINDOWS
====================
The music stays on your phone. This is only a window for your laptop:
it connects to the Rofpalys server that runs on the phone of the owner
(rofpalys server 1 --tunnel) and shows Rofpalys Web in its own app window.

Start
-----
1. Unzip this whole folder (right click -> Extract all).
2. Double-click  Rofpalys.exe
   (Windows may say "Windows protected your PC": click "More info" -> "Run anyway".
    The program is not signed with a paid certificate; its source is in the GitHub
    repository it was built from, folder windows/.)
3. Type the address of the server you got from the owner (https://....), press Connect.
   With two phones you can type BOTH addresses, separated by a space: Rofpalys uses the one
   that answers and switches to the other one by itself.
4. Sign in with your Gmail or phone number + password, or make a free account.
   (There is no access code.)

Optional: double-click Install.cmd to put "Rofpalys" in the Start menu and on the Desktop.
Uninstall.cmd removes them again.

If the screen says "Sorry, the server is not connected":
the phone of the owner is off, or Rofpalys is not running there right now. Rofpalys is still in DEV development
and uses a phone as its server. Press "Try again" later. The window reconnects by itself.

Needs: Windows 10 or 11 with Microsoft Edge (already included) or Google Chrome / Brave.
Settings: %APPDATA%\Rofpalys   (config.json = the server address(es); "profile" = the window's own browser data)
Command line: Rofpalys.exe --server https://ADDRESS    --reset    --browser "C:\path\chrome.exe"    --version

Rofpalys - GPL-3.0-or-later
