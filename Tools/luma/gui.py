from __future__ import annotations

import sys
import io
import contextlib
from pathlib import Path

from PySide6 import QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette, QColor, QFont, QTextCursor, QIcon

from pipeline.project_initialize import init_project
from pipeline.rename import rename_folder
from pipeline.packing import pack_folder
from pipeline.diagnostics import diagnose_textures
from pipeline.config import PACK_PROFILES


BANNER = r"""
┌───────────────────────────────────────────────┐
│                   LumaFlow                    │
│      cross-DCC PBR pipeline & initializer     │
│   maya · houdini · painter · designer · md    │
│        zbrush · unreal · unity · more         │
└───────────────────────────────────────────────┘
"""


# ---------- helpers --------------------------------------------------------


def capture_output(func, *args, **kwargs) -> str:
    """
    Run a function and capture anything it prints to stdout.
    Returns the captured text.
    """
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        func(*args, **kwargs)
    return buffer.getvalue()


def apply_dark_theme(app: QtWidgets.QApplication) -> None:
    """
    Simple dark theme using Qt's Fusion style and a dark palette.
    """
    app.setStyle("Fusion")
    palette = QPalette()

    # Base colors
    palette.setColor(QPalette.ColorRole.Window,        QColor(30, 30, 36))
    palette.setColor(QPalette.ColorRole.WindowText,    QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Base,          QColor(24, 24, 30))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(40, 40, 48))
    palette.setColor(QPalette.ColorRole.ToolTipBase,   QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.ToolTipText,   QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Text,          QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Button,        QColor(40, 40, 48))
    palette.setColor(QPalette.ColorRole.ButtonText,    QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.BrightText,    QColor(255, 0, 0))

    # Accent / highlight
    accent = QColor(140, 100, 255)
    palette.setColor(QPalette.ColorRole.Highlight,       accent)
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))

    app.setPalette(palette)

    # Simple stylesheet for a slightly more modern feel
    app.setStyleSheet("""
        QMainWindow {
            background-color: #1e1e24;
        }
        QLabel#TitleLabel {
            font-size: 24px;
            font-weight: 600;
        }
        QLabel#SubtitleLabel {
            font-size: 11px;
            color: #aaaaaa;
        }
        QLabel#ProjectLabel {
            font-size: 11px;
            color: #cccccc;
        }
        QTabBar::tab {
            padding: 6px 16px;
        }
        QPushButton {
            padding: 6px 12px;
            border-radius: 4px;
        }
        QPushButton:hover {
            background-color: #444455;
        }
        QLineEdit, QComboBox, QSpinBox, QListWidget {
            padding: 3px;
            border-radius: 3px;
        }
        QTextEdit {
            background-color: #181820;
            border-radius: 4px;
        }
    """)


class LogConsole(QtWidgets.QTextEdit):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setLineWrapMode(QtWidgets.QTextEdit.LineWrapMode.NoWrap)

        font = QFont("Consolas")
        font.setPointSize(9)
        self.setFont(font)

    def append_text(self, text: str) -> None:
        if not text:
            return
        self.moveCursor(QTextCursor.MoveOperation.End)
        self.insertPlainText(text)
        self.moveCursor(QTextCursor.MoveOperation.End)
        self.ensureCursorVisible()

    def append_line(self, line: str) -> None:
        self.append_text(line + "\n")

