// SPDX-License-Identifier: GPL-3.0-only
#include <QtWidgets>
#include <QPdfDocument>
#include <QPdfView>
#include <QMediaPlayer>
#include <QVideoWidget>
#include <QAudioOutput>
#include <archive.h>
#include <archive_entry.h>
#include <memory>

static QString sizeText(qint64 n) {
    return QLocale().formattedDataSize(n, 1, QLocale::DataSizeSIFormat);
}

class Picture : public QWidget {
public:
    QImage image;
    explicit Picture(QImage i) : image(std::move(i)) { setMinimumSize(1,1); }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::SmoothPixmapTransform);
        QSizeF s=image.size();
        s.scale(size().boundedTo(image.size()), Qt::KeepAspectRatio);
        p.drawImage(QRectF((width()-s.width())/2,(height()-s.height())/2,s.width(),s.height()),image);
    }
};

// Read only text runs, never extract, run macros, or follow links.
static QString documentText(const QByteArray &data) {
    QXmlStreamReader xml(data);
    xml.setEntityExpansionLimit(512);
    QString out;
    while (!xml.atEnd() && out.size() < 400000) {
        xml.readNext();
        if (xml.isDTD()) return {};
        if (xml.isCharacters() && !xml.isWhitespace()) out += xml.text();
        if (xml.isEndElement()) {
            const auto n=xml.name();
            if (n==u"p" || n==u"h" || n==u"tr" || n==u"br" || n==u"si") out+="\n";
            if (n==u"tab" || n==u"tc") out+="\t";
        }
    }
    return out.trimmed();
}

static QString archiveText(const QString &path, QString &info) {
    std::unique_ptr<archive,decltype(&archive_read_free)> a(archive_read_new(),archive_read_free);
    archive_read_support_format_zip(a.get());
    archive_read_support_format_tar(a.get());
    archive_read_support_format_7zip(a.get());
    archive_read_support_filter_gzip(a.get());
    archive_read_support_filter_xz(a.get());
    archive_read_support_filter_bzip2(a.get());
    archive_read_support_filter_zstd(a.get());
    if (archive_read_open_filename(a.get(),QFile::encodeName(path),65536)!=ARCHIVE_OK) return {};
    archive_entry *entry=nullptr;
    QStringList files;
    QMap<int,QString> slides;
    QElapsedTimer timer; timer.start();
    int budget=6000000;
    while (files.size()<1500 && timer.elapsed()<900 && archive_read_next_header(a.get(),&entry)==ARCHIVE_OK) {
        const QString name=QString::fromUtf8(archive_entry_pathname(entry)).left(500);
        files.append(name);
        const bool slide=name.startsWith("ppt/slides/slide") && name.endsWith(".xml");
        if (name!="word/document.xml" && name!="content.xml" && name!="xl/sharedStrings.xml" && !slide) continue;
        qint64 len=archive_entry_size(entry);
        if (len<1 || len>budget) continue;
        budget-=int(len);
        QByteArray buf(len,Qt::Uninitialized);
        if (archive_read_data(a.get(),buf.data(),len)!=len) continue;
        const auto text=documentText(buf);
        if (text.isEmpty()) continue;
        if (slide) {
            int n=QFileInfo(name).baseName().mid(5).toInt();
            slides[n]=QString("Slide %1\n\n").arg(n)+text;
        } else {
            info=name=="xl/sharedStrings.xml" ? "Spreadsheet text" : "Document text";
            return text;
        }
    }
    if (!slides.isEmpty()) { info="Slide text"; return slides.values().join("\n\n\n"); }
    info="Archive contents";
    return files.join('\n');
}

class Look : public QWidget {
    QStringList paths;
    int index=0;
    bool browse;
    QVBoxLayout *body;
    QLabel *details;
    QWidget *view=nullptr;
    QMediaPlayer *player=nullptr;

