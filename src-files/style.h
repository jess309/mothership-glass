// SPDX-License-Identifier: GPL-3.0-only
#pragma once
static constexpr auto chrome=R"QSS(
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

// Geometry is shared with Night. Keep the translucent material around the
// file view, with a brighter, quieter surface behind text and thumbnails.
static constexpr auto dayChrome=R"QSS(
#foot {background:rgba(255,255,255,78);}
#contentPane,#previewPane {background:rgba(255,255,255,176);}
#rule,QSplitter::handle {background:rgba(36,57,86,37);}
QSplitter#frame::handle {background:transparent;}
QSplitter::handle:hover, QSplitter#frame::handle:hover {background:#1574df;}
QLabel,QToolButton,QListView,QTreeView,QPlainTextEdit,QLineEdit {color:#172438;}
QLabel#caption {color:#000000;}
QLabel#muted,QLabel#empty {color:#465970;}
QToolButton:disabled {color:#788699;}
QToolButton:hover,#pill:hover {background:rgba(35,65,99,22);}
QToolButton:pressed {background:rgba(35,65,99,40);}
#switcher,#pill {background:rgba(44,65,100,17);border-color:rgba(42,62,89,25);}
#segment:checked {background:rgba(255,255,255,239);border-color:rgba(36,57,88,35);}
#heading {color:#394c63;}
#crumb {color:#41536b;}
#crumb:checked {color:#132237;}
QLineEdit {border-color:rgba(34,55,85,45);background:rgba(255,255,255,153);
           placeholder-text-color:#596a81;selection-color:white;selection-background-color:#1264cc;}
QLineEdit:focus {border-color:#1672de;background:rgba(255,255,255,233);}
#places::item:hover:enabled {background:rgba(37,69,105,20);}
#places::item:selected,#places::item:selected:hover {background:rgba(23,94,180,34);color:#0d356b;}
#places::item:disabled {color:#495d76;}
QPlainTextEdit {background:rgba(255,255,255,194);selection-color:white;selection-background-color:#1264cc;}
QHeaderView::section {color:#455973;border-right-color:rgba(36,57,86,32);border-bottom-color:rgba(36,57,86,36);}
QHeaderView::section:hover {background:rgba(30,71,117,19);}
QTabBar::tab {background:rgba(27,49,82,16);color:#455973;border-right-color:rgba(36,57,86,32);}
QTabBar::tab:selected {background:rgba(255,255,255,140);color:#152338;}
QTabBar::tab:hover {background:rgba(255,255,255,100);}
QScrollBar::handle {background:rgba(32,52,82,72);}
QScrollBar::handle:hover {background:rgba(32,52,82,119);}
QSlider::groove:horizontal {background:rgba(41,65,93,49);}
QSlider::sub-page:horizontal {background:#126bd7;}
QSlider::handle:horizontal {background:white;border:1px solid rgba(26,52,81,85);}
)QSS";

struct FileColors {
    bool light=false;
    QString tool() const {return light?"#25364b":"#e3ebfa";}
    QString place() const {return light?"#0864cc":"#62acff";}
    QString heading() const {return light?"#30679f":"#91b5e4";}
    QString search() const {return light?"#54687f":"#b7c8df";}
    QColor divider() const {return light?QColor(36,57,86,37):QColor(175,199,236,40);}
    QColor content() const {return light?QColor(246,248,252,221):QColor(23,28,37,197);}
    QColor sidebar() const {return light?QColor(169,193,224,63):QColor(123,162,225,40);}
    QColor sidebarBottom() const {return light?QColor(158,181,215,48):QColor(83,98,154,20);}
    QColor selection(bool focused) const {
        if(light)return focused?QColor("#1264cc"):QColor(58,92,145,39);
        return focused?QColor(28,114,225,226):QColor(105,145,205,90);
    }
    QColor hover() const {return light?QColor(41,101,180,22):QColor(184,209,255,29);}
    QColor alternate() const {return light?QColor(36,61,104,9):QColor(151,173,225,11);}
    QString sheet() const {
        auto css=QString::fromLatin1(chrome);
        if(light)css+=QString::fromLatin1(dayChrome);
        return css;
    }
    QString menu() const {
        return QString("QMenuBar {background:transparent;color:%1;border:none;}"
                       "QMenuBar::item{background:transparent;}"
                       "QMenuBar::item:selected{background:%2;color:white;border-radius:4px;}")
            .arg(light?"#000000":"#edf2fc",light?"#1264cc":"#43679e");
    }
};

// Aurorae extends the bottom of its title bar with these center tiles.
// Read the selected variant to match its opacity and both focus states.
struct WindowEdge {
    QColor active{30,43,62,202},inactive{27,39,56,202};
    FileColors colors;
    static WindowEdge current(){
        WindowEdge edge;
        using Paths=QStandardPaths;
        // KDE can omit General/ColorScheme when applying Breeze defaults.
        // A process launched under a previous Kvantum style may also keep its
        // old Qt palette until it restarts. Read the actual window color first.
        QSettings kde(Paths::writableLocation(Paths::GenericConfigLocation)+"/kdeglobals",QSettings::IniFormat);
        auto rgb=[&](QString key,QColor fallback){
            const auto parts=kde.value(key).toStringList();
            if(parts.size()<3)return fallback;
            int v[3];
            for(int i=0;i<3;i++){
                bool ok=false;v[i]=parts[i].toInt(&ok);
                if(!ok||v[i]<0||v[i]>255)return fallback;
            }
            return QColor(v[0],v[1],v[2]);
        };
        auto window=rgb("Colors:Window/BackgroundNormal",QApplication::palette().window().color());
        edge.colors.light=window.lightnessF()>.5;
        if(edge.colors.light){
            edge.active=rgb("Colors:Header/BackgroundNormal",rgb("WM/activeBackground",window));
            edge.inactive=rgb("Colors:Header][Inactive/BackgroundNormal",rgb("WM/inactiveBackground",window));
        }
        const auto file=Paths::locate(Paths::GenericConfigLocation,"kwinrc");
        if(file.isEmpty())return edge;
        QSettings kwin(file,QSettings::IniFormat);
        kwin.beginGroup("org.kde.kdecoration2");
        const QString prefix="__aurorae__svg__";
        const auto name=kwin.value("theme").toString();
        if(kwin.value("library")!="org.kde.kwin.aurorae.v2" || !name.startsWith(prefix))return edge;
        const auto theme=name.mid(prefix.size());
        const bool day=theme=="MothershipGlassDayA"||theme=="MothershipGlassDayB";
        const bool night=theme=="MothershipGlass-dark"||theme=="MothershipGlassNightA"||theme=="MothershipGlassNightB";
        if(edge.colors.light ? !day : !night)return edge;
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
