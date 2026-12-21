# Third-party software

The Windows build uses Python 3.13, PySide6 Essentials and Shiboken6 6.12.1, Qt, Argon2 via argon2-cffi, python-docx and lxml. See requirements.txt for pinned build and test dependencies. Their own licenses apply.

Qt, PySide6 and Shiboken6 are used under the GNU LGPL v3. The Qt libraries are distributed as separate replaceable libraries. Users may modify and replace them and reverse engineer the application to debug modifications to these libraries. Keep compatible libraries beside the executable in the original directory structure.

* https://www.gnu.org/licenses/lgpl-3.0.html
* https://www.gnu.org/licenses/gpl-3.0.html
* https://doc.qt.io/qtforpython-6/licenses.html
* https://code.qt.io/cgit/pyside/pyside-setup.git/
* https://code.qt.io/cgit/qt/qtbase.git/
* https://code.qt.io/cgit/qt/qtsvg.git/

Matching source archives for Qt Base, Qt SVG and PySide (including Shiboken) version 6.12.1 accompany the Windows ZIP as separate release assets. Use the original tar.xz files from the same release.

The Windows archive includes license texts in ThirdParty. Anyone redistributing binaries should review the source and notice requirements of the exact included versions.
