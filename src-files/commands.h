// SPDX-License-Identifier: GPL-3.0-only
// Browser actions. Included inside Browser.
void quickLook(){
    QStringList paths;
    for(const auto &u:urls())if(u.isLocalFile())paths<<u.toLocalFile();
    if(paths.isEmpty())return;
    auto exe=QStandardPaths::findExecutable("mothership-quicklook");
    if(exe.isEmpty())exe=QDir::homePath()+"/.local/share/dolphin/quicklook/quicklook";
    if(!QProcess::startDetached(exe,paths))QMessageBox::information(this,"Quick Look","Install the Mothership Quick Look viewer to use Spacebar previews.");
}
void openSelected(){
    auto all=selection();if(all.isEmpty())return;
    auto f=all.first();auto u=target(f);
    if(f.isDir()){go(u);return;}
    auto *job=new KIO::OpenUrlJob(u);
    job->setUiDelegate(KIO::createDefaultJobUiDelegate(KJobUiDelegate::AutoHandlingEnabled,this));
    job->setRunExecutables(false);job->start();
}
void info(){
    auto all=selection();
    if(all.isEmpty())KPropertiesDialog::showDialog(dir(),this);
    else KPropertiesDialog::showDialog(all,this);
}
bool localSelection(){
    const auto all=selection();
    if(all.isEmpty())return false;
    for(const auto &f:all)if(!f.url().isLocalFile())return false;
    return true;
}
void renameSelected(){
    if(!localSelection())return;
    auto *dialog=new KIO::RenameFileDialog(selection(),this);
    dialog->setAttribute(Qt::WA_DeleteOnClose);dialog->show();
}
void trashSelected(){
    if(!localSelection())return;
    using Ask=KIO::AskUserActionInterface;
    auto *job=new KIO::DeleteOrTrashJob(urls(),Ask::Trash,Ask::ForceConfirmation,this);
    job->start();
}
void copyFiles(bool cut){
    auto list=urls();if(list.isEmpty()||(cut&&!localSelection()))return;
    auto *mime=new QMimeData;
    mime->setUrls(list);mime->setData("application/x-kde-cutselection",cut?"1":"0");
    QApplication::clipboard()->setMimeData(mime);
}
void paste(QUrl dest){
    auto *mime=QApplication::clipboard()->mimeData();
    if(!dest.isLocalFile()||!mime||!mime->hasUrls())return;
    auto *job=KIO::paste(mime,dest);
    KJobWidgets::setWindow(job,this);
    if(mime->data("application/x-kde-cutselection")=="1"){
        QPointer<const QMimeData> guard(mime);
        connect(job,&KJob::result,this,[guard](KJob *j){
            if(!j->error()&&guard&&guard==QApplication::clipboard()->mimeData())QApplication::clipboard()->clear();
        });
    }
}
void mkdirHere(QUrl dest){
    if(!dest.isLocalFile())return;
    bool ok=false;
    auto name=QInputDialog::getText(this,"New Folder","Folder name",QLineEdit::Normal,"Untitled Folder",&ok);
    if(!ok)return;
    if(name.trimmed().isEmpty()||name=="."||name==".."||name.contains('/')){
        QMessageBox::information(this,"New Folder","Choose a folder name without a slash.");return;
    }
    auto u=local(QDir(dest.toLocalFile()).filePath(name));
    auto *job=KIO::mkdir(u);
    KJobWidgets::setWindow(job,this);
    KIO::FileUndoManager::self()->recordJob(KIO::FileUndoManager::Mkdir,{},u,job);
}
void context(Pane *p,QPoint pt,bool toolbar=false){
    if(!p)return;
    active=p;auto items=selection();updateStatus();
    QMenu m;
    auto dest=toolbar?dir():p->url;
    if(!items.empty()){
        auto f=items.first();auto u=target(f);
        m.addAction("Open",[this]{openSelected();});
        if(f.isDir())m.addAction("Open in New Tab",[this,u]{addTab(u);});
        if(u.isLocalFile())m.addAction("Quick Look",[this]{quickLook();});
        if(f.url().scheme()=="trash")m.addAction("Restore",[this]{KJobWidgets::setWindow(KIO::restoreFromTrash(urls()),this);});
        m.addSeparator();
        m.addAction("Copy",[this]{copyFiles(false);});
        if(localSelection())m.addAction("Cut",[this]{copyFiles(true);});
        m.addAction("Copy Location",[this]{
            QStringList s;for(auto u:urls())s<<pathText(u);
            QApplication::clipboard()->setText(s.join('\n'));
        });
        if(localSelection())m.addAction("Rename…",[this]{renameSelected();});
    }
    if(dest.isLocalFile()){
        auto *mime=QApplication::clipboard()->mimeData();
        m.addAction("Paste Here",[this,dest]{paste(dest);})->setEnabled(mime&&mime->hasUrls());
        m.addAction("New Folder…",[this,dest]{mkdirHere(dest);});
    }
    m.addSeparator();
    auto folder=items.size()==1&&items.first().isDir()?clean(target(items.first())):dest;
    if(folder.isLocalFile()){
        m.addAction(pins.contains(folder.toString())?"Remove from Favorites":"Add Folder to Favorites",[this,folder]{pin(folder);});
        if(!QStandardPaths::findExecutable("dolphin").isEmpty())m.addAction("Open Folder in Dolphin",[folder]{
            QProcess::startDetached("dolphin",{folder.toLocalFile()});
        });
    }
    m.addAction("Get Info",[this]{info();});
    if(localSelection()){m.addSeparator();m.addAction("Move to Trash…",[this]{trashSelected();});}
    m.exec(pt);
}
void sortMenu(QWidget *btn){
    QMenu m;m.addSection("Sort by");
    for(int i=0;i<sortTitles.size();++i){
        auto *a=m.addAction(sortTitles[i],[this,i]{if(prefs.sort!=i)sortFiles(i);});
        a->setCheckable(true);a->setChecked(i==prefs.sort);
    }
    m.addSeparator();
    auto *r=m.addAction("Descending",[this]{prefs.desc=!prefs.desc;configure();});
    r->setCheckable(true);r->setChecked(prefs.desc);
    auto *d=m.addAction("Folders First",[this]{prefs.foldersFirst=!prefs.foldersFirst;configure();});
    d->setCheckable(true);d->setChecked(prefs.foldersFirst);
    m.exec(below(btn));
}
void resetView(){
    prefs=Preferences{};
    prefs.colors=edge.colors;
    cfg.remove("views");sideWidth=198;previewWidth=305;
    rail->show();showRail->hide();frame->setSizes({sideWidth,width()-sideWidth});
    changeView(Columns);
}
void viewOptions(QWidget *btn=nullptr){
    QMenu m;
    auto check=[](QMenu *menu,QString text,bool on,std::function<void()> run){
        auto *a=menu->addAction(text,run);a->setCheckable(true);a->setChecked(on);return a;
    };
    m.addSection("View options");
    auto *cols=m.addMenu(QString("Visible Columns   %1").arg(prefs.count));
    for(int i=2;i<=5;++i)check(cols,QString::number(i),prefs.count==i,[this,i]{
        prefs.count=i;prefs.panes.clear();changeView(Columns);
    });
    auto *font=m.addMenu(QString("Text Size   %1 px").arg(prefs.font));
    for(int i:{12,13,14,15,16,18,20})check(font,QString("%1 px").arg(i),prefs.font==i,[this,i]{prefs.font=i;configure();});
    check(&m,"Show Sidebar",prefs.sidebar,[this]{toggleSidebar();});
    check(&m,"Preview in Icons and List",prefs.preview,[this]{togglePreview();});
    check(&m,"Show Thumbnails",prefs.thumbnails,[this]{prefs.thumbnails=!prefs.thumbnails;configure();});
    check(&m,"Show Hidden Files",prefs.hidden,[this]{toggleHidden();});
    check(&m,"Remember View per Folder",prefs.perFolder,[this]{
        prefs.perFolder=!prefs.perFolder;
        if(prefs.perFolder)cfg.setValue("views/"+keyFor(dir()),int(mode()));else initialMode=mode();
    });
    m.addSeparator();
    m.addAction("Reset View Settings",[this]{resetView();});
    m.exec(btn?below(btn):mapToGlobal(QPoint(width()/2,54)));
}
// A global menu can trigger an action without a key event in the editor.
QLineEdit *activeEditor() const {return qobject_cast<QLineEdit*>(focusWidget());}
void makeMenus(){
    auto *file=menuBar()->addMenu("&File"),*edit=menuBar()->addMenu("&Edit");
    auto *view=menuBar()->addMenu("&View"),*nav=menuBar()->addMenu("&Go");
    auto action=[this](QMenu *menu,QString text,QString shortcut,std::function<void()> call){
        auto *a=menu->addAction(text,this,call);
        a->setShortcut(QKeySequence(shortcut));addAction(a);return a;
    };
    action(file,"New Window","Ctrl+N",[this]{auto *w=new Browser(dir());w->show();});
    action(file,"New Tab","Ctrl+T",[this]{addTab(dir());});
    action(file,"New Folder…","Ctrl+Shift+N",[this]{mkdirHere(dir());});
    file->addSeparator();
    action(file,"Open","Ctrl+O",[this]{openSelected();});
    action(file,"Quick Look","Ctrl+Y",[this]{quickLook();});
    action(file,"Get Info","Ctrl+I",[this]{info();});
    action(file,"Rename…","F2",[this]{renameSelected();});
    action(file,"Move to Trash…","Del",[this]{if(!activeEditor())trashSelected();});
    file->addSeparator();
    action(file,"Close Tab","Ctrl+W",[this]{closeTab(current);});
    action(file,"Quit","Ctrl+Q",[]{QApplication::closeAllWindows();});
    auto *undo=action(edit,"Undo File Operation","Ctrl+Z",[]{KIO::FileUndoManager::self()->undo();});
    auto *manager=KIO::FileUndoManager::self();
    undo->setEnabled(manager->isUndoAvailable());
    connect(manager,&KIO::FileUndoManager::undoAvailable,undo,&QAction::setEnabled);
    edit->addSeparator();
    action(edit,"Cut","Ctrl+X",[this]{if(auto *e=activeEditor())e->cut();else copyFiles(true);});
    action(edit,"Copy","Ctrl+C",[this]{if(auto *e=activeEditor())e->copy();else copyFiles(false);});
    action(edit,"Paste","Ctrl+V",[this]{if(auto *e=activeEditor())e->paste();else paste(dir());});
    action(edit,"Select All","Ctrl+A",[this]{if(auto *e=activeEditor())e->selectAll();else if(active)active->view->selectAll();});
    action(edit,"Filter Folder","Ctrl+F",[this]{filter->setFocus();filter->selectAll();});
    for(int i=0;i<4;++i)action(view,modeTitles[i],QString("Ctrl+%1").arg(i+1),[this,i]{changeView(Mode(i));});
    view->addSeparator();
    action(view,"View Options…","Ctrl+J",[this]{viewOptions();});
    action(view,"Toggle Sidebar","Ctrl+B",[this]{toggleSidebar();});
    action(view,"Toggle Preview in Icons and List","Ctrl+Shift+P",[this]{togglePreview();});
    action(view,"Toggle Hidden Files","Ctrl+H",[this]{toggleHidden();})->setShortcuts({QKeySequence("Ctrl+H"),QKeySequence("Ctrl+Shift+.")});
    action(view,"Zoom In","Ctrl++",[this]{adjustZoom(1);})->setShortcuts({QKeySequence("Ctrl++"),QKeySequence("Ctrl+=")});
    action(view,"Zoom Out","Ctrl+-",[this]{adjustZoom(-1);});
    action(view,"Actual Size","Ctrl+0",[this]{zoom->setValue(Preferences{}.zoom(mode()));});
    action(view,"Refresh","F5",[this]{populate();rebuild();});
    action(nav,"Back","Alt+Left",[this]{history(false);});
    action(nav,"Forward","Alt+Right",[this]{history(true);});
    action(nav,"Enclosing Folder","Alt+Up",[this]{go(parentOf(dir()));});
    action(nav,"Home","Alt+Home",[this]{go(local(QDir::homePath()));});
    action(nav,"Go to Folder…","Ctrl+L",[this]{
        showLocation();
    });
    action(nav,"Next Tab","Ctrl+Tab",[this]{tabbar->setCurrentIndex((current+1)%tabs.size());});
    action(nav,"Previous Tab","Ctrl+Shift+Tab",[this]{tabbar->setCurrentIndex((current+tabs.size()-1)%tabs.size());});
    action(nav,"Cancel Filter or Location","Esc",[this]{
        stopEditing();if(active)active->view->setFocus();
    });
}
