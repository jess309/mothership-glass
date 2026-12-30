// SPDX-License-Identifier: GPL-3.0-only
#pragma once

template<class Base> class DropView final : public Base {
public:
    QTimer dwell;
    QUrl candidate;
    QPoint position;
    std::function<void(const QModelIndex&)> spring;
    DropView(){
        dwell.setSingleShot(true);
        dwell.setInterval(650);
        QObject::connect(&dwell,&QTimer::timeout,this,[this]{
            const auto index=this->indexAt(position);
            const auto item=asFile(index);
            // Recheck the pointer's row after a directory refresh or resort.
            if(this->isVisible()&&!item.isNull()&&item.isDir()&&target(item)==candidate)
                spring(index.siblingAtColumn(0));
        });
    }
    void cancelDwell(){dwell.stop();candidate.clear();}
    static bool allowed(const QMimeData *data,const QUrl &dest){
        if(!dest.isLocalFile()||!data->hasUrls())return false;
        for(const auto &src:data->urls())
            if(clean(src)==clean(dest)||clean(src).isParentOf(clean(dest)))return false;
        return true;
    }
    std::function<QUrl()> folder;
    std::function<void(QDropEvent*,const QUrl&)> dropFiles;
    void dragEnterEvent(QDragEnterEvent *e) override {
        cancelDwell();
        if(e->mimeData()->hasUrls())e->acceptProposedAction();
    }
    void dragLeaveEvent(QDragLeaveEvent *e) override {
        cancelDwell();
        Base::dragLeaveEvent(e);
    }
    void dragMoveEvent(QDragMoveEvent *e) override {
        position=e->position().toPoint();
        const auto item=asFile(this->indexAt(position));
        const bool dir=!item.isNull()&&item.isDir();
        const QUrl dest=dir?target(item):folder();
        if(!allowed(e->mimeData(),dest)){cancelDwell();e->ignore();return;}
        e->acceptProposedAction();
        if(!dir)cancelDwell();
        else if(candidate!=dest){
            candidate=dest;
            dwell.start();
        }
    }
    void dropEvent(QDropEvent *e) override {
        cancelDwell();
        auto item=asFile(this->indexAt(e->position().toPoint()));
        auto dest=!item.isNull()&&item.isDir()?target(item):folder();
        if(!allowed(e->mimeData(),dest)){e->ignore();return;}
        e->acceptProposedAction();
        dropFiles(e,dest);
    }
    void startDrag(Qt::DropActions) override {
        auto *mime=this->model()->mimeData(this->selectionModel()->selectedRows());
        if(!mime)return;
        auto *drag=new QDrag(this);drag->setMimeData(mime);
        auto f=asFile(this->currentIndex());
        if(!f.isNull())drag->setPixmap(fileIcon(f).pixmap(42,42));
        drag->exec(Qt::CopyAction|Qt::MoveAction|Qt::LinkAction,Qt::CopyAction);
        drag->deleteLater();
    }
};

