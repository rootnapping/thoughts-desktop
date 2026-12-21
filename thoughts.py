from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtCore import QEvent
import sys, os, re, sqlite3, time, io, base64, ctypes, traceback
from ctypes import wintypes
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt, QTimer, QBuffer, QIODevice, QLockFile, QSize
from PySide6.QtGui import (QIcon,QFont,QShortcut,QImage,QTextCursor,QTextCharFormat,
    QTextImageFormat,QPdfWriter,QPageSize,QPageLayout,QKeySequence,QTextDocument)
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QLabel,QHBoxLayout,
    QVBoxLayout,QPushButton,QTextEdit,QLineEdit,QListWidget,QListWidgetItem,
    QFileDialog,QInputDialog,QMessageBox,QMenu,QSplitter,QDialog,QAbstractItemView)
from PySide6.QtCore import QMarginsF
from docx import Document
from docx.shared import Inches

root=Path(os.environ["LOCALAPPDATA"])/"Thoughts"
root.mkdir(exist_ok=True)
iconpath=str(Path(__file__).with_name("hotdog.ico"))
def error(t,v,tb):
    with (root/"errors.log").open("a",encoding="utf8") as f:
        traceback.print_exception(t,v,tb,file=f)
    QMessageBox.warning(None,"Thoughts",str(v))
sys.excepthook=error

def button(label,fn,tip=""):
    b=QPushButton(label)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda:fn())
    b.setToolTip(tip or label)
    return b

def row(parent):
    h=QHBoxLayout()
    h.setSpacing(4)
    parent.addLayout(h)
    return h

class Editor(QTextEdit):
    def insertFromMimeData(self,m):
        if m.hasImage():
            self.photo(QImage(m.imageData()))
        elif m.hasText():
            self.insertPlainText(m.text())
    def photo(self,img):
        if img.isNull():return
        if img.width()>2000:img=img.scaledToWidth(2000,Qt.SmoothTransformation)
        buf=QBuffer()
        buf.open(QIODevice.WriteOnly)
        img.save(buf,"PNG")
        fmt=QTextImageFormat()
        fmt.setName("data:image/png;base64,"+bytes(buf.data().toBase64()).decode())
        fmt.setWidth(min(img.width(),460))
        self.textCursor().insertImage(fmt)
from PySide6.QtGui import (QColor,QPainter,QPen,QTextBlockFormat,QTextListFormat,
    QTextFormat,QTextCursor as C,QTextCharFormat as F,QTextImageFormat)
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QComboBox,QFormLayout,QDialogButtonBox,QSpinBox
from docx.enum.text import WD_COLOR_INDEX
import zlib

def blocks(doc):
    b=doc.begin()
    while b.isValid():
        yield b
        b=b.next()

# Reserved right gutter widths survive Qt rich-text serialization.
def state(b):
    return {36:False,37:True}.get(b.blockFormat().rightMargin())

def mark(b,done):
    c=C(b)
    bf=b.blockFormat()
    bf.setRightMargin(0 if done is None else 36+int(done))
    c.setBlockFormat(bf)
    c.movePosition(C.EndOfBlock,C.KeepAnchor)
    fmt=F()
    fmt.setFontStrikeOut(bool(done))
    if done:fmt.setForeground(QColor("#78828d"))
    else:fmt.setForeground(QColor("#21252d"))
    c.mergeCharFormat(fmt)

def tasktext(e):
    return "\n".join(("☑ " if state(b) else "☐ " if state(b)==False else "")+b.text() for b in blocks(e.document()))

class TaskEditor(Editor):
    def load(self,html):
        self.setHtml(html)
        self.setUndoRedoEnabled(False)
        for b in blocks(self.document()):
            s=b.text()
            if state(b) is None and s.startswith(("☐","☑")):
                c=C(b)
                c.movePosition(C.Right,C.KeepAnchor,2 if s[1:2]==" " else 1)
                c.removeSelectedText()
                mark(b,s[0]=="☑")
        self.setUndoRedoEnabled(True)
    def selected_blocks(self):
        c=self.textCursor()
        b=self.document().findBlock(c.selectionStart())
        result=[b]
        while b.next().isValid() and b.next().position()<c.selectionEnd():
            b=b.next()
            result.append(b)
        return result
    def check(self,remove=False):
        c=self.textCursor()
        items=self.selected_blocks()
        c.beginEditBlock()
        for b in items:
            if b.textList():b.textList().remove(b)
            done=state(b)
            mark(b,None if remove else not done if done is not None and len(items)==1 else bool(done))
        c.endEditBlock()
        self.setFocus()
        self.viewport().update()
    def gutter(self,b):
        return QRect(self.viewport().width()-28,self.cursorRect(C(b)).center().y()-9,18,18)
    def paintEvent(self,e):
        super().paintEvent(e)
        p=QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        b=self.cursorForPosition(self.viewport().rect().topLeft()).block()
        while b.isValid():
            r=self.gutter(b)
            if r.top()>self.viewport().height():break
            done=state(b)
            if done is not None:
                p.setPen(QPen(QColor("#65778b"),1.5))
                p.setBrush(QColor("#526d87") if done else Qt.NoBrush)
                p.drawRoundedRect(r,4,4)
                if done:
                    p.setPen(QPen(Qt.white,2))
                    x,y=r.x(),r.y()
                    p.drawLine(x+4,y+9,x+8,y+13)
                    p.drawLine(x+8,y+13,x+15,y+5)
            b=b.next()
        p.end()
    def mousePressEvent(self,e):
        b=self.cursorForPosition(e.pos()).block()
        if not self.isReadOnly() and e.button()==Qt.LeftButton and state(b) is not None and self.gutter(b).adjusted(-4,-4,4,4).contains(e.pos()):
            self.setTextCursor(C(b))
            self.check()
            return
        QTextEdit.mousePressEvent(self,e)
    def keyPressEvent(self,e):
        if self.isReadOnly():return super().keyPressEvent(e)
        c=self.textCursor()
        b=c.block()
        done=state(b)
        if e.key()==Qt.Key_V and e.modifiers()==(Qt.ControlModifier|Qt.ShiftModifier):
            self.insertPlainText(QApplication.clipboard().text())
            return
        if e.key() in (Qt.Key_Return,Qt.Key_Enter) and e.modifiers()==Qt.NoModifier and not c.hasSelection():
            if done is not None:
                if not b.text().strip():
                    self.check(True)
                    return
                c.beginEditBlock()
                c.insertBlock()
                mark(c.block(),False)
                fmt=c.charFormat()
                fmt.setFontStrikeOut(False)
                fmt.setForeground(QColor("#21252d"))
                c.setCharFormat(fmt)
                c.endEditBlock()
                self.setTextCursor(c)
                return
            if c.currentList() and not b.text():
                c.currentList().remove(b)
                c.setBlockFormat(QTextBlockFormat())
                return
        if e.key()==Qt.Key_Backspace and done is not None and not c.hasSelection() and c.atBlockStart():
            self.check(True)
            return
        super().keyPressEvent(e)
    def mouseDoubleClickEvent(self,e):
        if self.isReadOnly():return super().mouseDoubleClickEvent(e)
        cur=self.cursorForPosition(e.pos())
        for pos in [cur.position(),cur.position()-1]:
            if pos<0 or self.document().characterAt(pos)!="\ufffc":continue
            cur.setPosition(pos)
            cur.movePosition(C.Right,C.KeepAnchor)
            f=cur.charFormat().toImageFormat()
            if not f.isValid():continue
            size,ok=QInputDialog.getInt(self,"Resize image","Width in pixels",int(f.width()),24,2000)
            if ok:
                f.setWidth(size)
                cur.setCharFormat(f)
            return
        super().mouseDoubleClickEvent(e)



