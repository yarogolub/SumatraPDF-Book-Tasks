import os, sys, sqlite3
from pathlib import Path

# Enable native Windows text rendering before Tk creates any windows.
if sys.platform == 'win32':
    import ctypes
    user32 = ctypes.windll.user32
    try:
        system_aware = ctypes.c_void_p(-2)
        if not user32.SetProcessDpiAwarenessContext(system_aware):
            user32.SetThreadDpiAwarenessContext(system_aware)
    except AttributeError:
        user32.SetProcessDPIAware()

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import date

book = os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else ''
db = sqlite3.connect(Path(__file__).with_name('tasks.sqlite'))
db.execute('CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT, parent INTEGER, title TEXT, done INTEGER DEFAULT 0, star INTEGER DEFAULT 0, due TEXT DEFAULT "", note TEXT DEFAULT "")')
from PIL import Image, ImageDraw, ImageTk
from tkinter import font
with db:
    if 'pos' not in [r[1] for r in db.execute('pragma table_info(tasks)')]:
        db.execute('BEGIN IMMEDIATE')
        db.execute('ALTER TABLE tasks ADD COLUMN pos INTEGER')
        old=db.execute('SELECT id FROM tasks ORDER BY done,star DESC,id').fetchall()
        db.executemany('UPDATE tasks SET pos=? WHERE id=?',enumerate(i for i, in old))
    db.execute('CREATE TABLE IF NOT EXISTS folders(id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL, name TEXT NOT NULL COLLATE NOCASE, UNIQUE(scope,name))')
    db.execute('CREATE TABLE IF NOT EXISTS membership(task INTEGER PRIMARY KEY, folder INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS preferences(key TEXT PRIMARY KEY, value TEXT)')
# Use the local KaTeX typeface privately, without installing system fonts.
tex_face='Cambria'
if sys.platform=='win32':
    for path in sorted(Path(os.getenv('ProgramFiles','C:/Program Files')).glob('R/*/doc/html/katex/fonts/KaTeX_Main-Regular.ttf'),reverse=True):
        register=ctypes.windll.gdi32.AddFontResourceExW
        if register(str(path),16,None):
            register(str(path.with_name('KaTeX_Main-Bold.ttf')),16,None)
            tex_face='KaTeX_Main'
            break
if sys.platform=='win32':
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('BookTasks.SumatraPDF.Desktop')
root=tk.Tk()
def install_icons():
    from io import BytesIO
    with Image.open(Path(__file__).with_name('slogotest1.png')) as source:
        logo=source.convert('RGBA')
    def scaled(n):
        return logo.resize((n,n),Image.Resampling.LANCZOS)
    root.iconphoto(True,ImageTk.PhotoImage(scaled(32)),ImageTk.PhotoImage(scaled(16)))
    if sys.platform!='win32':
        return
    # Tk picks 16/32 even at 200% scaling. Supply native Windows sizes directly.
    create=user32.CreateIconFromResourceEx
    create.restype=ctypes.c_void_p
    handles=[]
    for metric in (49,11):  # SM_CXSMICON, SM_CXICON
        size=user32.GetSystemMetrics(metric)
        stream=BytesIO()
        scaled(size).save(stream,format='PNG')
        data=stream.getvalue()
        handles.append(create(data,len(data),True,0x30000,size,size,0))
    def set_icons(event):
        if not isinstance(event.widget,(tk.Tk,tk.Toplevel)):
            return
        hwnd=user32.GetAncestor(event.widget.winfo_id(),2)
        for kind,handle in enumerate(handles):
            if handle:
                user32.SendMessageW(hwnd,0x80,kind,ctypes.c_void_p(handle))
    root.bind_all('<Map>',set_icons,add='+')

try:
    install_icons()
except (OSError,tk.TclError):
    pass  # Keep tasks accessible if the logo is missing.
root.title('Book Tasks')
# Tk scales point-sized fonts automatically. Convert only pixel dimensions.
scale = root.winfo_fpixels('1i') / 96
def px(value):
    return round(value * scale)

