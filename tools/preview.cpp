// SPDX-License-Identifier: GPL-3.0-only
// Isolated desktop illustration. All app names, status and notifications are samples.
#include <KSvg/FrameSvg>
#include <QGuiApplication>
#include <QQuickItem>
#include <QProcess>
#include <QIcon>
#include <QDir>
#include <array>
#include <QPainter>
#include <QPainterPath>
#include <QQuickView>
#include <QQmlContext>
#include <QSvgRenderer>
#include <QFile>
#include <QThread>
#include <webp/mux.h>
#include <webp/encode.h>
#include <cmath>

constexpr int W=1280, H=720, S=2;
QString assets;
using Color = QColor;

QImage layer(int w,int h) {
    QImage img(w*S,h*S,QImage::Format_ARGB32_Premultiplied);
    img.fill(Qt::transparent);
    return img;
}
void setup(QPainter &p) {
    p.scale(S,S);
    p.setRenderHints(QPainter::Antialiasing|QPainter::SmoothPixmapTransform);
    p.setPen(Qt::NoPen);
}
void text(QPainter &p,int x,int y,QString value,int size,int weight,QBrush ink=Qt::white,double tracking=0) {
    QFont font("Noto Sans");
    font.setWeight(QFont::Weight(weight));
    font.setPixelSize(size);
    font.setLetterSpacing(QFont::AbsoluteSpacing,tracking);
    p.setFont(font);
    p.setPen(QPen(ink,1));
    p.drawText(QPointF(x,y),value);
    p.setPen(Qt::NoPen);
}
void box(QPainter &p,double x,double y,double w,double h,double radius,QBrush color) {
    p.setBrush(color);
    p.drawRoundedRect(QRectF(x,y,w,h),radius,radius);
}
QImage frame(QString asset,QString prefix,int w,int h,bool mask=false) {
    KSvg::FrameSvg f;
    f.setImagePath(assets+"/"+asset+".svg");
    f.setElementPrefix(prefix);
    f.setDevicePixelRatio(S);
    f.resizeFrame(QSizeF(w,h));
    QImage img=(mask?f.alphaMask():f.framePixmap()).toImage();
    if(img.isNull()) qFatal("Missing KSvg frame");
    img.setDevicePixelRatio(1);
    return img;
}

// Silk folds with a continuous luminous edge. Keep the title area quiet.
QImage sky(bool day) {
    auto img=layer(W,H);
    auto bell=[](double t){return std::exp(-t*t);};
    for(int y=0;y<H*S;++y) {
        auto row=reinterpret_cast<QRgb*>(img.scanLine(y));
        for(int x=0;x<W*S;++x) {
            double u=double(x)/(W*S),v=double(y)/(H*S);
            double r=9,g=13,b=39;
            auto tint=[&](double strength,double R,double G,double B){
                double a=qBound(0.,strength,1.);
                r+=a*(R-r);g+=a*(G-g);b+=a*(B-b);
            };
            tint(bell(2.5*(u-.88))*bell(1.94*(v-.16)),99,46,159);
            tint(bell(3*(u-.1))*bell(3*(v-.47)),22,43,98);
            for(int i=0;i<4;++i) {
                double t=u-.095*i;
                double edge=.69+.095*i-.85/(1+std::exp(-9*(t-.58)))+.092*std::sin(7*t+.64*i);
                double d=v-edge;
                double a=.5+.5*std::sin(u*5.25-2.1+1.25*i);
                double hot=bell((u-.84)*4);
                double R=20+a*85+116*hot,G=92+100*(1-a)-40*hot,B=231+18*a;
                tint(.65*bell((d+.055)*5),R,G,B);
                tint(.46*bell(d*33),R+62,G+57,255);
                if(d>=0){
                    tint(1,9,16,53);
                    tint(.87*bell(d*7),R,G,B);
                    tint(.65*bell(d*33),R+36,G+60,255);
                }
                tint(.92*bell(d*320),172+81*hot,243-42*a,255);
            }
            tint(.32*bell((v-.99)*7),5,12,48);
            tint(.56*bell((u-.24)*3.3)*bell((v-.42)*3),8,16,43);
            if(day) tint(.69,223+25*v,242-42*u,255);
            row[x]=qRgb(int(r),int(g),int(b));
        }
    }
    return img;
}