def export_file(edit,title,path):
    ext=Path(path).suffix.lower()
    if ext==".pdf":
        pdf=QPdfWriter(str(path))
        pdf.setResolution(96)
        pdf.setPageSize(QPageSize(QPageSize.A4))
        pdf.setPageMargins(QMarginsF(18,18,18,18),QPageLayout.Millimeter)
        doc=edit.document().clone()
        for b in blocks(doc):
            if state(b) is not None:
                tail=C(b)
                tail.movePosition(C.EndOfBlock)
                tail.insertText("   ☑" if state(b) else "   ☐",F())
        if title:
            cur=QTextCursor(doc)
            cur.insertBlock()
            cur.movePosition(QTextCursor.Start)
            fmt=QTextCharFormat()
            fmt.setFontPointSize(21)
            fmt.setFontWeight(QFont.Bold)
            cur.insertText(title,fmt)
        doc.print_(pdf)
        del pdf
        if not Path(path).stat().st_size:raise IOError("PDF not written")
        return
    if ext==".txt":
        Path(path).write_text((title+"\n\n" if title else "")+tasktext(edit).replace("\ufffc","[Image]"),encoding="utf-8")
        return
    word=Document() if ext==".docx" else None
    if word and title:word.add_heading(title,0)
    lines=["# "+title,""] if title else []
    block=edit.document().begin()
    while block.isValid():
        if word:p=word.add_paragraph()
        prefix=""
        if state(block) is not None:prefix="☑ " if state(block) else "☐ "
        elif block.textList():
            li=block.textList()
            prefix=(str(li.itemNumber(block)+1)+". " if li.format().style()==QTextListFormat.ListDecimal else "- ")
        if word and prefix:p.add_run(prefix)
        line=prefix
        it=block.begin()
        while not it.atEnd():
            frag=it.fragment()
            f=frag.charFormat()
            if f.isImageFormat():
                url=f.toImageFormat().name()
                if word:p.add_run().add_picture(io.BytesIO(base64.b64decode(url.split(",",1)[1])),width=Inches(min(5,f.toImageFormat().width()/96)))
                else:line+="![Image]("+url+")"
            else:
                s=frag.text()
                bold=f.fontWeight()>=600
                if word:
                    run=p.add_run(s)
                    run.bold=bold
                    run.italic=f.fontItalic()
                    run.underline=f.fontUnderline()
                    run.font.strike=f.fontStrikeOut()
                    if f.background().style()!=Qt.NoBrush:run.font.highlight_color=WD_COLOR_INDEX.YELLOW
                else:
                    mark="*"*(2*bold+int(f.fontItalic()))
                    if f.fontStrikeOut():mark="~~"+mark
                    line+=mark+s+mark[::-1]
            it+=1
        lines.append(line.replace("☐ ","- [ ] ").replace("☑ ","- [x] "))
        block=block.next()
    if word:word.save(str(path))
    else:Path(path).write_text("\n\n".join(lines),encoding="utf8")