root.geometry(f'{px(560)}x{min(px(650), root.winfo_screenheight()-px(90))}')
root.minsize(px(470),px(410))
themes={
    'Theme 1':dict(accent='#385eca',bg='#edf2fb',ink='#203252',header='#385eca',
        heading='white',sub='#e4edff',hover='#dae5ff',selection='#dee9ff',
        dots='#8999b6',done='#70809c',note='#576c90',late='#b23e37',star='#8496b7'),
    'Sumatra Inspired':dict(accent='#282828',bg='#ededed',ink='black',header='#fafafa',
        heading='black',sub='#444444',hover='#dedede',selection='#dcdcdc',
        dots='#808080',done='#747474',note='#505050',late='black',star='#797979'),
    'LaTeX':dict(accent='#483b2e',bg='#f2eee5',ink='#211d18',header='#fffdf7',
        heading='#211d18',sub='#635645',hover='#efe4cd',selection='#f3e6c9',
        dots='#ad9e88',done='#877c6d',note='#665643',late='#8b3023',star='#928471')
}
palette=themes['Theme 1']
blue,bg,ink=palette['accent'],palette['bg'],palette['ink']
root.configure(bg=bg)
ui_font=font.Font(family='Segoe UI',size=10)
root.option_add('*Font',str(ui_font))
root.option_add('*TCombobox*Listbox.font',str(ui_font))
style=ttk.Style(root)
for kind in ('TLabel','TButton','TEntry','TCombobox'):
    style.configure(kind,font=ui_font)
scope=book
show=tk.BooleanVar(value=True)
pick=None
chosen=set()
anchor=None
collapsed=set()
drag=None
pulse=None
frame=0
header=tk.Frame(root,bg=blue,padx=px(22),pady=px(15))
header.pack(fill='x')
heading=tk.Label(header,anchor='w')
heading.pack(fill='x')
statusbar=tk.Frame(header)
statusbar.pack(fill='x')
theme_choice=tk.StringVar(root)
theme_picker=tk.Menubutton(statusbar,text='Theme \u25be',indicatoron=False,relief='flat',
    borderwidth=0,padx=px(4),pady=px(1),cursor='hand2',takefocus=True,underline=0)
theme_menu=tk.Menu(theme_picker,tearoff=False,font=ui_font)
theme_picker.config(menu=theme_menu)
theme_picker.pack(side='right')
app_dir=Path(__file__).resolve().parent

def open_files():
    try:
        os.startfile(str(app_dir))
    except OSError as error:
        messagebox.showerror('Open folder',f'{app_dir}\n{error}',parent=root)

def export_files(include_data):
    from tkinter import filedialog
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile, ZIP_DEFLATED
    if include_data and not messagebox.askokcancel('Include personal data?',
            'This ZIP will include all saved tasks, notes, folders, book paths and preferences. PDFs are excluded.',parent=root):
        return
    path=filedialog.asksaveasfilename(parent=root,title='Save Book Tasks ZIP',
        initialfile='BookTasks-with-data.zip' if include_data else 'BookTasks.zip',
        defaultextension='.zip',filetypes=[('ZIP archive','*.zip')])
    if not path:return
    target=Path(path)
    if target.suffix.lower()!='.zip':
        return messagebox.showerror('Save ZIP','Choose a filename ending in .zip.',parent=root)
    try:
        with TemporaryDirectory(dir=target.parent) as tmp:
            archive=Path(tmp)/'BookTasks.zip'
            with ZipFile(archive,'w',ZIP_DEFLATED) as z:
                for filename in ('tasks.py','slogotest1.png','README.md','Install.cmd','install_book_tasks.py'):
                    z.write(app_dir/filename,filename)
                if include_data:
                    snapshot=Path(tmp)/'tasks.sqlite'
                    copy=sqlite3.connect(snapshot)
                    try:
                        db.backup(copy)
                        copy.execute('VACUUM')
                    finally:
                        copy.close()
                    z.write(snapshot,snapshot.name)
            archive.replace(target)
    except (OSError,sqlite3.Error) as error:
        return messagebox.showerror('Could not save ZIP',str(error),parent=root)
    messagebox.showinfo('Book Tasks',f'Saved to {target}',parent=root)

