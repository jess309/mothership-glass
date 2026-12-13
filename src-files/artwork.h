// SPDX-License-Identifier: GPL-3.0-only
#pragma once

struct Rendered { QImage image; QString text; QString extra; };
static bool hasArtwork(const QString &name) {
    static const QSet<QString> kinds={"png","jpg","jpeg","jxl","bmp","gif","webp","tiff","tif","heif","heic","avif","ico","pdf","svg","svgz","jp2"};
    return kinds.contains(QFileInfo(name).suffix().toLower());
}
static Rendered renderFile(const QString &path,int edge,bool textAllowed) {
    Rendered result;
    QFileInfo info(path);
    if(!info.isFile() || !info.isReadable())return result;
    if(info.suffix().toLower()=="pdf"){
        QPdfDocument pdf;
        if(pdf.load(path)==QPdfDocument::Error::None && pdf.pageCount()>0) {
            auto size=pdf.pagePointSize(0).scaled(edge,edge,Qt::KeepAspectRatio).toSize();
            if(size.isValid()) result.image=pdf.render(0,size);
            result.extra=QString("%1 page%2").arg(pdf.pageCount()).arg(pdf.pageCount()==1?"":"s");
        }
    } else if(hasArtwork(path)){
        QImageReader reader(path);reader.setAutoTransform(true);
        auto s=reader.size();
        if(s.isValid()){
            result.extra=QString("%1 × %2").arg(s.width()).arg(s.height());
            if(s.width()>edge||s.height()>edge)reader.setScaledSize(s.scaled(edge,edge,Qt::KeepAspectRatio));
        }
        result.image=reader.read();
    } else if(textAllowed) {
        QFile f(path);
        if(f.open(QIODevice::ReadOnly)){
            auto raw=f.read(32768);
            if(!raw.contains('\0') && raw.isValidUtf8()) result.text=QString::fromUtf8(raw.left(16384));
        }
    }
    return result;
}

