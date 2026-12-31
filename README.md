# Book Tasks for SumatraPDF

An unofficial Windows companion for keeping a separate to-do list for each PDF and a shared General list.

- Organize tasks into folders, add steps and notes, and track due dates.
- Select multiple tasks with Ctrl or Shift, drag to reorder, and star priorities.
- Choose Theme 1, Sumatra Inspired or LaTeX.
- Save data locally in SQLite. No account is required.

Download the repository using **Code > Download ZIP**. The app runs as a separate Python window launched from SumatraPDF.

Installation
------------

Extract the ZIP to a new writable folder. Keep tasks.py, slogotest1.png
and README.md together. If included, tasks.sqlite holds all saved lists,
notes, folders, book paths and the theme preference. Without that file,
Book Tasks creates a fresh database. Avoid overwriting an existing database.

Install Python 3.11 with Tcl/Tk and install Pillow using
    py -3.11 -m pip install Pillow
Run the following from the extracted folder to test General
    py -3.11 tasks.py

In SumatraPDF open Settings > Advanced Options. Add this block inside
Shortcuts [ ... ], replacing both example paths with the actual paths
on this computer. Keep "%1" so SumatraPDF passes the open book.

    [
        Cmd = CmdExec "C:\Python311\pythonw.exe" "C:\BookTasks\tasks.py" "%1"
        Key = Ctrl + Shift + Y
        Name = Book Tasks
        ToolbarText = To Do
    ]

Save the settings. Open a PDF and press Ctrl + Shift + Y.
To locate pythonw.exe run
    py -3.11 -c "import sys,pathlib; print(pathlib.Path(sys.executable).with_name('pythonw.exe'))"

PDFs are separate. Each book list is linked to the full PDF path.
A different path opens a separate list. General works at any path.
The LaTeX theme uses Cambria if the local R KaTeX fonts are unavailable.

Choosing a ZIP from the Files menu
----------------------------------

Both ZIPs include Book Tasks, all three themes, the custom icon and this
setup guide. Neither ZIP includes PDF files.

### Save ZIP without personal data

Use this to share the plugin with someone else. It leaves out tasks.sqlite.
A fresh installation starts with empty lists and the default Theme 1.
No tasks, notes, book paths or personal preferences are included.

### Save ZIP with all tasks and notes

Use this for a backup or a move to another computer. It also includes
tasks.sqlite with General and every book's tasks, folders, steps, notes,
due dates, stars, order, completion progress and selected theme.
The ZIP contains private notes and full PDF paths. Share it only with
someone who should have access to that information.

When moving computers, copy the PDFs separately. Keep their full paths
the same so that Book Tasks can find the corresponding lists.