def nav_icon(path):
    from PySide6.QtGui import QPainter, QPixmap
    from PySide6.QtSvg import QSvgRenderer
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{path}" stroke="#39495B" stroke-width="1.8" fill="none" stroke-linejoin="round" stroke-linecap="round"/></svg>'
    pix=QPixmap(72,72)
    pix.fill(Qt.transparent)
    painter=QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    icon=QIcon(pix)
    icon.addPixmap(pix,QIcon.Selected)
    return icon

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Thoughts")
        self.resize(1220,770)
        self.setMinimumSize(850,510)
        self.db=sqlite3.connect(root/"notes.sqlite")
        self.db.executescript("""
        create table if not exists notes(id integer primary key,title text,body text,plain text,folder text,star integer,pin integer,trash integer,stamp real);
        create table if not exists folders(name text primary key);
        create table if not exists prefs(k text primary key,v text);
        """)
        self.history_schema()
        if not self.pref("init"):
            self.db.executemany("insert or ignore into folders values(?)",[(s,) for s in ["TikTok","LinkedIn","YouTube","Personal"]])
            self.pref("init","1")
        self.backup(root/time.strftime("auto-%Y-%m-%d.sqlite"),True)
        self.palette_name=self.pref("theme") or "blue"
        self.lockfile=root/"privacy.hash"
        self.locked=False
        self.scope="All notes"
        self.current=None
        self.loading=False
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.save)
        self.split=QSplitter()
        self.pages=QStackedWidget()
        self.setCentralWidget(self.pages)
        self.pages.addWidget(self.split)
        self.gate=QWidget()
        self.gate.setObjectName("right")
        self.pages.addWidget(self.gate)
        layout=QVBoxLayout(self.gate)
        layout.addStretch()
        logo=QLabel()
        logo.setPixmap(QIcon(iconpath).pixmap(66,66))
        layout.addWidget(logo,0,Qt.AlignCenter)
        layout.addWidget(QLabel('<b style="font-size:24px">Thoughts is locked</b>'),0,Qt.AlignCenter)
        layout.addSpacing(14)
        self.password=QLineEdit()
        self.password.setFixedWidth(290)
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("App password")
        self.password.returnPressed.connect(self.unlock)
        layout.addWidget(self.password,0,Qt.AlignCenter)
        submit=button("Unlock",self.unlock)
        submit.setFixedWidth(290)
        submit.setObjectName("new")
        layout.addWidget(submit,0,Qt.AlignCenter)
        self.message=QLabel()
        layout.addWidget(self.message,0,Qt.AlignCenter)
        layout.addStretch()
        def panel(name,w,m):
            v=QWidget()
            v.setObjectName(name)
            v.setMinimumWidth(w)
            self.split.addWidget(v)
            box=QVBoxLayout(v)
            box.setContentsMargins(m,22,m,16)
            box.setSpacing(10)
            return box
        left=panel("left",190,15)
        mid=panel("mid",240,14)
        right=panel("right",405,22)
        self.split.setSizes([218,312,690])
        self.split.setChildrenCollapsible(False)
        self.split.setHandleWidth(1)
        brand=row(left)
        pic=QLabel()
        pic.setPixmap(QIcon(iconpath).pixmap(38,38))
        brand.addWidget(pic)
        brand.addWidget(QLabel('<b style="font-size:24px">Thoughts</b>'),1)
        left.addSpacing(12)
        new=button("＋   New note",self.new,"New note   Ctrl+N")
        new.setObjectName("new")
        left.addWidget(new)
        self.nav=QListWidget()
        self.nav.setFixedHeight(126)
        self.nav.setIconSize(QSize(20,20))
        for label,path,tip in [
            ("All notes","M6 3H18Q20 3 20 5V19Q20 21 18 21H6Q4 21 4 19V5Q4 3 6 3Z M8 8H16 M8 12H16 M8 16H13","All notes except those in Trash"),
            ("Unfiled","M2.5 13L6 5.5Q6.4 4.5 7.5 4.5H16.5Q17.6 4.5 18 5.5L21.5 13V18Q21.5 20 19.5 20H4.5Q2.5 20 2.5 18Z M2.5 13H8L10 16H14L16 13H21.5","Notes not yet in a folder"),
            ("Favorites","M12 2.5L15 8.7L22 9.7L17 14.6L18.2 21.5L12 18.2L5.8 21.5L7 14.6L2 9.7L9 8.7Z","Starred notes")]:
            item=QListWidgetItem(nav_icon(path),label,self.nav)
            item.setToolTip(tip)
        self.nav.setCurrentRow(0)
        left.addWidget(self.nav)
        head=row(left)
        head.addWidget(QLabel("  FOLDERS"),1)
        head.addWidget(button("＋",self.addfolder,"Create folder"))
        self.folders=QListWidget()
        left.addWidget(self.folders,1)
        self.loadfolders()
        self.nav.itemClicked.connect(lambda i:self.select(i.text()))
        self.folders.itemClicked.connect(lambda i:self.select("/"+i.text()))
        self.folders.setContextMenuPolicy(Qt.CustomContextMenu)
        self.folders.customContextMenuRequested.connect(self.foldermenu)
        left.addWidget(button("Trash",lambda:self.select("Trash")))
        self.theme=button("",self.switch,"Switch theme")
        left.addWidget(self.theme)
        left.addWidget(button("Settings   ···",self.settings))
        self.search=QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Search all notes      Ctrl K")
        mid.addWidget(self.search)
        self.heading=QLabel()
        self.heading.setTextFormat(Qt.PlainText)
        self.heading.setStyleSheet("font-size:21px;font-weight:700;padding:6px")
        section=row(mid)
        section.addWidget(self.heading,1)
        section.addWidget(button("#",self.tags,"Browse tags"))
        self.notes=QListWidget()
        self.notes.setTextElideMode(Qt.ElideRight)
        mid.addWidget(self.notes)
        self.notes.currentItemChanged.connect(self.pick)
        self.search.textChanged.connect(self.filter)
        bar=row(right)
        for label,fn,tip in [("⤢",self.focusmode,"Focus mode   F11"),("Aa",self.formatmenu,"Text style"),("☑",lambda:self.edit.check(),"Checklist"),("Image",self.image,"Insert image")]:
            bar.addWidget(button(label,fn,tip))
        for label,redo in [("↶",False),("↷",True)]:
            b=button(label,lambda redo=redo:self.undo_edit(redo),"Redo   Ctrl+Y" if redo else "Undo   Ctrl+Z")
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet("font-size:20px;padding:4px")
            bar.addWidget(b)
        bar.addStretch()
        self.star=button("☆",lambda:self.toggle("star"),"Favorite")
        bar.addWidget(self.star)
        bar.addWidget(button("Export ⌄",self.exportmenu))
        bar.addWidget(button("···",self.more,"Note actions"))
        right.addSpacing(14)
        self.title=QLineEdit()
        self.title.setPlaceholderText("Title")
        self.title.setObjectName("title")
        right.addWidget(self.title)
        meta=row(right)
        self.movebtn=button("Unfiled",self.move)
        meta.addWidget(self.movebtn)
        self.date=QLabel()
        meta.addWidget(self.date,1)
        self.findpanel=QWidget()
        h=QHBoxLayout(self.findpanel)
        h.setContentsMargins(0,0,0,0)
        self.findinput=QLineEdit()
        self.findinput.setPlaceholderText("Find in note")
        self.findnum=QLabel()
        h.addWidget(self.findinput,1)
        h.addWidget(self.findnum)
        h.addWidget(button("↑",lambda:self.find_step(-1)))
        h.addWidget(button("↓",lambda:self.find_step(1)))
        h.addWidget(button("×",self.find_hide))
        self.findinput.returnPressed.connect(lambda:self.find_step(1))
        self.findinput.textChanged.connect(self.find_update)
        self.findpanel.hide()
        self.hits=[]
        self.hit=-1
        right.addWidget(self.findpanel)
        self.edit=TaskEditor()
        self.edit.setPlaceholderText("Start writing…")
        self.edit.setFont(QFont("Segoe UI",13))
        right.addWidget(self.edit,1)
        self.status=QLabel()
        self.status.setAlignment(Qt.AlignRight)
        footer=row(right)
        self.stats=QLabel()
        self.stats.setStyleSheet("color:#606e80;font-size:12px")
        footer.addWidget(self.stats,1)
        footer.addWidget(self.status)
        self.edit.selectionChanged.connect(self.count)
        self.edit.textChanged.connect(self.count)
        self.edit.textChanged.connect(self.find_update)
        self.title.textChanged.connect(self.dirty)
        self.edit.textChanged.connect(self.dirty)
        for key,fn in [("Ctrl+F",self.find_open),("Esc",self.find_hide),("Ctrl+Shift+T",self.top),("Ctrl+L",self.lock_now),("Ctrl+N",self.new),("Ctrl+K",self.searchfocus),("Ctrl+S",self.save),("F11",self.focusmode),("Ctrl+B",lambda:self.styletext("Bold")),("Ctrl+I",lambda:self.styletext("Italic")),("Ctrl+U",lambda:self.styletext("Underline"))]:
            QShortcut(QKeySequence(key),self,activated=fn)
        self.applytheme()
        self.refresh(True)
        self.new()
        self.quick=None
        self.hot=ctypes.windll.user32.RegisterHotKey(int(self.winId()),818,0x4006,32)
        self.edit.setFocus()
        if self.lockfile.exists():self.lock_now()

    def check_password(self,value):
        try:return PasswordHasher().verify(self.lockfile.read_text(encoding="ascii").strip(),value)
        except (OSError,ValueError,VerificationError):return False

    def lock_now(self):
        if self.locked:return
        if not self.lockfile.exists():
            self.configure_lock()
            return
        self.locked=True
        if self.quick:self.quick.hide()
        self.password.clear()
        self.message.clear()
        self.pages.setCurrentWidget(self.gate)
        self.split.setEnabled(False)
        for key in self.findChildren(QShortcut):key.setEnabled(False)
        self.password.setFocus()
        self.save()

    def unlock(self):
        if not self.locked:return
        ok=self.check_password(self.password.text())
        self.password.clear()
        if not ok:
            self.message.setText("Incorrect password. Try again.")
            self.password.setFocus()
            return
        self.locked=False
        self.split.setEnabled(True)
        self.pages.setCurrentWidget(self.split)
        for key in self.findChildren(QShortcut):key.setEnabled(True)
        self.edit.setFocus()

    def configure_lock(self):
        if self.locked:return
        if self.lockfile.exists():
            action=self.menu(["Lock now    Ctrl+L","Change password","Turn off App Lock"])
            if not action:return
            if action.startswith("Lock"):return self.lock_now()
            old,ok=QInputDialog.getText(self,"App Lock","Current password",QLineEdit.Password)
            if not ok or self.locked:return
            if not self.check_password(old):
                return QMessageBox.warning(self,"App Lock","Incorrect password.")
            if action.startswith("Turn"):
                self.lockfile.unlink()
                return QMessageBox.information(self,"Thoughts","App Lock is off.")
        prompt=("Lock on launch, minimize or Ctrl+L.\nThis only hides the app. Notes, backups and exports remain unencrypted.\nThere is no password recovery in the app.\n\nNew password (at least 8 characters)")
        new,ok=QInputDialog.getText(self,"App Lock",prompt,QLineEdit.Password)
        if not ok or self.locked:return
        if len(new.strip())<8:
            return QMessageBox.warning(self,"App Lock","Use at least 8 characters.")
        confirm,ok=QInputDialog.getText(self,"App Lock","Confirm new password",QLineEdit.Password)
        if not ok or self.locked:return
        if confirm!=new:
            return QMessageBox.warning(self,"App Lock","Passwords do not match.")
        pending=self.lockfile.with_suffix(".tmp")
        pending.write_text(PasswordHasher().hash(new),encoding="ascii")
        os.replace(pending,self.lockfile)
        self.lock_now()

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange and self.isMinimized() and hasattr(self,"quick") and self.lockfile.exists():
            self.lock_now()

    def pref(self,k,v=None):
        if v is not None:
            self.db.execute("insert or replace into prefs values(?,?)",(k,v))
            self.db.commit()
        return (self.db.execute("select v from prefs where k=?",(k,)).fetchone() or [""])[0]
    def switch(self):
        names=["blue","oat","lemon"]
        self.palette_name=names[(names.index(self.palette_name)+1)%3]
        self.pref("theme",self.palette_name)
        self.applytheme()
    def applytheme(self):
        side,mid,paper,sel,accent=("#faf6f1","#fdfaf7","#fffefd","#f1e7dd","#936c54") if self.palette_name=="oat" else ("#eaf4ff","#f7faff","#ffffff","#dceaff","#396dcc")
        lemon=self.palette_name=="lemon"
        if lemon:
            side,mid,paper,sel,accent="#f5f5f4","#ffffff","#ffffff","#ffedb3","#ffcc32"
        ink="#322508" if lemon else "white"
        hover="#f4bd21" if lemon else "#485b73"
        theme_color="#88610a" if lemon else accent
        self.theme.setStyleSheet(f"color:{theme_color};font-weight:600")
        self.theme.setText("●   "+{"oat":"Oat Milk","blue":"Morning Mist","lemon":"Classic Yellow"}[self.palette_name]+"    ⇄")
        self.setStyleSheet(f"""
        QWidget {{ color:#21252d; font-family:'Segoe UI','Microsoft YaHei UI';font-size:15px; background:transparent; }}
        QMainWindow,QDialog,#right,QMenu,QMessageBox,QInputDialog {{background:{paper}}}
        #left {{background:{side}}} #mid {{background:{mid}}}
        QSplitter::handle {{background:#e2e4e8}}
        QPushButton {{border:0;padding:7px;border-radius:7px;font-weight:500}}
        QPushButton:hover,QMenu::item:selected,QListWidget::item:hover {{background:{sel}}}
        #new {{color:{ink};background:{accent};font-size:16px;padding:11px;font-weight:600}}
        #new:hover {{background:{hover}}}
        QListWidget,QTextEdit {{border:none;outline:none}}
        QListWidget::item {{height:39px;padding-left:9px;border-radius:8px}}
        QListWidget::item:selected {{background:{sel};color:#19232e;font-weight:600}}
        QLineEdit {{background:{paper};border:1px solid #dedfe4;border-radius:8px;padding:9px}}
        #title {{font: bold 32px 'Georgia';border:none;padding:5px}}
        QTextEdit {{font-size:18px;padding:3px;selection-background-color:{sel};selection-color:#222}}
        QMenu {{border:1px solid #ddd;padding:5px}} QMenu::item {{padding:7px 17px}}
        QScrollBar:vertical {{width:8px}} QScrollBar::handle:vertical {{background:#c7ced6;border-radius:4px;min-height:25px}}
        """)
        self.status.setStyleSheet("color:#636c79;font-size:13px")
        self.date.setStyleSheet("color:#636c79;font-size:13px")
    def loadfolders(self):
        self.folders.clear()
        self.names=[r[0] for r in self.db.execute("select name from folders order by rowid")]
        self.folders.addItems(self.names)
    def addfolder(self,old=None):
        name,ok=QInputDialog.getText(self,"Folder","Folder name",text=old or "")
        name=name.strip()
        if not ok or not name:return
        if name in self.names+["Unfiled","Trash","Favorites","All notes"]:
            return QMessageBox.information(self,"Thoughts","Please choose another name.")
        self.save()
        with self.db:
            self.db.execute("insert into folders values(?)",(name,))
            if old:
                self.db.execute("update notes set folder=? where folder=?",(name,old))
                self.db.execute("delete from folders where name=?",(old,))
        self.loadfolders()
        self.select("/"+name)
    def foldermenu(self,pos):
        item=self.folders.itemAt(pos)
        if not item:return
        name=item.text()
        choice=self.menu(["Rename","Remove folder"])
        if choice=="Rename":self.addfolder(name)
        if choice=="Remove folder" and QMessageBox.question(self,"Remove folder","Move notes to Unfiled and remove folder?")==QMessageBox.Yes:
            self.save()
            with self.db:
                self.db.execute("update notes set folder='' where folder=?",(name,))
                self.db.execute("delete from folders where name=?",(name,))
            self.loadfolders()
            self.select("Unfiled")
    def select(self,scope):
        self.save()
        self.scope=scope
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.nav.setCurrentRow(["All notes","Unfiled","Favorites"].index(scope) if scope in ["All notes","Unfiled","Favorites"] else -1)
        self.folders.setCurrentRow(self.names.index(scope[1:]) if scope.startswith("/") else -1)
        self.refresh(True)
    def filter(self):
        self.save()
        self.refresh(True)
    def refresh(self,first=False):
        self.notes.blockSignals(True)
        self.notes.clear()
        q=self.search.text().casefold().strip()
        s=self.scope
        self.heading.setText("Search results" if q else s.lstrip("/")[:20])
        target=None
        for i,t,p,f,star,pin,stamp in self.db.execute("select id,title,plain,folder,star,pin,stamp from notes where trash=? order by pin desc,stamp desc",(int(s=="Trash"),)):
            if q:
                if q not in (t+"\n"+p).casefold():continue
            elif (s=="Unfiled" and f) or (s=="Favorites" and not star) or (s.startswith("/") and f!=s[1:]):continue
            parts=p.strip().splitlines()
            title=t or (parts[0] if parts else "Untitled")
            sub=" ".join(parts[0 if t else 1:]).replace("\ufffc","[Image]")
            tasks=re.findall(r"^[☑☐]",p,re.M)
            if tasks:sub=f"{tasks.count('☑')}/{len(tasks)} completed"
            item=QListWidgetItem()
            item.setData(Qt.UserRole,i)
            item.setSizeHint(QSize(1,86))
            self.notes.addItem(item)
            card=QWidget()
            card.setAttribute(Qt.WA_TransparentForMouseEvents)
            box=QVBoxLayout(card)
            box.setContentsMargins(12,8,8,8)
            box.setSpacing(2)
            for line,css in [(("↑ " if pin else "")+("★ " if star else "")+title,"font-weight:600"),(sub or f or "Unfiled","color:#505c6b;font-size:13px"),(datetime.fromtimestamp(stamp).strftime("%b %d   %H:%M"),"color:#657182;font-size:12px")]:
                label=QLabel()
                label.setTextFormat(Qt.PlainText)
                label.setStyleSheet(css)
                label.setText(line[:29]+("…" if len(line)>29 else ""))
                label.setMinimumWidth(0)
                box.addWidget(label)
            self.notes.setItemWidget(item,card)
            if i==self.current:target=item
        if first:target=self.notes.item(0)
        if target:self.notes.setCurrentItem(target)
        self.notes.blockSignals(False)
        if first:self.openid(target.data(Qt.UserRole) if target else None)
    def pick(self,item,prev):
        if item:
            i=item.data(Qt.UserRole)
            self.save(False)
            self.openid(i)
    def openid(self,i):
        self.loading=True
        self.current=i
        if i:
            t,b,f,star,stamp=self.db.execute("select title,body,folder,star,stamp from notes where id=?",(i,)).fetchone()
        else:t,b,f,star,stamp="","",self.scope[1:] if self.scope.startswith("/") else "",0,time.time()
        self.folder=f
        self.title.setText(t)
        self.last_version=None
        self.findpanel.hide()
        self.hits=[]
        self.edit.setExtraSelections([])
        self.edit.load(b)
        self.edit.setUndoRedoEnabled(False)
        self.apply_font()
        self.edit.setUndoRedoEnabled(True)
        self.count()
        self.edit.moveCursor(QTextCursor.End)
        self.movebtn.setText((f or "Unfiled")[:20]+"  ⌄")
        self.star.setText("★" if star else "☆")
        self.date.setText(datetime.fromtimestamp(stamp).strftime("   %b %d, %Y    %H:%M"))
        self.status.setText("✓  Saved locally" if i else "New note  ·  Auto-save on")
        self.loading=False
    def new(self):
        self.save()
        if self.scope in ("Trash","Favorites") or self.search.text():self.select("All notes")
        self.notes.clearSelection()
        self.notes.setCurrentRow(-1)
        self.openid(None)
        self.edit.setFocus()
    def dirty(self):
        if self.loading:return
        self.status.setText("Saving…")
        self.timer.start(300)
    def save(self,refresh=True):
        if self.loading or not self.timer.isActive() and self.status.text()!="Saving…":return
        self.timer.stop()
        t,p=self.title.text(),tasktext(self.edit)
        if not self.current and not (t.strip() or p.strip()):
            self.status.setText("New note  ·  Auto-save on")
            return
        args=(t,self.edit.toHtml(),p,self.folder,time.time())
        with self.db:
            if self.current:
                self.snapshot()
                self.db.execute("update notes set title=?,body=?,plain=?,folder=?,stamp=? where id=?",args+(self.current,))
            else:self.current=self.db.execute("insert into notes(title,body,plain,folder,stamp,star,pin,trash) values(?,?,?,?,?,0,0,0)",args).lastrowid
        self.status.setText("✓  Saved locally")
        if refresh:self.refresh()
    def menu(self,labels):
        from PySide6.QtGui import QCursor
        m=QMenu(self)
        for name in labels:m.addAction(name.replace("&","&&"))
        a=m.exec(QCursor.pos())
        result=labels[m.actions().index(a)] if a else None
        m.deleteLater()
        return result
    def toggle(self,col):
        self.save()
        if not self.current:return
        with self.db:self.db.execute(f"update notes set {col}=1-{col} where id=?",(self.current,))
        if col=="star":self.star.setText("★" if self.star.text()=="☆" else "☆")
        self.refresh(col=="trash" or self.scope=="Favorites" and col=="star")
    def move(self):
        choices=["Unfiled"]+["Folder: "+f for f in self.names]
        choice=self.menu(choices)
        if choice is None:return
        idx=choices.index(choice)
        name="Unfiled" if not idx else self.names[idx-1]
        if not name:return
        self.folder="" if not idx else name
        self.movebtn.setText(name[:20]+"  ⌄")
        self.dirty()
        self.save()
        if self.current and self.scope!="Trash":
            i=self.current
            self.select("/"+self.folder if self.folder else "Unfiled")
            self.openid(i)
            self.refresh()
    def more(self):
        self.save()
        if not self.current:return
        pin,trash=self.db.execute("select pin,trash from notes where id=?",(self.current,)).fetchone()
        name=self.menu(["Unpin" if pin else "Pin","Version history","Move to Trash"] if not trash else ["Restore","Delete permanently"])
        if name in ("Unpin","Pin"):self.toggle("pin")
        elif name=="Version history":self.history()
        elif name in ("Move to Trash","Restore"):self.toggle("trash")
        elif name and QMessageBox.question(self,"Delete","Permanently delete this note?")==QMessageBox.Yes:
            with self.db:self.db.execute("delete from notes where id=?",(self.current,))
            self.refresh(True)
    def focusmode(self):
        hide=self.split.widget(0).isVisible()
        for i in range(2):self.split.widget(i).setVisible(not hide)
    def searchfocus(self):
        if not self.search.isVisible():self.focusmode()
        self.search.setFocus()
        self.search.selectAll()
    def image(self):
        file=QFileDialog.getOpenFileName(self,"Insert image","","Images (*.png *.jpg *.jpeg *.bmp *.webp)")[0]
        if file:self.edit.photo(QImage(file))
    def formatmenu(self):
        self.styletext(self.menu(["Title","Heading","Body","Bold","Italic","Underline","Strikethrough","Highlight","Bulleted list","Numbered list","Checklist","Remove checkboxes","Clear formatting"]))
    def history_schema(self):
        self.db.executescript("""
        create table if not exists revisions(rid integer primary key,nid integer,stamp real,title text,content blob);
        create index if not exists versions_by_note on revisions(nid,rid);
        create trigger if not exists remove_versions after delete on notes begin
          delete from revisions where nid=old.id;
        end;
        """)
        self.last_version=None
    def snapshot(self,force=False):
        if not self.current or not force and self.pref('history')!='on':return
        if not force and self.last_version and self.last_version[0]==self.current and time.time()-self.last_version[1]<60:return
        title,html,stamp=self.db.execute("select title,body,stamp from notes where id=?",(self.current,)).fetchone()
        packed=zlib.compress(html.encode("utf8"),2)
        last=self.db.execute("select title,content from revisions where nid=? order by rid desc limit 1",(self.current,)).fetchone()
        if last!=(title,packed):
            self.db.execute("insert into revisions values(null,?,?,?,?)",(self.current,stamp,title,packed))
            self.db.execute("delete from revisions where nid=? and rid not in (select rid from revisions where nid=? order by rid desc limit 30)",(self.current,self.current))
        self.last_version=(self.current,time.time())
    def revert(self,rid):
        title,content=self.db.execute("select title,content from revisions where rid=? and nid=?",(rid,self.current)).fetchone()
        html=zlib.decompress(content).decode()
        with self.db:self.snapshot(True)
        self.title.setText(title)
        self.edit.load(html)
        self.apply_font()
        self.dirty()
        self.save()
    def history(self):
        self.save()
        entries=self.db.execute("select rid,stamp,title from revisions where nid=? order by rid desc",(self.current,)).fetchall()
        if not entries:
            if self.pref("history")!="on":
                if QMessageBox.question(self,"Version history","History is off to save space. Keep up to 30 previous versions per note? Images can increase storage use.")==QMessageBox.Yes:
                    self.pref("history","on")
                return
            return QMessageBox.information(self,"Version history","No previous versions yet.")
        d=QDialog(self)
        d.setWindowTitle("Version history")
        d.resize(690,510)
        layout=QVBoxLayout(d)
        choices=QComboBox()
        for rid,stamp,title in entries:
            choices.addItem(datetime.fromtimestamp(stamp).strftime("%Y-%m-%d   %H:%M:%S    ")+(title or "Untitled"),rid)
        preview=TaskEditor()
        preview.setReadOnly(True)
        preview.setAttribute(Qt.WA_TransparentForMouseEvents,False)
        def display():
            data=self.db.execute("select content from revisions where rid=?",(choices.currentData(),)).fetchone()[0]
            preview.load(zlib.decompress(data).decode())
        choices.currentIndexChanged.connect(display)
        display()
        layout.addWidget(choices)
        layout.addWidget(preview)
        layout.addWidget(QLabel("Restoring also saves a copy of your current text."))
        h=row(layout)
        h.addWidget(button("Cancel",d.reject))
        h.addWidget(button("Restore this version",d.accept))
        if d.exec() and not self.locked:self.revert(choices.currentData())
    def count(self):
        c=self.edit.textCursor()
        text=(c.selectedText() if c.hasSelection() else self.edit.toPlainText()).replace("\ufffc","")
        n=len(re.findall(r"[\u3400-\u9fff]|[^\W\u3400-\u9fff]+",text))
        self.stats.setText(("Selected   " if c.hasSelection() else "")+f"{n} words   ·   {len(text)} chars")
    def find_open(self):
        self.findpanel.show()
        self.findinput.setFocus()
        self.findinput.selectAll()
        self.find_update()
    def find_hide(self):
        self.findpanel.hide()
        self.hits=[]
        self.edit.setExtraSelections([])
        self.edit.setFocus()
    def find_update(self):
        if self.findpanel.isHidden():return
        doc=self.edit.document()
        term=self.findinput.text()
        self.hits=[]
        c=C(doc)
        while term:
            c=doc.find(term,c)
            if c.isNull():break
            hit=QTextEdit.ExtraSelection()
            hit.cursor=c
            hit.format.setBackground(QColor("#fff0af"))
            self.hits.append(hit)
        self.hit=-1
        self.find_step(1)
    def find_step(self,delta):
        n=len(self.hits)
        self.hit=(self.hit+delta)%n if n else -1
        self.findnum.setText(f"{self.hit+1}/{n}")
        for i,h in enumerate(self.hits):
            h.format.setBackground(QColor("#ffbf60" if i==self.hit else "#fff0af"))
        self.edit.setExtraSelections(self.hits)
        if n and not self.edit.hasFocus():
            self.edit.setTextCursor(self.hits[self.hit].cursor)
            self.edit.ensureCursorVisible()
    def top(self):
        self.ontop=not getattr(self,"ontop",False)
        ctypes.windll.user32.SetWindowPos(wintypes.HWND(int(self.winId())),wintypes.HWND(-1 if self.ontop else -2),0,0,0,0,3)
    def tags(self):
        tags=sorted({tag for (p,) in self.db.execute("select plain from notes where trash=0") for tag in re.findall(r"(?<!\w)#[\w-]+",p)})
        if not tags:return QMessageBox.information(self,"Tags","Write #work or #灵感 in a note to create a tag.")
        tag=self.menu(tags)
        if tag:
            self.select("All notes")
            self.search.setText(tag)
    def typography(self):
        d=QDialog(self)
        d.setWindowTitle("Editor appearance")
        form=QFormLayout(d)
        combos=[]
        for key,label,options,default in [
            ("family","Font",["Segoe UI","Georgia","Calibri","Microsoft YaHei","Consolas","Times New Roman"],"Segoe UI"),
            ("size","Text size",["Small","Medium","Large","Extra Large"],"Medium"),
            ("space","Line spacing",["Compact","Standard","Relaxed"],"Standard")]:
            box=QComboBox()
            box.addItems(options)
            box.setCurrentText(self.pref(key) or default)
            combos.append((key,box))
            form.addRow(label,box)
        controls=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        controls.accepted.connect(d.accept)
        controls.rejected.connect(d.reject)
        form.addRow(controls)
        if d.exec():
            for k,box in combos:self.pref(k,box.currentText())
            self.apply_font()
    def apply_font(self):
        family=self.pref("family") or "Segoe UI"
        px={"Small":15,"Medium":18,"Large":21,"Extra Large":24}.get(self.pref("size"),18)
        self.edit.setStyleSheet(f"font-family:'{family}';font-size:{px}px")
        font=QFont(family)
        font.setPixelSize(px)
        self.edit.document().setDefaultFont(font)
        gap={"Compact":100,"Standard":120,"Relaxed":150}.get(self.pref("space"),120)
        c=C(self.edit.document())
        c.select(C.Document)
        fmt=QTextBlockFormat()
        fmt.setLineHeight(gap,QTextBlockFormat.ProportionalHeight.value)
        c.mergeBlockFormat(fmt)
    def undo_edit(self,redo=False):
        target=self.title if self.title.hasFocus() else self.edit
        if redo:target.redo()
        else:target.undo()
    def styletext(self,name):
        if not name:return
        e=self.edit
        c=e.textCursor()
        e.setFocus()
        if name=="Checklist":return e.check()
        if name=="Remove checkboxes":return e.check(True)
        if name in ("Bulleted list","Numbered list"):
            c.beginEditBlock()
            for b in e.selected_blocks():
                if state(b) is not None:mark(b,None)
            c.createList(QTextListFormat.ListDisc if name=="Bulleted list" else QTextListFormat.ListDecimal)
            c.endEditBlock()
            return
        fmt=F()
        current=c.charFormat()
        if name=="Bold":fmt.setFontWeight(QFont.Normal if current.fontWeight()>=600 else QFont.Bold)
        elif name=="Italic":fmt.setFontItalic(not current.fontItalic())
        elif name=="Underline":fmt.setFontUnderline(not current.fontUnderline())
        elif name=="Strikethrough":fmt.setFontStrikeOut(not current.fontStrikeOut())
        elif name=="Highlight":fmt.setBackground(QColor("#ffed91") if current.background().style()==Qt.NoBrush else Qt.NoBrush)
        elif name in ("Title","Heading","Body"):
            fmt.setFontPointSize({"Title":23,"Heading":18,"Body":self.edit.document().defaultFont().pixelSize()*0.75}[name])
            fmt.setFontWeight(QFont.Normal if name=="Body" else QFont.Bold)
        elif name=="Clear formatting":
            if not c.hasSelection():c.select(C.BlockUnderCursor)
            c.beginEditBlock()
            for b in e.selected_blocks():
                if b.textList():b.textList().remove(b)
                if state(b) is not None:mark(b,None)
            for pos in range(c.selectionStart(),c.selectionEnd()):
                if e.document().characterAt(pos) in ("\ufffc","\u2029"):continue
                part=C(e.document())
                part.setPosition(pos)
                part.setPosition(pos+1,C.KeepAnchor)
                part.setCharFormat(F())
            c.endEditBlock()
            return
        e.mergeCurrentCharFormat(fmt)


    def exportmenu(self):
        fmt=self.menu(["PDF (*.pdf)","Word (*.docx)","Markdown (*.md)","Text (*.txt)"])
        if not fmt:return
        ext=fmt.split("*")[1][:-1]
        name=re.sub(r'[\\/:*?"<>|]',"_",self.title.text() or self.edit.toPlainText().split("\n")[0])[:60] or "Thoughts"
        file=QFileDialog.getSaveFileName(self,"Export",name+ext,fmt)[0]
        if file:
            if not file.lower().endswith(ext):file+=ext
            tmp=Path(file).with_name(".thoughts-"+str(time.time_ns())+ext)
            export_file(self.edit,self.title.text(),tmp)
            os.replace(tmp,file)
            self.status.setText("✓  Exported")
    def backup(self,path,auto=False):
        if auto and path.exists():return
        out=sqlite3.connect(path)
        try:self.db.backup(out)
        finally:out.close()
        if auto:
            for old in sorted(root.glob("auto-????-??-??.sqlite"))[:-7]:old.unlink()
    def settings(self):
        a=self.menu(["App Lock","Editor appearance","Disable version history" if self.pref("history")=="on" else "Enable version history","Unpin window" if getattr(self,"ontop",False) else "Always on top","Switch theme","Back up notes","Restore backup","Open data folder","Keyboard shortcuts"])
        self.save()
        if a=="App Lock":self.configure_lock()
        elif a=="Enable version history":self.pref("history","on")
        elif a=="Disable version history":self.pref("history","off")
        elif a=="Editor appearance":self.typography()
        elif a in ("Always on top","Unpin window"):self.top()
        elif a=="Switch theme":self.switch()
        elif a=="Open data folder":os.startfile(root)
        elif a=="Keyboard shortcuts":
            QMessageBox.information(self,"Thoughts","Ctrl+F   Find in note\nCtrl+Shift+T   Always on top\nCtrl+Z / Y   Undo / redo\nCtrl+Shift+V   Paste plain text\nCtrl+L   Lock app\nCtrl+N   New note\nCtrl+K   Search\nCtrl+B / I / U   Format\nF11   Focus mode\nCtrl+Shift+Space   Quick capture"+("" if self.hot else " (unavailable)"))
        elif a=="Back up notes":
            path=QFileDialog.getSaveFileName(self,"Backup","Thoughts-backup.sqlite","Backup (*.sqlite)")[0]
            if path and Path(path).resolve()!=root/"notes.sqlite":self.backup(path)
        elif a=="Restore backup":
            path=QFileDialog.getOpenFileName(self,"Restore",str(root),"Backup (*.sqlite)")[0]
            if not path or Path(path).resolve()==root/"notes.sqlite":return
            if QMessageBox.question(self,"Restore","Replace all notes? A safety backup will be kept.")!=QMessageBox.Yes:return
            src=sqlite3.connect(Path(path).as_uri()+"?mode=ro",uri=True)
            try:
                for table in ["notes","folders","prefs"]:
                    sql="select sql from sqlite_master where type='table' and name=?"
                    if src.execute(sql,(table,)).fetchone()!=self.db.execute(sql,(table,)).fetchone():raise ValueError("Invalid backup")
                if src.execute("pragma integrity_check").fetchone()[0]!="ok":raise ValueError("Damaged backup")
                self.backup(root/("before-restore-"+str(time.time_ns())+".sqlite"))
                src.backup(self.db)
                self.history_schema()
            finally:src.close()
            self.loadfolders()
            self.select("All notes")
    def nativeEvent(self,kind,msg):
        m=wintypes.MSG.from_address(int(msg))
        if m.message==0x312 and m.wParam==818:QTimer.singleShot(0,self.capture)
        return super().nativeEvent(kind,msg)
    def capture(self):
        if self.locked:
            self.showNormal()
            self.raise_()
            self.activateWindow()
            self.password.setFocus()
            return
        if not self.quick:
            self.quick=QDialog(self,Qt.WindowStaysOnTopHint|Qt.Dialog)
            self.quick.setWindowTitle("Thoughts   ·   Quick capture")
            self.quick.resize(480,245)
            box=QVBoxLayout(self.quick)
            self.qedit=QTextEdit()
            self.qedit.setPlaceholderText("What's on your mind?")
            box.addWidget(self.qedit)
            box.addWidget(button("Save to Unfiled    Ctrl+Enter",self.capture_save))
            QShortcut(QKeySequence("Ctrl+Return"),self.quick,activated=self.capture_save)
            QShortcut(QKeySequence("Ctrl+Enter"),self.quick,activated=self.capture_save)
        self.quick.showNormal()
        self.quick.raise_()
        self.quick.activateWindow()
        self.qedit.setFocus()
    def capture_save(self):
        p=self.qedit.toPlainText()
        if not p.strip():return
        d=QTextDocument()
        d.setPlainText(p)
        with self.db:self.db.execute("insert into notes values(null,'',?,?,'',0,0,0,?)",(d.toHtml(),p,time.time()))
        self.qedit.clear()
        self.quick.hide()
        self.refresh()
    def closeEvent(self,e):
        e.ignore()
        self.save()
        if self.quick:self.capture_save()
        if self.hot:ctypes.windll.user32.UnregisterHotKey(int(self.winId()),818)
        self.db.close()
        e.accept()

if __name__=="__main__":
    app=QApplication(sys.argv)
    app.setWindowIcon(QIcon(iconpath))
    lock=QLockFile(str(root/"app.lock"))
    if not lock.tryLock(150):
        user=ctypes.windll.user32
        user.FindWindowW.restype=wintypes.HWND
        h=user.FindWindowW(None,"Thoughts")
        if h:
            user.ShowWindow(wintypes.HWND(h),9)
            user.SetForegroundWindow(wintypes.HWND(h))
        sys.exit()
    w=Window()
    if os.environ.get("THOUGHTS_SELFTEST")=="1" and root.parent.name.startswith("ThoughtsTest-") and not w.locked:
        w.setAttribute(Qt.WA_DontShowOnScreen)
        w.show()
        app.processEvents()
        w.edit.setPlainText("Test 任务")
        w.edit.check()
        w.edit.check()
        w.save()
        w.openid(w.current)
        assert state(w.edit.document().begin())
        for ext in ["docx","pdf"]:
            export_file(w.edit,"Test",root/("test."+ext))
        w.grab().save(str(root/"ui.png"))
        (root/"ok").write_text("PASS")
        QTimer.singleShot(6000,w.close)
    else:w.show()
    sys.exit(app.exec())


