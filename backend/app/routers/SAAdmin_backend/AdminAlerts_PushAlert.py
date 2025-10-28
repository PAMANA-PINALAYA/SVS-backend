import requests
from PyQt5.QtWidgets import (
    QWidget, QLabel, QLineEdit, QTextEdit, QPushButton, QVBoxLayout, QHBoxLayout,
    QComboBox, QMessageBox, QFrame, QScrollArea, QCheckBox, QGroupBox, QFileDialog, QSizePolicy
)
from PyQt5.QtGui import QFont, QPixmap, QColor
from PyQt5.QtCore import Qt
import os
import shutil

LOCATIONS_API_URL = "http://localhost:8000/admin/locations"
RESPONDERS_API_URL = "http://localhost:8000/admin/responders"
PUSH_ALERT_API_URL = "http://localhost:8000/admin/push_alert"
LOG_ACTION_API_URL = "http://localhost:8000/admin/log_action"

def get_locations():
    resp = requests.get(LOCATIONS_API_URL)
    resp.raise_for_status()
    return resp.json()

def get_responders():
    resp = requests.get(RESPONDERS_API_URL)
    resp.raise_for_status()
    return [(r["id"], r["full_name"], r["assigned_at"]) for r in resp.json()]

def push_alert(title, message, created_by, target_group, risk_level, target_location=None, assigned_responder=None, photo=None):
    payload = {
        "title": title,
        "message": message,
        "created_by": created_by,
        "target_group": target_group,
        "risk_level": risk_level,
        "target_location": target_location,
        "assigned_responder": int(assigned_responder) if assigned_responder is not None else None,
        "photo": photo
    }
    resp = requests.post(PUSH_ALERT_API_URL, json=payload)
    return resp.ok

def log_action(user_id, action_type, description, related_id=None, user_name=None, user_photo=None):
    resp = requests.post(LOG_ACTION_API_URL, params={
        "user_id": user_id,
        "action_type": action_type,
        "description": description,
        "related_id": related_id,
        "user_name": user_name,
        "user_photo": user_photo
    })
    resp.raise_for_status()
    return resp.json().get("success", False)