// Approximate refraction with a displaced, blurred wallpaper inside the real
// KSvg mask. No window-system state or live compositor is needed for the preview.
QImage glass(const QImage &bg,QString asset,QString prefix,int x,int y,int w,int h) {
    auto img=layer(w+24,h+24);
    auto mask=frame(asset,prefix,w,h,true);
    auto blurred=bg.copy(S*x,S*y,S*w,S*h).scaled(w/7,h/7,Qt::IgnoreAspectRatio,Qt::SmoothTransformation)
        .scaled(w*S,h*S,Qt::IgnoreAspectRatio,Qt::SmoothTransformation);
    for(int j=0;j<S*h;++j) {
        auto row=reinterpret_cast<QRgb*>(img.scanLine(j+12*S))+12*S;
        for(int i=0;i<S*w;++i) {
            double dx=i+.5-S*w*.5,dy=j+.5-S*h*.5;
            double d=std::min(S*w*.5-std::abs(dx),S*h*.5-std::abs(dy))/S;
            double bend=.14*std::exp(-d*.11)+.028;
            int xx=qBound(0,int(i-dx*bend),S*w-1), yy=qBound(0,int(j-dy*bend),S*h-1);
            QRgb c=blurred.pixel(xx,yy);
            int a=qAlpha(mask.pixel(i,j));
            row[i]=qPremultiply(qRgba(qRed(c),qGreen(c),qBlue(c),a));
        }
    }
    QPainter p(&img);
    p.drawImage(0,0,frame(asset,"shadow",w+24,h+24));
    p.drawImage(12*S,12*S,frame(asset,prefix,w,h));
    return img;
}

QImage icon(int n) {
    auto img=layer(60,60);
    QPainter p(&img);setup(p);
    if(n==0){
        QSvgRenderer files(QString("share/icons/hicolor/scalable/apps/mothership-files.svg"));
        files.render(&p,QRectF(-2,-2,64,64));
        return img;
    }
    const char *colors[][2]={{"",""},{"#414656","#090916"},{"#49d3ff","#1265ef"},{"#ffffff","#dee8fa"},
        {"#ffbe6a","#fc5781"},{"#ff6587","#db1045"},{"#6deda8","#00a78c"},{"#fffef8","#f7e6cb"},
        {"#dddfff","#7b8eac"},{"#b783ff","#5823d5"},{"#fcfeff","#c3d5eb"}};
    QLinearGradient grad(0,1,12,59);
    grad.setColorAt(0,Color(colors[n][0]));grad.setColorAt(1,Color(colors[n][1]));
    p.setPen(QPen(Color(255,255,255,100),1));
    box(p,2,2,56,56,14,grad);
    p.setPen(Qt::NoPen);
    QPainterPath clip; clip.addRoundedRect(QRectF(2,2,56,56),14,14);p.setClipPath(clip);
    auto pen=[&](QColor ink,double width){p.setPen(QPen(ink,width,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));p.setBrush(Qt::NoBrush);};
    switch(n) {
    case 1:
        pen(Qt::white,3);p.drawPolyline(QPolygonF{{14,18},{24,28},{14,38}});p.drawLine(29,39,42,39);break;
    case 2:
        pen(Qt::white,2);p.drawEllipse(9,9,42,42);
        for(int i=0;i<16;i++){p.translate(30,30);p.rotate(22.5);p.translate(-30,-30);p.drawLine(30,12,30,14);}
        p.setPen(Qt::NoPen);p.setBrush(Qt::white);p.drawPolygon(QPolygonF{{14,46},{26,26},{34,34}});
        p.setBrush(Color("#ff364f"));p.drawPolygon(QPolygonF{{46,14},{26,26},{34,34}});break;
    case 3:
        box(p,1,1,58,16,0,Color("#f94359"));text(p,20,14,"SAT",10,750);
        text(p,12,48,"12",32,600,Color("#172540"),-1);break;
    case 4:
        p.setBrush(Color("#fffad1"));p.drawEllipse(32,11,14,14);
        p.setBrush(Color("#8547bd"));p.drawPolygon(QPolygonF{{0,44},{21,20},{53,59},{0,59}});
        p.setBrush(Color("#38237d"));p.drawPolygon(QPolygonF{{0,60},{42,29},{60,48},{60,60}});break;
    case 5:
        p.setBrush(Qt::white);p.drawPolygon(QPolygonF{{20,17},{44,11},{44,19},{20,25}});
        p.drawRect(20,21,3,20);p.drawRect(41,16,3,20);
        p.drawEllipse(11,36,12,10);p.drawEllipse(32,31,12,10);break;
    case 6:
        p.setBrush(Qt::white);p.drawEllipse(9,12,42,32);
        p.drawPolygon(QPolygonF{{18,37},{13,49},{29,40}});
        for(int j=0;j<3;++j){p.setBrush(Color("#0ac28f"));p.drawEllipse(19+j*9,26,4,4);}break;
    case 7:
        box(p,1,1,58,15,0,Color("#ffbc27"));
        for(int j=0;j<4;++j)box(p,10,23+8*j,40,1,0,Color("#bdac9e"));break;
    case 8:
        p.translate(30,30);pen(Color("#334360"),3.5);p.drawEllipse(-17,-17,34,34);p.drawEllipse(-8,-8,16,16);
        for(int i=0;i<12;++i){p.rotate(30);p.drawLine(0,-16,0,-21);}break;
    case 9: {
        pen(Qt::white,3.5);
        constexpr int levels[]={5,11,7,17,12,6,3};
        for(int j=0;j<7;++j){int v=levels[j];p.drawLine(12+6*j,30-v,12+6*j,30+v);}break;
    }
    case 10:
        for(int j=0;j<9;++j)box(p,12+13*(j%3),12+13*(j/3),10,10,3,Color::fromHsv((198+51*j)%360,177,222));break;
    }
    return img;
}