struct Pane : QWidget {
    Mode mode;
    Preferences &prefs;
    QUrl url;
    KDirModel *model;
    KDirSortFilterProxyModel *proxy;
    QAbstractItemView *view;
    QListView *list=nullptr;
    QTreeView *tree=nullptr;
    QLabel *empty=nullptr;
    void updateHeadingIcon(){
        if(heading)heading->setIcon(glyph(url.path()=="/"?"drive":"folder",prefs.colors.heading()));
    }
    Preview *gallery=nullptr;
    QToolButton *heading=nullptr;
    QUrl wanted;
    bool selectAfterLoad=false;
    bool busy=true, internal=false,firstOnLoad=false;
    std::function<void(Pane*)> choose,open,notify;
    std::function<void(Pane*,QPoint)> menu;
    std::function<void(int)> sortBy;
    std::function<bool(Pane*,QKeyEvent*)> key;
    std::function<void(Pane*)> headClick;
    std::function<void(Pane*,const QModelIndex&)> spring;
    std::function<void()> quick;
    std::function<void(QDropEvent*,const QUrl&)> dropFiles;
    Pane(const QUrl &where, Mode m,Preferences &settings): mode(m),prefs(settings),url(where) {
        setMinimumWidth(mode==Columns?130:168);
        setObjectName("contentPane");
        auto *l=new QVBoxLayout(this);margins(l);
        model=new KDirModel(this);
        model->dirLister()->setAutoErrorHandlingEnabled(false);
        proxy=new KDirSortFilterProxyModel(this);
        proxy->setSourceModel(model);proxy->setDynamicSortFilter(true);
        proxy->setFilterCaseSensitivity(Qt::CaseInsensitive);proxy->setFilterKeyColumn(0);
        if(mode==Columns){
            heading=new QToolButton;
            heading->setObjectName("heading");
            heading->setToolButtonStyle(Qt::ToolButtonTextBesideIcon);
            heading->setSizePolicy(QSizePolicy::Expanding,QSizePolicy::Fixed);
            heading->setMinimumWidth(10);heading->setFixedHeight(34);heading->setIconSize({16,16});
            updateHeadingIcon();
            heading->setToolTip(pathText(url));heading->setAccessibleName(titleOf(url));
            connect(heading,&QToolButton::clicked,this,[this]{headClick(this);});
            l->addWidget(heading);l->addWidget(line());
        }
        if(mode==Details){
            auto *v=new DropView<QTreeView>;tree=v;view=v;initDrop(v);
            tree->setRootIsDecorated(false);tree->setItemsExpandable(false);
            tree->setExpandsOnDoubleClick(false);tree->setUniformRowHeights(true);
            tree->setAllColumnsShowFocus(true);
        }else{
            auto *v=new DropView<QListView>;list=v;view=v;initDrop(v);
            if(mode==Icons||mode==Gallery) {
                list->setViewMode(QListView::IconMode);list->setMovement(QListView::Static);
                list->setFlow(QListView::LeftToRight);list->setWrapping(mode==Icons);
            }
            if(mode==Gallery){
                gallery=new Preview(true,prefs.colors,[this]{quick();});
                l->addWidget(gallery,1);l->addWidget(line());
            }
            if(mode!=Gallery)list->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
            list->setResizeMode(QListView::Adjust);
            list->setUniformItemSizes(true);list->setWordWrap(false);
        }
        view->setObjectName("files");
        view->setFrameShape(QFrame::NoFrame);view->setModel(proxy);
        view->setItemDelegate(new Delegate(mode,prefs,view->viewport()));
        view->setMouseTracking(true);
        view->setSelectionBehavior(QAbstractItemView::SelectRows);
        view->setSelectionMode(QAbstractItemView::ExtendedSelection);
        view->setEditTriggers(QAbstractItemView::NoEditTriggers);
        view->setVerticalScrollMode(QAbstractItemView::ScrollPerPixel);
        view->setHorizontalScrollMode(QAbstractItemView::ScrollPerPixel);
        view->setDragEnabled(true);view->setAcceptDrops(true);
        view->setDragDropMode(QAbstractItemView::DragDrop);
        // Static icon and gallery layouts disable drops on the viewport.
        // Keep their positions fixed while accepting external file URLs.
        view->viewport()->setAcceptDrops(true);
        view->setDefaultDropAction(Qt::CopyAction);
        view->setContextMenuPolicy(Qt::CustomContextMenu);
        view->installEventFilter(this);view->viewport()->installEventFilter(this);
        view->setAccessibleName(titleOf(url));l->addWidget(view,mode==Gallery?0:1);
        empty=label("Loading…","empty");
        empty->setParent(view->viewport());empty->setWordWrap(true);empty->setAlignment(Qt::AlignCenter);
        empty->setAttribute(Qt::WA_TransparentForMouseEvents);
        if(tree){
            for(auto i:{KDirModel::Owner,KDirModel::Group,KDirModel::Permissions})tree->setColumnHidden(i,true);
            auto *h=tree->header();
            h->setDefaultAlignment(Qt::AlignLeft|Qt::AlignVCenter);h->setSectionsClickable(true);
            h->setStretchLastSection(false);h->setMinimumSectionSize(66);
            h->setSectionsMovable(false);
            h->setContextMenuPolicy(Qt::CustomContextMenu);
            connect(h,&QWidget::customContextMenuRequested,this,[this,h](QPoint pt){
                QMenu menu;
                for(int i=1;i<sortKeys.size();++i){
                    auto *a=menu.addAction(sortTitles[i],[this,i]{prefs.fields^=(1<<i);configure();});
                    a->setCheckable(true);a->setChecked(prefs.fields&(1<<i));
                }
                menu.exec(h->mapToGlobal(pt));
            });
            for(int i=0;i<sortKeys.size();++i)h->resizeSection(sortKeys[i],prefs.widths[i]);
            h->setSectionResizeMode(0,QHeaderView::Stretch);
            connect(h,&QHeaderView::sectionClicked,this,[this](int k){sortBy(sortKeys.indexOf(k));});
            connect(h,&QHeaderView::sectionResized,this,[this](int i,int,int n){
                int k=sortKeys.indexOf(i);
                if(k>0&&n>20)prefs.widths[k]=n;
            });
        }
        connect(view,&QAbstractItemView::clicked,this,[this](const QModelIndex &){choose(this);});
        connect(view,&QAbstractItemView::doubleClicked,this,[this](const QModelIndex &){open(this);});
        connect(view,&QWidget::customContextMenuRequested,this,[this](QPoint pos){
            auto i=view->indexAt(pos);
            if(!i.isValid())view->clearSelection();
            else if(!view->selectionModel()->isSelected(i))
                view->selectionModel()->setCurrentIndex(i,QItemSelectionModel::ClearAndSelect|QItemSelectionModel::Rows);
            menu(this,view->viewport()->mapToGlobal(pos));
        });
        connect(view->selectionModel(),&QItemSelectionModel::selectionChanged,this,[this]{
            if(!internal && notify)notify(this);
        });
        connect(model->dirLister(),&KCoreDirLister::completed,this,[this]{
            busy=false;updateMessage();selectWanted(true);
            if(gallery && !view->currentIndex().isValid() && proxy->rowCount()>0)selectFirst();
            if(notify)notify(this);
        });
        connect(model->dirLister(),&KCoreDirLister::jobError,this,[this](KIO::Job *job){
            busy=false;error=job->errorString();updateMessage();
        });
        auto changed=[this]{
            updateMessage();
            if(wanted.isValid()||firstOnLoad)selectWanted(false);
            if(notify)notify(this);
        };
        connect(proxy,&QAbstractItemModel::rowsInserted,this,changed);
        connect(proxy,&QAbstractItemModel::rowsRemoved,this,changed);
        connect(proxy,&QAbstractItemModel::modelReset,this,changed);
        configure();
    }
    template<class T> void initDrop(T *v){
        v->folder=[this]{return url;};
        v->spring=[this](const QModelIndex &i){spring(this,i);};
        v->dropFiles=[this](QDropEvent *e,const QUrl &u){dropFiles(e,u);};
    }
    QString error;
    void load(){
        model->dirLister()->setShowHiddenFiles(prefs.hidden);
        model->openUrl(url);
    }
    void configure(){
        int n=prefs.zoom(mode);
        view->setIconSize({n,n});
        if(list){
            if(mode==Icons || mode==Gallery)list->setGridSize(view->itemDelegate()->sizeHint({},{}));
            if(mode==Gallery)list->setFixedHeight(n+38);
            list->doItemsLayout();
        }
        if(tree) {
            for(int i=1;i<sortKeys.size();++i)tree->setColumnHidden(sortKeys[i],!(prefs.fields&(1<<i)));
            tree->setIconSize({n,n});tree->doItemsLayout();
            tree->header()->setSortIndicatorShown(true);
            tree->header()->setSortIndicator(sortKeys[prefs.sort],prefs.desc?Qt::DescendingOrder:Qt::AscendingOrder);
        }
        proxy->setSortFoldersFirst(prefs.foldersFirst);
        proxy->sort(sortKeys[prefs.sort],prefs.desc?Qt::DescendingOrder:Qt::AscendingOrder);
        view->viewport()->update();
    }
    void updateMessage(){
        empty->setGeometry(view->viewport()->rect().adjusted(8,0,-8,0));
        empty->setText(!error.isEmpty()?error:busy?"Loading…":proxy->filterRegularExpression().pattern().isEmpty()?"Empty folder":"No matches");
        empty->setVisible(proxy->rowCount()==0);
    }
    void filter(const QString &s){
        proxy->setFilterFixedString(s);updateMessage();
    }
    void resizeEvent(QResizeEvent *e) override {
        QWidget::resizeEvent(e);
        if(heading)heading->setText(heading->fontMetrics().elidedText(QString::fromUtf8("  ")+titleOf(url),Qt::ElideMiddle,qMax(25,width()-68)));
    }
    bool eventFilter(QObject *o,QEvent *e) override {
        if(empty && o==view->viewport() && e->type()==QEvent::Resize)updateMessage();
        if(o==view && e->type()==QEvent::KeyPress && key && key(this,static_cast<QKeyEvent*>(e)))return true;
        if(o==view && e->type()==QEvent::KeyRelease){
            auto *k=static_cast<QKeyEvent*>(e);
            if(k->key()==Qt::Key_Up||k->key()==Qt::Key_Down||k->key()==Qt::Key_PageUp||k->key()==Qt::Key_PageDown
               ||k->key()==Qt::Key_Home||k->key()==Qt::Key_End||((k->key()==Qt::Key_Left||k->key()==Qt::Key_Right)&&mode!=Columns)
               || (!k->text().isEmpty()&&k->modifiers()==Qt::NoModifier&&k->key()<Qt::Key_Escape)){
                if(choose)choose(this);
            }
        }
        return QWidget::eventFilter(o,e);
    }
    KFileItemList selected() const {
        KFileItemList r;
        for(auto i:view->selectionModel()->selectedRows(0)){
            auto f=asFile(i);if(!f.isNull())r<<f;
        }
        return r;
    }
    void select(const QModelIndex &i){
        if(!i.isValid())return;
        internal=true;
        view->selectionModel()->setCurrentIndex(i,QItemSelectionModel::ClearAndSelect|QItemSelectionModel::Rows);
        view->scrollTo(i,QAbstractItemView::EnsureVisible);internal=false;
    }
    void selectFirst(){
        if(proxy->rowCount()){
            firstOnLoad=false;select(proxy->index(0,0));if(choose)choose(this);
        } else firstOnLoad=busy;
    }
    void highlight(QUrl u,bool show=false){
        wanted=u;selectAfterLoad=show;selectWanted(false);
    }
    void selectWanted(bool complete){
        if(wanted.isValid()){
            auto i=proxy->mapFromSource(model->indexForUrl(wanted));
            if(i.isValid()){
                select(i);wanted=QUrl();
                if(selectAfterLoad){
                    selectAfterLoad=false;
                    QTimer::singleShot(0,this,[this]{if(choose)choose(this);});
                }
            }
            else if(complete)wanted=QUrl();
        }
        if(firstOnLoad&&proxy->rowCount()>0)QTimer::singleShot(0,this,[this]{if(firstOnLoad)selectFirst();});
    }
};
