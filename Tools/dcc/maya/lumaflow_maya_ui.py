import os
import json
import subprocess
from pathlib import Path

import maya.cmds as cmds
from maya import OpenMayaUI as omui

from PySide2 import QtWidgets, QtCore, QtGui
from shiboken2 import wrapInstance

# ---------- helpers: project + config --------------------------------------

def _find_luma_project_root_from_maya() -> Path | None:
    """
    Starting from the current Maya workspace root, walk up the directory tree
    until we find a folder that contains project_config.json.
    That folder is treated as the Luma project root.
    """
    maya_root_str = cmds.workspace(q=True, rootDirectory=True)
    start = Path(maya_root_str).resolve()

    for candidate in [start] + list(start.parents):
        cfg_path = candidate / "project_config.json"
        if cfg_path.is_file():
            return candidate

    return None


def _load_luma_project_context():
    proj_root = _find_luma_project_root_from_maya()
    if proj_root is None:
        cmds.warning(
            "LumaFlow: Could not find project_config.json by walking up from the "
            "current Maya workspace. Is this scene inside a Luma project?"
        )
        return None

    config_path = proj_root / "project_config.json"
    try:
        with config_path.open("r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception as e:
        cmds.warning(f"LumaFlow: Failed to read project_config.json: {e}")
        return None

    # paths.textures_engine_ready is optional; default to 'textures/engine_ready'
    paths_cfg = cfg.get("paths", {})
    tex_rel = paths_cfg.get("textures_engine_ready", "textures/engine_ready")

    textures_folder = (proj_root / tex_rel).resolve()
    profile = cfg.get("pbr_profile", "unreal_orm")

    return {
        "project_root": proj_root,
        "textures_folder": textures_folder,
        "profile": profile,
        "config": cfg,
    }


def _build_lumaflow_env_and_tools_dir():
    luma_python = os.environ.get("LUMA_PYTHON", "python")
    luma_root = os.environ.get("LUMA_ROOT", "")

    if not luma_root:
        cmds.warning("LumaFlow: LUMA_ROOT environment variable is not set.")
        return None, None, None

    tools_dir = Path(luma_root).resolve()
    if not tools_dir.is_dir():
        cmds.warning(f"LumaFlow: LUMA_ROOT does not point to a valid folder: {tools_dir}")
        return None, None, None

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(tools_dir) + (os.pathsep + existing_pp if existing_pp else "")

    return luma_python, tools_dir, env


# ---------- Qt helpers -----------------------------------------------------


def _maya_main_window():
    """
    Return Maya's main window as a QtWidgets.QWidget so we can parent our dialog.
    """
    ptr = omui.MQtUtil.mainWindow()
    if ptr is None:
        return None
    return wrapInstance(int(ptr), QtWidgets.QWidget)


class LumaFlowLog(QtWidgets.QTextEdit):
    """
    Simple log output area.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setLineWrapMode(QtWidgets.QTextEdit.NoWrap)
        font = QtGui.QFont("Consolas")
        font.setPointSize(9)
        self.setFont(font)

    def append_line(self, text: str):
        self.moveCursor(QtGui.QTextCursor.End)
        self.insertPlainText(text + "\n")
        self.moveCursor(QtGui.QTextCursor.End)
        self.ensureCursorVisible()

    def append_block(self, text: str):
        if not text:
            return
        self.moveCursor(QtGui.QTextCursor.End)
        self.insertPlainText(text)
        self.moveCursor(QtGui.QTextCursor.End)
        self.ensureCursorVisible()


class LumaFlowMayaWindow(QtWidgets.QDialog):

    WINDOW_TITLE = "LumaFlow – Maya"

    def __init__(self, parent=None):
        super().__init__(parent or _maya_main_window())
        self.setWindowTitle(self.WINDOW_TITLE)
        self.setObjectName("LumaFlowMayaWindow")
        self.setMinimumSize(520, 360)

        self.context = _load_luma_project_context()

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(6)

        # Header
        header_layout = QtWidgets.QHBoxLayout()
        title_label = QtWidgets.QLabel("LumaFlow")
        font = title_label.font()
        font.setPointSize(14)
        font.setBold(True)
        title_label.setFont(font)

        self.project_label = QtWidgets.QLabel("")
        self._update_project_label()

        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.project_label)
        main_layout.addLayout(header_layout)

        # Context fields
        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)

        self.project_root_edit = QtWidgets.QLineEdit()
        self.project_root_edit.setReadOnly(True)

        self.textures_folder_edit = QtWidgets.QLineEdit()
        self.profile_edit = QtWidgets.QLineEdit()

        if self.context is not None:
            self.project_root_edit.setText(str(self.context["project_root"]))
            self.textures_folder_edit.setText(str(self.context["textures_folder"]))
            self.profile_edit.setText(self.context["profile"])

        form.addRow("Project root:", self.project_root_edit)
        form.addRow("Textures folder:", self.textures_folder_edit)
        form.addRow("Profile:", self.profile_edit)

        self.dry_run_checkbox = QtWidgets.QCheckBox("Dry run (no file changes)")
        form.addRow("", self.dry_run_checkbox)

        main_layout.addLayout(form)

        # Buttons
        btn_layout = QtWidgets.QHBoxLayout()
        self.btn_diag = QtWidgets.QPushButton("Diagnose")
        self.btn_texpass = QtWidgets.QPushButton("Run Texture Pass")
        self.btn_close = QtWidgets.QPushButton("Close")

        self.btn_diag.clicked.connect(self.on_diagnose_clicked)
        self.btn_texpass.clicked.connect(self.on_texture_pass_clicked)
        self.btn_close.clicked.connect(self.close)

        btn_layout.addWidget(self.btn_diag)
        btn_layout.addWidget(self.btn_texpass)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

        # Log
        self.log = LumaFlowLog()
        main_layout.addWidget(self.log, 1)

        # Initial status
        if self.context is None:
            self.log.append_line("LumaFlow: Could not find a Luma project from "
                                 "current Maya workspace.")
        else:
            self.log.append_line(f"Project root: {self.context['project_root']}")
            self.log.append_line(f"Textures folder: {self.context['textures_folder']}")
            self.log.append_line(f"Profile: {self.context['profile']}")
            self.log.append_line("Ready.")

    def _update_project_label(self):
        if self.context is None:
            self.project_label.setText("Project: (not found)")
        else:
            name = self.context["config"].get("name", self.context["project_root"].name)
            self.project_label.setText(f"Project: {name}")

    # ---- operations -------------------------------------------------------

    def _run_luma_command(self, args_list, label):
        """
        Call 'python -m luma <args_list>' in a subprocess and stream output to the log.
        """
        luma_python, tools_dir, env = _build_lumaflow_env_and_tools_dir()
        if luma_python is None:
            self.log.append_line("LumaFlow: LUMA_ROOT / LUMA_PYTHON not configured.")
            return

        cmd_list = [luma_python, "-m", "luma"] + args_list

        self.log.append_line(f"\n[Running] {' '.join(cmd_list)}")
        try:
            result = subprocess.run(
                cmd_list,
                cwd=str(tools_dir),
                env=env,
                capture_output=True,
                text=True,
            )
        except Exception as e:
            msg = f"LumaFlow [{label}]: Failed to run command: {e}"
            self.log.append_line(msg)
            cmds.warning(msg)
            return

        if result.stdout:
            self.log.append_block(f"\n[LumaFlow {label} stdout]\n{result.stdout}")
        if result.stderr:
            self.log.append_block(f"\n[LumaFlow {label} stderr]\n{result.stderr}")

        if result.returncode != 0:
            msg = f"LumaFlow [{label}] exited with code {result.returncode}"
            self.log.append_line(msg)
            cmds.warning(msg)
        else:
            self.log.append_line(f"[LumaFlow {label}] finished successfully.")

    def _get_current_folder_and_profile(self):
        folder_str = self.textures_folder_edit.text().strip()
        if not folder_str:
            self.log.append_line("No textures folder specified.")
            cmds.warning("LumaFlow: No textures folder specified.")
            return None, None
        folder = Path(folder_str)
        profile = self.profile_edit.text().strip() or "unreal_orm"
        return folder, profile

    # ---- button handlers --------------------------------------------------

    def on_diagnose_clicked(self):
        folder, profile = self._get_current_folder_and_profile()
        if folder is None:
            return

        self.log.append_line(f"\n--- Diagnose ---")
        self.log.append_line(f"Textures folder: {folder}")
        self.log.append_line(f"Profile: {profile}")

        args = [
            "diagnose",
            "-f", str(folder),
            "--profile", profile,
        ]
        self._run_luma_command(args, "diagnose")

    def on_texture_pass_clicked(self):
        folder, profile = self._get_current_folder_and_profile()
        if folder is None:
            return

        dry = self.dry_run_checkbox.isChecked()
        dry_flag = ["--dry-run"] if dry else []

        self.log.append_line(f"\n--- Texture Pass (rename -> pack -> diagnose) ---")
        self.log.append_line(f"Textures folder: {folder}")
        self.log.append_line(f"Profile: {profile}")
        self.log.append_line(f"Dry run: {dry}")

        # a) rename
        self._run_luma_command(
            ["rename", "-f", str(folder)] + dry_flag,
            "rename",
        )

        # b) pack
        self._run_luma_command(
            ["pack", "-f", str(folder), "--profile", profile] + dry_flag,
            "pack",
        )

        # c) diagnose (typically not dry-run)
        self._run_luma_command(
            ["diagnose", "-f", str(folder), "--profile", profile],
            "diagnose",
        )


# ---------- entry point for Maya ------------------------------------------


_lumaflow_maya_window_instance = None


def show_lumaflow_window():
    """
    Open (or raise) the LumaFlow Maya window.
    """
    global _lumaflow_maya_window_instance

    parent = _maya_main_window()
    if _lumaflow_maya_window_instance is not None:
        try:
            _lumaflow_maya_window_instance.close()
        except RuntimeError:
            # Window was deleted
            _lumaflow_maya_window_instance = None

    _lumaflow_maya_window_instance = LumaFlowMayaWindow(parent=parent)
    _lumaflow_maya_window_instance.show()
    _lumaflow_maya_window_instance.raise_()
    _lumaflow_maya_window_instance.activateWindow()


if __name__ == "__main__":
    show_lumaflow_window()
