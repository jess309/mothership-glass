// SPDX-License-Identifier: GPL-3.0-only
// Offscreen instances of the actual Files and Quick Look windows. All of
// their model data is made here in the preview script's temporary home.
#define FILES_TEST
#include "../src-files/main.cpp"
#define main quickLookEntry
#include "../src-viewer/quicklook.cpp"
#undef main
#include <QtTest/QTest>

static void artwork(int id, const QString &path) {
    // A series of original travel prints, with fixed seeds for each scene.
    static const char *palette[][6] = {
        {"#2e2674","#f26f7a","#ffd991","#fc9478","#592567","#161835"},
        {"#0a1650","#4856cc","#98caff","#5f73d2","#253984","#0b153e"},
        {"#0b1934","#467fa0","#ecdfc1","#5ba4bd","#244667","#111934"},
        {"#7375c6","#f8a9a0","#ffdfa0","#f0a588","#a34774","#331848"},
        {"#731d53","#ec4053","#ffb350","#f56637","#8f213b","#31102d"},
        {"#192556","#6964bd","#fea6b8","#7569ad","#403472","#15132b"},
        {"#052e48","#09acbe","#ffeeb6","#41c9c9","#016679","#04283e"},
        {"#291351","#be4278","#ffbd6e","#ee6d67","#53264e","#150e33"},
        {"#15305d","#028894","#adeeb2","#319f9c","#064055","#031630"},
        {"#402962","#d578b7","#ffcbcf","#b77dbc","#663185","#281349"}
    };
    const auto &col=palette[id];
    QImage pic(1440,960,QImage::Format_RGB32);
    QPainter p(&pic);
    p.setRenderHint(QPainter::Antialiasing);
    p.setPen(Qt::NoPen);
    QRandomGenerator rng(911+id*131);
    auto rand=[&](){return rng.generateDouble();};
    const double cx=365+id*211%712, cy=245+id*57%132, r=83+id*29%86;
    QColor accent(col[2]), deep(col[5]);
    QLinearGradient sky(0,0,0,690);
    sky.setColorAt(0,QColor(col[0]));sky.setColorAt(.57,QColor(col[1]));sky.setColorAt(1,accent);
    p.fillRect(pic.rect(),sky);
    QRadialGradient sun(cx,cy,490);
    sun.setColorAt(0,QColor(255,242,174,165));sun.setColorAt(1,QColor(255,211,162,0));
    p.fillRect(pic.rect(),sun);
    for(int i=0;i<160;i++){
        double a=rand()*1.9,x=rand()*1440,y=rand()*320;
        p.setBrush(QColor(245,251,255,45+int(rand()*160)));
        p.drawEllipse(QPointF(x,y),a,a);
    }
    p.setBrush(QColor("#fff4c7"));
    QPainterPath disc;
    disc.addEllipse(QPointF(cx,cy),r,r);
    if(id==1 || id==2 || id==9) {
        QPainterPath shade;
        shade.addEllipse(QPointF(cx+r*.48,cy-r*.32),r*.97,r*.97);
        disc=disc.subtracted(shade);
    }
    p.drawPath(disc);
    for(int j=0;j<48;j++){
        double x=rand()*1530-90,y=120+rand()*400;
        p.setBrush(QColor(255,224,193,12+int(46*rand())));
        p.drawEllipse(QPointF(x,y),40+rand()*200,1.2+rand()*6);
    }
    // Hazy ridgelines at several depths, followed by the reflection.
    for(int k=0;k<5;k++) {
        QPainterPath land;
        land.moveTo(0,700);
        for(int x=0;x<=1440;x+=3){
            auto f=(x-cx)/320.;
            double h=cy+105+k*57+48*std::cos(f*1.95+k)+44*std::sin(f*3.34+id+k*2.2)
                +12*std::sin(f*11+id+4*k)+6*std::sin(f*26)+rand()*6-std::abs(f)*36;
            land.lineTo(x,h);
        }
        land.lineTo(1440,700);
        p.fillPath(land,QColor(col[4]));
        // Lighten successive strips of distant terrain.
        p.fillPath(land,QColor(accent.red(),accent.green(),accent.blue(),145-k*32));
    }
    if (id==0 || id==5 || id==8) {
        // Snow caps on the alpine prints.
        int summit=id==0?930:440;
        p.save();
        if(id==5){p.translate(1440,0);p.scale(-1,1);}
        p.translate(summit,128);
        p.setBrush(QColor(col[4]));
        p.drawPolygon(QPolygonF{{-530,545},{-270,286},{-199,245},{-77,117},{0,0},
                                {131,146},{233,212},{283,281},{480,545}});
        p.setBrush(QColor(col[5]));
        p.drawPolygon(QPolygonF{{0,0},{131,146},{233,212},{283,281},{480,545},
                                {-100,545},{40,323},{-9,239},{33,199}});
        p.setBrush(QColor("#ffe9d8"));
        p.drawPolygon(QPolygonF{{-199,245},{-77,117},{0,0},{131,146},{93,128},
                                {70,146},{11,88},{-5,160},{-21,121},{-111,212},{-102,179}});
        p.restore();
    }
    QLinearGradient water(0,663,0,960);
    water.setColorAt(0,accent);water.setColorAt(.18,QColor(col[3]));water.setColorAt(1,QColor(col[4]));
    p.fillRect(0,663,1440,297,water);
    for(int i=0;i<900;i++){
        double u=rand(),x=rand()*1440,y=663+u*297;
        bool bright=std::abs(x-cx)<r*(1.18-u*.73)*(rand()+.2);
        p.setBrush(bright?QColor(255,240,188,130):QColor(250,212,212,40));
        p.drawEllipse(QPointF(x,y),2+rand()*38,.35+rand()*u*2);
    }
    for(int i=0;i<2;i++) {
        p.save();
        if(i) {p.translate(1440,0);p.scale(-1,1);}
        double w=275+rand()*236,high=114+rand()*224;
        QPainterPath headland;
        headland.moveTo(0,765);
        for(int x=0;x<w;x+=4) {
            double f=x/w;
            double y=715-high*(1-f)*(1+.13*std::sin(f*11)) + rand()*8;
            headland.lineTo(x,y);
            if(x%12==0){
                double h=8+rand()*90*(1-f);
                p.setBrush(deep);
                p.drawPolygon(QPolygonF{{x-h*.16,y+12},{double(x),y-h},{x+h*.16,y+12}});
            }
        }
        headland.lineTo(w+50,722);headland.lineTo(0,744);
        p.fillPath(headland,deep);
        p.restore();
    }
    // A tiny sailboat gives the larger preview a focal point.
    p.translate(id%2?554:880,803);p.setBrush(deep);
    p.drawPolygon(QPolygonF{{-54,-7},{50,-7},{34,5},{-40,5}});
    p.drawRect(-2,-111,4,106);p.setBrush(QColor("#fff1cd"));
    p.drawPolygon(QPolygonF{{-7,-105},{-7,-16},{-46,-16}});
    p.drawPolygon(QPolygonF{{6,-88},{6,-16},{39,-16}});
    p.end();
    if(!pic.save(path,"JPG",94)) qFatal("Cannot save tour art");
}

