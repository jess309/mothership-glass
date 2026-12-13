// SPDX-License-Identifier: GPL-3.0-only
#pragma once
static const char *chrome=R"QSS(
QWidget#root, #bar, #rail { background:transparent; }
#rail { border-right:1px solid transparent; }
#foot { background:rgba(90,115,153,17); }
#contentPane,#previewPane { background:rgba(15,19,26,53); }
#rule,QSplitter::handle { background:rgba(175,199,236,40); border:none; }
QSplitter#frame::handle { background:transparent; }
QSplitter::handle:hover, QSplitter#frame::handle:hover { background:#4d9cff; }
QLabel,QToolButton,QListView,QTreeView,QPlainTextEdit,QLineEdit {color:#eef4ff;}
QLabel#caption {font-size:17px; font-weight:650; padding-left:5px;}
QLabel#previewName {font-size:16px; font-weight:600;}
QLabel#muted,QLabel#empty {color:#a3b3ca; font-size:13px;}
QToolButton {background:transparent; border:1px solid transparent; border-radius:7px; padding:0px;}
QToolButton:disabled {color:#8494aa;}
QToolButton:hover {background:rgba(206,221,255,25);}
QToolButton:pressed {background:rgba(197,218,255,50);}
QToolButton::menu-indicator {image:none;}
#switcher,#pill {background:rgba(161,187,229,19);border:1px solid rgba(190,211,248,30);border-radius:10px;}
#pill {padding-left:9px;}
#pill:hover {background:rgba(165,200,248,42);}
#segment:checked {background:rgba(182,203,237,56);border:1px solid rgba(216,229,255,46);}
#heading {padding-left:8px; text-align:left;font-size:13px;font-weight:600;color:#c6d5ea;border-radius:0px;}
#crumb {color:#c7d5ea;padding:2px 5px;font-size:12px;}
#crumb:checked {color:#f0f6ff; font-weight:600;}
QLineEdit { border:1px solid rgba(201,224,255,37);background:rgba(5,12,24,61);padding:4px 7px;border-radius:9px;selection-background-color:#2875d7; }
QLineEdit:focus {border:1px solid #60aafa;background:rgba(20,31,46,174);}
QAbstractItemView#files,QListWidget#places {background:transparent;border:none;outline:0;}
#places {font-size:14px;}
#places::item {border-radius:7px; padding:0 6px; margin:1px 0;}
#places::item:hover:enabled {background:rgba(174,200,255,21);}
#places::item:selected {background:rgba(153,188,235,44);color:white;}
#places::item:disabled {color:#a0b1c9;}
QPlainTextEdit {background:rgba(27,35,48,188);padding:10px;border-radius:10px;}
QHeaderView, QHeaderView::section {background:transparent;}
QHeaderView::section {padding:7px 8px;font-size:12px;color:#b5c4dc;font-weight:600;border:0;border-right:1px solid rgba(181,203,247,30);border-bottom:1px solid rgba(181,203,247,30);}
QHeaderView::section:hover {background:rgba(174,200,255,21);}
QTabBar::tab {background:rgba(4,9,19,45);color:#99acc8;padding:5px 12px;border-right:1px solid rgba(230,242,255,26);}
QTabBar::tab:selected {background:rgba(175,200,255,20);color:white;}
QTabBar::tab:hover {background:rgba(175,200,255,30);}
QScrollBar:vertical {width:9px;background:transparent;margin:0;}
QScrollBar:horizontal {height:9px;background:transparent;margin:0;}
QScrollBar::handle {background:rgba(196,216,242,57);border-radius:3px;margin:1px;min-width:26px;min-height:26px;}
QScrollBar::handle:hover {background:rgba(192,217,248,118);}
QScrollBar::add-line,QScrollBar::sub-line {height:0;width:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QSlider::groove:horizontal {height:4px;border-radius:2px;background:rgba(185,203,230,56);}
QSlider::sub-page:horizontal {border-radius:2px;background:#4998f8;}
QSlider::handle:horizontal {margin:-5px 0;width:14px;border-radius:7px;background:#f3f7ff;}
)QSS";

// Aurorae extends the bottom of its title bar with these center tiles.
// Read the selected variant to match its opacity and both focus states.
struct WindowEdge {
    QColor active{30,43,62,202},inactive{27,39,56,202};
    static WindowEdge current(){
        WindowEdge edge;
        using Paths=QStandardPaths;
        const auto file=Paths::locate(Paths::GenericConfigLocation,"kwinrc");
        if(file.isEmpty())return edge;
        QSettings kwin(file,QSettings::IniFormat);
        kwin.beginGroup("org.kde.kdecoration2");
        const QString prefix="__aurorae__svg__";
        const auto name=kwin.value("theme").toString();
        if(kwin.value("library")!="org.kde.kwin.aurorae.v2" || !name.startsWith(prefix))return edge;
        const auto theme=name.mid(prefix.size());
        if(theme!="MothershipGlass-dark" && theme!="MothershipGlassNightA" && theme!="MothershipGlassNightB")return edge;
        const auto path=Paths::locate(Paths::GenericDataLocation,"aurorae/themes/"+theme+"/decoration.svg");
        if(path.isEmpty())return edge;
        QSvgRenderer svg(path);
        auto sample=[&](QString tile,QColor &color){
            if(!svg.elementExists(tile))return;
            QImage pixel(1,1,QImage::Format_ARGB32_Premultiplied);
            pixel.fill(Qt::transparent);
            QPainter painter(&pixel);
            svg.render(&painter,tile,QRectF(pixel.rect()));
            painter.end();
            if(pixel.pixelColor(0,0).alpha())color=pixel.pixelColor(0,0);
        };
        sample("decoration-center",edge.active);
        sample("decoration-inactive-center",edge.inactive);
        return edge;
    }
};