QString variant(bool day) { return day?"day":"night"; }


// Drive the actual QML delegates on a fixed clock. A small offscreen window
// per state keeps the two pages and both themes independent of wall time.
class Sample {
    QQuickView view;
public:
    void open(QString component, const QVariantMap &args, bool day=false) {
        view.setColor(Qt::transparent);
        view.rootContext()->setContextProperty("previewDay",day);
        view.setInitialProperties(args);
        view.setSource(QUrl::fromLocalFile(assets+"/"+component+".qml"));
        if(view.status()!=QQuickView::Ready) qFatal("Sample component failed");
        view.show();
        for(int n=0;n<30;n++){ QGuiApplication::processEvents(); QThread::msleep(6); }
    }
    QImage grab() {
        QGuiApplication::processEvents();
        auto img=view.grabWindow();
        if(img.isNull()) qFatal("Could not render component");
        img.setDevicePixelRatio(1);
        return img;
    }
    void set(const char *prop,int value) { view.rootObject()->setProperty(prop,value); }
    void fan(bool desk, int page, int current) {
        QStringList names=desk ? QStringList{"Alpenglow","Blue Hour","Crescent","Dawn","Ember","Fjord","Iris","Lagoon","Solstice","Spruce"}
            : QStringList{"Iris","Solstice","Fjord","Crescent","Alpenglow","Spruce",""};
        QVariantList items;
        for(auto n:names) {
            auto path=assets+"/"+n+".jpg";
            items << QVariantMap{{"name", n.isEmpty() ? "Open Downloads" : n+".jpg"},
                {"path",QUrl::fromLocalFile(path)},{"openFolder",n.isEmpty()},
                {"icon",n.isEmpty()?"folder-downloads":"image-x-generic"},{"image",!n.isEmpty()}};
        }
        open("Fan",{{"width",540},{"desktop",desk},{"down",desk},{"availableHeight",576},{"rows",items}});
        set("page",page);
        set("current",current);
        for(int n=0;n<35;n++){ QGuiApplication::processEvents(); QThread::msleep(5); }
        view.resize(552,view.height()); // Leave space for the 115% hover scale.
        if(view.rootObject()->property("count").toInt()!=(page?3:7)) qFatal("Unexpected fan layout");
    }
    QImage at(int ms) {
        int count=0;
        for(auto *item:view.rootObject()->childItems()){
            if(!item->property("progress").isValid())continue;
            double d=qBound(0.,(ms-item->property("index").toInt()*22)/230.,1.);
            item->setProperty("progress",1-std::pow(1-d,3));
            count++;
        }
        if(count!=view.rootObject()->property("count").toInt())qFatal("Fan delegates missing");
        return grab();
    }
};