int main(int argc,char **argv) {
    QApplication app(argc,argv);
    if(argc!=2 || QGuiApplication::platformName()!="offscreen") return 2;
    QString out=QFileInfo(argv[1]).absoluteFilePath();
    if (QDir::homePath()!=out+"/Studio") qFatal("Run through tools/preview.sh");
    app.setQuitOnLastWindowClosed(false);
    QIcon::setThemeSearchPaths({"/usr/share/icons"});
    QIcon::setThemeName("breeze-dark");
    QFont f("Noto Sans");f.setPixelSize(14);app.setFont(f);
    QLocale::setDefault(QLocale(QLocale::English,QLocale::UnitedStates));
    QDir fs;
    QString home=QDir::homePath(),root=home+"/Pictures/Atlas",folder=root+"/Coast";
    for(auto n:{"Desktop","Documents","Downloads","Music","Videos","Pictures/Archive","Pictures/Atlas","Pictures/Studies"})
        fs.mkpath(home+"/"+n);
    for(auto n:{"Coast","Forests","Highlands","Islands","Valleys"}) fs.mkpath(root+"/"+n);
    QStringList art{"Alpenglow","Blue Hour","Crescent","Dawn","Ember","Fjord","Lagoon","Solstice","Spruce","Iris"};
    auto save=[&](QString name,QWidget *w){
        QTest::qWait(180);
        if(!w->grab().save(out+"/"+name+".png")) qFatal("Cannot render tour window");
    };
    auto add=[&](int i){
        QFile file(folder+"/"+art[i]+".jpg");
        if(!QFile::copy(out+"/"+art[i]+".jpg",file.fileName()))qFatal("Cannot populate sample folder");
        if(!file.open(QIODevice::ReadWrite))qFatal("Sample file is not writable");
        file.setFileTime(QDateTime(QDate(2025,6,12), QTime(9,14+i*3)),QFileDevice::FileModificationTime);
    };
    for(int i=0;i<art.size();i++){
        artwork(i,out+"/"+art[i]+".jpg");
        if(i<6)add(i);
    }
    QSettings cfg(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)+"/mothership-files.conf",QSettings::IniFormat);
    cfg.setValue("view",int(Icons));cfg.setValue("size",QSize(966,516));
    cfg.setValue("sideWidth",168);cfg.setValue("sizeIcons",148);cfg.setValue("font",15);
    cfg.setValue("sizeColumns",28);cfg.setValue("sizeGallery",74);cfg.sync();
    // Keep the tour's night scenes independent of the host Qt palette.
    QPalette night=app.palette();
    night.setColor(QPalette::Window,QColor("#171f30"));app.setPalette(night);
    auto *b=new Browser(local(folder));
    b->menuBar()->hide();
    // Keep only the synthetic home locations, regardless of mounted volumes.
    for(int i=b->places->count()-1;i>=0;--i){
        auto url=b->places->item(i)->data(Qt::UserRole).toUrl();
        if(i>=9||(url.isLocalFile()&&!url.toLocalFile().startsWith(home)))
            delete b->places->takeItem(i);
    }
    b->resize(966,516);
    b->show();b->activateWindow();
    auto shot=[&](QString name,int count){
        if(!QTest::qWaitFor([&](){return !b->active->busy && b->active->proxy->rowCount()==count;},4500))
            qFatal("Demo directory was not loaded");
        b->active->view->setFocus();
        QTest::qWait(180);
        save(name,b);
    };
    shot("coast",6);
    for(int i=6;i<=7;i++){
        add(i);
        b->active->model->dirLister()->updateDirectory(local(folder));
        if(!QTest::qWaitFor([&](){return b->active->proxy->rowCount()==i+1;},4000))qFatal("Sample file missing");
        b->active->select(b->active->proxy->index(i,0));
        shot(i==6?"lagoon-grid":"final-grid",i+1);
    }
    for(Mode m:{Details,Columns,Gallery}){
        b->changeView(m);
        shot(modeTitles[m],8);
    }
    b->hide();
    QPalette dark=app.palette();
    dark.setColor(QPalette::Window,QColor("#171f30"));dark.setColor(QPalette::WindowText,Qt::white);
    dark.setColor(QPalette::ButtonText,Qt::white);app.setPalette(dark);
    for(int i:{7,6}){
        Look look({folder+"/"+art[i]+".jpg"});
        look.resize(780,558);look.show();save("Look-"+art[i],&look);
    }
    delete b;
    return 0;
}