// All decoding runs outside the UI thread. Limit queued thumbnail work when scrolling.
class ThumbCache : public QObject {
    QCache<QString,QPixmap> pixmaps{48*1024};
    QSet<QString> loading;
    QThreadPool pool;
public:
    ThumbCache(){pool.setMaxThreadCount(3);}
    QPixmap get(const KFileItem &f,QWidget *repaint){
        if(!f.isLocalFile() || f.isDir() || !hasArtwork(f.name()) || f.size()>128ull*1024*1024) return {};
        QString path=f.url().toLocalFile();
        auto key=path+"|"+QString::number(f.time(KFileItem::ModificationTime).toMSecsSinceEpoch())+"|"+QString::number(f.size());
        if(auto *pm=pixmaps.object(key))return *pm;
        if(!loading.contains(key)&&loading.size()<20) {
            loading.insert(key);
            auto *w=new QFutureWatcher<Rendered>(this);
            connect(w,&QFutureWatcher<Rendered>::finished,this,[this,key,w]{
                auto *pm=new QPixmap(QPixmap::fromImage(w->result().image));
                pixmaps.insert(key,pm,1+int(pm->width()*pm->height()/256));
                loading.remove(key);w->deleteLater();
                for(const auto &v:std::as_const(views)) if(v && v->isVisible())v->update();
            });
            w->setFuture(QtConcurrent::run(&pool,[path]{return renderFile(path,256,false);}));
        }
        if(!views.contains(repaint))views.append(repaint);
        return {};
    }
    QList<QPointer<QWidget>> views;
    void forget(QWidget *w){views.removeAll(w);views.removeAll(nullptr);}
};
static ThumbCache *thumbs(){
    static auto *tc=new ThumbCache;
    return tc;
}
struct Preferences {
    FileColors colors;
    int icon=80, list=22, col=24, gallery=84, font=14, count=3;
    bool foldersFirst=true, thumbnails=true, preview=false, hidden=false, sidebar=true, perFolder=false;
    int sort=0;
    bool desc=false;
    QList<int> widths{260,136,185,120};
    QList<int> panes;
    int fields=14;
    int &zoom(Mode mode) {
        switch(mode){case Icons:return icon;case Details:return list;case Columns:return col;case Gallery:return gallery;}
        return icon;
    }
    static int low(Mode m){return m==Columns||m==Details?16:40;}
    static int high(Mode m){return m==Columns||m==Details?42:160;}
};
static KFileItem asFile(const QModelIndex &index) {
    return index.siblingAtColumn(0).data(KDirModel::FileItemRole).value<KFileItem>();
}
class Delegate : public QStyledItemDelegate {
    Mode mode;
    Preferences &prefs;
    QWidget *viewport;
public:
    Delegate(Mode m,Preferences &pr,QWidget *v):QStyledItemDelegate(v),mode(m),prefs(pr),viewport(v){}
    ~Delegate() override {thumbs()->forget(viewport);}
    QSize sizeHint(const QStyleOptionViewItem &,const QModelIndex &) const override {
        int n=prefs.zoom(mode);
        if(mode==Icons)return {qMax(112,n+42),n+prefs.font*3+23};
        if(mode==Gallery)return {n+22,n+18};
        return {90,qMax(n+9,prefs.font+12)};
    }
    void paint(QPainter *p,const QStyleOptionViewItem &op,const QModelIndex &idx) const override {
        p->save();p->setRenderHint(QPainter::Antialiasing);
        const bool selected=op.state & QStyle::State_Selected;
        const bool hover=op.state & QStyle::State_MouseOver;
        const bool focused=op.state & QStyle::State_Active;
        auto f=asFile(idx);
        auto rect=op.rect;int n=prefs.zoom(mode);
        bool grid=mode==Icons||mode==Gallery;
        auto bg=rect.adjusted(4,1,-4,-1);
        if(mode==Details){bg=rect; bg.adjust(0,1,0,-1);}
        if(grid)bg=rect.adjusted(3,3,-3,-3);
        p->setClipRect(rect);
        const auto &ink=prefs.colors;
        const bool reverse=selected&&(focused||!ink.light);
        QColor text=ink.light?QColor("#172438"):QColor(238,243,252);
        QColor secondary=ink.light?QColor("#475b74"):QColor(166,182,204);
        if(selected || hover || (mode==Details && idx.row()%2)){
            auto color=selected?ink.selection(focused):hover?ink.hover():ink.alternate();
            p->setPen(Qt::NoPen);p->setBrush(color);
            if(mode==Details)p->drawRect(bg);else p->drawRoundedRect(bg,grid?10:6,grid?10:6);
            if(reverse)text=secondary=Qt::white;
        }
        auto font=op.font;font.setPixelSize(prefs.font);font.setWeight(QFont::Normal);
        p->setFont(font);
        if(idx.column()!=0){
            auto t=idx.column()==KDirModel::Size?(f.isDir()?QString("—"):bytes(f.size())):
                   idx.column()==KDirModel::ModifiedTime?modified(f):idx.data().toString();
            p->setPen(secondary);
            auto r=rect.adjusted(9,0,-9,0);
            p->drawText(r, Qt::AlignVCenter|Qt::AlignLeft,p->fontMetrics().elidedText(t,Qt::ElideRight,r.width()));
            p->restore();return;
        }
        int y=mode==Icons?bg.top()+7:bg.center().y()-n/2+1;
        QRect ir(grid?bg.center().x()-n/2:bg.x()+8,y,n,n);
        QPixmap img;
        if(prefs.thumbnails && (grid||n>=22))img=thumbs()->get(f,viewport);
        if(!img.isNull()){
            auto s=img.size().scaled(ir.size(),Qt::KeepAspectRatio);
            QRect dest(QPoint(),s);dest.moveCenter(ir.center());
            p->setRenderHint(QPainter::SmoothPixmapTransform);
            QPainterPath clip;clip.addRoundedRect(dest,4,4);p->save();p->setClipPath(clip,Qt::IntersectClip);
            p->drawPixmap(dest,img);p->restore();
        }else{
            auto ic=qvariant_cast<QIcon>(idx.data(Qt::DecorationRole));
            if(ic.isNull()) ic=fileIcon(f);
            // Small theme icons are often monochrome. Downsample the full color variant.
            if(n<40 && !ic.isNull()){
                p->setRenderHint(QPainter::SmoothPixmapTransform);
                p->drawPixmap(ir,ic.pixmap(64,64));
            }else ic.paint(p,ir);
        }
        QString name=f.text();
        if(name.isEmpty())name=idx.data().toString();
        p->setPen(text);
        if(mode==Columns && f.isDir()){
            glyph("right",reverse?"#ffffff":ink.light?"#667a94":"#95a5bd").paint(p,QRect(bg.right()-19,rect.center().y()-6,13,13));
        }
        if(mode==Icons){
            QRect tr=bg.adjusted(4,n+11,-4,-2);
            auto fm=p->fontMetrics();QString t=name;
            if(fm.horizontalAdvance(name)>tr.width()){
                int cut=1;
                while(cut<t.size() && fm.horizontalAdvance(QStringView(t).left(cut+1).toString())<=tr.width())++cut;
                while(cut>1 && cut<t.size() && t[cut].isLowSurrogate())--cut;
                t=t.left(cut)+"\n"+fm.elidedText(t.mid(cut),Qt::ElideMiddle,tr.width());
            }
            p->drawText(tr,Qt::AlignTop|Qt::AlignHCenter,t);
        } else if(mode!=Gallery){
            auto trect=bg.adjusted(n+16,0,mode==Columns&&f.isDir()?-22:-7,0);
            p->drawText(trect,Qt::AlignVCenter|Qt::AlignLeft,p->fontMetrics().elidedText(name,Qt::ElideMiddle,trect.width()));
        }
        p->restore();
    }
};

