"""Register this folder's Book Tasks in SumatraPDF for the current user."""
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from tkinter import Tk, filedialog, messagebox

APP = Path(__file__).resolve().parent
TITLE = 'Book Tasks setup'
SETTINGS = 'SumatraPDF-settings.txt'


def configure(text, pythonw, script):
    newline = '\r\n' if '\r\n' in text else '\n'
    command = f'Cmd = CmdExec "{pythonw}" "{script}" "%1"'
    if re.search(r'(?im)^[ \t]*Name\s*=\s*Book Tasks\s*$', text):
        if any(line.strip().casefold() == command.casefold() for line in text.splitlines()):
            return text
        raise ValueError('Book Tasks is already registered. Your existing shortcut and lists have been left alone.')
    if re.search(r'(?im)^[ \t]*Key\s*=\s*ctrl\s*\+\s*shift\s*\+\s*y\s*$', text):
        raise ValueError('Ctrl + Shift + Y is in use. Choose another key using the manual setup in README.md.')
    block = newline.join(['\t[', '\t\t' + command, '\t\tKey = Ctrl + Shift + Y',
                           '\t\tName = Book Tasks', '\t\tToolbarText = To Do', '\t]', ''])
    matches = list(re.finditer(r'(?im)^[ \t]*Shortcuts[ \t]*\[[ \t]*\r?\n', text))
    if len(matches) == 1:
        offset = matches[0].end()
        return text[:offset] + block + text[offset:]
    if re.search(r'(?im)^[ \t]*Shortcuts\b', text) or not text.strip():
        raise ValueError('Unrecognized settings format. Use manual setup in README.md.')
    return text + newline + 'Shortcuts [' + newline + block + ']' + newline


def write_settings(path, original, updated):
    backup = path.with_suffix(datetime.now().strftime('.%Y%m%d-%H%M%S-%f.bak'))
    with backup.open('xb') as f:
        f.write(original)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_bytes(updated)
        if path.read_bytes() != original:
            raise ValueError('Settings changed during installation. Close SumatraPDF and retry.')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return backup


def check_closed():
    shell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.check_output([str(shell), '-NoProfile', '-NonInteractive', '-Command',
        'if (Get-Process -Name SumatraPDF -ErrorAction SilentlyContinue) { "running" }'])
    if b'running' in result:
        raise ValueError('Close all SumatraPDF windows and run Install.cmd again.')


def install():
    for name in ('tasks.py', 'slogotest1.png', 'README.md'):
        if not (APP / name).is_file():
            raise ValueError('Extract the entire ZIP before running Install.cmd.')
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    if not pythonw.is_file():
        raise ValueError('Python for Windows with pythonw.exe is required.')
    check_closed()
    path = Path(os.environ['LOCALAPPDATA']) / 'SumatraPDF' / SETTINGS
    if not path.is_file() or '--portable' in sys.argv:
        selected = filedialog.askopenfilename(title='Select SumatraPDF settings', filetypes=[('SumatraPDF', SETTINGS)])
        if not selected:
            return
        path = Path(selected)
    if path.name.lower() != SETTINGS.lower():
        raise ValueError('Select ' + SETTINGS)
    original = path.read_bytes()
    encoding = 'utf-8-sig' if original.startswith(b'\xef\xbb\xbf') else 'utf-8'
    updated = configure(original.decode(encoding), pythonw, APP / 'tasks.py').encode(encoding)
    if not messagebox.askokcancel(TITLE, f'Register Book Tasks from this folder?\n{APP}\n\nSettings file\n{path}\n\nKeep this folder after setup. Pillow will be installed with pip if needed.'):
        return
    with tempfile.NamedTemporaryFile(dir=APP):
        pass
    test = [sys.executable, '-c', 'from PIL import Image, ImageTk; Image.Resampling.LANCZOS']
    if subprocess.run(test, stderr=subprocess.DEVNULL).returncode:
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'Pillow>=9.1'], check=True)
        subprocess.run(test, check=True)
    check_closed()
    note = 'Already configured.'
    if updated != original:
        backup = write_settings(path, original, updated)
        note = f'Settings backup saved to\n{backup}'
    messagebox.showinfo(TITLE, f'Open a PDF in SumatraPDF and press Ctrl + Shift + Y.\n\n{note}')


if __name__ == '__main__':
    root = Tk()
    root.withdraw()
    try:
        install()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        messagebox.showerror(TITLE, str(error))
        sys.exit(1)
    finally:
        root.destroy()
