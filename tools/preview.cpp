// SPDX-License-Identifier: GPL-3.0-only
// Render the actual KSvg slices under Qt, without capturing the user's desktop.
#include <KSvg/FrameSvg>
#include <QGuiApplication>
#include <QPainter>
#include <QPainterPath>
#include <QSvgRenderer>
#include <QDir>
#include <cmath>

int main(int argc, char **argv) {
    QGuiApplication app(argc, argv);
    const QString root = QDir::currentPath() + "/share/plasma/desktoptheme/MothershipGlass/";
    QImage canvas(2000, 1000, QImage::Format_RGB32);
    for (int y = 0; y < canvas.height(); y++) {
        auto line = reinterpret_cast<QRgb *>(canvas.scanLine(y));
        for (int x = 0; x < canvas.width(); x++) {
            double u = x / 2000., v = y / 1000.;
            double r = 6, g = 11, b = 28;
            auto mix = [&](double a, double R, double G, double B) {
                a = qBound(0.,a,1.);
                r += a*(R-r); g += a*(G-g); b += a*(B-b);
            };
            auto gauss = [](double v) {return std::exp(-v*v);};
            mix(gauss((u-.32)*2)*gauss((v-.4)*2),43,45,120);
            for (int i=0;i<3;i++) {
                double d = v-.54-.32*std::sin(3.9*u+1.8+.5*i)-.19*i;
                double h = .5+.5*std::sin(5*u+.9*i);
                mix(gauss(d*2.9)*(.6-.10*i),75+h*90,100-60*h,222);
                if(d>=0) {
                    mix(1,7,17,48);
                    mix(gauss(6.5*d),16+99*h,188-105*h,238);
                    mix(gauss(52*d),138+110*h,230-87*h,250);
                    mix(gauss(306*d),222,248,255);
                }
            }
            mix(.38*gauss((u-.70)*3.3)*gauss((v-.395)*4.2),12,19,48);
            mix(.6*gauss((v-1.)*3.8),7,11,32);
            line[x]=qRgb(int(r),int(g),int(b));
        }
    }
    QPainter p(&canvas);
    p.scale(2,2);
    p.setRenderHint(QPainter::Antialiasing);
    auto label=[&](int x,int y,const QString &s,int size=15,int weight=450, QColor c=QColor("#f5f9ff")){
        QFont font("Noto Sans"); font.setWeight(QFont::Weight(weight)); font.setPixelSize(size);
        p.setFont(font); p.setPen(c); p.drawText(x,y,s);
    };
    auto frame=[&](QString asset,QString prefix,int x,int y,int w,int h){
        KSvg::FrameSvg f;
        f.setImagePath(root+asset+".svg");
        f.setElementPrefix(prefix);
        f.resizeFrame(QSizeF(w,h));
        if(f.framePixmap().isNull()) qFatal("missing frame");
        p.drawPixmap(x,y,f.framePixmap());
    };
    auto surface=[&](QString asset,QString prefix,int x,int y,int w,int h){
        frame(asset,prefix+"shadow",x-12,y-12,w+24,h+24);
        frame(asset,prefix,x,y,w,h);
    };
    auto pill=[&](int x,int y,int w,int h,int radius,QColor color){
        p.setPen(Qt::NoPen); p.setBrush(color);p.drawRoundedRect(x,y,w,h,radius,radius);
    };
    label(26,26,"Plasma",15,720);
    pill(99,5,48,29,7,QColor(238,248,255,55));
    label(109,26,"File");label(165,26,"Edit");label(216,26,"View");label(276,26,"Go");label(319,26,"Window");label(406,26,"Help");
    label(877,26,"Fri   10:24 AM",14,600);
    surface("dialogs/background","",97,40,265,250);
    auto row=[&](int y,QString left,QString right=""){
        label(117,y,left,15,500);
        if (!right.isEmpty()) label(292,y,right,13,510,QColor("#c3d6f1"));
    };
    row(72,"New Window","Ctrl+N");
    row(103,"New Tab","Ctrl+T");
    pill(111,119,236,1,0,QColor(220,233,255,44));
    pill(105,128,249,32,8,QColor("#166bd6"));
    row(149,"New Folder","F10");
    row(181,"Open Recent","       ›");
    row(212,"Properties","Alt+↵");
    pill(111,228,236,1,0,QColor(220,233,255,44));
    row(261,"Close Window","Ctrl+Q");
    label(476,178,"Mothership",56,720);
    label(476,241,"Glass",56,350);
    label(480,280,"KDE Plasma 6",19,510,QColor("#d4edff"));
    surface("widgets/panel-background","south-",295,393,410,84);
    const char *colors[]={"#2682ed","#9e60eb","#13a793","#f45265","#5875b7","#0c1731"};
    const char *symbols[]={"⊞","♪","✦","♥","⚙",">_"};
    for(int i=0;i<6;i++) {
        int x=312+65*i;
        QLinearGradient grad(x,405,x+52,460);
        grad.setColorAt(0,QColor(colors[i]).lighter(145));grad.setColorAt(1,QColor(colors[i]));
        p.setPen(QPen(QColor(248,253,255,70),.8));p.setBrush(grad);
        p.drawRoundedRect(x,407,52,52,13,13);
        QFont icon("DejaVu Sans");icon.setPixelSize(i==5?22:30); icon.setWeight(QFont::DemiBold);
        p.setFont(icon);p.setPen(Qt::white);p.drawText(QRect(x,406,52,52),Qt::AlignCenter,QString::fromUtf8(symbols[i]));
    }
    pill(336,465,4,4,2,Qt::white);
    p.end();
    return !canvas.scaledToWidth(1600,Qt::SmoothTransformation).save("docs/preview.png");
}