# ---------- main window ----------------------------------------------------

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        # Active project root for this GUI session
        self.project_root: Path | None = None

        # Set window icon from SVG next to this file
        icon_path = Path(__file__).with_name("lumaflow_icon.png")
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.setWindowTitle("LumaFlow")
        self.resize(900, 600)

        central = QtWidgets.QWidget(self)
        self.setCentralWidget(central)

        layout = QtWidgets.QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Header row
        header = QtWidgets.QHBoxLayout()

        title_label = QtWidgets.QLabel("LumaFlow")
        title_label.setObjectName("TitleLabel")
        subtitle_label = QtWidgets.QLabel("cross-DCC PBR pipeline & project tools")
        subtitle_label.setObjectName("SubtitleLabel")

        header_labels = QtWidgets.QVBoxLayout()
        header_labels.addWidget(title_label)
        header_labels.addWidget(subtitle_label)

        header.addLayout(header_labels)
        header.addStretch()

        # Project info + Set Project button (top-right)
        project_layout = QtWidgets.QHBoxLayout()
        self.project_label = QtWidgets.QLabel("Project: (none)")
        self.project_label.setObjectName("ProjectLabel")
        self.set_project_btn = QtWidgets.QPushButton("Set Project")
        self.set_project_btn.clicked.connect(self.on_set_project)

        project_layout.addWidget(self.project_label)
        project_layout.addWidget(self.set_project_btn)

        header.addLayout(project_layout)

        layout.addLayout(header)

        # Tabs
        self.tabs = QtWidgets.QTabWidget()
        layout.addWidget(self.tabs, 1)

        # Log console
        self.log = LogConsole()
        layout.addWidget(self.log, 1)

        # Banner on startup
        self.log.append_text(BANNER + "\n\n")

        # Build tabs
        self._build_project_tab()
        self._build_textures_tab()

    # ----- Project tab -----------------------------------------------------

    def _build_project_tab(self) -> None:
        widget = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(widget)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        # Project name (for initializing new project)
        self.proj_name_edit = QtWidgets.QLineEdit()
        form.addRow("Project name:", self.proj_name_edit)

        # Root folder (where projects live)
        root_layout = QtWidgets.QHBoxLayout()
        self.proj_root_edit = QtWidgets.QLineEdit()
        browse_root_btn = QtWidgets.QPushButton("Browse…")
        browse_root_btn.clicked.connect(self.on_browse_root_for_init)
        root_layout.addWidget(self.proj_root_edit)
        root_layout.addWidget(browse_root_btn)
        form.addRow("Root folder:", root_layout)

        # Engine
        self.engine_combo = QtWidgets.QComboBox()
        self.engine_combo.addItems(["unreal", "unity", "offline"])
        form.addRow("Engine:", self.engine_combo)

        # Tools (multi-select)
        self.tools_list = QtWidgets.QListWidget()
        for tool in ["maya", "unreal", "unity", "painter", "designer",
                     "marvelous", "zbrush", "houdini"]:
            item = QtWidgets.QListWidgetItem(tool)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            if tool in ("maya", "unreal", "painter"):
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
            self.tools_list.addItem(item)
        form.addRow("Tools:", self.tools_list)

        # PBR profile
        self.pbr_profile_combo = QtWidgets.QComboBox()
        self.pbr_profile_combo.addItems(list(PACK_PROFILES.keys()))
        form.addRow("PBR profile:", self.pbr_profile_combo)

        # Texture resolution
        self.tex_res_spin = QtWidgets.QSpinBox()
        self.tex_res_spin.setRange(256, 16384)
        self.tex_res_spin.setValue(2048)
        form.addRow("Default tex res:", self.tex_res_spin)

        # Color space
        self.color_space_edit = QtWidgets.QLineEdit("aces_1.3")
        form.addRow("Color space:", self.color_space_edit)

        # Engine versions
        self.unreal_ver_edit = QtWidgets.QLineEdit()
        form.addRow("Unreal version:", self.unreal_ver_edit)

        self.unity_ver_edit = QtWidgets.QLineEdit()
        form.addRow("Unity version:", self.unity_ver_edit)

        # Initialize button (only for *creating* projects)
        init_btn = QtWidgets.QPushButton("Initialize Project")
        init_btn.clicked.connect(self.on_init_project)
        form.addRow("", init_btn)

        self.tabs.addTab(widget, "Project")

    def on_browse_root_for_init(self) -> None:
        start_dir = self.proj_root_edit.text() or str(Path.home())
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            "Select project root (where new project folder will be created)",
            start_dir,
        )
        if folder:
            self.proj_root_edit.setText(folder)

    def on_init_project(self) -> None:
        name = self.proj_name_edit.text().strip()
        root = self.proj_root_edit.text().strip()
        if not name or not root:
            QtWidgets.QMessageBox.warning(
                self, "Missing data", "Please set both project name and root folder."
            )
            return

        # The project directory that will be created
        self.project_root = Path(root) / name

        tools: list[str] = []
        for i in range(self.tools_list.count()):
            item = self.tools_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                tools.append(item.text())

        engine = self.engine_combo.currentText()
        pbr_profile = self.pbr_profile_combo.currentText()
        tex_res = int(self.tex_res_spin.value())
        color_space = self.color_space_edit.text().strip() or "aces_1.3"
        unreal_ver = self.unreal_ver_edit.text().strip() or None
        unity_ver = self.unity_ver_edit.text().strip() or None

        try:
            self.log.append_line(
                f"[LumaFlow] Initializing project '{name}' at '{root}'..."
            )
            text = capture_output(
                init_project,
                name=name,
                root=root,
                tools=tools,
                engine=engine,
                pbr_profile=pbr_profile,
                default_texture_res=tex_res,
                color_space=color_space,
                unreal_version=unreal_ver,
                unity_version=unity_ver,
            )
            self.log.append_text(text)
            # Update project label on success
            self.project_label.setText(f"Project: {self.project_root.name}")
            self.log.append_line("[LumaFlow] Project initialization complete.\n")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Project init failed:\n{e}")
            self.log.append_line(f"[ERROR] Project init failed: {e}\n")

    # ----- Global project selection (top-right button) ---------------------

    def on_set_project(self) -> None:
        start_dir = str(self.project_root) if self.project_root else str(Path.home())
        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            "Select existing project root",
            start_dir,
        )
        if not folder:
            return

        self.project_root = Path(folder)
        self.project_label.setText(f"Project: {self.project_root.name}")
        self.log.append_line(f"[LumaFlow] Active project set to '{self.project_root}'.\n")

    # ----- Textures tab ----------------------------------------------------

    def _build_textures_tab(self) -> None:
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        # Folder selection
        folder_layout = QtWidgets.QHBoxLayout()
        self.tex_folder_edit = QtWidgets.QLineEdit()
        browse_tex_btn = QtWidgets.QPushButton("Browse…")
        browse_tex_btn.clicked.connect(self.on_browse_tex_folder)
        folder_layout.addWidget(self.tex_folder_edit)
        folder_layout.addWidget(browse_tex_btn)
        layout.addLayout(folder_layout)

        # Profile & buttons
        control_layout = QtWidgets.QHBoxLayout()
        control_layout.addWidget(QtWidgets.QLabel("Profile:"))
        self.tex_profile_combo = QtWidgets.QComboBox()
        self.tex_profile_combo.addItems(list(PACK_PROFILES.keys()))
        control_layout.addWidget(self.tex_profile_combo)
        control_layout.addStretch()

        rename_btn = QtWidgets.QPushButton("Rename")
        rename_btn.clicked.connect(self.on_rename_textures)
        pack_btn = QtWidgets.QPushButton("Pack")
        pack_btn.clicked.connect(self.on_pack_textures)
        diagnose_btn = QtWidgets.QPushButton("Diagnose")
        diagnose_btn.clicked.connect(self.on_diagnose_textures)

        control_layout.addWidget(rename_btn)
        control_layout.addWidget(pack_btn)
        control_layout.addWidget(diagnose_btn)
        layout.addLayout(control_layout)

        layout.addStretch()
        self.tabs.addTab(widget, "Textures")

    def on_browse_tex_folder(self) -> None:
        if self.project_root is not None:
            start_dir = str(self.project_root)
        else:
            start_dir = self.tex_folder_edit.text() or str(Path.home())

        folder = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            "Select texture folder",
            start_dir,
        )
        if folder:
            self.tex_folder_edit.setText(folder)

    def _get_tex_folder_and_profile(self):
        folder_str = self.tex_folder_edit.text().strip()
        if not folder_str:
            QtWidgets.QMessageBox.warning(
                self, "Missing folder", "Please select a texture folder."
            )
            return None, ""
        folder = Path(folder_str)
        if not folder.is_dir():
            QtWidgets.QMessageBox.warning(
                self, "Invalid folder", f"Not a directory:\n{folder}"
            )
            return None, ""
        profile = self.tex_profile_combo.currentText()
        return folder, profile

    def on_rename_textures(self) -> None:
        folder, profile = self._get_tex_folder_and_profile()
        if folder is None:
            return

        self.log.append_line(f"[LumaFlow] Renaming textures in '{folder}'...")
        try:
            text = capture_output(rename_folder, folder, dry_run=False)
            self.log.append_text(text)
            self.log.append_line("[LumaFlow] Rename complete.\n")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Rename failed:\n{e}")
            self.log.append_line(f"[ERROR] Rename failed: {e}\n")

    def on_pack_textures(self) -> None:
        folder, profile = self._get_tex_folder_and_profile()
        if folder is None:
            return

        self.log.append_line(
            f"[LumaFlow] Packing textures in '{folder}' with profile '{profile}'..."
        )
        try:
            text = capture_output(
                pack_folder,
                folder,
                profile_name=profile,
                dry_run=False,
            )
            self.log.append_text(text)
            self.log.append_line("[LumaFlow] Pack complete.\n")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Pack failed:\n{e}")
            self.log.append_line(f"[ERROR] Pack failed: {e}\n")

    def on_diagnose_textures(self) -> None:
        folder, profile = self._get_tex_folder_and_profile()
        if folder is None:
            return

        self.log.append_line(
            f"[LumaFlow] Diagnosing textures in '{folder}' with profile '{profile}'..."
        )
        try:
            text = capture_output(
                diagnose_textures,
                folder,
                profile_name=profile,
            )
            self.log.append_text(text)
            self.log.append_line("[LumaFlow] Diagnose complete.\n")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Diagnose failed:\n{e}")
            self.log.append_line(f"[ERROR] Diagnose failed: {e}\n")

# ---------- entry point ----------------------------------------------------

def main() -> None:
    app = QtWidgets.QApplication(sys.argv)
    apply_dark_theme(app)

    icon_path = Path(__file__).with_name("lumaflow_icon.png")
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
