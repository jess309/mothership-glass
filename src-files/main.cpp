// SPDX-License-Identifier: GPL-3.0-only
#include <QtWidgets>
#include <QtConcurrent>
#include <QSvgRenderer>
#include <QPdfDocument>
#include <KDirModel>
#include <KDirLister>
#include <KDirSortFilterProxyModel>
#include <KFileItem>
#include <KFileItemActions>
#include <KFileItemListProperties>
#include <KPropertiesDialog>
#include <KIO/JobUiDelegateFactory>
#include <KIO/DropJob>
#include <KIO/PasteJob>
#include <KIO/CopyJob>
#include <KIO/MkdirJob>
#include <KIO/RestoreJob>
#include <KIO/OpenUrlJob>
#include <KIO/FileUndoManager>
#include <KIO/AskUserActionInterface>
#include <KIO/DeleteOrTrashJob>
#include <KIO/RenameFileDialog>
#include <KJobWidgets>
#include <KWindowEffects>
#include <functional>
#include <cmath>

using namespace Qt::StringLiterals;
enum Mode { Icons, Details, Columns, Gallery };
const QStringList modeTitles{"Icons","List","Columns","Gallery"};
const QStringList sortTitles{"Name","Size","Date Modified","Kind"};
const QList<int> sortKeys{KDirModel::Name,KDirModel::Size,KDirModel::ModifiedTime,KDirModel::Type};
static QUrl local(const QString &s) { return QUrl::fromLocalFile(QDir::cleanPath(s)); }
static QString pathText(const QUrl &u) {return u.toDisplayString(QUrl::PreferLocalFile|QUrl::RemovePassword);}
static QUrl clean(QUrl u) {return u.adjusted(QUrl::NormalizePathSegments|QUrl::StripTrailingSlash|QUrl::RemovePassword);}
static QUrl parentOf(QUrl u) {
    u=clean(u);
    if(u.path().size()<=1 || u.hasQuery()) return {};
    auto path=u.path(); u.setPath(path.left(qMax<qsizetype>(1,path.lastIndexOf('/')))); return u;
}
static QString titleOf(const QUrl &u) {
    if (u.isLocalFile() && clean(u)==local(QDir::homePath())) return "Home";
    if (u.scheme()=="filenamesearch") return "Search Results";
    if (u.scheme()=="recentlyused") return "Recents";
    if (u.path()=="/" || u.path().isEmpty()) {
        if (u.scheme()=="trash") return "Trash";
        if (u.isLocalFile()) return "Computer";
        if (!u.host().isEmpty()) return u.host();
    }
    return u.fileName().isEmpty()?pathText(u):u.fileName();
}
static QString bytes(qint64 n) {
    return QLocale().formattedDataSize(n,1,QLocale::DataSizeSIFormat);
}
static QString modified(const KFileItem &f) {
    auto t=f.time(KFileItem::ModificationTime).toLocalTime();
    if (!t.isValid()) return "—";
    auto d=t.date().daysTo(QDate::currentDate());
    return (d==0?"Today":d==1?"Yesterday":QLocale().toString(t.date(), "MMM d, yyyy"))
        +", "+QLocale().toString(t.time(),QLocale::ShortFormat);
}
static QUrl target(const KFileItem &f) {
    if(f.url().scheme()=="recentlyused" && f.targetUrl().isValid()) return f.targetUrl();
    return f.url();
}
static QIcon glyph(const QString &id, QString color="#e3ebfa") {
    static const QHash<QString,QString> paths{
        {"left","M15.5 5 8.5 12l7 7"}, {"right","m8.5 5 7 7-7 7"}, {"up","m5 12 7-7 7 7M12 5v15"},
        {"down","m6 9 6 6 6-6"}, {"side","M5 4h14q3 0 3 3v10q0 3-3 3H5q-3 0-3-3V7q0-3 3-3ZM9 4v16M5 8h1m-1 3h1"},
        {"icons","M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"},
        {"list","M3 6h1m4 0h13M3 12h1m4 0h13M3 18h1m4 0h13"},
        {"columns","M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM8.5 4v16M15.5 4v16"},
        {"gallery","M4 4h16q2 0 2 2v8q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM3 20h3m3 0h6m3 0h3"},
        {"sort","M3 5h13M3 10h10M3 15h6M18 10v10m-4-4 4 4 4-4"},
        {"options","M3 6h4m4 0h10M3 12h11m4 0h3M3 18h6m4 0h8M7 4h4v4H7zM14 10h4v4h-4zM9 16h4v4H9z"},
        {"search","M17 10.5a6.7 6.7 0 1 1-13.4 0 6.7 6.7 0 0 1 13.4 0ZM15.2 15.2 21 21"},
        {"home","m2 11 10-8 10 8M5 9v11h5v-7h4v7h5V9"},
        {"desktop","M4 4h16q2 0 2 2v9H2V6q0-2 2-2ZM12 15v5m-5 0h10"},
        {"docs","M6 2h8l5 5v15H5V2h1m7 0v6h6M8 12h8m-8 4h6"},
        {"downloads","M12 3v12m-5-5 5 5 5-5M3 15v5h18v-5"},
        {"photos","M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM3 17l6-6 5 5 3-3 5 5M17 8a1 1 0 1 0 0 .1"},
        {"music","M9 17V6l11-3v12M9 17a3.3 2.8 0 1 1-1-2M20 15a3.3 2.8 0 1 1-1-2M9 9l11-3"},
        {"movies","M4 5h11q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM17 10l5-3v10l-5-3"},
        {"recents","M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 6v6l4 2"},
        {"folder","M2 8V5q0-1 2-1h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V8ZM2 10h20"},
        {"drive","M3 14 5 5h14l2 9v5H3zM3 14h18m-4 2.5h1"},
        {"trash","M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"},
        {"eye","M2 12Q11-3 22 12 12 27 2 12ZM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0Z"},
        {"star","M12 2l3 6.6 7 .9-5.2 5 1.4 7.1L12 18l-6.3 3.6L7 14.5l-5-5 7-.9z"},
        {"new","M2 17V6q0-2 2-2h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-3ZM12 10v7m-3.5-3.5h7"},
        {"plus","M5 12h14M12 5v14"}, {"minus","M5 12h14"},
        {"more","M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM8 12h.2m3.7 0h.2m3.7 0h.2"},
        {"info","M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 16v-5m0-3v-.2"},
        {"preview","M5 4h14q3 0 3 3v10q0 3-3 3H5q-3 0-3-3V7q0-3 3-3ZM15 4v16"},
        {"close","M6 6l12 12M18 6 6 18"}
    };
    static QHash<QString,QIcon> cache;
    auto key=id+color;
    if (cache.contains(key)) return cache.value(key);
    QByteArray xml=QString("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path fill='none' stroke='%1' stroke-width='1.85' stroke-linecap='round' stroke-linejoin='round' d='%2'/></svg>").arg(color,paths.value(id)).toUtf8();
    QSvgRenderer renderer(xml); QPixmap px(72,72);px.fill(Qt::transparent);
    QPainter painter(&px);renderer.render(&painter);painter.end();
    return cache[key]=QIcon(px);
}
static QToolButton *tool(const QString &icon,const QString &tip,std::function<void()> f={}) {
    auto *b=new QToolButton;
    b->setToolTip(tip); b->setAccessibleName(tip);
    b->setProperty("fileGlyph",icon);
    b->setAutoRaise(true);b->setIcon(glyph(icon));b->setIconSize({20,20});b->setFixedSize(34,32);
    if(f) QObject::connect(b,&QToolButton::clicked,b,[f]{f();});
    return b;
}
static QLabel *label(const QString &text,const QString &name={}) {
    auto *l=new QLabel(text); l->setTextFormat(Qt::PlainText);l->setObjectName(name);return l;
}
static QFrame *line(bool vertical=false) {
    auto *w=new QFrame; w->setObjectName("rule");
    if(vertical)w->setFixedWidth(1);else w->setFixedHeight(1);return w;
}
static void margins(QLayout *l,int n=0,int spacing=0) {
    l->setContentsMargins(n,n,n,n);l->setSpacing(spacing);
}
static QString keyFor(const QUrl &dir) {
    return QCryptographicHash::hash(clean(dir).toEncoded(),QCryptographicHash::Sha256).toHex();
}
static QIcon fileIcon(const KFileItem &f) {
    auto ico=QIcon::fromTheme(f.iconName());
    if(ico.isNull()) ico=QIcon::fromTheme(f.isDir()?"folder":"text-x-generic");
    return ico;
}