files_button=tk.Menubutton(statusbar,text='Files \u25be',indicatoron=False,relief='flat',
    borderwidth=0,padx=px(4),pady=px(1),cursor='hand2',takefocus=True,underline=0)
files_menu=tk.Menu(files_button,tearoff=False,font=ui_font)
files_menu.add_command(label='Open Book Tasks folder',command=open_files)
files_menu.add_separator()
files_menu.add_command(label='Save ZIP without personal data',command=lambda:export_files(False))
files_menu.add_command(label='Save ZIP with all tasks and notes',command=lambda:export_files(True))
files_button.config(menu=files_menu)
files_button.pack(side='right')

# Keep the explanation above the native menu, clear of its click targets.
zip_tips={
    2: 'For sharing. Includes the plugin, themes, icon and guide.\nStarts with empty lists. No personal data or PDFs.',
    3: 'For backups or moving. Adds all lists, notes, progress,\nbook paths and preferences. No PDFs.'
}
zip_hint=tk.Label(header,anchor='w',justify='left',font=ui_font,pady=0,bd=0)
def show_zip_hint(event=None):
    tip=zip_tips.get(files_menu.index('active'))
    if tip:
        zip_hint.config(text=tip,bg=palette['header'],fg=palette['heading'])
        zip_hint.place(in_=heading,x=0,y=-px(9),relwidth=1,relheight=1,height=px(9))
        zip_hint.lift()
    else:
        zip_hint.place_forget()
    root.update_idletasks()

files_menu.bind('<<MenuSelect>>',show_zip_hint)
files_menu.bind('<Unmap>',lambda e:zip_hint.place_forget())

status=tk.Label(statusbar,anchor='w')
status.pack(fill='x')
bar=tk.Frame(root,bg=bg)
bar.pack(fill='x',padx=px(14),pady=px(10))
def button(parent,text,fn):
    b=tk.Button(parent,text=text,command=fn,relief='flat',bd=0,bg='white',fg=blue,activebackground='#dae5ff',padx=px(10),pady=px(6),cursor='hand2')
    b.pack(side='left',padx=px(2))
    return b
def switch(value):
    global scope
    scope=value
    entry.delete(0,'end')
    refresh()
    c.yview_moveto(0)
    entry.focus_set()
tabs={v:button(bar,n,lambda v=v:switch(v)) for v,n in ([(book,'This book')] if book else [])+[('','General')]}
completed=tk.Checkbutton(bar,text='Show completed',variable=show,bg=bg,fg=ink,activebackground=bg,command=lambda:refresh(pick))
completed.pack(side='right')
current={}
folderbar=tk.Frame(root,bg=bg)
folderbar.pack(fill='x',padx=px(14),pady=(0,px(10)))
picker=ttk.Combobox(folderbar,font=ui_font,state='readonly',width=12)
picker.pack(side='left',expand=True,fill='x',padx=(0,px(5)))
def open_folder(event):
    current[scope]=list(folders)[picker.current()]
    refresh()
    c.yview_moveto(0)
    entry.focus_set()
picker.bind('<<ComboboxSelected>>',open_folder)

def folder_name(rename=False):
    fid=current.get(scope) if rename else None
    name=simpledialog.askstring('Rename folder' if rename else 'New folder',
        'Folder name',initialvalue=folders.get(fid,'') if rename else '',parent=root)
    if not name or not name.strip():return
    name=name.strip()
    if any(k!=fid and v.casefold()==name.casefold() for k,v in folders.items()):
        return messagebox.showwarning('Folder name','Choose a different name.',parent=root)
    try:
        with db:
            if rename:
                db.execute('UPDATE folders SET name=? WHERE id=?',(name,fid))
            else:
                current[scope]=db.execute('INSERT INTO folders(scope,name) VALUES(?,?)',
                    (os.path.normcase(scope),name)).lastrowid
    except sqlite3.IntegrityError:
        messagebox.showwarning('Folder name','That folder already exists.',parent=root)
    refresh()
    entry.focus_set()

