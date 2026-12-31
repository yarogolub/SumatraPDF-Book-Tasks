# Book Tasks for SumatraPDF

An unofficial Windows companion for keeping a separate to-do list for each PDF and a shared General list.

- Organize tasks into folders, add steps and notes, and track due dates.
- Select multiple tasks with Ctrl or Shift, drag to reorder, and star priorities.
- Choose Theme 1, Sumatra Inspired or LaTeX.
- Save data locally in SQLite. No account is required.

Download the repository using **Code > Download ZIP**. The app runs as a separate Python window launched from SumatraPDF.

## Screenshots

With a PDF open, click **To Do** beside the zoom controls or press **Ctrl + Shift + Y** to open that book's list.

[![SumatraPDF toolbar with the To Do button immediately to the right of Zoom In](screenshots/toolbar.png)](screenshots/toolbar.png)

| Theme 1 ? Reading progress | LaTeX ? Sharing and backups |
| --- | --- |
| [![Blue and white reading list with Read 1.1 checked off and one of six tasks complete](screenshots/t1.png)](screenshots/t1.png) | [![LaTeX theme with the Files menu open and Save ZIP without personal data highlighted](screenshots/t2.png)](screenshots/t2.png) |
| Check off sections as you read. **This book** tracks the current PDF, while **General** keeps tasks you can access from any book. | Hover over either ZIP option in **Files** to see what it includes. Share a clean copy or back up your tasks and notes. Neither ZIP includes PDFs. |

Installation
------------

1. Open SumatraPDF once, then close all of its windows.
2. Extract the entire ZIP to a permanent, writable folder such as Documents/BookTasks.
3. Double-click **Install.cmd** and confirm the folder and settings file. If Python is missing, install Python for Windows with Tcl/Tk and the launcher, then run setup again.
4. Open a PDF in SumatraPDF and press **Ctrl + Shift + Y** or use **To Do** on the toolbar when available.

Setup uses Python 3.9 or later and installs Pillow with pip if needed. It backs up the SumatraPDF settings beside the original file before adding the shortcut. It leaves an existing Book Tasks shortcut in place. Keep the extracted folder in place. If you already use Book Tasks, back up your lists before updating.

For portable SumatraPDF, choose the settings file beside your portable executable when prompted. If you also have a standard installation, run `python install_book_tasks.py --portable` from the extracted folder to choose the file.

To uninstall, close SumatraPDF and remove only the Book Tasks block from Shortcuts in its settings file. Keep tasks.sqlite if you want to retain your data.

### Manual setup

Keep all extracted files together. If included, tasks.sqlite holds all saved lists,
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

## Up next

- [ ] **Create tasks from PDF highlights.** Select text in SumatraPDF and choose **Create Annotation → To-do list task** to highlight the passage and add it to the book's list. Hover over the highlight to reveal a checkbox beside it. Checking it completes the task and hides the checkbox. An **Undo** button stays visible for four seconds, with a shrinking ring around the countdown from 4 to 0.

This feature is planned and is not included in the current release.