#include "style.h"
#include "artwork.h"
#include "pane.h"
#include "browser.h"

#ifndef FILES_TEST
int main(int argc,char **argv){
    QApplication app(argc,argv);
    QCoreApplication::setApplicationName("mothership-files");
    QGuiApplication::setApplicationDisplayName("Mothership Files");
    app.setDesktopFileName("mothership-files");
    app.setWindowIcon(QIcon::fromTheme("mothership-files",glyph("folder")));
    QImageReader::setAllocationLimit(160);
    QCommandLineParser parser;
    parser.setApplicationDescription("Browse folders with Mothership Files.");
    parser.addHelpOption();
    parser.addPositionalArgument("directory","Starting directory or a file to reveal.","[directory]");
    parser.process(app);
    auto args=parser.positionalArguments();
    QUrl start=local(QDir::homePath()), reveal;
    if(!args.isEmpty()){
        auto u=QUrl::fromUserInput(args.first(),QDir::currentPath(),QUrl::AssumeLocalFile);
        if(u.isLocalFile() && QFileInfo(u.toLocalFile()).isFile()){reveal=u;u=parentOf(u);}
        if(u.isValid())start=clean(u);
    }
    auto *w=new Browser(start);
    w->show();
    if(!reveal.isEmpty())w->revealItem(reveal);
    return app.exec();
}
#endif