def remove_folder():
    fid=current.get(scope)
    if not fid:return
    if not messagebox.askyesno('Remove folder',f'Remove "{folders[fid]}"? All its tasks and steps will return to the main list.',parent=root):return
    with db:
        db.execute('DELETE FROM membership WHERE folder=?',(fid,))
        db.execute('DELETE FROM folders WHERE id=?',(fid,))
    refresh()

def assign(task,fid):
    db.execute('DELETE FROM membership WHERE task=?',(task,))
    if fid:
        db.execute('INSERT INTO membership SELECT ?,id FROM folders WHERE id=? AND scope=?',
                   (task,fid,os.path.normcase(scope)))

def relocate_many(ids,fid):
    key=os.path.normcase(scope)
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if fid is not None and not db.execute('SELECT 1 FROM folders WHERE id=? AND scope=?',(fid,key)).fetchone():
                raise ValueError('The destination folder no longer exists.')
            pos=db.execute('SELECT coalesce(max(pos),0) FROM tasks WHERE scope=?',(key,)).fetchone()[0]
            for task in ids:
                row=db.execute('SELECT folder FROM tasks LEFT JOIN membership ON task=tasks.id WHERE tasks.id=? AND scope=? AND parent IS NULL',(task,key)).fetchone()
                if row!=(current.get(scope),):
                    raise ValueError('A selected task changed. Please select the tasks again.')
                assign(task,fid)
            # Keep existing unpositioned tasks ahead of the new arrivals.
            others=db.execute('SELECT id FROM tasks LEFT JOIN membership ON task=tasks.id WHERE scope=? AND parent IS NULL AND folder IS ? AND pos IS NULL ORDER BY id',(key,fid)).fetchall()
            for (task,) in others:
                pos+=1
                db.execute('UPDATE tasks SET pos=? WHERE id=?',(pos,task))
            for task in ids:
                pos+=1
                db.execute('UPDATE tasks SET pos=? WHERE id=?',(pos,task))
    except (ValueError,sqlite3.Error) as error:
        messagebox.showerror('Could not move tasks',str(error),parent=root)
        refresh()
        return
    current[scope]=fid
    refresh(ids[0])
    reveal(ids[0])

def move_menu():
    ids=[i for i in layout if i in chosen]
    if not ids:return
    targets=[k for k in folders if k!=current.get(scope)]
    if not targets:return
    win=tk.Toplevel(root)
    win.title('Move tasks')
    win.transient(root)
    win.grab_set()
    ttk.Label(win,text='Move the selected task and its steps to' if len(ids)==1 else f'Move {len(ids)} tasks and their steps to').pack(anchor='w',padx=px(16),pady=px(10))
    dest=tk.Listbox(win,width=36,height=min(10,len(targets)),exportselection=False)
    for k in targets:dest.insert('end',folders[k])
    dest.pack(fill='both',expand=True,padx=px(16))
    dest.selection_set(0)
    def confirm(event=None):
        if not dest.curselection():return
        fid=targets[dest.curselection()[0]]
        win.destroy()
        relocate_many(ids,fid)
    controls=ttk.Frame(win)
    controls.pack(pady=px(12))
    ttk.Button(controls,text='Cancel',command=win.destroy).pack(side='left',padx=px(4))
    ttk.Button(controls,text='Move',command=confirm).pack(side='left')
    dest.bind('<Double-1>',confirm)
    win.bind('<Return>',confirm)
    win.bind('<Escape>',lambda e:win.destroy())
    dest.focus_set()

