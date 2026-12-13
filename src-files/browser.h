// SPDX-License-Identifier: GPL-3.0-only
#pragma once

struct Location {
    QUrl url;
    Mode mode;
    QList<QUrl> past,future;
};

class Browser : public QMainWindow {
public:
    QSettings cfg{QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)+"/mothership-files.conf",QSettings::IniFormat};
    Preferences prefs;
    QList<Location> tabs;
    int current=0,sideWidth=198,previewWidth=305;
    QStringList pins;
    QWidget *root=new QWidget,*rail=new QWidget,*bar=new QWidget,*discard=new QWidget(this);
    WindowEdge edge;
    QFileSystemWatcher appearanceFiles;
    QTimer appearanceTimer;
    QAction *searchIcon=nullptr;
    QSplitter *frame=new QSplitter,*body=new QSplitter;
    QListWidget *places=new QListWidget;
    QTabBar *tabbar=new QTabBar;
    QLineEdit *filter=new QLineEdit,*address=new QLineEdit;
    QLabel *caption=label("","caption"),*status=label("","muted");
    QToolButton *back,*forward,*up,*eye,*newFolderButton;
    QToolButton *modes[4];
    QSlider *zoom=new QSlider(Qt::Horizontal);
    QHBoxLayout *trail=new QHBoxLayout;
    QList<Pane*> panes;
    Pane *active=nullptr;
    Preview *preview=nullptr;
    Location &tab(){return tabs[current];}
    Mode mode(){return tab().mode;}
    QUrl dir(){return tab().url;}
    Mode initialMode=Columns;
    explicit Browser(QUrl start) {
        setAttribute(Qt::WA_DeleteOnClose);
        setAttribute(Qt::WA_TranslucentBackground);
        discard->hide();
        readSettings();
        start=clean(start);
        tabs.append(Location{start,preferred(start,initialMode),{},{}});
        setMinimumSize(810,465);
        resize(cfg.value("size",QSize(1210,738)).toSize().boundedTo(screen()->availableGeometry().size()));
        root->setObjectName("root");root->setAttribute(Qt::WA_StyledBackground);setCentralWidget(root);
        auto *base=new QVBoxLayout(root);margins(base);base->addWidget(frame);
        frame->setObjectName("frame");frame->setHandleWidth(1);frame->setChildrenCollapsible(false);
        frame->addWidget(rail);rail->setObjectName("rail");
        rail->setMinimumWidth(144);rail->setMaximumWidth(345);
        setupPlaces();
        auto *right=new QWidget;frame->addWidget(right);
        frame->setStretchFactor(0,0);frame->setStretchFactor(1,1);
        auto *stack=new QVBoxLayout(right);margins(stack);
        stack->addWidget(toolbar());stack->addWidget(line());
        tabbar->setExpanding(true);tabbar->setDrawBase(false);tabbar->setTabsClosable(true);
        tabbar->setElideMode(Qt::ElideMiddle);
        tabbar->addTab(titleOf(dir()));tabbar->hide();
        connect(tabbar,&QTabBar::currentChanged,this,[this](int i){
            if(i>=0&&i<tabs.size()){current=i;rebuild();}
        });
        connect(tabbar,&QTabBar::tabCloseRequested,this,[this](int i){closeTab(i);});
        stack->addWidget(tabbar);
        body->setHandleWidth(1);body->setChildrenCollapsible(false);
        stack->addWidget(body,1);stack->addWidget(line());stack->addWidget(footer());
        connect(body,&QSplitter::splitterMoved,this,[this]{
            if(mode()==Columns && body->count()==prefs.count)prefs.panes=body->sizes();
            if(mode()!=Columns && preview)previewWidth=preview->width();
        });
        connect(frame,&QSplitter::splitterMoved,this,[this]{if(prefs.sidebar)sideWidth=rail->width();update();});

        frame->setSizes({sideWidth,width()-sideWidth});rail->setVisible(prefs.sidebar);
        refreshAppearance(true);
        makeMenus();rebuild();
        // Coalesce the scheme and decoration writes, and reattach the watch
        // after KConfig atomically replaces a file.
        appearanceTimer.setSingleShot(true);
        appearanceTimer.setInterval(100);
        connect(&appearanceTimer,&QTimer::timeout,this,[this]{refreshAppearance();});
        connect(&appearanceFiles,&QFileSystemWatcher::fileChanged,this,[this]{appearanceTimer.start();});
    }
    void refreshAppearance(bool initial=false){
        const auto config=QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
        for(const auto &path:{config+"/kdeglobals",config+"/kwinrc"})
            if(!appearanceFiles.files().contains(path)&&QFileInfo::exists(path))appearanceFiles.addPath(path);
        edge=WindowEdge::current();
        update();
        if(!initial && prefs.colors.light==edge.colors.light)return;
        prefs.colors=edge.colors;
        const auto &ink=prefs.colors;
        root->setStyleSheet(ink.sheet());
        menuBar()->setStyleSheet(ink.menu());
        for(auto *button:root->findChildren<QToolButton*>()){
            auto key=button->property("fileGlyph").toString();
            if(!key.isEmpty())button->setIcon(glyph(key,ink.tool()));
        }
        searchIcon->setIcon(glyph("search",ink.search()));
        for(int i=0;i<places->count();i++){
            auto *item=places->item(i);
            const auto key=item->data(Qt::UserRole+1).toString();
            if(!key.isEmpty())item->setIcon(glyph(key,ink.place()));
        }
        if(!initial){
            for(auto *pane:std::as_const(panes)){
                pane->updateHeadingIcon();
                pane->view->viewport()->update();
            }
            refreshHeader();
        }
    }
    void paintEvent(QPaintEvent *e) override {
        QMainWindow::paintEvent(e);
        // Share one fade across the menu, sidebar and toolbar in logical coordinates.
        // Replace the style background so the glass tint is applied only once.
        const int end=bar->mapTo(this,QPoint(0,bar->height())).y();
        constexpr qreal join=0.04; // Leave room for fractional-scale rounding at the edge.
        QPainter p(this);
        p.setCompositionMode(QPainter::CompositionMode_Source);
        QLinearGradient header(0,0,0,end);
        header.setColorAt(join,isActiveWindow()?edge.active:edge.inactive);
        header.setColorAt(1,prefs.colors.content());
        p.fillRect(rect(),header);
        if(!rail->isVisible())return;
        p.setCompositionMode(QPainter::CompositionMode_SourceOver);
        const auto side=QRect(rail->mapTo(this,QPoint()),rail->size());
        // The sidebar may start below an in-window menu.
        const auto fade=qBound(0.0,double(end-side.top())/qMax(1,side.height()),1.0);
        QLinearGradient tint(0,side.top(),0,side.top()+side.height());
        auto transparent=prefs.colors.sidebar();transparent.setAlpha(0);
        tint.setColorAt(join*fade,transparent);
        tint.setColorAt(fade,prefs.colors.sidebar());
        tint.setColorAt(1,prefs.colors.sidebarBottom());
        p.fillRect(side,tint);
        const auto *divider=frame->handle(1);
        QLinearGradient rule(0,side.top(),0,end);
        transparent=prefs.colors.divider();transparent.setAlpha(0);
        rule.setColorAt(join,transparent);
        rule.setColorAt(1,prefs.colors.divider());
        // The grab area extends beyond the one-unit splitter on both sides.
        const int x=divider->mapTo(this,divider->rect().center()).x();
        p.fillRect(QRect(x,side.y(),frame->handleWidth(),side.height()),rule);
    }
    void changeEvent(QEvent *e) override {
        QMainWindow::changeEvent(e);
        if(e->type()==QEvent::ActivationChange){
            if(isActiveWindow())refreshAppearance();
            else update();
        }else if(e->type()==QEvent::PaletteChange){
            appearanceTimer.start();
        }
    }
    void showEvent(QShowEvent *e) override {
        QMainWindow::showEvent(e);
        if(QGuiApplication::platformName().startsWith("wayland")||QGuiApplication::platformName()=="xcb")
            KWindowEffects::enableBlurBehind(windowHandle(),true);
    }
    void closeEvent(QCloseEvent *e) override {saveSettings();QMainWindow::closeEvent(e);}
    void readSettings(){
        initialMode=Mode(qBound(0,cfg.value("view",2).toInt(),3));
        for(int i=0;i<4;++i){auto m=Mode(i);
            prefs.zoom(m)=qBound(Preferences::low(m),cfg.value("size"+modeTitles[i],prefs.zoom(m)).toInt(),Preferences::high(m));
            prefs.widths[i]=qBound(70,cfg.value("width"+sortTitles[i],prefs.widths[i]).toInt(),1800);
        }
        prefs.fields=cfg.value("fields",14).toInt()&14;
        prefs.sort=qBound(0,cfg.value("sort",0).toInt(),3);
        prefs.font=qBound(11,cfg.value("font",14).toInt(),22);
        prefs.count=qBound(2,cfg.value("count",3).toInt(),5);
        for(auto v:cfg.value("panes").toList())prefs.panes.append(qBound(100,v.toInt(),3000));
        prefs.desc=cfg.value("descending",false).toBool();
        prefs.preview=cfg.value("preview",false).toBool();
        prefs.sidebar=cfg.value("sidebar",true).toBool();
        prefs.hidden=cfg.value("hidden",false).toBool();
        prefs.foldersFirst=cfg.value("foldersFirst",true).toBool();
        prefs.thumbnails=cfg.value("thumbnails",true).toBool();
        prefs.perFolder=cfg.value("perFolder",false).toBool();
        sideWidth=qBound(144,cfg.value("sideWidth",198).toInt(),345);
        previewWidth=qBound(160,cfg.value("previewWidth",305).toInt(),1024);
        pins=cfg.value("favorites").toStringList();
    }
    void saveSettings(){
        cfg.setValue("fields",prefs.fields);
        cfg.setValue("view",int(initialMode));cfg.setValue("sort",prefs.sort);
        cfg.setValue("count",prefs.count);cfg.setValue("font",prefs.font);
        cfg.setValue("size",isMaximized()?normalGeometry().size():size());
        cfg.setValue("descending",prefs.desc);cfg.setValue("perFolder",prefs.perFolder);
        cfg.setValue("sidebar",prefs.sidebar);cfg.setValue("preview",prefs.preview);
        cfg.setValue("hidden",prefs.hidden);cfg.setValue("thumbnails",prefs.thumbnails);
        cfg.setValue("foldersFirst",prefs.foldersFirst);
        cfg.setValue("sideWidth",sideWidth);cfg.setValue("previewWidth",previewWidth);
        cfg.setValue("favorites",pins);
        QVariantList widths;for(auto n:prefs.panes)widths<<n;cfg.setValue("panes",widths);
        for(int i=0;i<4;++i){
            cfg.setValue("size"+modeTitles[i],prefs.zoom(Mode(i)));
            cfg.setValue("width"+sortTitles[i],prefs.widths[i]);
        }
        cfg.sync();
    }
    Mode preferred(const QUrl &url,Mode fallback){
        return prefs.perFolder?Mode(qBound(0,cfg.value("views/"+keyFor(url),int(initialMode)).toInt(),3)):fallback;
    }
    void setupPlaces(){
        auto *l=new QVBoxLayout(rail);margins(l,9,1);
        auto *row=new QHBoxLayout;margins(row,0,5);
        auto *btn=tool("side","Hide sidebar (Ctrl+B)",[this]{toggleSidebar();});
        row->addWidget(btn);
        auto *name=label("Files");name->setStyleSheet("font-size:16px;font-weight:650;");
        row->addWidget(name);row->addStretch();
        row->addWidget(tool("plus","New tab (Ctrl+T)",[this]{addTab(dir());}));
        l->addLayout(row);l->addSpacing(5);
        places->setObjectName("places");places->setFrameShape(QFrame::NoFrame);
        places->setIconSize({20,20});places->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
        places->setVerticalScrollMode(QAbstractItemView::ScrollPerPixel);
        places->setTextElideMode(Qt::ElideMiddle);places->setContextMenuPolicy(Qt::CustomContextMenu);
        l->addWidget(places,1);populate();
        connect(places,&QListWidget::itemClicked,this,[this](QListWidgetItem *i){
            if(auto url=i->data(Qt::UserRole).toUrl();url.isValid())go(url);
        });
        connect(places,&QListWidget::itemActivated,this,[this](QListWidgetItem *i){
            auto u=i->data(Qt::UserRole).toUrl(); if(u.isValid()&&u!=dir())go(u);
        });
        connect(places,&QWidget::customContextMenuRequested,this,[this](QPoint pt){
            auto *i=places->itemAt(pt);if(!i)return;
            auto u=i->data(Qt::UserRole).toUrl();if(!u.isValid())return;
            QMenu m; m.addAction("Open in New Tab",[this,u]{addTab(u);});
            if(pins.contains(u.toString()))m.addAction("Remove from Favorites",[this,u]{pin(u);});
            m.exec(places->viewport()->mapToGlobal(pt));
        });
    }
    void populate(){
        places->clear();
        auto title=[this](QString text){
            auto *i=new QListWidgetItem(text,places);
            auto f=i->font();f.setPixelSize(12);f.setWeight(QFont::DemiBold);i->setFont(f);
            i->setFlags(Qt::NoItemFlags);i->setSizeHint({100,34});
        };
        auto item=[this](QString icon,QString name,QUrl u){
            auto *i=new QListWidgetItem(glyph(icon,prefs.colors.place()),name,places);
            i->setData(Qt::UserRole+1,icon);
            i->setSizeHint({100,34});i->setToolTip(pathText(u));i->setData(Qt::UserRole,clean(u));
        };
        title("Favorites");
        item("recents","Recents",QUrl("recentlyused:/files/"));
        item("home","Home",local(QDir::homePath()));
        auto place=[&](QString icon,QString name,QStandardPaths::StandardLocation kind){
            auto path=QStandardPaths::writableLocation(kind);
            if(!path.isEmpty()&&path!=QDir::homePath()&&QFileInfo(path).isDir())item(icon,name,local(path));
        };
        place("desktop","Desktop",QStandardPaths::DesktopLocation);
        place("docs","Documents",QStandardPaths::DocumentsLocation);
        place("downloads","Downloads",QStandardPaths::DownloadLocation);
        place("photos","Pictures",QStandardPaths::PicturesLocation);
        place("music","Music",QStandardPaths::MusicLocation);
        place("movies","Videos",QStandardPaths::MoviesLocation);
        for(auto s:pins){QUrl u(s);if(u.isLocalFile())item("folder",titleOf(u),u);}
        title("Locations");item("drive","Computer",local("/"));
        for(const auto &v:QStorageInfo::mountedVolumes()){
            auto path=v.rootPath();
            if(v.isValid()&&v.isReady()&&(path.startsWith("/run/media/")||path.startsWith("/media/")||path.startsWith("/mnt/")))
                item("drive",v.name().isEmpty()?QFileInfo(path).fileName():v.name(),local(path));
        }
        item("trash","Trash",QUrl("trash:/"));
    }
    void pin(QUrl u){
        if(!u.isLocalFile())return;
        auto s=clean(u).toString();
        if(!pins.removeAll(s))pins.append(s);
        cfg.setValue("favorites",pins);populate();syncPlaces();
    }
    void syncPlaces(){
        int best=-1,n=-1;
        for(int i=0;i<places->count();++i){
            auto u=places->item(i)->data(Qt::UserRole).toUrl();
            if(u.isValid()&&(dir()==u||(u.path()!="/"&&u.isParentOf(dir())))&&u.path().size()>n){best=i;n=u.path().size();}
        }
        places->setCurrentRow(best);
    }
    void toggleSidebar(){
        prefs.sidebar=!prefs.sidebar;rail->setVisible(prefs.sidebar);
        if(prefs.sidebar)frame->setSizes({sideWidth,width()-sideWidth});
        showRail->setVisible(!prefs.sidebar);
    }
    void showLocation(){
        caption->hide();address->setText(pathText(dir()));address->show();address->setFocus();address->selectAll();
    }
    bool eventFilter(QObject *o,QEvent *e) override {
        if(e->type()==QEvent::Resize){
            if(o==caption)updateCaption();
            if(o==filter){
                const int available=filter->width()-46;
                const auto fm=filter->fontMetrics();
                filter->setPlaceholderText(available>=fm.horizontalAdvance("Filter folder")?"Filter folder":
                    available>=fm.horizontalAdvance("Filter")?"Filter":"");
            }
        }
        if(o==caption && e->type()==QEvent::MouseButtonRelease){
            showLocation();return true;
        }
        return QMainWindow::eventFilter(o,e);
    }
    QToolButton *showRail;
    QWidget *toolbar(){
        bar->setObjectName("bar");bar->setFixedHeight(54);
        auto *l=new QHBoxLayout(bar);margins(l,8,2);
        l->addWidget(showRail=tool("side","Show sidebar (Ctrl+B)",[this]{toggleSidebar();}));
        showRail->setVisible(!prefs.sidebar);
        l->addWidget(back=tool("left","Back (Alt+Left)",[this]{history(false);}));
        l->addWidget(forward=tool("right","Forward (Alt+Right)",[this]{history(true);}));
        l->addWidget(up=tool("up","Enclosing folder (Alt+Up)",[this]{go(parentOf(dir()));}));
        caption->setMinimumWidth(70);caption->installEventFilter(this);caption->setCursor(Qt::PointingHandCursor);
        caption->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Preferred);
        l->addWidget(caption,1);
        address->setMinimumWidth(65);address->setPlaceholderText("Go to folder");address->hide();
        l->addWidget(address,1);
        connect(address,&QLineEdit::returnPressed,this,[this]{
            QString s=address->text();
            if(s=="~"||s.startsWith("~/"))s.replace(0,1,QDir::homePath());
            if(s.isEmpty())return;
            auto u=QUrl::fromUserInput(s,dir().isLocalFile()?dir().toLocalFile():QDir::homePath(),QUrl::AssumeLocalFile);
            if(u.isLocalFile()&&QFileInfo(u.toLocalFile()).isFile()){go(parentOf(u));revealItem(u);}
            else if(u.isValid())go(u);
        });
        auto *seg=new QFrame;seg->setObjectName("switcher");
        auto *sw=new QHBoxLayout(seg);margins(sw,2,1);l->addWidget(seg);
        QStringList ids{"icons","list","columns","gallery"};
        for(int i=0;i<4;++i){
            auto *b=tool(ids[i],modeTitles[i]+QString(" (Ctrl+%1)").arg(i+1),[this,i]{changeView(Mode(i));});
            b->setObjectName("segment");b->setCheckable(true);b->setFixedSize(34,29);
            modes[i]=b;sw->addWidget(b);
        }
        l->addSpacing(6);
        auto *sort=tool("sort","Sort by");l->addWidget(sort);
        connect(sort,&QToolButton::clicked,this,[this,sort]{sortMenu(sort);});
        auto *options=tool("options","View options (Ctrl+J)");l->addWidget(options);
        connect(options,&QToolButton::clicked,this,[this,options]{viewOptions(options);});
        l->addSpacing(4);auto *rule=line(true);rule->setFixedHeight(22);l->addWidget(rule);l->addSpacing(4);
        l->addWidget(newFolderButton=tool("new","New folder (Ctrl+Shift+N)",[this]{mkdirHere(dir());}));
        l->addWidget(eye=tool("eye","Quick Look (Space)",[this]{quickLook();}));
        auto *more=tool("more","File actions");l->addWidget(more);
        connect(more,&QToolButton::clicked,this,[this,more]{context(active,below(more),true);});
        l->addSpacing(6);filter->setMinimumWidth(64);filter->setMaximumWidth(190);
        filter->setFixedHeight(31);filter->setClearButtonEnabled(true);
        filter->setPlaceholderText("Filter folder");filter->setAccessibleName("Filter folder");
        filter->installEventFilter(this);
        searchIcon=filter->addAction(QIcon(),QLineEdit::LeadingPosition);
        l->addWidget(filter);
        connect(filter,&QLineEdit::textChanged,this,[this](QString s){
            if(!panes.empty()){active=panes.last();active->filter(s);updateStatus();}
        });
        return bar;
    }
    QWidget *footer(){
        auto *foot=new QWidget;foot->setObjectName("foot");foot->setFixedHeight(35);
        auto *l=new QHBoxLayout(foot);margins(l,4,4);l->addLayout(trail,1);
        l->addWidget(status);l->addSpacing(7);
        auto *a=tool("minus","Zoom out (Ctrl+-)",[this]{adjustZoom(-1);});
        auto *b=tool("plus","Zoom in (Ctrl++)",[this]{adjustZoom(1);});
        for(auto *btn:{a,b}){btn->setFixedSize(24,24);btn->setIconSize({14,14});}
        zoom->setAccessibleName("Icon size");zoom->setFixedWidth(90);
        l->addWidget(a);l->addWidget(zoom);l->addWidget(b);
        connect(zoom,&QSlider::valueChanged,this,[this](int v){prefs.zoom(mode())=v;configure();});
        return foot;
    }
    static QPoint below(QWidget *b){return b->mapToGlobal(QPoint(0,b->height()+4));}
    #include "navigation.h"
    #include "commands.h"
};