    static QLabel *label(QString s) {
        auto *l=new QLabel;
        l->setTextFormat(Qt::PlainText); l->setText(s);
        l->setAlignment(Qt::AlignCenter);
        return l;
    }
    static QToolButton *button(QString name, QString tip, QStyle::StandardPixmap fallback) {
        auto *b=new QToolButton;
        b->setAutoRaise(true);
        b->setIcon(QIcon::fromTheme(name,qApp->style()->standardIcon(fallback)));
        b->setToolTip(tip);
        b->setFocusPolicy(Qt::NoFocus);
        b->setIconSize(QSize(19,19));
        return b;
    }
    QWidget *plain(QString text, bool mono) {
        auto *v=new QPlainTextEdit;
        v->setReadOnly(true);
        v->setFrameShape(QFrame::NoFrame);
        v->setFont(mono ? QFontDatabase::systemFont(QFontDatabase::FixedFont) : font());
        v->document()->setDocumentMargin(24);
        v->setPlainText(text);
        return v;
    }
    QWidget *summary(const QFileInfo &f, QString caption) {
        auto *v=new QWidget; auto *layout=new QVBoxLayout(v);
        auto *icon=label({});
        icon->setPixmap(QFileIconProvider().icon(f).pixmap(112,112));
        layout->addStretch();
        layout->addWidget(icon);
        auto *name=label(fontMetrics().elidedText(f.fileName(),Qt::ElideMiddle,430));
        QFont title=font(); title.setPointSizeF(title.pointSizeF()+3); title.setBold(true);
        name->setFont(title); layout->addWidget(name);
        layout->addWidget(label(caption));
        layout->addStretch();
        return v;
    }
    QWidget *media(const QFileInfo &f, bool video) {
        auto *v=new QWidget;
        auto *box=new QVBoxLayout(v);
        box->setContentsMargins(0,0,0,0);
        auto *m=new QMediaPlayer(v);
        player=m;
        m->setAudioOutput(new QAudioOutput(m));
        if (video) {
            auto *display=new QVideoWidget;
            m->setVideoOutput(display);
            box->addWidget(display,1);
        } else box->addWidget(summary(f,"Audio"),1);
        auto *controls=new QHBoxLayout;
        controls->setContentsMargins(12,4,12,4);
        auto *play=button("media-playback-start","Play or pause",QStyle::SP_MediaPlay);
        auto *slider=new QSlider(Qt::Horizontal);
        slider->setFocusPolicy(Qt::NoFocus);
        slider->setRange(0,10000);
        auto *time=label("0:00");
        controls->addWidget(play);controls->addWidget(slider,1);controls->addWidget(time);
        box->addLayout(controls);
        connect(play,&QToolButton::clicked,m,[m]{if(m->isPlaying())m->pause();else m->play();});
        connect(m,&QMediaPlayer::playingChanged,play,[play](bool playing){
            play->setIcon(qApp->style()->standardIcon(playing?QStyle::SP_MediaPause:QStyle::SP_MediaPlay));
        });
        connect(m,&QMediaPlayer::positionChanged,v,[=](qint64 pos){
            if(!slider->isSliderDown() && m->duration()>0) slider->setValue(int(10000*pos/m->duration()));
            auto clock=[](qint64 ms){return QString("%1:%2").arg(ms/60000).arg(ms/1000%60,2,10,QChar('0'));};
            time->setText(clock(pos)+" / "+clock(m->duration()));
        });
        connect(slider,&QSlider::sliderMoved,m,[m](int pos){ m->setPosition(pos*m->duration()/10000); });
        connect(m,&QMediaPlayer::errorOccurred,v,[time] {time->setText("Playback unavailable");});
        m->setSource(QUrl::fromLocalFile(f.absoluteFilePath()));
        m->play();
        return v;
    }
    QWidget *preview(const QFileInfo &f,QString &info) {
        const QString path=f.absoluteFilePath();
        if (f.isDir() && f.isReadable()) {
            QStringList names;
            QDirIterator it(path,QDir::AllEntries|QDir::NoDotAndDotDot);
            while (it.hasNext() && names.size()<1000) { it.next();names<<it.fileName()+(it.fileInfo().isDir()?"/":""); }
            names.sort(Qt::CaseInsensitive);
            info=names.size()==1000 ? "First 1,000 items" : QString::number(names.size())+(names.size()==1?" item":" items");
            return names.empty() ? summary(f,"Empty folder") : plain(names.join('\n'),false);
        }
        if (!f.isFile() || !f.isReadable()) return summary(f,"Preview unavailable");
        auto mime=QMimeDatabase().mimeTypeForFile(f);
        const QString type=mime.name();
        info=mime.comment();
        if (type=="application/pdf") {
            auto *v=new QPdfView;
            auto *doc=new QPdfDocument(v);
            if (doc->load(path)!=QPdfDocument::Error::None) {
                delete v; return summary(f,"Locked or unreadable PDF");
            }
            v->setDocument(doc);
            v->setPageMode(QPdfView::PageMode::MultiPage);
            v->setZoomMode(QPdfView::ZoomMode::FitToWidth);
            v->setFrameShape(QFrame::NoFrame);
            info=QString("PDF   ·   %1").arg(doc->pageCount())+(doc->pageCount()==1?" page":" pages");
            return v;
        }
        if (type.startsWith("image/") || type=="application/x-krita") {
            QImageReader r(path);
            r.setAutoTransform(true);
            QSize s=r.size();
            if (s.isValid()) info=QString("%1 × %2").arg(s.width()).arg(s.height());
            if (s.width()>4096||s.height()>4096) r.setScaledSize(s.scaled(4096,4096,Qt::KeepAspectRatio));
            if (r.supportsAnimation() && r.imageCount()>1) {
                auto *p=new Picture(QImage{});
                auto *movie=new QMovie(path,{},p);
                if(s.isValid()) movie->setScaledSize(s.boundedTo(s.scaled(1600,1200,Qt::KeepAspectRatio)));
                connect(movie,&QMovie::frameChanged,p,[p,movie]{p->image=movie->currentImage();p->update();});
                movie->start();
                return p;
            }
            QImage img=r.read();
            if(!img.isNull())return new Picture(img);
        }
        const auto ext=f.suffix().toLower();
        static const QStringList archives={"zip","7z","tgz","tar","gz","bz2","xz","zst","docx","pptx","xlsx","odt","ods","odp","epub"};
        if(archives.contains(ext)) {
            auto text=archiveText(path,info);
            if(!text.isEmpty()) return plain(text,info=="Archive contents");
        }
        static const QStringList playable={"mp4","m4v","mkv","webm","mov","avi","mpg","mpeg","ogv","mp3","wav","flac","m4a","ogg","opus","aac","aif","aiff","wma","wmv","m4b"};
        if(playable.contains(ext) && (type.startsWith("audio/")||type.startsWith("video/")||type=="application/ogg"))
            return media(f,type.startsWith("video/"));
        QFile file(path);
        if(file.open(QIODevice::ReadOnly)) {
            const auto bytes=file.read(512*1024);
            if(bytes.isEmpty())return summary(f,"Empty file");
            if (!bytes.contains('\0') && (mime.inherits("text/plain") || QString::fromUtf8(bytes.left(8192)).count(QChar::ReplacementCharacter)<3)) {
                if(!file.atEnd()) info+="   ·   First 512 KiB";
                return plain(QString::fromUtf8(bytes),!QStringList{"md","txt","markdown"}.contains(ext));
            }
        }
        return summary(f,info);
    }
    void showFile() {
        if (player) { player->stop(); player=nullptr; }
        if (view) {body->removeWidget(view);view->hide();view->deleteLater();}
        QFileInfo f(paths.at(index));
        setWindowTitle(f.fileName().isEmpty()?f.absoluteFilePath():f.fileName());
        QString info;
        view=preview(f,info);
        body->insertWidget(0,view,1);
        if (f.isFile()) info+="   ·   "+sizeText(f.size());
        details->setText(info);
        view->setFocus();
    }
    void step(int delta) {
        if(browse) {
            browse=false;
            QFileInfo f(paths.first());
            QDir d=f.dir();
            auto filter=QDir::Files|QDir::Readable;
            if(f.isHidden())filter|=QDir::Hidden;
            auto names=d.entryList(filter,QDir::Name|QDir::IgnoreCase);
            int pos=names.indexOf(f.fileName());
            if(pos>=0) {
                paths.clear();
                for(const auto &name:names)paths<<d.filePath(name);
                index=pos;
            }
        }
        int n=index+delta;
        if(n>=0 && n<paths.size()) {index=n;showFile();}
    }
public:
    explicit Look(QStringList files) : paths(std::move(files)),browse(paths.size()==1) {
        setWindowIcon(QIcon::fromTheme("document-preview"));
        setMinimumSize(360,240);
        const auto area=QGuiApplication::screenAt(QCursor::pos());
        const auto available=(area?area:screen())->availableGeometry();
        resize(qMin(990,int(available.width()*.73)),qMin(770,int(available.height()*.76)));
        body=new QVBoxLayout(this);body->setContentsMargins(0,0,0,0);body->setSpacing(0);
        auto *bar=new QHBoxLayout;bar->setContentsMargins(12,6,12,6);
        auto *prev=button("go-previous","Previous file (←)",QStyle::SP_ArrowBack);
        auto *next=button("go-next","Next file (→)",QStyle::SP_ArrowForward);
        connect(prev,&QToolButton::clicked,this,[this]{step(-1);});
        connect(next,&QToolButton::clicked,this,[this]{step(1);});
        details=label({});details->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Preferred);
        bar->addWidget(prev);bar->addWidget(next);bar->addWidget(details,1);
        auto *closeButton=button("window-close","Close (Space or Esc)",QStyle::SP_TitleBarCloseButton);
        connect(closeButton,&QToolButton::clicked,this,&QWidget::close);
        bar->addSpacing(24);bar->addWidget(closeButton);
        body->addLayout(bar);
        qApp->installEventFilter(this);
        showFile();
    }
    bool eventFilter(QObject *obj, QEvent *ev) override {
        if(ev->type()==QEvent::KeyPress) {
            auto *key=static_cast<QKeyEvent*>(ev);
            if(key->modifiers()==Qt::NoModifier) {
                switch(key->key()) {
                case Qt::Key_Escape: case Qt::Key_Space:
                    if(!key->isAutoRepeat()) close();
                    return true;
                case Qt::Key_Left: step(-1);return true;
                case Qt::Key_Right: step(1);return true;
                }
            }
        }
        return QWidget::eventFilter(obj,ev);
    }
};
int main(int argc,char **argv) {
    if(argc<2) return 0;
    // Paths are data, even when a file name resembles a Qt command-line option.
    QStringList files;
    for (int i=1;i<argc;++i) {
        const QFileInfo f(QFile::decodeName(argv[i]));
        if (f.isFile() || f.isDir()) files << f.absoluteFilePath();
    }
    if (files.isEmpty()) return 1;
    argc=1;
    argv[1]=nullptr;
    QApplication app(argc,argv);
    app.setApplicationName("Quick Look");
    app.setDesktopFileName("mothership-quicklook");
    QImageReader::setAllocationLimit(256);
    Look window(files);
    window.show();
    return app.exec();
}