button(folderbar,'+ Folder',folder_name)
renamebtn=button(folderbar,'Rename',lambda:folder_name(True))
removebtn=button(folderbar,'Remove',remove_folder)
movebtn=button(folderbar,'Move task',move_menu)
bottom=tk.Frame(root,bg='white',padx=px(10),pady=px(8))
bottom.pack(side='bottom',fill='x',padx=px(14),pady=(0,px(14)))
entry=tk.Entry(bottom,font=('Segoe UI',12),relief='flat',fg=ink)
entry.pack(side='left',expand=True,fill='x',ipady=px(4))
actions=tk.Frame(root,bg=bg)
actions.pack(side='bottom',fill='x',padx=px(12),pady=px(10))
panel=tk.Frame(root,bg=bg)
panel.pack(expand=True,fill='both',padx=px(14))
c=tk.Canvas(panel,bg=bg,highlightthickness=0,yscrollincrement=1)
scroll=ttk.Scrollbar(panel,command=c.yview)
scroll.pack(side='right',fill='y')
c.configure(yscrollcommand=scroll.set)
c.pack(fill='both',expand=True)
icons=[]
def make_icons(name):
    icons.clear()
    for k in range(7):
        img=Image.new('RGBA',(144,144))
        d=ImageDraw.Draw(img)
        r=[50,52,61,64,60,57,56][k]
        if name=='Theme 1':
            d.ellipse((72-r,72-r,72+r,72+r),fill=blue if k else 'white',outline=blue,width=8)
        else:
            r=round(r*.82)
            d.rectangle((72-r,72-r,72+r,72+r),fill=blue if k else 'white',outline=blue,width=5)
        if k:
            d.line([(45,72),(65,92),(101,53)],fill='white',width=11,joint='curve')
        icons.append(ImageTk.PhotoImage(img.resize((px(36),px(36)),Image.Resampling.LANCZOS)))
fonts=[font.Font(family='Segoe UI',size=11,overstrike=n) for n in (0,1)]
def selected():return pick if len(chosen)<=1 else None
def refresh(sel=None,keep=False):
    global anchor
    global rows,groups,pick,folders
    key=os.path.normcase(scope)
    folders={None:'Main list'}
    folders.update(db.execute('SELECT id,name FROM folders WHERE scope=? ORDER BY name',(key,)))
    if current.get(scope) not in folders:current[scope]=None
    fid=current.get(scope)
    picker.configure(values=list(folders.values()))
    picker.current(list(folders).index(fid))
    for btn in (renamebtn,removebtn):btn.config(state='normal' if fid else 'disabled')
    locations=dict(db.execute('SELECT task,folder FROM membership JOIN folders ON folders.id=folder WHERE scope=?',(key,)))
    rows={r[0]:r for r in db.execute('SELECT id,parent,title,done,star,due,note FROM tasks WHERE scope=? ORDER BY pos IS NULL,pos,id',(os.path.normcase(scope),))}
    rows={i:r for i,r in rows.items() if locations.get(r[1] or i)==fid}
    groups={}
    for i,r in rows.items(): groups.setdefault(r[1],[]).append(i)
    pick=sel if sel in rows else None
    if not keep:
        chosen.clear()
        anchor=(rows[pick][1] or pick) if pick else None
        if anchor:chosen.add(anchor)
    top=groups.get(None,[])
    heading.config(text=Path(scope).name or 'General')
    status.config(text=f'{sum(rows[i][3] for i in top)} of {len(top)} complete    ·    Drag the dots to reorder')
    for v,b in tabs.items():b.config(bg=blue if scope==v else 'white',fg='white' if scope==v else blue)
    draw()
