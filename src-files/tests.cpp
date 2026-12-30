// SPDX-License-Identifier: GPL-3.0-only
// Run with bash tools/test-apps.sh for a disposable home, clipboard and D-Bus.
#define FILES_TEST
#include "main.cpp"
#include <QtTest>
#define VERIFY(x) do {if(!(x)){qCritical()<<"Check failed on line"<<__LINE__<<#x;return 1;}}while(0)
static bool loaded(Browser *b){
    return QTest::qWaitFor([b]{
        for(auto *p:b->panes)if(p->busy)return false;
        return true;
    },4000);
}
static bool click(Browser *b,Pane *p,QString name){
    for(int i=0;i<p->proxy->rowCount();++i){
        auto idx=p->proxy->index(i,0);
        if(idx.data().toString()!=name)continue;
        p->view->scrollTo(idx);QTest::qWait(20);
        auto r=p->view->visualRect(idx);
        if(r.isEmpty())return false;
        QTest::mouseClick(p->view->viewport(),Qt::LeftButton,{},r.center());
        QTest::qWait(60);return loaded(b);
    }
    return false;
}
int main(int argc,char **argv){
    QTemporaryDir temp;
    if(!temp.isValid())return 2;
    qputenv("XDG_CONFIG_HOME",QFile::encodeName(temp.path()+"/config"));
    QApplication app(argc,argv);
    app.setQuitOnLastWindowClosed(false);
    if(qEnvironmentVariableIsSet("TEST_ICON_PATH"))QIcon::setThemeSearchPaths(QStringList{qEnvironmentVariable("TEST_ICON_PATH")}+QIcon::themeSearchPaths());
    QIcon::setThemeName(qEnvironmentVariable("TEST_ICON_THEME","breeze-dark"));
    QString root=temp.path()+"/Documents/Studio",work=root+"/Projects",folder=work+"/Coast";
    QDir fs;
    for(auto n:{"Archive","Collections","Projects","Research","Shared","Templates","Work in Progress"})fs.mkpath(root+"/"+n);
    for(auto n:{"Atlas","Brand Guides","Coast","Editorial","Exhibitions","Films","Mockups","Studio Notes","Wildflowers"})fs.mkpath(work+"/"+n);
    for(auto n:{"Artwork","Exports","References","Source Files"})fs.mkpath(folder+"/"+n);
    for(auto n:{"Brief.txt","Credits.txt","Launch checklist.md","Palette.csv","Shot list.txt",".hidden"}){
        QFile f(folder+"/"+n);VERIFY(f.open(QIODevice::WriteOnly));
        f.write("Coast\n\nField notes from the Pacific.\n\nA study in light, color and the horizon.\n");
    }
    for(int i=0;i<4;++i){
        QImage im(840,600,QImage::Format_RGB32);
        QPainter painter(&im);
        QLinearGradient grad(0,0,0,600);
        grad.setColorAt(0,QColor::fromHsv(205+i*23,196,194));
        grad.setColorAt(0.6,QColor::fromHsv(34+i*7,94,254));
        grad.setColorAt(1,QColor::fromHsv(210+i*18,231,118));
        painter.fillRect(im.rect(),grad);painter.setRenderHint(QPainter::Antialiasing);
        painter.setPen(Qt::NoPen);painter.setBrush(QColor(255,241,197,220));
        painter.drawEllipse(QPointF(255+100*i,270),99,99);
        for(int j=0;j<5;++j){
            QPainterPath path;path.moveTo(0,600);path.lineTo(0,390+j*40);
            path.cubicTo(285,200+j*90,470,607-j*12,850,290+j*60);path.lineTo(850,600);
            painter.fillPath(path,QColor::fromHsv(202+6*j+i*17,140+j*18,192-j*20));
        }
        painter.end();VERIFY(im.save(folder+QString("/Study %1.png").arg(i+1)));
    }
    // Pin the test appearance independently of the machine running the suite.
    // Include the case where Breeze defaults have no General/ColorScheme key.
    auto changeScheme=[&](bool day){
        QSettings kde(temp.path()+"/config/kdeglobals",QSettings::IniFormat);
        kde.setValue("Colors:Window/BackgroundNormal",day?QStringList{"239","240","241"}:QStringList{"23","28","37"});
        kde.setValue("Colors:Header/BackgroundNormal",QStringList{"222","224","226"});
        kde.setValue("Colors:Header][Inactive/BackgroundNormal",QStringList{"239","240","241"});
        kde.sync();
    };
    const bool day=qEnvironmentVariableIsSet("TEST_LIGHT");
    changeScheme(day);
    auto *b=new Browser(local(folder));b->show();b->activateWindow();QTest::qWait(350);
    auto snap=[&](QString name){
        QTest::qWait(250);
        if(argc>1)b->grab().save(QString::fromLocal8Bit(argv[1])+"/"+name+".png");
    };
    snap("columns");VERIFY(loaded(b));
    // Drag targets must include the viewport, even in static icon layouts.
    auto acceptsFile=[&]{
        auto *target=b->active->view->viewport();
        QMimeData data;
        data.setUrls({local(folder+"/Brief.txt")});
        QDragEnterEvent enter(target->rect().center(),Qt::CopyAction,&data,Qt::LeftButton,Qt::ControlModifier);
        QApplication::sendEvent(target,&enter);
        QDragLeaveEvent leave;
        QApplication::sendEvent(target,&leave);
        return target->acceptDrops() && enter.isAccepted();
    };
    VERIFY(acceptsFile());
    // Match the decoration across the sidebar, its splitter, and the toolbar.
    auto checkEdge=[&]{
        const auto edge=b->isActiveWindow()?b->edge.active:b->edge.inactive;
        const auto image=b->grab().toImage();
        for(int x=0;x<image.width();++x){
            const auto c=image.pixelColor(x,0);
            if(qAbs(c.alpha()-edge.alpha())>1 || qAbs(c.red()-edge.red())>1 ||
               qAbs(c.green()-edge.green())>1 || qAbs(c.blue()-edge.blue())>1)return false;
        }
        return true;
    };
    VERIFY(checkEdge());
    VERIFY(b->prefs.colors.light==day);
    if(day){
        VERIFY(b->edge.active==QColor(222,224,226)&&b->edge.inactive==QColor(239,240,241));
        VERIFY(b->caption->text()=="Coast");
        VERIFY(b->caption->palette().color(QPalette::WindowText)==QColor(Qt::black));
        VERIFY(b->menuBar()->styleSheet().contains("color:#000000"));
    }
    if(b->prefs.sidebar){
        b->toggleSidebar();QTest::qWait(50);VERIFY(checkEdge());
        b->toggleSidebar();QTest::qWait(50);VERIFY(checkEdge());
    }
    VERIFY(b->mode()==Columns&&b->panes.size()==3);
    VERIFY(b->panes[0]->selected().count()==1 && b->panes[1]->selected().count()==1);
    VERIFY(b->panes.last()->proxy->rowCount()==13);
    VERIFY(click(b,b->panes.last(),"Study 2.png"));snap("preview");
    VERIFY(b->preview&&b->body->count()==3&&b->selection().count()==1);
    QTest::mouseClick(b->modes[Gallery],Qt::LeftButton);VERIFY(loaded(b));snap("gallery");
    VERIFY(acceptsFile());
    VERIFY(b->mode()==Gallery&&b->selection().size()==1&&b->selection().first().name()=="Study 2.png");
    QTest::keyClick(b->active->view,Qt::Key_1,Qt::ControlModifier);VERIFY(loaded(b));snap("icons");
    VERIFY(acceptsFile());
    VERIFY(b->mode()==Icons&&b->dir()==local(folder));
    QTest::mouseClick(b->modes[Details],Qt::LeftButton);VERIFY(loaded(b));snap("list");
    VERIFY(acceptsFile());
    VERIFY(b->mode()==Details&&b->dir()==local(folder));
    b->filter->setFocus();QTest::keyClicks(b->filter,"Study");QTest::qWait(100);
    VERIFY(b->active->proxy->rowCount()==4);
    // A live switch must repaint, not rebuild the KIO models or drop edits.
    auto *pane=b->active;
    const auto selected=b->selection();
    const auto icon=b->eye->icon().cacheKey();
    for(bool light:{!day,day}){
        changeScheme(light);
        VERIFY(QTest::qWaitFor([&]{return b->prefs.colors.light==light;},1600));
        VERIFY(checkEdge());
        VERIFY(b->active==pane && b->filter->text()=="Study" && b->selection()==selected);
        VERIFY((b->filter->palette().text().color().lightness()<128)==light);
        VERIFY((b->caption->palette().windowText().color().lightness()<128)==light);
        VERIFY((b->eye->icon().cacheKey()==icon)==(light==day));
        const auto surface=b->grab().toImage();
        const auto pixel=surface.pixelColor(surface.width()-15,surface.height()-56);
        VERIFY((pixel.lightness()>128)==light);
    }
    QTest::keyClick(b->filter,Qt::Key_Escape);VERIFY(b->active->proxy->rowCount()==13);
    b->toggleHidden();VERIFY(loaded(b)&&b->active->proxy->rowCount()==14);
    b->toggleHidden();b->changeView(Columns);VERIFY(loaded(b));
    VERIFY(click(b,b->panes.last(),"Artwork"));VERIFY(b->dir()==local(folder+"/Artwork"));
    VERIFY(b->panes.count()==3&&b->panes.last()->proxy->rowCount()==0);
    b->history(false);VERIFY(loaded(b));VERIFY(b->dir()==local(folder));
    VERIFY(click(b,b->panes[1],"Atlas"));VERIFY(b->dir()==local(work+"/Atlas"));
    VERIFY(click(b,b->panes[1],"Coast"));VERIFY(b->dir()==local(folder));
    QTest::keyClick(b->panes[1]->view,Qt::Key_Right);QTest::qWait(75);
    VERIFY(loaded(b));VERIFY(b->dir()==local(folder+"/Artwork"));
    QTest::keyClick(b->active->view,Qt::Key_Left);QTest::qWait(75);
    VERIFY(loaded(b));VERIFY(b->dir()==local(folder));
    VERIFY(click(b,b->panes.last(),"Brief.txt"));
    VERIFY(b->preview&&b->preview->quick->isEnabled());
    b->filter->setText("Study");
    VERIFY(b->selection().empty());
    VERIFY(b->preview&&!b->preview->quick->isEnabled());
    b->filter->clear();
    b->changeView(Icons);VERIFY(loaded(b));
    VERIFY(click(b,b->active,"Brief.txt"));
    auto bin=temp.path()+"/bin";VERIFY(fs.mkpath(bin));
    QFile stub(bin+"/mothership-quicklook");VERIFY(stub.open(QIODevice::WriteOnly));
    stub.write("#!/bin/sh\nprintf '%s' \"$1\" > \"$TEST_QUICKLOOK\"\n");
    stub.close();VERIFY(stub.setPermissions(QFileDevice::ReadOwner|QFileDevice::ExeOwner));
    qputenv("PATH",QFile::encodeName(bin)+":"+qgetenv("PATH"));
    qputenv("TEST_QUICKLOOK",QFile::encodeName(temp.path()+"/seen"));
    QTest::keyClick(b->active->view,Qt::Key_Space);
    QFile seen(temp.path()+"/seen");
    VERIFY(QTest::qWaitFor([&]{return seen.size()>0;},2000));
    VERIFY(seen.open(QIODevice::ReadOnly)&&seen.readAll()==QFile::encodeName(folder+"/Brief.txt"));
    QTest::keyClick(b->active->view,Qt::Key_C,Qt::ControlModifier);
    b->paste(local(folder+"/Exports"));
    VERIFY(QTest::qWaitFor([&]{return QFileInfo::exists(folder+"/Exports/Brief.txt");},3000));
    b->go(local(folder+"/Exports"));VERIFY(loaded(b));VERIFY(click(b,b->active,"Brief.txt"));
    b->copyFiles(true);b->paste(local(folder+"/Artwork"));
    VERIFY(QTest::qWaitFor([&]{return QFileInfo::exists(folder+"/Artwork/Brief.txt")&&!QFileInfo::exists(folder+"/Exports/Brief.txt");},3000));
    b->go(local(folder));VERIFY(loaded(b));
    b->addTab(local(root));VERIFY(loaded(b));VERIFY(b->dir()==local(root)&&b->tabs.size()==2);
    b->closeTab(1);VERIFY(loaded(b));VERIFY(b->dir()==local(folder));
    // Use real viewports, directory models and KIO copies in a disposable tree.
    for(auto mode:{Icons,Details,Gallery,Columns}){
        b->go(local(root));b->changeView(mode);VERIFY(loaded(b));
        QString name=QString("Drop-%1.txt").arg(int(mode));
        QFile source(root+"/"+name);VERIFY(source.open(QIODevice::WriteOnly));
        source.write("original");source.close();
        QMimeData data;data.setUrls({local(source.fileName())});
        auto hover=[&](const QString &path,bool cancel){
            auto *p=b->panes.last();
            auto *viewport=p->view->viewport();
            auto idx=p->proxy->mapFromSource(p->model->indexForUrl(local(path)));
            if(!idx.isValid())return false;
            p->view->scrollTo(idx);QTest::qWait(30);
            auto pt=p->view->visualRect(idx).center();
            QDragEnterEvent enter(pt,Qt::CopyAction,&data,Qt::LeftButton,Qt::ControlModifier);
            QApplication::sendEvent(viewport,&enter);
            QDragMoveEvent move(pt,Qt::CopyAction,&data,Qt::LeftButton,Qt::ControlModifier);
            QApplication::sendEvent(viewport,&move);
            if(!move.isAccepted())return false;
            if(cancel){
                QDragLeaveEvent leave;QApplication::sendEvent(viewport,&leave);
                QTest::qWait(730);
                return b->dir()==local(root)&&source.exists();
            }
            return QTest::qWaitFor([&]{return b->dir()==local(path);},1600)&&loaded(b);
        };
        VERIFY(hover(work,true));
        VERIFY(hover(work,false));VERIFY(hover(folder,false));
        VERIFY(source.exists()&&!QFileInfo::exists(folder+"/"+name));
        auto *vp=b->panes.last()->view->viewport();
        auto pt=vp->rect().bottomRight()-QPoint(2,2);
        if(asFile(b->panes.last()->view->indexAt(pt)).isDir())pt=QPoint(1,1);
        QDragEnterEvent enter(pt,Qt::CopyAction,&data,Qt::LeftButton,Qt::ControlModifier);
        QApplication::sendEvent(vp,&enter);
        QDropEvent drop(pt,Qt::CopyAction,&data,Qt::LeftButton,Qt::ControlModifier);
        QApplication::sendEvent(vp,&drop);
        VERIFY(drop.isAccepted());
        VERIFY(QTest::qWaitFor([&]{return QFileInfo::exists(folder+"/"+name);},3000));
        VERIFY(source.exists());
    }
    b->go(local(folder));b->changeView(Icons);VERIFY(loaded(b));
    // Closing a tab on either side must leave the active view intact.
    b->addTab(local(folder));b->addTab(local(root));b->tabbar->setCurrentIndex(1);
    VERIFY(loaded(b));b->filter->setText("Brief");
    VERIFY(click(b,b->active,"Brief.txt"));
    auto *kept=b->active;
    for(int index:{2,0}){
        b->closeTab(index);
        VERIFY(b->active==kept&&b->filter->text()=="Brief"&&b->urls()==QList<QUrl>{local(folder+"/Brief.txt")});
        VERIFY(b->dir()==local(folder)&&b->current==b->tabbar->currentIndex());
    }
    // Edit menu actions in a text field should never operate on selected files.
    auto trigger=[b](const QString &text){
        for(auto *action:b->actions())if(action->text()==text){action->trigger();return true;}
        return false;
    };
    b->filter->setFocus();
    VERIFY(trigger("Select All")&&b->filter->selectedText()=="Brief");
    VERIFY(trigger("Cut")&&b->filter->text().isEmpty()&&QApplication::clipboard()->text()=="Brief");
    VERIFY(trigger("Paste")&&b->filter->text()=="Brief");
    b->showLocation();VERIFY(trigger("Copy")&&QApplication::clipboard()->text()==folder);
    b->stopEditing();
    b->resetView();VERIFY(loaded(b)&&b->mode()==Columns&&b->prefs.colors.light==day);
    b->prefs.perFolder=true;b->changeView(Details);VERIFY(loaded(b));
    b->go(local(work));b->changeView(Columns);VERIFY(loaded(b));b->go(local(folder));
    VERIFY(loaded(b)&&b->mode()==Details);
    b->adjustZoom(1);int z=b->prefs.list;b->close();QTest::qWait(90);
    auto *other=new Browser(local(folder));other->show();VERIFY(loaded(other));
    VERIFY(other->prefs.list==z&&other->mode()==Details);
    other->close();QTest::qWait(100);
    auto *home=new Browser(local(QDir::homePath()));home->show();VERIFY(loaded(home));
    home->changeView(Columns);VERIFY(loaded(home));QTest::qWait(250);if(argc>1)home->grab().save(QString::fromLocal8Bit(argv[1])+"/home.png");
    VERIFY(home->body->count()==3&&home->panes.size()==1);
    home->close();QTest::qWait(100);
    fprintf(stderr,"PASS: four views, columns, preview, selection, filter, hidden files, history, arrows, Spacebar dispatch, copy and move, tabs and saved settings\n");
    return 0;
}
