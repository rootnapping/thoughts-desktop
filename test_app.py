import io,os,tempfile,sys
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
os.environ["LOCALAPPDATA"]=tmp.name

import thoughts as t
sys.excepthook=sys.__excepthook__
a=t.QApplication([])
w=t.Window()
w.setAttribute(t.Qt.WA_DontShowOnScreen)
w.show()
a.processEvents()
w.title.setText("今天 Hello")
w.edit.setPlainText("你好 world")
w.edit.check()
im=t.QImage(80,80,t.QImage.Format_RGB32)
im.fill(t.Qt.red)
w.edit.photo(im)
w.save()
i=w.current
w.new()
w.edit.setPlainText("Second")
w.save()
w.search.setText("你好")
assert w.notes.count()==1 and w.current==i
assert 'data:image' in w.edit.toHtml()
w.toggle('pin')
w.toggle('star')
w.switch()
a.processEvents()
w.grab().save('preview.png')
for ext in ['docx','pdf','md','txt']:
    p=Path(tmp.name)/('note.'+ext)
    t.export_file(w.edit,w.title.text(),p)
    print(ext,p.stat().st_size)
    if ext=='docx':
        d=t.Document(p)
        assert len(d.inline_shapes)==1 and '你好' in d.paragraphs[-1].text
    if ext=='pdf':
        from pypdf import PdfReader
        text=PdfReader(io.BytesIO(p.read_bytes())).pages[0].extract_text()
        print(text)
        assert '你好' in text
w.toggle('trash')
w.select("Trash")
assert w.current==i
w.toggle('trash')
w.capture()
w.qedit.setText("quick")
w.capture_save()
w.close()
w=t.Window()
assert w.notes.count()==3 and w.palette_name=="oat"
w.close()
w=t.Window()
w.switch()
assert w.palette_name=="lemon"
w.select("Unfiled")
assert w.notes.count()==3
w.lockfile.write_text(t.PasswordHasher().hash("test-only-password"))
w.lock_now()
assert w.locked and not w.split.isEnabled()
w.password.setText("wrong")
w.unlock()
assert w.locked
w.close()
w=t.Window()
assert w.locked and w.pages.currentWidget()==w.gate
w.setAttribute(t.Qt.WA_DontShowOnScreen)
w.show()
a.processEvents()
w.capture()
assert w.quick is None
w.password.setText("test-only-password")
w.unlock()
assert not w.locked and w.split.isEnabled()
w.select("All notes")
a.processEvents()
w.grab().scaledToWidth(900).save("yellow-preview.png")
w.showMinimized()
a.processEvents()
assert w.locked
w.close()
print("PASS")

