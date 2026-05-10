RECONCILER — Windows Quick-Start
=================================

REQUIREMENTS
------------
Windows 10 or later (64-bit).
No Python installation required — reconciler.exe is self-contained.


1. EXTRACT THE ZIP
------------------
Right-click reconciler-win64.zip and choose "Extract All...".
Pick a destination folder, e.g.:

    C:\Tools\reconciler\

The folder will contain:
    reconciler.exe
    README-WIN.txt  (this file)


2. OPEN A TERMINAL
------------------
Option A — Command Prompt:
  Press Win+R, type cmd, press Enter.

Option B — PowerShell:
  Press Win+R, type powershell, press Enter.

Navigate to the folder where you extracted the zip:

    cd C:\Tools\reconciler


3. VERIFY THE INSTALLATION
--------------------------
Run the following command to confirm reconciler is working:

    reconciler.exe --help

You should see a list of available commands and options.


4. AVAILABLE COMMANDS
---------------------
reconciler.exe load <file.xlsx>
    Load a spreadsheet and start a reconciliation session.
    Example: reconciler.exe load data.xlsx

reconciler.exe validate
    Validate the loaded data. Reports empty cells, duplicates,
    text inconsistencies, and similar entries.

reconciler.exe autofix
    Apply automatic corrections to the loaded data (trim spaces,
    fix capitalisation, remove obvious duplicates).

reconciler.exe export <output.xlsx>
    Export the corrected data to a new XLSX file.
    The original file is never overwritten.
    Example: reconciler.exe export data_fixed.xlsx

reconciler.exe status
    Show the current session status: which file is loaded,
    hash integrity check, and last operation performed.

reconciler.exe clear
    Clear the current session and remove all temporary data
    stored in the .reconciler/ folder.


5. ADDING THE FOLDER TO PATH (OPTIONAL)
----------------------------------------
Adding the reconciler folder to your PATH lets you run
reconciler.exe from any directory without typing the full path.

Steps (Windows 10 / 11):
  1. Press Win+S and search for "Environment Variables".
  2. Click "Edit the system environment variables".
  3. In the System Properties window, click "Environment Variables...".
  4. Under "User variables", select "Path" and click "Edit".
  5. Click "New" and paste the full path to the folder, e.g.:
         C:\Tools\reconciler
  6. Click OK on all dialogs.
  7. Open a new terminal window (the change takes effect in new windows).

After this, you can run reconciler.exe from any folder:

    reconciler.exe load C:\Users\you\Documents\data.xlsx


6. FIRST-LAUNCH LATENCY
------------------------
The first time you run reconciler.exe after extracting the zip,
startup may take several seconds. This is normal.

PyInstaller bundles the Python runtime and all dependencies into
the single .exe. On first launch Windows extracts those files to
a temporary directory. Subsequent launches may reuse the cached files if the temp folder
still exists, and will start faster.

If you move or delete the temp folder (%TEMP%\_MEI*), the slow
extraction happens again on the next launch.


SUPPORT
-------
Report issues at: https://github.com/nilloferreiira/reconceiler/issues