QImage history(const QImage &bg) {
    auto panel=glass(bg,"night-popup","",828,51,424,362);
    QPainter p(&panel);setup(p);
    text(p,33,54,"Notifications",20,650);
    const QString labels[]={"Files","Calendar","Discover"};
    const QString titles[]={"Screenshot saved","Design review","Updates available"};
    const QString details[]={"Pictures / Screenshots","Today at 10:00 AM","All apps are ready to update"};
    const QString times[]={"Now","5 min","12 min"};
    constexpr int tiles[]={0,3,10};
    for(int i=0;i<3;++i) {
        int y=72+i*97;
        box(p,26,y,396,90,15,Color(255,255,255,31));
        p.drawImage(QRect(39,y+22,46,46),icon(tiles[i]));
        text(p,98,y+23,labels[i],13,500,Color("#d9e5ff"));
        text(p,358,y+23,times[i],12,500,Color("#d9e5ff"));
        text(p,98,y+48,titles[i],16,650);
        text(p,98,y+70,details[i],14,450,Color("#e2ebff"));
    }
    return panel;
}

// Logical coordinates are shared by the 2x master, the README and the video.
using Point=QPointF;
using Rect=QRectF;
double unit(double u){return qBound(0.,u,1.);}
double ease(double u){u=unit(u);return u*u*(3-2*u);}
double ramp(int t,int begin,int duration) {return ease(double(t-begin)/duration);}
void put(QPainter &p,const QImage &img,double x,double y,double scale=1,double alpha=1) {
    if(alpha<=0)return;
    p.save();
    p.setOpacity(p.opacity()*unit(alpha));
    p.drawImage(Rect(x,y,img.width()*scale/S,img.height()*scale/S),img);
    p.restore();
}
void stroke(QPainter &p,Rect r,double radius,Color c,double weight=1) {
    p.setBrush(Qt::NoBrush);p.setPen(QPen(c,weight));p.drawRoundedRect(r,radius,radius);p.setPen(Qt::NoPen);
}
void shadow(QPainter &p,Rect r,double radius) {
    for(int i=1;i<=26;i++) {
        auto outer=r.adjusted(-i,-i*.52,i,i*1.48);
        box(p,outer.x(),outer.y(),outer.width(),outer.height(),radius+i,Color(1,6,24,12-i*4/10));
    }
}
QImage sampleImage(QString name) {
    QImage img(assets+"/"+name);
    if(img.isNull())qFatal("Missing %s",qPrintable(name));
    return img.convertToFormat(QImage::Format_ARGB32_Premultiplied);
}
QImage themed(QString name){
    auto img=QIcon::fromTheme(name).pixmap(120).toImage();
    if(img.isNull())qFatal("Install Breeze icons to render %s",qPrintable(name));
    img.setDevicePixelRatio(1);
    return img.scaled(120,120,Qt::IgnoreAspectRatio,Qt::SmoothTransformation);
}

