# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'firstQT.ui'
##
## Created by: Qt User Interface Compiler version 6.10.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QPushButton,
    QSizePolicy, QSpacerItem, QStackedWidget, QVBoxLayout,
    QWidget)
import resources_rc

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.setEnabled(True)
        MainWindow.resize(816, 653)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(MainWindow.sizePolicy().hasHeightForWidth())
        MainWindow.setSizePolicy(sizePolicy)
        font = QFont()
        font.setItalic(False)
        MainWindow.setFont(font)
        MainWindow.setStyleSheet(u"background-color:rgb(0, 0, 0);")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout_9 = QGridLayout(self.centralwidget)
        self.gridLayout_9.setObjectName(u"gridLayout_9")
        self.gridLayout_9.setContentsMargins(0, 0, 0, 0)
        self.icons_name_widget = QWidget(self.centralwidget)
        self.icons_name_widget.setObjectName(u"icons_name_widget")
        self.icons_name_widget.setEnabled(True)
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.icons_name_widget.sizePolicy().hasHeightForWidth())
        self.icons_name_widget.setSizePolicy(sizePolicy1)
        self.icons_name_widget.setStyleSheet(u"QWidget{	\n"
"	background-color: white;\n"
"}\n"
"\n"
"QPushButton{\n"
"	color: black;\n"
"	text-align: left;\n"
"	min-height:35px;\n"
"	border:none;\n"
"	padding-left:10px;\n"
"	padding-right:20px;\n"
"	border-radius: 9px;\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"	background-color: #F9F9F9;\n"
"	color: #0055ff;\n"
"}\n"
"\n"
"QPushButton:checked{\n"
"	background-color:#F2F2F2;\n"
"	color:rgb(0, 85, 255);\n"
"	font-weight:bold;\n"
"	padding-right:12px;\n"
"}")
        self.verticalLayout_4 = QVBoxLayout(self.icons_name_widget)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.verticalLayout_4.setContentsMargins(2, -1, 3, -1)
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.app_logo2 = QLabel(self.icons_name_widget)
        self.app_logo2.setObjectName(u"app_logo2")
        self.app_logo2.setEnabled(True)
        self.app_logo2.setMinimumSize(QSize(40, 40))
        self.app_logo2.setMaximumSize(QSize(40, 40))
        self.app_logo2.setPixmap(QPixmap(u":/icons&images/pfp.png"))
        self.app_logo2.setScaledContents(True)

        self.horizontalLayout.addWidget(self.app_logo2)

        self.app_name = QLabel(self.icons_name_widget)
        self.app_name.setObjectName(u"app_name")
        self.app_name.setStyleSheet(u"font: 700 9pt \"Verdana\";\n"
"color:black\n"
"")

        self.horizontalLayout.addWidget(self.app_name)


        self.verticalLayout_4.addLayout(self.horizontalLayout)

        self.verticalLayout_2 = QVBoxLayout()
        self.verticalLayout_2.setSpacing(15)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout_2.setContentsMargins(-1, 15, 2, -1)
        self.image_compressor_text_button = QPushButton(self.icons_name_widget)
        self.image_compressor_text_button.setObjectName(u"image_compressor_text_button")
        self.image_compressor_text_button.setEnabled(True)
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.image_compressor_text_button.sizePolicy().hasHeightForWidth())
        self.image_compressor_text_button.setSizePolicy(sizePolicy2)
        self.image_compressor_text_button.setMinimumSize(QSize(0, 35))
        font1 = QFont()
        font1.setBold(False)
        self.image_compressor_text_button.setFont(font1)
        icon = QIcon()
        icon.addFile(u":/icons&images/compression.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.image_compressor_text_button.setIcon(icon)
        self.image_compressor_text_button.setCheckable(True)
        self.image_compressor_text_button.setAutoExclusive(True)

        self.verticalLayout_2.addWidget(self.image_compressor_text_button)

        self.app2_text_button = QPushButton(self.icons_name_widget)
        self.app2_text_button.setObjectName(u"app2_text_button")
        self.app2_text_button.setEnabled(True)
        self.app2_text_button.setCheckable(True)
        self.app2_text_button.setAutoExclusive(True)

        self.verticalLayout_2.addWidget(self.app2_text_button)

        self.app3_text_button = QPushButton(self.icons_name_widget)
        self.app3_text_button.setObjectName(u"app3_text_button")
        self.app3_text_button.setEnabled(True)
        self.app3_text_button.setCheckable(True)
        self.app3_text_button.setAutoExclusive(True)

        self.verticalLayout_2.addWidget(self.app3_text_button)

        self.app2_icon_2 = QPushButton(self.icons_name_widget)
        self.app2_icon_2.setObjectName(u"app2_icon_2")
        self.app2_icon_2.setEnabled(True)
        self.app2_icon_2.setCheckable(True)
        self.app2_icon_2.setAutoExclusive(True)

        self.verticalLayout_2.addWidget(self.app2_icon_2)


        self.verticalLayout_4.addLayout(self.verticalLayout_2)

        self.verticalSpacer_5 = QSpacerItem(20, 363, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_4.addItem(self.verticalSpacer_5)


        self.gridLayout_9.addWidget(self.icons_name_widget, 0, 1, 1, 1)

        self.icons_only_widget = QWidget(self.centralwidget)
        self.icons_only_widget.setObjectName(u"icons_only_widget")
        self.icons_only_widget.setEnabled(True)
        sizePolicy1.setHeightForWidth(self.icons_only_widget.sizePolicy().hasHeightForWidth())
        self.icons_only_widget.setSizePolicy(sizePolicy1)
        self.icons_only_widget.setStyleSheet(u"QWidget{	\n"
"	background-color: rgb(255, 255, 255);\n"
"}\n"
"\n"
"QPushButton{\n"
"	color: black;\n"
"	height:35px;\n"
"	border:none;\n"
"	border-radius:9px;\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"	background-color: #F9F9F9;\n"
"	color: #0055ff;\n"
"}\n"
"\n"
"QPushButton:checked{\n"
"	background-color:#F2F2F2;\n"
"}")
        self.gridLayout_4 = QGridLayout(self.icons_only_widget)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.gridLayout_4.setContentsMargins(2, -1, 2, -1)
        self.gridLayout_5 = QGridLayout()
        self.gridLayout_5.setObjectName(u"gridLayout_5")
        self.app_logo1 = QLabel(self.icons_only_widget)
        self.app_logo1.setObjectName(u"app_logo1")
        self.app_logo1.setEnabled(True)
        sizePolicy1.setHeightForWidth(self.app_logo1.sizePolicy().hasHeightForWidth())
        self.app_logo1.setSizePolicy(sizePolicy1)
        self.app_logo1.setMinimumSize(QSize(40, 40))
        self.app_logo1.setMaximumSize(QSize(40, 40))
        font2 = QFont()
        font2.setKerning(True)
        self.app_logo1.setFont(font2)
        self.app_logo1.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.app_logo1.setAutoFillBackground(False)
        self.app_logo1.setStyleSheet(u"")
        self.app_logo1.setFrameShape(QFrame.Shape.NoFrame)
        self.app_logo1.setFrameShadow(QFrame.Shadow.Plain)
        self.app_logo1.setPixmap(QPixmap(u":/icons&images/pfp.png"))
        self.app_logo1.setScaledContents(True)
        self.app_logo1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.app_logo1.setWordWrap(False)
        self.app_logo1.setMargin(0)
        self.app_logo1.setIndent(-1)

        self.gridLayout_5.addWidget(self.app_logo1, 0, 0, 1, 1)


        self.gridLayout_4.addLayout(self.gridLayout_5, 0, 0, 1, 1)

        self.verticalLayout = QVBoxLayout()
        self.verticalLayout.setSpacing(15)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(-1, 15, -1, -1)
        self.image_compressor_icon = QPushButton(self.icons_only_widget)
        self.image_compressor_icon.setObjectName(u"image_compressor_icon")
        self.image_compressor_icon.setEnabled(True)
        self.image_compressor_icon.setIcon(icon)
        self.image_compressor_icon.setIconSize(QSize(20, 20))
        self.image_compressor_icon.setCheckable(True)
        self.image_compressor_icon.setAutoExclusive(True)

        self.verticalLayout.addWidget(self.image_compressor_icon)

        self.app2_icon = QPushButton(self.icons_only_widget)
        self.app2_icon.setObjectName(u"app2_icon")
        self.app2_icon.setEnabled(True)
        self.app2_icon.setCheckable(True)
        self.app2_icon.setAutoExclusive(True)

        self.verticalLayout.addWidget(self.app2_icon)

        self.app3_icon = QPushButton(self.icons_only_widget)
        self.app3_icon.setObjectName(u"app3_icon")
        self.app3_icon.setEnabled(True)
        self.app3_icon.setCheckable(True)
        self.app3_icon.setAutoExclusive(True)

        self.verticalLayout.addWidget(self.app3_icon)

        self.app4_icon = QPushButton(self.icons_only_widget)
        self.app4_icon.setObjectName(u"app4_icon")
        self.app4_icon.setEnabled(True)
        self.app4_icon.setCheckable(True)
        self.app4_icon.setAutoExclusive(True)

        self.verticalLayout.addWidget(self.app4_icon)


        self.gridLayout_4.addLayout(self.verticalLayout, 1, 0, 1, 1)

        self.verticalSpacer_2 = QSpacerItem(20, 366, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_4.addItem(self.verticalSpacer_2, 2, 0, 1, 1)


        self.gridLayout_9.addWidget(self.icons_only_widget, 0, 0, 1, 1)

        self.stacked_container = QWidget(self.centralwidget)
        self.stacked_container.setObjectName(u"stacked_container")
        self.stacked_container_layout = QVBoxLayout(self.stacked_container)
        self.stacked_container_layout.setObjectName(u"stacked_container_layout")
        self.stacked_container_layout.setContentsMargins(0, 0, 0, 0)
        self.shared_header = QWidget(self.stacked_container)
        self.shared_header.setObjectName(u"shared_header")
        self.shared_header.setMaximumSize(QSize(16777215, 50))
        self.shared_header_layout = QHBoxLayout(self.shared_header)
        self.shared_header_layout.setObjectName(u"shared_header_layout")
        self.shared_header_layout.setContentsMargins(10, 5, 10, 5)
        self.menu_btn = QPushButton(self.shared_header)
        self.menu_btn.setObjectName(u"menu_btn")
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy3.setHorizontalStretch(0)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.menu_btn.sizePolicy().hasHeightForWidth())
        self.menu_btn.setSizePolicy(sizePolicy3)
        self.menu_btn.setMinimumSize(QSize(0, 0))
        self.menu_btn.setMaximumSize(QSize(30, 30))
        self.menu_btn.setFont(font1)
        self.menu_btn.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.menu_btn.setStyleSheet(u"#menu_btn {\n"
"    background-color: #f0f0f0;      \n"
"    border-top: 2px solid #ffffff;  \n"
"    border-left: 2px solid #ffffff; \n"
"    border-bottom: 2px solid #808080; \n"
"    border-right: 2px solid #808080;  \n"
"    border-radius: 4px;            \n"
"    padding: 5px;\n"
"}\n"
"\n"
"#menu_btn:pressed {\n"
"    background-color: #e0e0e0;      \n"
"    border-top: 2px solid #808080;  \n"
"    border-left: 2px solid #808080; \n"
"    border-bottom: 2px solid #ffffff; \n"
"    border-right: 2px solid #ffffff; \n"
"    padding-left: 7px;            \n"
"    padding-top: 7px;\n"
"}")
        icon1 = QIcon()
        icon1.addFile(u":/icons&images/menu.png", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.menu_btn.setIcon(icon1)
        self.menu_btn.setIconSize(QSize(24, 24))
        self.menu_btn.setCheckable(True)
        self.menu_btn.setChecked(False)
        self.menu_btn.setAutoDefault(False)
        self.menu_btn.setFlat(False)

        self.shared_header_layout.addWidget(self.menu_btn)

        self.horizontalSpacer_shared_header = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.shared_header_layout.addItem(self.horizontalSpacer_shared_header)


        self.stacked_container_layout.addWidget(self.shared_header)

        self.stackedWidget = QStackedWidget(self.stacked_container)
        self.stackedWidget.setObjectName(u"stackedWidget")
        self.stackedWidget.setEnabled(True)
        sizePolicy1.setHeightForWidth(self.stackedWidget.sizePolicy().hasHeightForWidth())
        self.stackedWidget.setSizePolicy(sizePolicy1)
        self.stackedWidget.setMinimumSize(QSize(0, 0))
        self.stackedWidget.setAutoFillBackground(False)
        self.stackedWidget.setStyleSheet(u"background-color: rgb(249, 249, 249);")
        self.home_page = QWidget()
        self.home_page.setObjectName(u"home_page")
        self.home_page.setStyleSheet(u"/* The background of the whole page */\n"
"#home_page {\n"
"    background-color: #f8f9fa; /* Very clean, soft white-grey */\n"
"}\n"
"\n"
"/* The Title Text */\n"
"QLabel#title_label {\n"
"    color: #2c3e50;\n"
"    font-family: \"Segoe UI\";\n"
"    font-weight: bold;\n"
"}\n"
"\n"
"/* The Subtitle/Instruction Text */\n"
"QLabel#instruction_label {\n"
"    color: #7f8c8d;\n"
"    font-family: \"Segoe UI\";\n"
"    margin-top: 5px;\n"
"}")
        self.verticalLayout_6 = QVBoxLayout(self.home_page)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.verticalSpacer_6 = QSpacerItem(20, 114, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_6.addItem(self.verticalSpacer_6)

        self.AllinOneLogo = QLabel(self.home_page)
        self.AllinOneLogo.setObjectName(u"AllinOneLogo")
        self.AllinOneLogo.setMaximumSize(QSize(128, 128))
        self.AllinOneLogo.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.AllinOneLogo.setPixmap(QPixmap(u"icons&images/AllinOne Logo.png"))
        self.AllinOneLogo.setScaledContents(True)
        self.AllinOneLogo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.AllinOneLogo.setIndent(-1)

        self.verticalLayout_6.addWidget(self.AllinOneLogo, 0, Qt.AlignmentFlag.AlignHCenter)

        self.title_label = QLabel(self.home_page)
        self.title_label.setObjectName(u"title_label")
        font3 = QFont()
        font3.setFamilies([u"Segoe UI"])
        font3.setPointSize(18)
        font3.setBold(True)
        font3.setItalic(False)
        self.title_label.setFont(font3)
        self.title_label.setStyleSheet(u"color: #333333;\n"
"font: 700 18pt \"Segoe UI\";\n"
"")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_6.addWidget(self.title_label)

        self.verticalSpacer_7 = QSpacerItem(20, 6, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.verticalLayout_6.addItem(self.verticalSpacer_7)

        self.instruction_label = QLabel(self.home_page)
        self.instruction_label.setObjectName(u"instruction_label")
        font4 = QFont()
        font4.setFamilies([u"Segoe UI"])
        font4.setPointSize(9)
        font4.setBold(False)
        font4.setItalic(False)
        self.instruction_label.setFont(font4)
        self.instruction_label.setStyleSheet(u"color: rgb(136, 136, 136);\n"
"font: 9pt \"Segoe UI\";")
        self.instruction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_6.addWidget(self.instruction_label)

        self.verticalSpacer_8 = QSpacerItem(20, 295, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_6.addItem(self.verticalSpacer_8)

        self.stackedWidget.addWidget(self.home_page)
        self.Image_compressor_page = QWidget()
        self.Image_compressor_page.setObjectName(u"Image_compressor_page")
        self.verticalLayout_3 = QVBoxLayout(self.Image_compressor_page)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.header_layout_1 = QWidget(self.Image_compressor_page)
        self.header_layout_1.setObjectName(u"header_layout_1")
        self.verticalLayout_5 = QVBoxLayout(self.header_layout_1)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.verticalLayout_5.setContentsMargins(0, 5, -1, 5)
        self.gridLayout_7 = QGridLayout()
        self.gridLayout_7.setObjectName(u"gridLayout_7")
        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_7.addItem(self.horizontalSpacer_2, 0, 2, 1, 1)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_7.addItem(self.horizontalSpacer, 0, 0, 1, 1)

        self.image_compressor_header_label = QLabel(self.header_layout_1)
        self.image_compressor_header_label.setObjectName(u"image_compressor_header_label")
        self.image_compressor_header_label.setStyleSheet(u"#image_compressor_header_label {\n"
"	font: 20pt \"MV Boli\";\n"
"	color: black\n"
"}")

        self.gridLayout_7.addWidget(self.image_compressor_header_label, 0, 1, 1, 1)


        self.verticalLayout_5.addLayout(self.gridLayout_7)


        self.verticalLayout_3.addWidget(self.header_layout_1)

        self.verticalLayout_12 = QVBoxLayout()
        self.verticalLayout_12.setObjectName(u"verticalLayout_12")
        self.verticalSpacer_3 = QSpacerItem(20, 28, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_12.addItem(self.verticalSpacer_3)

        self.horizontalLayout_6 = QHBoxLayout()
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_6.addItem(self.horizontalSpacer_4)

        self.image_compressor_frame = QFrame(self.Image_compressor_page)
        self.image_compressor_frame.setObjectName(u"image_compressor_frame")
        self.image_compressor_frame.setEnabled(True)
        sizePolicy3.setHeightForWidth(self.image_compressor_frame.sizePolicy().hasHeightForWidth())
        self.image_compressor_frame.setSizePolicy(sizePolicy3)
        self.image_compressor_frame.setMinimumSize(QSize(411, 341))
        self.image_compressor_frame.setAcceptDrops(True)
        self.image_compressor_frame.setAutoFillBackground(False)
        self.image_compressor_frame.setStyleSheet(u"#image_compressor_frame{\n"
"	border: 2px solid rgb(156, 156, 156);\n"
"	border-radius: 10px;\n"
"	background-color: transparent;\n"
"}\n"
"#image_compressor_frame[drag_active=\"true\"] {\n"
"    border: 2px dashed #0093ef;  \n"
"}")
        self.image_compressor_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.image_compressor_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.image_compressor_frame.setLineWidth(2)
        self.image_compressor_frame.setMidLineWidth(0)
        self.gridLayout_2 = QGridLayout(self.image_compressor_frame)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.horizontalLayout_5 = QHBoxLayout()
        self.horizontalLayout_5.setSpacing(10)
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.horizontalLayout_5.setContentsMargins(5, 5, 5, 5)
        self.target_size_label = QLabel(self.image_compressor_frame)
        self.target_size_label.setObjectName(u"target_size_label")
        self.target_size_label.setStyleSheet(u"color: rgb(0, 0, 0);")

        self.horizontalLayout_5.addWidget(self.target_size_label)

        self.target_size_input = QLineEdit(self.image_compressor_frame)
        self.target_size_input.setObjectName(u"target_size_input")
        self.target_size_input.setMaximumSize(QSize(80, 16777215))
        self.target_size_input.setStyleSheet(u"QLineEdit#target_size_input {\n"
"    background-color: #ffffff;\n"
"    border: 1px solid #dcdcdc;\n"
"    border-radius: 5px;\n"
"    padding: 4px 8px;\n"
"    color: #333333;\n"
"    font-size: 10pt;\n"
"}\n"
"\n"
"/* Change border color when the user clicks inside to type */\n"
"QLineEdit#target_size_input:focus {\n"
"    border: 1.5px solid #0093ef; /* Matches your compress button blue */\n"
"    background-color: #f0f8ff;   /* Very subtle blue tint */\n"
"}\n"
"\n"
"/* Style for when the input is invalid (we can trigger this in Python) */\n"
"QLineEdit#target_size_input[error=\"true\"] {\n"
"    border: 1px solid red;\n"
"}")

        self.horizontalLayout_5.addWidget(self.target_size_input)

        self.label_2 = QLabel(self.image_compressor_frame)
        self.label_2.setObjectName(u"label_2")
        self.label_2.setStyleSheet(u"QLabel {\n"
"    color: #666666; /* Subtle grey so it doesn't distract from the main header */\n"
"    font-weight: 600;\n"
"    font-size: 9pt;\n"
"    background: transparent;\n"
"}")

        self.horizontalLayout_5.addWidget(self.label_2)


        self.gridLayout_2.addLayout(self.horizontalLayout_5, 1, 0, 1, 1)

        self.compress_button = QPushButton(self.image_compressor_frame)
        self.compress_button.setObjectName(u"compress_button")
        self.compress_button.setEnabled(True)
        font5 = QFont()
        font5.setFamilies([u"Segoe UI"])
        font5.setPointSize(10)
        font5.setWeight(QFont.Black)
        font5.setItalic(False)
        font5.setKerning(True)
        self.compress_button.setFont(font5)
        self.compress_button.setStyleSheet(u"/* Normal State */\n"
"#compress_button {\n"
"    background-color: rgb(0, 147, 239);\n"
"    color: white;\n"
"    font: 900 10pt \"Segoe UI\";\n"
"    border-radius: 6px;\n"
"    border: none;\n"
"    padding: 8px;\n"
"}\n"
"\n"
"/* Hover State (Glow/Lighten) */\n"
"#compress_button:hover {\n"
"    background-color: rgb(0, 160, 255); /* Slightly lighter blue */\n"
"    border: 1px solid rgba(255, 255, 255, 50); /* Subtle inner glow */\n"
"}\n"
"\n"
"/* Pressed State (Tactile/Sink) */\n"
"#compress_button:pressed {\n"
"    background-color: rgb(0, 110, 180); /* Darker blue */\n"
"    padding-top: 10px;   /* Moves text down slightly */\n"
"    padding-left: 9px;   /* Moves text right slightly */\n"
"}\n"
"\n"
"/* Disabled State (In case you disable it when no file is selected) */\n"
"#compress_button:disabled {\n"
"    background-color: rgb(180, 180, 180);\n"
"    color: rgb(220, 220, 220);\n"
"}")
        self.compress_button.setCheckable(False)

        self.gridLayout_2.addWidget(self.compress_button, 3, 0, 1, 1)

        self.gridLayout_3 = QGridLayout()
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.files_supported_label = QLabel(self.image_compressor_frame)
        self.files_supported_label.setObjectName(u"files_supported_label")
        self.files_supported_label.setEnabled(True)
        font6 = QFont()
        font6.setFamilies([u"Segoe UI"])
        font6.setPointSize(7)
        font6.setBold(False)
        font6.setItalic(False)
        self.files_supported_label.setFont(font6)
        self.files_supported_label.setCursor(QCursor(Qt.CursorShape.CrossCursor))
        self.files_supported_label.setStyleSheet(u"color:rgb(162, 162, 162);\n"
"font: 7pt \"Segoe UI\";")
        self.files_supported_label.setTextFormat(Qt.TextFormat.AutoText)
        self.files_supported_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_3.addWidget(self.files_supported_label, 4, 0, 1, 1)

        self.image_preview_label = QLabel(self.image_compressor_frame)
        self.image_preview_label.setObjectName(u"image_preview_label")
        self.image_preview_label.setMinimumSize(QSize(200, 200))
        self.image_preview_label.setStyleSheet(u"#image_preview_label{\n"
"	border: 1px solid rgb(172, 172, 172);\n"
"	border-radius: 4px;\n"
"	color:rgb(255, 0, 0);\n"
"}")
        self.image_preview_label.setFrameShape(QFrame.Shape.StyledPanel)
        self.image_preview_label.setScaledContents(False)
        self.image_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_3.addWidget(self.image_preview_label, 7, 0, 1, 1)

        self.browse_button = QPushButton(self.image_compressor_frame)
        self.browse_button.setObjectName(u"browse_button")
        self.browse_button.setEnabled(True)
        sizePolicy2.setHeightForWidth(self.browse_button.sizePolicy().hasHeightForWidth())
        self.browse_button.setSizePolicy(sizePolicy2)
        self.browse_button.setAutoFillBackground(False)
        self.browse_button.setStyleSheet(u"#browse_button {\n"
"    background-color: #f8f9fa;      /* Very light grey */\n"
"    border: 1px solid #ced4da;      /* Subtle border */\n"
"    border-radius: 4px;\n"
"    color: #007bff;                 /* Blue text */\n"
"    font: 700 9pt \"Segoe UI\";\n"
"    padding: 6px 15px;\n"
"}\n"
"\n"
"/* Change color when mouse hovers over it */\n"
"#browse_button:hover {\n"
"    background-color: #e2e6ea;\n"
"    border-color: #adb5bd;\n"
"}\n"
"\n"
"/* \"Sink\" effect when clicked */\n"
"#browse_button:pressed {\n"
"    background-color: #dae0e5;\n"
"    border-style: inset;            /* Makes the border look pushed in */\n"
"    padding-top: 8px;               /* Subtle downward movement */\n"
"    padding-left: 17px;             /* Subtle rightward movement */\n"
"}")
        self.browse_button.setCheckable(False)

        self.gridLayout_3.addWidget(self.browse_button, 3, 0, 1, 1)

        self.or_label = QLabel(self.image_compressor_frame)
        self.or_label.setObjectName(u"or_label")
        self.or_label.setEnabled(True)
        self.or_label.setFont(font)
        self.or_label.setStyleSheet(u"color: rgb(255, 0, 0);")
        self.or_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_3.addWidget(self.or_label, 2, 0, 1, 1)

        self.drag_and_drop_label = QLabel(self.image_compressor_frame)
        self.drag_and_drop_label.setObjectName(u"drag_and_drop_label")
        self.drag_and_drop_label.setEnabled(True)
        font7 = QFont()
        font7.setFamilies([u"Segoe UI"])
        font7.setPointSize(16)
        font7.setBold(False)
        font7.setItalic(False)
        self.drag_and_drop_label.setFont(font7)
        self.drag_and_drop_label.setStyleSheet(u"color: rgb(0, 0, 0);\n"
"font: 16pt \"Segoe UI\";")
        self.drag_and_drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.gridLayout_3.addWidget(self.drag_and_drop_label, 0, 0, 1, 1)


        self.gridLayout_2.addLayout(self.gridLayout_3, 0, 0, 1, 1)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout_2.addItem(self.verticalSpacer, 2, 0, 1, 1)


        self.horizontalLayout_6.addWidget(self.image_compressor_frame)

        self.horizontalSpacer_5 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_6.addItem(self.horizontalSpacer_5)


        self.verticalLayout_12.addLayout(self.horizontalLayout_6)

        self.verticalSpacer_4 = QSpacerItem(20, 48, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_12.addItem(self.verticalSpacer_4)


        self.verticalLayout_3.addLayout(self.verticalLayout_12)

        self.stackedWidget.addWidget(self.Image_compressor_page)
        self.page_2 = QWidget()
        self.page_2.setObjectName(u"page_2")
        self.label_3 = QLabel(self.page_2)
        self.label_3.setObjectName(u"label_3")
        self.label_3.setGeometry(QRect(230, 180, 49, 16))
        self.stackedWidget.addWidget(self.page_2)

        self.stacked_container_layout.addWidget(self.stackedWidget)


        self.gridLayout_9.addWidget(self.stacked_container, 0, 2, 1, 1)

        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)
        self.menu_btn.toggled.connect(self.icons_only_widget.setHidden)
        self.menu_btn.toggled.connect(self.icons_name_widget.setVisible)
        self.image_compressor_icon.toggled.connect(self.image_compressor_text_button.setChecked)
        self.app2_icon.toggled.connect(self.app2_text_button.setChecked)
        self.app3_icon.toggled.connect(self.app3_text_button.setChecked)
        self.app4_icon.toggled.connect(self.app2_icon_2.setChecked)
        self.image_compressor_text_button.toggled.connect(self.image_compressor_icon.setChecked)
        self.app2_text_button.toggled.connect(self.app2_icon.setChecked)
        self.app3_text_button.toggled.connect(self.app3_icon.setChecked)
        self.app2_icon_2.toggled.connect(self.app4_icon.setChecked)

        self.menu_btn.setDefault(False)
        self.stackedWidget.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.app_logo2.setText("")
        self.app_name.setText(QCoreApplication.translate("MainWindow", u"All in One", None))
        self.image_compressor_text_button.setText(QCoreApplication.translate("MainWindow", u"Image Compressor", None))
        self.app2_text_button.setText(QCoreApplication.translate("MainWindow", u"App2", None))
        self.app3_text_button.setText(QCoreApplication.translate("MainWindow", u"App3", None))
        self.app2_icon_2.setText(QCoreApplication.translate("MainWindow", u"App4", None))
        self.app_logo1.setText("")
        self.image_compressor_icon.setText("")
        self.app2_icon.setText("")
        self.app3_icon.setText("")
        self.app4_icon.setText("")
        self.menu_btn.setText("")
        self.AllinOneLogo.setText("")
        self.title_label.setText(QCoreApplication.translate("MainWindow", u"Welcome to All in One - Toolkit", None))
        self.instruction_label.setText(QCoreApplication.translate("MainWindow", u"Select a tool from the sidebar to get started", None))
        self.image_compressor_header_label.setText(QCoreApplication.translate("MainWindow", u"Image Compressor", None))
        self.target_size_label.setText(QCoreApplication.translate("MainWindow", u"Target Size:", None))
        self.target_size_input.setPlaceholderText(QCoreApplication.translate("MainWindow", u"400", None))
        self.label_2.setText(QCoreApplication.translate("MainWindow", u"KB", None))
        self.compress_button.setText(QCoreApplication.translate("MainWindow", u"Compress Image", None))
        self.files_supported_label.setText(QCoreApplication.translate("MainWindow", u"Files Supported: png, jpeg, jpg, webp", None))
        self.image_preview_label.setText(QCoreApplication.translate("MainWindow", u"No Image Selected", None))
        self.browse_button.setText(QCoreApplication.translate("MainWindow", u"BROWSE", None))
        self.or_label.setText(QCoreApplication.translate("MainWindow", u"or", None))
        self.drag_and_drop_label.setText(QCoreApplication.translate("MainWindow", u"Drag and Drop", None))
        self.label_3.setText(QCoreApplication.translate("MainWindow", u"Next App", None))
    # retranslateUi