class ImageArea : public QWidget {
public:
    QImage image;
    QIcon icon;
    explicit ImageArea(QWidget *parent=nullptr):QWidget(parent){setMinimumSize(60,60);}
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);p.setRenderHint(QPainter::SmoothPixmapTransform);
        auto area=rect().adjusted(8,8,-8,-8);
        if(image.isNull()){
            int d=qMin(146,qMin(area.height(),area.width()));
            QRect r(0,0,d,d);r.moveCenter(area.center());icon.paint(&p,r);
        } else {
            auto sz=image.size().scaled(area.size(),Qt::KeepAspectRatio);
            QRect r(QPoint(),sz);r.moveCenter(area.center());
            p.drawImage(r,image);
        }
    }
};
class Preview : public QWidget {
    ImageArea *art=new ImageArea;
    QStackedWidget *stack=new QStackedWidget;
    QPlainTextEdit *text=new QPlainTextEdit;
    QLabel *title=label("","previewName"), *meta=label("","muted"),*date=label("","muted");
    quint64 serial=0;
public:
    QToolButton *quick;
    Preview(bool gallery,const FileColors &ink,std::function<void()> action) {
        setObjectName("previewPane");setMinimumWidth(154);
        auto *l=new QVBoxLayout(this);margins(l,14,6);
        text->setReadOnly(true);text->setFrameStyle(QFrame::NoFrame);
        text->setFont(QFontDatabase::systemFont(QFontDatabase::FixedFont));
        text->setFocusPolicy(Qt::NoFocus);
        stack->addWidget(art);stack->addWidget(text);l->addWidget(stack,1);
        for(auto *b:{title,meta,date}){
            b->setAlignment(Qt::AlignCenter); b->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Preferred);
            l->addWidget(b);
        }
        quick=tool("eye","Quick Look (Space)",action);
        quick->setIcon(glyph("eye",ink.tool()));
        quick->setText("Quick Look");quick->setToolButtonStyle(Qt::ToolButtonTextBesideIcon);
        quick->setFixedSize(128,31);quick->setObjectName("pill");
        if(!gallery)l->addWidget(quick,0,Qt::AlignHCenter);else {quick->setParent(this);quick->hide();}
    }
    void showEntry(const KFileItem &f) {
        auto token=++serial;
        stack->setCurrentWidget(art);art->image={};
        art->icon=f.isNull()?glyph("eye","#60708b"):fileIcon(f);
        art->update();text->clear();quick->setEnabled(!f.isNull() && target(f).isLocalFile());
        QString n=f.isNull()?"Select an item":f.text();
        title->setToolTip(n);title->setText(n);
        QString desc;
        if(!f.isNull())desc=f.isDir()?"Folder":bytes(f.size())+"   ·   "+f.mimeComment();
        meta->setText(desc);date->setText(f.isNull()?"":modified(f));
        if(f.isNull()||f.isDir()||!target(f).isLocalFile()||f.size()>256ull*1024*1024)return;
        auto path=target(f).toLocalFile();
        auto *w=new QFutureWatcher<Rendered>(this);
        connect(w,&QFutureWatcher<Rendered>::finished,this,[=,this]{
            w->deleteLater();if(token!=serial)return;
            auto r=w->result();
            if(!r.image.isNull()){art->image=r.image;art->update();}
            else if(!r.text.isEmpty()){text->setPlainText(r.text);stack->setCurrentWidget(text);}
            if(!r.extra.isEmpty())meta->setText(r.extra+"   ·   "+bytes(f.size()));
        });
        w->setFuture(QtConcurrent::run([path]{return renderFile(path,1440,true);}));
    }
};