// A fixed size shelf. Only the artwork and its reflected light move on hover.
constexpr int tiles=13;
int slotX(int i){return 212+i*70+(i>=11?16:0);}
QImage desktop(bool day) {
    auto img=sky(day);
    const Color ink(day?"#142449":"#ffffff");
    auto dock=glass(img,variant(day)+(day?"-dock":"-snow"),"south",155,619,970,80);
    auto lamp=frame("lights","south-normal",70,80);
    QPainter p(&img);setup(p);
    QFile logo("share/icons/hicolor/scalable/apps/mothership-menu-symbolic.svg");
    if(!logo.open(QIODevice::ReadOnly)) qFatal("Cannot read launcher artwork");
    QSvgRenderer planet(logo.readAll().replace("currentColor",ink.name().toLatin1()));
    planet.render(&p,Rect(19,5,28,28));
    text(p,60,25,"Files",16,700,ink);
    text(p,116,25,"File     Edit     View     Go     Window     Help",15,500,ink);
    text(p,563,25,"Sat, Dec 12    9:41 AM",15,600,ink);
    for(int i=0;i<2;++i){
        box(p,1221,11+10*i,24,6,3,ink);
        box(p,1224+12*i,12+10*i,4,4,2,day?Qt::white:Color("#39326f"));
    }
    put(p,dock,143,607);
    box(p,954,632,1.5,50,.75,day?Color(0,20,60,80):Color(255,255,255,90));
    for(int i=0;i<tiles;++i) {
        QImage tile=i<11?icon(i):themed(i==11?"folder-downloads":"user-trash");
        int x=slotX(i),y=day?657:650;
        double scale=i==12?.75:1.;
        if(!day) {
            QImage mirror=layer(60,20);
            QPainter m(&mirror);setup(m);
            m.drawImage(Rect(30-30*scale,-2,60*scale,36*scale),tile.flipped(Qt::Vertical));
            m.setCompositionMode(QPainter::CompositionMode_DestinationIn);
            QLinearGradient fade(0,0,0,19);
            fade.setColorAt(0,Color(255,255,255,136));fade.setColorAt(1,Qt::transparent);
            m.fillRect(QRect(0,0,60,20),fade);m.end();
            put(p,mirror,x-30,y+28);
        }
        if(i==0 || i==1 || i==2 || i==5 || i==8) {
            if(day)box(p,x-3,690,6,5,2.5,Color("#334672"));
            else put(p,lamp,x-35,619);
        }
        put(p,tile,x-30*scale,y-30*scale,scale);
    }
    return img;
}
void hover(QPainter &p,Point tip) {
    if(tip.y()<602)return;
    for(int i=0;i<tiles;i++) {
        double x=slotX(i),y=650;
        double a=ease((54-std::abs(x-tip.x()))/36.)*ease((tip.y()-602)/38.);
        if(a==0)continue;
        auto tile=i<11?icon(i):themed(i==11?"folder-downloads":"user-trash");
        double s=(1+.08*a)*(i==12?.75:1.);
        QImage halo=tile.convertToFormat(QImage::Format_ARGB32_Premultiplied);
        QPainter mask(&halo);mask.setCompositionMode(QPainter::CompositionMode_SourceIn);
        mask.fillRect(halo.rect(),Color("#62c6ff"));mask.end();
        for(int j=0;j<30;j++){
            double r=3+(j%3)*3, angle=j*2.4;
            put(p,halo,x-30*s+r*std::cos(angle),y-30*s+r*std::sin(angle),s,.056*a);
        }
        put(p,tile,x-30*s,y-30*s,s);
    }
}
void traffic(QPainter &p,int x,int y) {
    for(int i=0;i<3;i++) {
        p.setBrush(Color(std::array{"#ff605a","#ffbe35","#28c840"}[i]));
        p.drawEllipse(Point(x+i*20,y),6.1,6.1);
    }
}
QImage window(QString name,bool look=false) {
    auto shot=sampleImage(name+".png");
    int w=shot.width()/S, h=shot.height()/S+32;
    auto img=layer(w+56,h+56);
    QPainter p(&img);setup(p);p.translate(28,22);
    Rect rect(0,0,w,h);
    shadow(p,rect,14);
    QPainterPath path;path.addRoundedRect(rect,14,14);p.setClipPath(path);
    p.fillRect(rect,Color("#151b29"));
    // Carry the toolbar's top edge through the decoration.
    QLinearGradient title(0,0,0,33);
    title.setColorAt(0,Color("#313e54"));title.setColorAt(1,Color("#1f2b3d"));
    p.fillRect(0,0,w,33,title);
    if(!look)p.drawImage(Rect(0,0,169,32),shot,Rect(0,0,S*169,2));
    traffic(p,20,17);
    QString label=look?name.mid(5)+".jpg":"Coast  —  Mothership Files";
    text(p,w/2-(look?39:89),22,label,14,550,Color("#ecf5ff"));
    put(p,shot,0,32);
    p.setClipping(false);
    stroke(p,rect,14,Color(228,244,255,90));
    return img;
}

#include "Tour.h"

