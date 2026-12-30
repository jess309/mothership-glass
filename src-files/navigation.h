// SPDX-License-Identifier: GPL-3.0-only
// Browser navigation and column lifetime. Included inside Browser.
void updateCaption(){
    caption->setText(caption->fontMetrics().elidedText(titleOf(dir()),Qt::ElideMiddle,
                                                       qMax(0,caption->contentsRect().width())));
}
void refreshHeader(){
    auto name=titleOf(dir());
    setWindowTitle(name+" — Mothership Files");
    updateCaption();caption->setToolTip(pathText(dir()));
    tabbar->setTabText(current,name);tabbar->setTabToolTip(current,pathText(dir()));
    back->setEnabled(!tab().past.isEmpty());forward->setEnabled(!tab().future.isEmpty());
    up->setEnabled(parentOf(dir()).isValid());newFolderButton->setEnabled(dir().isLocalFile());
    for(int i=0;i<4;++i)modes[i]->setChecked(mode()==i);
    {
        QSignalBlocker guard(zoom);
        zoom->setRange(Preferences::low(mode()),Preferences::high(mode()));
        zoom->setValue(prefs.zoom(mode()));
    }
    syncPlaces();
    while(auto item=trail->takeAt(0)){
        if(auto *w=item->widget()){w->hide();w->deleteLater();}
        delete item;
    }
    QList<QUrl> ancestors;
    for(auto u=dir();u.isValid()&&ancestors.size()<4;u=parentOf(u)){
        ancestors.prepend(u);
        if(u==local(QDir::homePath()))break;
    }
    for(auto u:ancestors){
        if(u!=ancestors.first()){
            auto *sep=label("");sep->setPixmap(glyph("right",prefs.colors.light?"#62748b":"#8294af").pixmap(12,12));trail->addWidget(sep);
        }
        auto *b=new QToolButton;b->setObjectName("crumb");
        b->setToolTip(pathText(u));b->setText(b->fontMetrics().elidedText(titleOf(u),Qt::ElideMiddle,125));
        b->setSizePolicy(QSizePolicy::Preferred,QSizePolicy::Fixed);b->setMinimumWidth(14);
        if(u==dir()){b->setCheckable(true);b->setChecked(true);}
        connect(b,&QToolButton::clicked,this,[this,u]{go(u);});trail->addWidget(b);
    }
    trail->addStretch();
    updateStatus();
}
KFileItemList selection() const {return active?active->selected():KFileItemList();}
QList<QUrl> urls() const {
    QList<QUrl> result;
    for(const auto &f:selection())result<<target(f);
    return result;
}
void updateStatus(){
    if(!active||panes.isEmpty())return;
    auto items=selection();
    auto n=panes.last()->proxy->rowCount();
    auto text=QString("%1 item%2").arg(n).arg(n==1?"":"s");
    if(items.count()>1)text=QString("%1 selected").arg(items.size());
    else if(items.count()==1&&!items.first().isDir())text+="   ·   "+bytes(items.first().size());
    status->setText(text);
    eye->setEnabled(!items.empty()&&target(items.first()).isLocalFile());
    // Column clicks populate their own preview. Filtering or clearing the
    // selection can invalidate it without another click.
    if(mode()!=Columns||items.size()!=1){
        KFileItem item=items.count()==1?items.at(0):KFileItem{};
        if(active->gallery)active->gallery->showEntry(item);
        if(preview)preview->showEntry(item);
    }
}
void retire(QWidget *w){
    if(!w)return;
    w->hide();w->setParent(discard);
    // A nested column can scroll the original drag source out of view.
    // Keep its viewport alive until the native drag loop has returned.
    if(auto *drag=w->findChild<QDrag*>())
        connect(drag,&QObject::destroyed,w,&QObject::deleteLater);
    else w->deleteLater();
}
QList<QWidget*> fillers;
void clearFillers(){
    while(!fillers.empty())retire(fillers.takeLast());
}
void truncateAfter(int i){
    clearFillers();
    if(preview){retire(preview);preview=nullptr;}
    while(panes.size()>i+1)retire(panes.takeLast());
}
void appendPreview(){
    preview=new Preview(false,prefs.colors,[this]{quickLook();});
    preview->setAttribute(Qt::WA_StyledBackground);body->addWidget(preview);
}
void fitPanes(){
    if(mode()==Columns){
        while(body->count()>prefs.count&&panes.size()>1)retire(panes.takeFirst());
        while(body->count()<prefs.count){
            auto *space=new QWidget;space->setMinimumWidth(100);
            space->setAttribute(Qt::WA_StyledBackground);space->setObjectName("contentPane");
            auto *layout=new QVBoxLayout(space);margins(layout,0,0);
            auto *head=label("","muted");head->setFixedHeight(34);head->setAlignment(Qt::AlignCenter);
            layout->addWidget(head);layout->addWidget(line());layout->addStretch();
            if(body->count()==panes.size()&&!preview){
                auto *icon=label("");icon->setPixmap(glyph("columns","#617593").pixmap(37,37));
                layout->addWidget(icon,0,Qt::AlignCenter);layout->addSpacing(10);
                auto *hint=label("Select a folder to see its contents","muted");hint->setWordWrap(true);
                hint->setAlignment(Qt::AlignCenter);hint->setContentsMargins(14,0,14,0);
                layout->addWidget(hint);
            }
            layout->addStretch();
            fillers.append(space);body->addWidget(space);
        }
        if(prefs.panes.size()==body->count())body->setSizes(prefs.panes);
        else body->setSizes(QList<int>(body->count(),320));
    }else if(preview)body->setSizes({qMax(250,frame->width()-(prefs.sidebar?sideWidth:0)-previewWidth),previewWidth});
}
Pane *appendPane(QUrl u){
    auto *p=new Pane(u,mode(),prefs);
    p->setAttribute(Qt::WA_StyledBackground);
    panes<<p;body->addWidget(p);
    p->choose=[this](Pane *v){if(panes.contains(v))choose(v);};
    p->open=[this](Pane *v){if(panes.contains(v)){active=v;openSelected();}};
    p->notify=[this](Pane *v){
        if(!panes.contains(v))return;
        if(v->view->hasFocus() && !v->internal)active=v;
        if(v==active||v==panes.last())updateStatus();
    };
    p->menu=[this](Pane *v,QPoint pt){if(panes.contains(v))context(v,pt);};
    p->headClick=[this](Pane *v){go(v->url);};
    p->quick=[this]{quickLook();};
    p->sortBy=[this](int k){sortFiles(k);};
    p->key=[this](Pane *v,QKeyEvent *e){
        if(!panes.contains(v))return false;
        if(e->modifiers()!=Qt::NoModifier)return false;
        int k=e->key();
        if(k==Qt::Key_Space||k==Qt::Key_Return||k==Qt::Key_Enter){
            active=v;
            if(!e->isAutoRepeat()){
                if(k==Qt::Key_Space)quickLook();else openSelected();
            }
            return true;
        }
        if(mode()==Columns&&(k==Qt::Key_Right||k==Qt::Key_Left)){
            auto i=panes.indexOf(v);
            if(k==Qt::Key_Left){
                if(i>0){
                    auto *prev=panes[i-1];prev->view->setFocus();choose(prev);
                }else if(parentOf(v->url).isValid()){
                    auto here=v->url;go(parentOf(here));revealItem(here);
                }
            }else{
                active=v;
                if(v->selected().isEmpty()){v->selectFirst();return true;}
                auto f=v->selected().first();
                if(f.isDir()){
                    if(i+1>=panes.size()||panes[i+1]->url!=clean(target(f)))choose(v);
                    if(panes.last()!=v){
                        active=panes.last();active->view->setFocus();active->selectFirst();
                    }
                }
            }
            return true;
        }
        return false;
    };
    p->spring=[this](Pane *v,const QModelIndex &i){
        if(!panes.contains(v))return;
        if(mode()==Columns){
            v->select(i);
            choose(v,true);
            return;
        }
        // Reuse the native drop target. Rebuilding the window mid-drag can
        // invalidate the source and lose the next move or drop on Wayland.
        auto next=clean(target(asFile(i)));
        stopEditing();
        remember(next);
        v->url=next;
        v->wanted.clear();
        v->busy=true;
        v->error.clear();
        v->view->setAccessibleName(titleOf(next));
        v->load();
        refreshHeader();
    };
    p->dropFiles=[this](QDropEvent *e,const QUrl &dest){KJobWidgets::setWindow(KIO::drop(e,dest),this);};
    p->load();
    return p;
}
void revealItem(QUrl file){
    if(!panes.empty()){active=panes.last();active->highlight(file,true);updateStatus();}
}
void stopEditing(){
    address->hide();caption->show();
    if(!filter->text().isEmpty())filter->clear();
}
void rebuild(QUrl reveal={}){
    stopEditing();
    active=nullptr;truncateAfter(-1);
    QList<QUrl> chain{dir()};
    if(mode()==Columns&&dir().isLocalFile()){
        while(chain.size()<prefs.count && chain.first()!=local(QDir::homePath())){
            auto ancestor=parentOf(chain.first());
            if(!ancestor.isValid())break;
            chain.prepend(ancestor);
        }
    }
    for(int i=0;i<chain.size();++i){
        auto *p=appendPane(chain[i]);
        if(i+1<chain.size())p->highlight(chain[i+1]);
    }
    active=panes.last();
    if(mode()!=Columns&&mode()!=Gallery&&prefs.preview)appendPreview();
    if(reveal.isValid())active->highlight(reveal,mode()==Columns&&reveal.isLocalFile()&&QFileInfo(reveal.toLocalFile()).isFile());
    fitPanes();refreshHeader();active->view->setFocus();
}
void remember(QUrl u){
    if(u==dir())return;
    tab().past<<dir();if(tab().past.size()>150)tab().past.removeFirst();
    tab().future.clear();tab().url=u;
}
void choose(Pane *p,bool spring=false){
    active=p;auto items=p->selected();
    if(p->mode!=Columns){updateStatus();return;}
    auto i=panes.indexOf(p); if(i<0)return;
    bool folder=items.size()==1&&items.first().isDir();
    QUrl next=folder?clean(target(items.first())):p->url;
    if(folder&&next==dir()&&i+1<panes.size()&&panes[i+1]->url==next){
        updateStatus();return;
    }
    if(filter->text().size() && (folder||p!=panes.last()))stopEditing();
    active=p;remember(next);
    if(folder&&!spring&&preferred(next,Columns)!=Columns){
        tab().mode=preferred(next,Columns);rebuild();return;
    }
    truncateAfter(i);
    if(folder)appendPane(next);
    if(items.size()==1&&(!folder||panes.size()+1==prefs.count)){
        appendPreview();preview->showEntry(items.first());
    }
    fitPanes();refreshHeader();
}
void go(QUrl u){
    if(!u.isValid())return;
    u=clean(u);
    auto old=dir();
    remember(u);tab().mode=preferred(u,mode());
    rebuild(parentOf(old)==u?old:QUrl{});
}
void history(bool next){
    auto &src=next?tab().future:tab().past;
    auto &dst=next?tab().past:tab().future;
    if(src.empty())return;
    auto old=dir();dst<<old;
    tab().url=src.takeLast();tab().mode=preferred(dir(),mode());
    rebuild(parentOf(old)==dir()?old:QUrl{});
}
void changeView(Mode m){
    auto items=selection();QUrl reveal;
    if(items.size()==1&&active->url==dir())reveal=items.first().url();
    if(prefs.perFolder)cfg.setValue("views/"+keyFor(dir()),int(m));
    else initialMode=m;
    tab().mode=m;rebuild(reveal);
}
void addTab(QUrl u){
    u=clean(u);
    tabs.append(Location{u,preferred(u,mode()),{},{}});
    tabbar->addTab(titleOf(u));tabbar->show();
    tabbar->setCurrentIndex(tabs.size()-1);
}
void closeTab(int index){
    if(index<0||index>=tabs.size())return;
    if(tabs.size()==1){close();return;}
    const bool closingCurrent=index==current;
    tabs.removeAt(index);
    {QSignalBlocker guard(tabbar);tabbar->removeTab(index);current=tabbar->currentIndex();}
    tabbar->setVisible(tabs.size()>1);
    if(closingCurrent)rebuild();
}
void configure(){for(auto *p:std::as_const(panes))p->configure();}
void adjustZoom(int factor){zoom->setValue(zoom->value()+factor*(mode()==Columns||mode()==Details?2:10));}
void sortFiles(int i){
    if(i<0||i>3)return;
    prefs.desc=prefs.sort==i?!prefs.desc:false;
    prefs.sort=i;configure();
}
void toggleHidden(){prefs.hidden=!prefs.hidden;rebuild();}
void togglePreview(){prefs.preview=!prefs.preview;changeView(mode());}