def draw(event=None):
    global layout,height
    c.delete('all')
    layout={}
    top=groups.get(None,[])
    chosen.intersection_update(i for i in top if show.get() or not rows[i][3])
    for btn in actions.winfo_children():
        btn.config(state='disabled' if len(chosen)>1 else 'normal')
    movebtn.config(text=f'Move ({len(chosen)})' if chosen else 'Move tasks',state='normal' if chosen and len(folders)>1 else 'disabled')
    status.config(text=f'{sum(rows[i][3] for i in top)} of {len(top)} complete    \u00b7    Ctrl/Shift-click to select')
    w=c.winfo_width()
    y=0
    for t in groups.get(None,[]):
        for i in [t]+([] if t in collapsed else groups.get(t,[])):
            _,p,title,done,star,due,note=rows[i]
            if done and not show.get() and i!=pulse:continue
            x=px(36) if p else 0
            steps=groups.get(i,[])
            info=[]
            if steps:info.append(f'{sum(rows[j][3] for j in steps)}/{len(steps)} steps')
            if due:info.append('Due '+due)
            if note:info.append('Notes')
            h=px(66 if info else 54)
            layout[i]=(x,y,h)
            mid=y+h//2
            c.create_rectangle(x,y,w,y+h-px(2),fill=palette['selection'] if i==pick or i in chosen else 'white',outline='')
            if i==pick or i in chosen:c.create_rectangle(x,y,x+px(3),y+h-px(2),fill=blue,outline='')
            for a in (px(14),px(20)):
                for b in (-px(6),0,px(6)):c.create_oval(x+a,mid+b,x+a+px(3),mid+b+px(3),fill=palette['dots'],outline='')
            c.create_image(x+px(51),mid,image=icons[frame if i==pulse else 6 if done else 0])
            if steps:c.create_text(w-px(65),mid,text='▸' if i in collapsed else '▾',fill=blue,font=('Segoe UI Symbol',15))
            f=fonts[done]
            limit=max(10,w-x-px(166))
            if f.measure(title)>limit:
                lo,hi=0,len(title)
                while hi-lo>1:
                    m=(lo+hi)//2
                    if f.measure(title[:m]+'…')<=limit:lo=m
                    else:hi=m
                title=title[:lo]+'…'
            c.create_text(x+px(80),mid-(px(10) if info else 0),anchor='w',text=title,font=f,fill=palette['done'] if done else ink)
            if info:c.create_text(x+px(80),mid+px(12),anchor='w',text='   ·   '.join(info),fill=palette['late'] if due and due<date.today().isoformat() and not done else palette['note'],font=detail_font)
            c.create_text(w-px(25),mid,text='★' if star else '☆',fill=blue if star else palette['star'],font=('Segoe UI Symbol',17))
            y+=h
        y+=px(5)
    height=max(y,1)
    c.config(scrollregion=(0,0,w,height))
    if not layout:c.create_text(w/2,px(90),text='No tasks yet' if not rows else 'All caught up',fill=blue,font=(face,14))
def reveal(i):
    if i not in layout:return
    _,y,h=layout[i]
    top=c.canvasy(0)
    if y<top:c.yview_moveto(y/height)
    elif y+h>top+c.winfo_height():c.yview_moveto((y+h-c.winfo_height())/height)
def move(i,target):
    order=groups[rows[i][1]].copy()
    order.remove(i)
    order.insert(target,i)
    with db:db.executemany('UPDATE tasks SET pos=? WHERE id=?',enumerate(order))
    refresh(i)
    reveal(i)
def shift(delta):
    if len(chosen)>1 or pick not in layout:return
    siblings=groups[rows[pick][1]]
    visible=[j for j in siblings if j in layout]
    n=visible.index(pick)+delta
    if 0<=n<len(visible):move(pick,siblings.index(visible[n]))
def animate(i,k=1):
    global pulse,frame
    if k>1 and pulse!=i:return
    pulse=i if k<=6 else None
    frame=k
    draw()
    if pulse:root.after(26,animate,i,k+1)
def add(event=None):
    title=entry.get().strip()
    if not title: return
    with db:
        i=db.execute('INSERT INTO tasks(scope,title) VALUES(?,?)',(os.path.normcase(scope),title)).lastrowid
        assign(i,current.get(scope))
    entry.delete(0,'end')
    refresh(i)
    reveal(i)
    entry.focus_set()
def step():
    i=selected()
    if not i: return
    parent=rows[i][1] or i
    title=simpledialog.askstring('Add step',rows[parent][2],parent=root)
    if title and title.strip():
        with db:
            db.execute('UPDATE tasks SET done=0 WHERE id=?',(parent,))
            db.execute('INSERT INTO tasks(scope,parent,title) SELECT scope,id,? FROM tasks WHERE id=?',(title.strip(),parent))
        collapsed.discard(parent)
        refresh(parent)
        reveal(groups[parent][-1])