class AdminPushAlert(QWidget):
    def __init__(self, admin_id, admin_name=None, title="", message="", image_path=None, parent=None):
        super().__init__(parent)
        self.admin_id = admin_id
        self.admin_name = admin_name

        self.detected_dir = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__), "..", "..", "..", "backend", "Detected_Footages"
            )
        )
        if not os.path.exists(self.detected_dir):
            os.makedirs(self.detected_dir)

        if image_path and not os.path.isabs(image_path):
            abs_image_path = os.path.join(self.detected_dir, image_path)
        else:
            abs_image_path = image_path
        self.image_path = abs_image_path

        self.setStyleSheet("""
            QWidget { background: #f5f7fa; }
            QLabel.title { font-size: 22px; font-weight: bold; color: #0984e3; }
            QLabel.section { font-size: 16px; font-weight: bold; color: #636e72; margin-top: 18px; }
            QLineEdit, QTextEdit, QComboBox {
                background: #f7f7f7;
                border: 1px solid #b2bec3;
                border-radius: 8px;
                font-size: 15px;
                padding: 8px;
            }
            QPushButton {
                background: #0984e3;
                color: #fff;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
                padding: 10px 28px;
            }
            QPushButton:hover { background: #00b894; }
            QGroupBox {
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 12px;
                font-size: 15px;
                font-weight: bold;
                color: #636e72;
                background: #fff;
            }
            QScrollArea {
                background: #fff;
                border-radius: 8px;
                border: 1px solid #e0e0e0;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(18)

        # Title
        title_lbl = QLabel("Push Alert to Responders")
        title_lbl.setObjectName("title")
        title_lbl.setFont(QFont("Poppins", 22, QFont.Bold))
        title_lbl.setStyleSheet("color: #0984e3;")
        main_layout.addWidget(title_lbl, alignment=Qt.AlignLeft)

        # Attach Image Button and Preview
        attach_layout = QHBoxLayout()
        self.attach_btn = QPushButton("Attach Image (Optional)")
        self.attach_btn.setStyleSheet("background: #636e72; color: #fff; border-radius: 8px; font-size: 14px;")
        self.attach_btn.clicked.connect(self.attach_image)
        attach_layout.addWidget(self.attach_btn)
        attach_layout.addStretch()
        main_layout.addLayout(attach_layout)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignLeft)
        self.image_label.setFixedHeight(120)
        self.update_image_label()
        main_layout.addWidget(self.image_label)

        # Title input
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Alert Title")
        self.title_input.setText(title)
        main_layout.addWidget(self.title_input)

        # Message input
        self.message_input = QTextEdit()
        self.message_input.setPlaceholderText("Type your alert message here...")
        self.message_input.setFixedHeight(100)
        self.message_input.setText(message)
        main_layout.addWidget(self.message_input)

        # Risk Level
        risk_layout = QHBoxLayout()
        risk_label = QLabel("Risk Level")
        risk_label.setObjectName("section")
        risk_label.setFont(QFont("Poppins", 15, QFont.Bold))
        risk_layout.addWidget(risk_label)
        self.risk_level_combo = QComboBox()
        self.risk_level_combo.addItems(["Low", "Moderate", "High"])
        risk_layout.addWidget(self.risk_level_combo)
        risk_layout.addStretch()
        main_layout.addLayout(risk_layout)

        # Target Group
        group_layout = QHBoxLayout()
        group_label = QLabel("Target Group")
        group_label.setObjectName("section")
        group_label.setFont(QFont("Poppins", 15, QFont.Bold))
        group_layout.addWidget(group_label)
        self.target_group_combo = QComboBox()
        self.target_group_combo.addItems(["All Responders", "By Location"])
        self.target_group_combo.currentIndexChanged.connect(self.update_dropdowns)
        group_layout.addWidget(self.target_group_combo)
        group_layout.addStretch()
        main_layout.addLayout(group_layout)

        # Location Combo
        self.location_combo = QComboBox()
        self.location_combo.addItem("Select Location")
        self.location_combo.setVisible(False)
        self.location_combo.currentIndexChanged.connect(self.update_dropdowns)
        main_layout.addWidget(self.location_combo)

        # Checkbox area for batch selection
        self.responder_checkbox_group = QGroupBox("Select Responders")
        self.responder_checkbox_layout = QVBoxLayout(self.responder_checkbox_group)
        self.responder_checkbox_group.setVisible(False)
        self.responder_checkboxes = []
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.responder_checkbox_group)
        scroll.setMinimumHeight(120)
        main_layout.addWidget(scroll)

        # Send Button
        send_btn_layout = QHBoxLayout()
        self.send_btn = QPushButton("Send Alert")
        self.send_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.send_btn.clicked.connect(self.send_alert)
        send_btn_layout.addStretch()
        send_btn_layout.addWidget(self.send_btn)
        main_layout.addLayout(send_btn_layout)

        # Only fetch locations at startup
        self.locations = get_locations()
        self.location_combo.addItems(self.locations if self.locations else ["No locations"])

        self.update_dropdowns()

    def update_image_label(self):
        if self.image_path and os.path.exists(self.image_path):
            pixmap = QPixmap(self.image_path)
            self.image_label.setPixmap(pixmap.scaled(120, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        elif self.image_path:
            self.image_label.setText("Image not found.")
        else:
            self.image_label.setText("No image attached.")

    def attach_image(self):
        file_dialog = QFileDialog(self)
        file_dialog.setNameFilter("Images (*.png *.jpg *.jpeg *.bmp)")
        if file_dialog.exec_():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                src_path = selected_files[0]
                filename = os.path.basename(src_path)
                dest_path = os.path.join(self.detected_dir, filename)
                if not os.path.exists(dest_path):
                    shutil.copy(src_path, dest_path)
                self.image_path = dest_path
                self.update_image_label()

    def update_dropdowns(self):
        group = self.target_group_combo.currentText()
        self.location_combo.setVisible(group == "By Location")

        for cb in self.responder_checkboxes:
            self.responder_checkbox_layout.removeWidget(cb)
            cb.deleteLater()
        self.responder_checkboxes = []

        filtered_responders = []
        if group == "All Responders":
            responders = get_responders()
            filtered_responders = responders
        elif group == "By Location":
            selected_location = self.location_combo.currentText()
            responders = get_responders()
            filtered_responders = [r for r in responders if r[2] == selected_location]

        if filtered_responders:
            self.responder_checkbox_group.setVisible(True)
            for rid, name, loc in filtered_responders:
                cb = QCheckBox(f"{name} ({loc})")
                cb.setChecked(True)
                cb.setProperty("responder_id", rid)
                self.responder_checkbox_layout.addWidget(cb)
                self.responder_checkboxes.append(cb)
        else:
            self.responder_checkbox_group.setVisible(False)

    def send_alert(self):
        title = self.title_input.text().strip()
        message = self.message_input.toPlainText().strip()
        risk_level = self.risk_level_combo.currentText().lower()
        group = self.target_group_combo.currentText()

        selected_responder_ids = [cb.property("responder_id") for cb in self.responder_checkboxes if cb.isChecked()]

        if not title or not message:
            QMessageBox.warning(self, "Missing Info", "Please enter both title and message.")
            return

        if not selected_responder_ids:
            QMessageBox.warning(self, "No Recipients", "Please select at least one responder.")
            return

        photo_filename = os.path.basename(self.image_path) if self.image_path and os.path.exists(self.image_path) else None

        failed = False
        for rid in selected_responder_ids:
            ok = push_alert(title, message, self.admin_id, "individual", risk_level, None, rid, photo=photo_filename)
            if ok is False:
                failed = True

        if not failed:
            log_action(self.admin_id, "push_alert", f"Pushed alert '{title}' to selected responders", None, self.admin_name)
            QMessageBox.information(self, "Alert Sent", "Alert has been sent to selected responders.")
            self.title_input.clear()
            self.message_input.clear()
            self.image_path = None
            self.update_image_label()
            for cb in self.responder_checkboxes:
                cb.setChecked(True)
        else:
            QMessageBox.critical(self, "Error", "Failed to send alert.")