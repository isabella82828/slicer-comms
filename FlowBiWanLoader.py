import os
import json
import qt
import slicer
from slicer.ScriptedLoadableModule import *
from datetime import datetime

SHARED_FOLDER = r"C:\ProgramData\FlowControl\exchange"

# ──────────────────────────────────────────────────────────────────────────────
# Module registration
# ──────────────────────────────────────────────────────────────────────────────

class FlowControlLoader(ScriptedLoadableModule):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent.title        = "FlowControl Loader"
        self.parent.categories   = ["FlowControl"]
        self.parent.contributors = ["FlowControl Team"]
        self.parent.helpText     = (
            "Automatically loads DICOM images and surgical plan data "
            "from the FlowControl exchange folder."
        )

# ──────────────────────────────────────────────────────────────────────────────
# UI
# ──────────────────────────────────────────────────────────────────────────────

class FlowControlLoaderWidget(ScriptedLoadableModuleWidget):

    def setup(self):
        super().setup()

        self.plan_label = qt.QLabel("No plan loaded.")
        self.plan_label.setWordWrap(True)
        self.layout.addWidget(self.plan_label)

        self.load_plan_btn = slicer.util.createButton("Load Latest Patient Plan")
        self.load_plan_btn.clicked.connect(self.load_plan_data)
        self.layout.addWidget(self.load_plan_btn)

        self.load_ct_btn = slicer.util.createButton("Load CT DICOM")
        self.load_ct_btn.clicked.connect(self.load_ct)
        self.load_ct_btn.setEnabled(False)
        self.layout.addWidget(self.load_ct_btn)

        self.load_rad_btn = slicer.util.createButton("Load Radiograph DICOM")
        self.load_rad_btn.clicked.connect(self.load_radiograph)
        self.load_rad_btn.setEnabled(False)
        self.layout.addWidget(self.load_rad_btn)

        self.load_all_btn = slicer.util.createButton("Load All")
        self.load_all_btn.clicked.connect(self.load_all)
        self.layout.addWidget(self.load_all_btn)

        self.layout.addStretch()

        self._plan = None
        self._patient_folder = None

    # ──────────────────────────────────────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _find_latest_patient_folder(self):
        dicom_root = os.path.join(SHARED_FOLDER, "dicom")
        if not os.path.exists(dicom_root):
            return None
        folders = [f for f in os.scandir(dicom_root) if f.is_dir()]
        if not folders:
            return None
        return max(folders, key=lambda f: f.stat().st_mtime).path

    def _read_plan(self, patient_folder):
        path = os.path.join(patient_folder, "plan_data.json")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    # ──────────────────────────────────────────────────────────────────────────
    # Button handlers
    # ──────────────────────────────────────────────────────────────────────────

    def load_plan_data(self):
        patient_folder = self._find_latest_patient_folder()
        if patient_folder is None:
            slicer.util.warningDisplay(
                "No patient folders found in:\n"
                f"{os.path.join(SHARED_FOLDER, 'dicom')}\n\n"
                "Make sure FlowControl has uploaded a DICOM folder first."
            )
            return

        plan = self._read_plan(patient_folder)
        if plan is None:
            slicer.util.warningDisplay(
                f"No plan_data.json found in:\n{patient_folder}"
            )
            return

        self._plan = plan
        self._patient_folder = patient_folder

        patient = plan.get("patient", {})
        summary = (
            f"Patient ID:    {patient.get('id', '—')}\n"
            f"Surgery Date:  {patient.get('surgery_date', '—')}\n"
            f"Etiology:      {patient.get('etiology_raw', '—')}\n"
            f"Folder:        {os.path.basename(patient_folder)}"
        )
        self.plan_label.setText(summary)
        self.load_ct_btn.setEnabled(True)
        self.load_rad_btn.setEnabled(True)

    def load_ct(self):
        if self._patient_folder is None:
            slicer.util.warningDisplay("Please load the plan first.")
            return

        ct_path = os.path.join(self._patient_folder, "ct")
        if not os.path.exists(ct_path):
            slicer.util.warningDisplay(f"CT folder not found:\n{ct_path}")
            return

        slicer.util.loadVolume(ct_path)

    def load_radiograph(self):
        if self._patient_folder is None:
            slicer.util.warningDisplay("Please load the plan first.")
            return

        rad_path = os.path.join(self._patient_folder, "radiograph")
        if not os.path.exists(rad_path):
            slicer.util.warningDisplay(f"Radiograph folder not found:\n{rad_path}")
            return

        slicer.util.loadVolume(rad_path)

    def load_all(self):
        self.load_plan_data()
        if self._patient_folder is None:
            return
        self.load_ct()
        self.load_radiograph()