def toggle(i,star=False):
    if not i:return
    with db:
        if star: db.execute('UPDATE tasks SET star=1-star WHERE id=?',(i,))
        else:
            done=1-rows[i][3]
            db.execute('UPDATE tasks SET done=? WHERE id=? OR parent=?',(done,i,i))
            if rows[i][1]:
                db.execute('UPDATE tasks SET done=(SELECT min(done) FROM tasks WHERE parent=?) WHERE id=?',(rows[i][1],)*2)
    refresh(i)
    if not star:
        global pulse
        if done:animate(i)
        elif pulse==i:
            pulse=None
            draw()
def edit():
    i=selected()
    if not i:return
    win=tk.Toplevel(root)
    win.title('Task details')
    win.transient(root)
    win.grab_set()
    fields=[]
    for label,value in [('Task',rows[i][2]),('Due date (YYYY-MM-DD)',rows[i][5]),('Notes',rows[i][6])]:
        ttk.Label(win,text=label).pack(anchor='w',padx=px(14),pady=px(5))
        box=tk.Text(win,width=42,height=7,wrap='word') if label=='Notes' else ttk.Entry(win,width=42,font=ui_font)
        box.insert('1.0' if label=='Notes' else 0,value)
        box.pack(fill='x',padx=px(14))
        fields.append(box)
    def save():
        title,due=[f.get().strip() for f in fields[:2]]
        try:
            if due: due=date.fromisoformat(due).isoformat()
        except ValueError:
            return messagebox.showerror('Invalid date','Use YYYY-MM-DD or clear the date.',parent=win)
        if not title:return
        with db: db.execute('UPDATE tasks SET title=?,due=?,note=? WHERE id=?',(title,due,fields[2].get('1.0','end-1c'),i))
        win.destroy()
        refresh(i)
    ttk.Button(win,text='Save',command=save).pack(pady=px(12))
    fields[0].focus_set()
def delete():
    i=selected()
    if i and messagebox.askyesno('Delete','Delete “'+rows[i][2]+'” and any steps?',parent=root):
        with db:
            db.execute('DELETE FROM membership WHERE task=?',(i,))
            db.execute('DELETE FROM tasks WHERE id=? OR parent=?',(i,i))
        refresh()
def hit(e):
    return next((i for i,(x,y,h) in layout.items() if e.x>=x and y<=c.canvasy(e.y)<y+h),None)
def click(e):
    global drag,pick,anchor
    drag=None
    i=hit(e)
    if not i:return
    c.focus_set()
    x=e.x-layout[i][0]
    right=c.winfo_width()-e.x
    task=rows[i][1] or i
    state=getattr(e,'state',0)
    if state&5 and x>=px(74) and right>=px(82):
        visible=[j for j in layout if rows[j][1] is None]
        if task not in visible:return
        if state&1 and anchor in visible:
            a,b=sorted((visible.index(anchor),visible.index(task)))
            if not state&4:chosen.clear()
            chosen.update(visible[a:b+1])
        else:
            chosen.symmetric_difference_update({task})
            anchor=task
        pick=task if task in chosen else next(iter(chosen),None)
        draw()
        return
    pick=i
    anchor=task
    chosen.clear()
    chosen.add(task)
    if x<px(32):drag=(i,None)
    elif x<px(74):toggle(i);return
    elif right<px(44):toggle(i,True);return
    elif right<px(82) and i in groups:collapsed.symmetric_difference_update({i})
    draw()
