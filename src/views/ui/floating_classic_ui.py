# -*- coding: utf-8 -*-
"""悬浮窗界面构建代码（手工维护）。

界面不再由 Qt Designer 或 uic 生成；标签 objectName 是 FloatingWindow 的公共契约。
"""

from PySide6.QtCore import QCoreApplication, QMetaObject, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout


class Ui_Dialog:
    """构建悬浮窗的输出状态与电压/电流读数区域。"""

    def setupUi(self, Dialog):
        if not Dialog.objectName():
            Dialog.setObjectName("floating_card")
        Dialog.setWindowModality(Qt.WindowModality.NonModal)
        Dialog.setMouseTracking(True)
        Dialog.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        self.card_layout = QVBoxLayout(Dialog)
        self.card_layout.setObjectName("card_layout")
        self.card_layout.setContentsMargins(14, 10, 14, 10)
        self.card_layout.setSpacing(6)

        self.output_row = QHBoxLayout()
        self.output_row.setObjectName("output_row")
        self.output_row.setSpacing(6)
        self.output_caption = QLabel(Dialog)
        self.output_caption.setObjectName("output_caption")
        caption_font = QFont()
        caption_font.setPointSize(10)
        self.output_caption.setFont(caption_font)
        self.output_row.addWidget(self.output_caption)
        self.output_row.addStretch()

        self.output_status_label = QLabel(Dialog)
        self.output_status_label.setObjectName("output_status_label")
        self.output_status_label.setProperty("outputState", "unknown")
        self.output_status_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
        )
        status_font = QFont()
        status_font.setPointSize(10)
        status_font.setBold(True)
        self.output_status_label.setFont(status_font)
        self.output_row.addWidget(self.output_status_label)
        self.card_layout.addLayout(self.output_row)

        self.readout_separator = QFrame(Dialog)
        self.readout_separator.setObjectName("readout_separator")
        self.readout_separator.setFrameShape(QFrame.Shape.HLine)
        self.readout_separator.setFixedHeight(1)
        self.card_layout.addWidget(self.readout_separator)

        self.readout_row = QHBoxLayout()
        self.readout_row.setObjectName("readout_row")
        self.readout_row.setSpacing(12)

        self.voltage_column = QVBoxLayout()
        self.voltage_column.setObjectName("voltage_column")
        self.voltage_column.setSpacing(0)
        self.voltage_caption = QLabel(Dialog)
        self.voltage_caption.setObjectName("voltage_caption")
        self.voltage_caption.setFont(caption_font)
        self.voltage_column.addWidget(self.voltage_caption)
        self.voltage_label = QLabel(Dialog)
        self.voltage_label.setObjectName("voltage_label")
        readout_font = QFont()
        readout_font.setPointSize(30)
        readout_font.setBold(True)
        self.voltage_label.setFont(readout_font)
        self.voltage_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.voltage_column.addWidget(self.voltage_label)
        self.readout_row.addLayout(self.voltage_column, 1)

        self.current_column = QVBoxLayout()
        self.current_column.setObjectName("current_column")
        self.current_column.setSpacing(0)
        self.current_caption = QLabel(Dialog)
        self.current_caption.setObjectName("current_caption")
        self.current_caption.setFont(caption_font)
        self.current_column.addWidget(self.current_caption)
        self.current_label = QLabel(Dialog)
        self.current_label.setObjectName("current_label")
        self.current_label.setFont(readout_font)
        self.current_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.current_column.addWidget(self.current_label)
        self.readout_row.addLayout(self.current_column, 1)
        self.card_layout.addLayout(self.readout_row)

        self.retranslateUi(Dialog)
        QMetaObject.connectSlotsByName(Dialog)

    def retranslateUi(self, Dialog):
        translate = lambda text: QCoreApplication.translate("Dialog", text, None)
        Dialog.setWindowTitle(translate("Dialog"))
        self.output_caption.setText(translate("输出"))
        self.output_status_label.setText(translate("未知"))
        self.voltage_caption.setText(translate("电压"))
        self.current_caption.setText(translate("电流"))
        self.voltage_label.setToolTip(translate("当前电压"))
        self.voltage_label.setText(translate("12.00 V"))
        self.current_label.setToolTip(translate("当前电流"))
        self.current_label.setText(translate("0.00 A"))
