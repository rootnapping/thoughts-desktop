import os,sys,tempfile
from pathlib import Path
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["LOCALAPPDATA"]=tmp.name
import thoughts as t
from PySide6.QtTest import QTest
sys.excepthook=sys.__excepthook__
a=t.QApplication([])
w=t.Window()
w.setAttribute(t.Qt.WA_DontShowOnScreen)
w.show()
a.processEvents()
e=w.edit
e.setPlainText("Buy apples\n拍摄视频 #工作\nSend email")
e.selectAll()
e.check()
w.save()
i=w.current
print(t.tasktext(e))
w.openid(i)
assert t.tasktext(e).count("☐")==3
b=e.document().begin()
QTest.mouseClick(e.viewport(),t.Qt.LeftButton,pos=e.gutter(b).center())
print(t.tasktext(e))
assert t.state(b) and t.C(b).charFormat().fontStrikeOut()
e.undo()
assert not t.state(b)
e.redo()
w.save()
w.openid(i)
assert t.state(e.document().begin())
w.find_open()
w.findinput.setText("视频")
assert len(w.hits)==1
w.find_hide()
e.moveCursor(t.C.End)
QTest.keyClick(e,t.Qt.Key_Return)
assert t.state(e.textCursor().block())==False
QTest.keyClick(e,t.Qt.Key_Return)
assert t.state(e.textCursor().block()) is None
e.insertPlainText("Another paragraph")
w.save()
w.openid(i)
w.switch()
w.switch()
a.processEvents()
w.grab().scaledToWidth(1050,t.Qt.SmoothTransformation).save("tasks-preview.png")
for ext in ("md","docx","pdf"):
    f=Path(tmp.name)/("output."+ext)
    t.export_file(e,"List",f)
    if ext=="docx":assert any(r.font.strike for r in t.Document(f).paragraphs[1].runs)
    if ext=="md":assert "- [x]" in f.read_text(encoding="utf8")
e.selectAll()
w.styletext("Highlight")
w.styletext("Highlight")
w.styletext("Clear formatting")
w.styletext("Numbered list")
assert e.textCursor().currentList()
w.save()
assert w.db.execute("select count(*) from revisions").fetchone()[0]==0
w.pref('history','on')
w.openid(i)
old=e.toPlainText()
e.setPlainText('Changed')
w.save()
rid=w.db.execute("select rid from revisions where nid=?",(i,)).fetchone()[0]
w.revert(rid)
assert e.toPlainText()==old
assert w.db.execute("select count(*) from revisions").fetchone()[0]>=2
w.pref('family','Georgia')
w.pref('size','Large')
w.pref('space','Relaxed')
w.apply_font()
assert e.document().defaultFont().family()=="Georgia"
w.top()
w.top()
w.close()
print("EDITOR PASS")