class Movie {
    WebPAnimEncoder *encoder;
    WebPConfig config;
    int time=0;
public:
    Movie() {
        WebPAnimEncoderOptions options;
        if(!WebPAnimEncoderOptionsInit(&options)||!WebPConfigInit(&config)) qFatal("WebP setup failed");
        options.kmax=0;
        config.quality=85;config.method=3;config.thread_level=1;
        encoder=WebPAnimEncoderNew(W,H,&options);
        if(!encoder) qFatal("WebP encoder unavailable");
    }
    void add(const QImage &img,int duration) {
        auto frame=img.scaled(W,H,Qt::IgnoreAspectRatio,Qt::SmoothTransformation).convertToFormat(QImage::Format_RGBA8888);
        WebPPicture pic;
        WebPPictureInit(&pic);
        pic.use_argb=1;pic.width=W;pic.height=H;
        if(!WebPPictureImportRGBA(&pic,frame.constBits(),frame.bytesPerLine()) ||
           !WebPAnimEncoderAdd(encoder,&pic,time,&config)) qFatal("Cannot encode frame");
        WebPPictureFree(&pic);
        time+=duration;
    }
    void save() {
        WebPData data;
        WebPDataInit(&data);
        if(!WebPAnimEncoderAdd(encoder,nullptr,time,nullptr) || !WebPAnimEncoderAssemble(encoder,&data))
            qFatal("WebP encoding failed");
        QFile file("docs/effects.webp");
        if(!file.open(QIODevice::WriteOnly) || file.write(reinterpret_cast<const char*>(data.bytes),data.size)!=qint64(data.size))
            qFatal("Cannot write demo");
        WebPDataClear(&data);
    }
    ~Movie(){WebPAnimEncoderDelete(encoder);}
};

int main(int argc,char **argv) {
    QGuiApplication app(argc,argv);
    if(argc<2) qFatal("Run tools/preview.sh");
    assets=argv[1];
    QIcon::setThemeSearchPaths({"/usr/share/icons"});
    QIcon::setThemeName("breeze-dark");
    QFont font("Noto Sans");font.setPixelSize(14);app.setFont(font);
    Tour tour;
    auto poster=tour.render(0);
    if(poster!=tour.render(Tour::seconds*1000-1))qFatal("The loop does not return to its cover");
    if(!poster.scaledToWidth(1600,Qt::SmoothTransformation).convertToFormat(QImage::Format_RGB32).save("docs/preview.png"))
        qFatal("Cannot write preview");
    auto pair=layer(1040,248);
    QPainter p(&pair);
    p.drawImage(0,0,tour.dark,120*S,596*S,1040*S,124*S);
    p.drawImage(0,124*S,tour.light,120*S,596*S,1040*S,124*S);p.end();
    if(!pair.convertToFormat(QImage::Format_RGB32).save("docs/docks.png"))qFatal("Cannot write docks");

    Movie movie;
    QProcess video;
    bool mp4=argc==3 && *argv[2];
    if(mp4) {
        video.setProcessChannelMode(QProcess::ForwardedChannels);
        video.start("ffmpeg",{"-loglevel","error","-n","-f","rawvideo","-pix_fmt","bgra",
            "-s","2560x1440","-framerate","30","-i","pipe:0","-vf","scale=1920:1080:flags=lanczos,format=yuv420p",
            "-c:v","libx264","-crf","16","-preset","veryfast","-threads","5","-movflags","+faststart","-an",argv[2]});
        if(!video.waitForStarted())qFatal("Cannot start FFmpeg");
    }
    constexpr int fps=30;
    for(int i=0;i<Tour::seconds*fps;i+=(mp4?1:2)){
        int t=i*1000/fps;
        auto img=tour.render(t);
        if(mp4){
            if(video.write(reinterpret_cast<const char*>(img.constBits()),img.sizeInBytes())!=img.sizeInBytes())
                qFatal("Video output error");
            while(video.bytesToWrite()>img.sizeInBytes())
                if(!video.waitForBytesWritten())qFatal("Video encoder stopped");
        }
        if(i%2==0)movie.add(img,(i+2)*1000/fps-t);
    }
    if(mp4){
        video.closeWriteChannel();
        if(!video.waitForFinished()||video.exitStatus()!=QProcess::NormalExit||video.exitCode())
            qFatal("Video encoding failed");
    }
    movie.save();
}
