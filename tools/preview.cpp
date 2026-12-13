// SPDX-License-Identifier: GPL-3.0-only
// Isolated desktop illustration. All app names, status and notifications are samples.
#include <KSvg/FrameSvg>
#include <QGuiApplication>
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

constexpr int W=1280, H=748, S=2;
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

QImage controls(bool day) {
    QQuickView view;
    view.setColor(Qt::transparent);
    view.rootContext()->setContextProperty("previewDay",day);
    view.setSource(QUrl::fromLocalFile(assets+"/ControlPreview.qml"));
    if(view.status()!=QQuickView::Ready) qFatal("Control preview failed");
    view.show();
    for(int i=0;i<20;++i){QGuiApplication::processEvents(); QThread::msleep(10);}
    auto img=view.grabWindow();
    if(img.isNull())qFatal("Control preview is empty");
    img.setDevicePixelRatio(1);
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

QImage desktop(bool day) {
    auto img=sky(day);
    const Color ink(day?"#142449":"#ffffff");
    const Color accent(day?"#223771":"#c8f5ff");
    auto dock=glass(img,variant(day)+(day?"-dock":"-snow"),"south",236,647,808,80);
    auto lamp=frame("lights","south-normal",70,80);
    QPainter p(&img);
    setup(p);
    QFile logo("share/icons/hicolor/scalable/apps/mothership-menu-symbolic.svg");
    if(!logo.open(QIODevice::ReadOnly)) qFatal("Cannot read launcher artwork");
    QSvgRenderer planet(logo.readAll().replace("currentColor",ink.name().toLatin1()));
    if(!planet.isValid()) qFatal("Invalid launcher SVG");
    planet.render(&p,QRectF(19,5,28,28));
    text(p,60,25,"Files",16,700,ink);
    text(p,116,25,"File     Edit     View     Go     Window     Help",15,500,ink);
    text(p,563,25,"Sat, Dec 12    9:41 AM",15,600,ink);
    for(int i=0;i<2;++i){
        box(p,1221,11+10*i,24,6,3,ink);
        box(p,1224+12*i,12+10*i,4,4,2,day?Qt::white:Color("#39326f"));
    }
    text(p,89,199,"KDE PLASMA 6",16,650,accent,3.8);
    text(p,83,295,"Mothership",93,700,ink,-4.6);
    QLinearGradient sheen(85,315,329,386);
    sheen.setColorAt(0,ink);sheen.setColorAt(1,day?Color("#394997"):Color("#86e7ff"));
    text(p,84,386,"Glass",96,400,sheen,-3.7);

    p.drawImage(QRect(224,635,832,104),dock);
    for(int i=0;i<11;++i) {
        auto tile=icon(i);
        int x=260+70*i, y=day?655:648;
        if(!day) {
            QImage mirror=layer(60,20);
            QPainter m(&mirror);setup(m);
            m.drawImage(QRect(0,-2,60,36),tile.flipped(Qt::Vertical));
            m.setCompositionMode(QPainter::CompositionMode_DestinationIn);
            QLinearGradient fade(0,0,0,19);
            fade.setColorAt(0,Color(255,255,255,136));fade.setColorAt(1,Qt::transparent);
            m.fillRect(QRect(0,0,60,20),fade);m.end();
            p.drawImage(QRect(x,y+58,60,20),mirror);
        }
        if(i==0 || i==1 || i==2 || i==5 || i==8) {
            if(day)box(p,x+27,718,6,5,2.5,Color("#334672"));
            else p.drawImage(QRect(x-5,647,70,80),lamp);
        }
        p.drawImage(QRect(x,y,60,60),tile);
    }
    return img;
}
QImage popup(const QImage &bg,bool day) {
    auto popup=glass(bg,variant(day)+"-popup","",828,51,424,580);
    QPainter p(&popup);
    p.drawImage(QRect(26*S,24*S,396*S,556*S),controls(day));
    return popup;
}

QImage history(const QImage &bg) {
    auto panel=glass(bg,"night-popup","",828,51,424,362);
    QPainter p(&panel);setup(p);
    text(p,33,54,"Notifications",20,650);
    const QString labels[]={"Files","Calendar","Discover"};
    const QString titles[]={"Export complete","Design review","Updates available"};
    const QString details[]={"Saved to Pictures","Today at 10:00 AM","All apps are ready to update"};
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

QImage scene(const QImage &base,const QImage &panel,double opacity=1.,int dx=0,int dy=0) {
    QImage img=base.copy();
    QPainter p(&img);
    p.setOpacity(opacity);
    p.drawImage((816+dx)*S,(39+dy)*S,panel);
    return img;
}

QImage swipe(const QImage &bg,const QImage &panel,double progress) {
    auto img=scene(bg,panel,1,round(468*(1-progress)));
    QPainter p(&img); setup(p);
    p.setOpacity(progress);
    text(p,146,454,"Swipe left with two fingers from the right edge",20,550,Qt::white,-.2);
    p.translate(89+36*(1-progress),447);
    p.setPen(QPen(Qt::white,2,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
    p.setBrush(Qt::NoBrush);
    p.drawPolyline(QPolygonF{{6,-6},{0,0},{6,6}});
    p.drawLine(0,0,16,0);
    p.setBrush(Color(255,255,255,115));
    p.drawEllipse(24,-10,8,20);
    p.drawEllipse(36,-14,8,24);
    return img;
}

void compareDocks(const QImage &dark,const QImage &light) {
    auto pair=layer(888,260);
    QPainter p(&pair);
    p.drawImage(0,0,dark,196*S,618*S,888*S,130*S);
    p.drawImage(0,130*S,light,196*S,618*S,888*S,130*S);
    p.end();
    if(!pair.convertToFormat(QImage::Format_RGB32).save("docs/docks.png")) qFatal("Cannot write dock comparison");
}

class Movie {
    WebPAnimEncoder *encoder;
    WebPConfig config;
    int time=0;
public:
    Movie() {
        WebPAnimEncoderOptions options;
        if(!WebPAnimEncoderOptionsInit(&options)||!WebPConfigInit(&config)) qFatal("WebP setup failed");
        config.quality=91;config.method=5;config.thread_level=1;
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
    if(argc!=2) qFatal("Run tools/preview.sh");
    assets=argv[1];
    const auto dark=desktop(false),light=desktop(true);
    const auto nightPanel=popup(dark,false), dayPanel=popup(light,true), alerts=history(dark);
    const auto night=scene(dark,nightPanel), day=scene(light,dayPanel);
    if(!night.scaledToWidth(1600,Qt::SmoothTransformation).convertToFormat(QImage::Format_RGB32).save("docs/preview.png"))
        qFatal("Cannot write preview");
    compareDocks(dark,light);
    Movie movie;
    movie.add(night,3000);
    for(int i=1;i<=6;++i)movie.add(scene(dark,nightPanel,1-i/6.,0,-4*i),i==6?340:44);
    for(int i=1;i<=11;++i)movie.add(swipe(dark,alerts,1-pow(1-i/11.,3)),i==11?2050:40);
    for(int i=1;i<=8;++i)movie.add(swipe(dark,alerts,1-pow(i/8.,2)),i==8?260:40);
    for(int i=1;i<=6;++i)movie.add(scene(light,dayPanel,i/7.,0,4*(i-7)),44);
    movie.add(day,3000);
    movie.save();
}