def motion(e):
    global drag
    if not drag:return
    i=drag[0]
    if e.y<px(20):c.yview_scroll(-px(12),'units')
    if e.y>c.winfo_height()-px(20):c.yview_scroll(px(12),'units')
    siblings=groups[rows[i][1]]
    visible=[j for j in siblings if j in layout and j!=i]
    if not visible:return
    y=c.canvasy(e.y)
    prev=[j for j in visible if layout[j][1]+layout[j][2]/2<y]
    rest=[j for j in siblings if j!=i]
    target=rest.index(prev[-1])+1 if prev else rest.index(visible[0])
    drag=(i,target)
    c.delete('line')
    if prev:
        last=prev[-1]
        if last not in collapsed:
            last=next((j for j in reversed(groups.get(last,[])) if j in layout),last)
        line=layout[last][1]+layout[last][2]-px(2)
    else:line=layout[visible[0]][1]+1
    c.create_line(layout[i][0],line,c.winfo_width(),line,width=px(3),fill=blue,tags='line')
def release(e):
    global drag
    if drag and drag[1]!=None:move(*drag)
    drag=None
    c.delete('line')
def double(e):
    if e.state&5:return click(e)
    i=hit(e)
    if i and layout[i][0]+px(74)<=e.x<c.winfo_width()-px(82):edit()
    else:click(e)
c.bind('<Configure>',draw)
c.bind('<Button-1>',click)
c.bind('<Double-1>',double)
c.bind('<B1-Motion>',motion)
c.bind('<ButtonRelease-1>',release)
c.bind('<MouseWheel>',lambda e:c.yview_scroll(-px(e.delta/2),'units'))
c.bind('<space>',lambda e:toggle(selected()))
c.bind('<Delete>',lambda e:delete())
root.bind('<Alt-Up>',lambda e:shift(-1))
root.bind('<Alt-Down>',lambda e:shift(1))
entry.bind('<Return>',add)
addbtn=button(bottom,'＋ Add task',add)
for name,fn in [('+ Add step',step),('Edit details',edit),('Delete',delete),('↑',lambda:shift(-1)),('↓',lambda:shift(1))]:
    button(actions,name,fn)
def apply_theme(name):
    global palette,blue,bg,ink,face,detail_font
    palette=themes[name]
    blue,bg,ink=palette['accent'],palette['bg'],palette['ink']
    tex=name=='LaTeX'
    face={'Theme 1':'Segoe UI','Sumatra Inspired':'Tahoma','LaTeX':tex_face}[name]
    ui_font.configure(family=face,size=11 if tex else 10)
    size=12 if tex else 11
    detail_font=(face,10 if tex else 9)
    theme_choice.set(name)
    for widget in (root,bar,folderbar,actions,panel,c):
        widget.config(bg=bg)
    for widget in (header,statusbar,heading,status,theme_picker,files_button):
        widget.config(bg=palette['header'])
    heading.config(fg=palette['heading'],font=(face,19 if tex else 18,'bold'))
    status.config(fg=palette['sub'])
    for menu_button in (theme_picker,files_button):
        menu_button.config(font=detail_font,fg=palette['sub'],activebackground=palette['hover'],activeforeground=ink)
    completed.config(bg=bg,activebackground=bg,fg=ink)
    for container in (bar,folderbar,actions,bottom):
        for btn in container.winfo_children():
            if isinstance(btn,tk.Button):
                btn.config(bg='white',fg=blue,activebackground=palette['hover'])
    addbtn.config(bg=blue,fg='white')
    entry.config(fg=ink,font=(face,13 if tex else 12))
    for f in fonts:f.configure(family=face,size=size)
    make_icons(name)
    refresh(pick,keep=True)

def change_theme():
    name=theme_choice.get()
    with db:
        db.execute("INSERT OR REPLACE INTO preferences VALUES('theme',?)",(name,))
    apply_theme(name)
    entry.focus_set()

for theme_name in themes:
    theme_menu.add_radiobutton(label=theme_name,value=theme_name,variable=theme_choice,command=change_theme)
saved=db.execute("SELECT value FROM preferences WHERE key='theme'").fetchone()
apply_theme(saved[0] if saved and saved[0] in themes else 'Theme 1')
root.bind('<FocusIn>' ,lambda e:refresh(pick,keep=True) if e.widget==root and not drag else None)
entry.focus_set()
if __name__=='__main__':root.mainloop()
