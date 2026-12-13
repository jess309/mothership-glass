// SPDX-License-Identifier: GPL-3.0-only
#pragma once

// Keyframes in milliseconds. Relative positions stay in desktop coordinates
// so the same cursor lands on the QML and widget controls at either resolution.
struct Key {int at; double x,y;};
Point motion(int t,std::initializer_list<Key> keys) {
    Key a=*keys.begin();
    for(auto b:keys) {
        if(b.at==a.at)continue;
        if(t<b.at){
            double f=ramp(t,a.at,b.at-a.at);
            return {a.x+f*(b.x-a.x),a.y+f*(b.y-a.y)};
        }
        a=b;
    }
    return {a.x,a.y};
}
void pointer(QPainter &p,Point pt,int t,std::initializer_list<int> clicks,double alpha=1){
    p.save();p.translate(pt);p.setOpacity(unit(alpha));
    for(int click:clicks){
        if(t<click||t>=click+390)continue;
        double u=(t-click)/390.,r=8+22*ease(u);
        p.setBrush(Color(103,196,255,int(85*(1-u))));
        p.setPen(QPen(Color(239,252,255,int(245*(1-u))),2.3));
        p.drawEllipse(Point(),r,r);
    }
    QPolygonF arrow{{0,0},{1,24},{7,18},{12,29},{17,26},{12,16},{21,15}};
    p.translate(1.3,2);
    p.setBrush(Color(1,5,26,100));p.setPen(QPen(Color(1,5,26,70),4));
    p.drawPolygon(arrow);p.translate(-1.3,-2);
    p.setBrush(Color("#101827"));p.setPen(QPen(Qt::white,2,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
    p.drawPolygon(arrow);p.restore();
}
void keycap(QPainter &p,int x,int y,QString name,int w) {
    box(p,x,y+3,w,41,10,Color(0,7,29,155));
    box(p,x,y,w,41,10,Color("#ecf5ff"));
    text(p,x+14,y+28,name,19,650,Color("#142344"));
}
void heading(QPainter &p,QString small,QString large,QString line,bool day=false){
    QBrush ink=day?Color("#132349"):Qt::white;
    text(p,84,215,small,16,700,day?Color("#283f74"):Color("#a6eaff"),3);
    text(p,80,293,large,65,680,ink,-2.8);
    text(p,84,344,line,25,450,ink,-.55);
}
void centered(QPainter &p,int x,int y,QString title,int size,int weight,Color ink=Qt::white){
    QFont f("Noto Sans");f.setPixelSize(size);f.setWeight(QFont::Weight(weight));
    text(p,x-QFontMetrics(f).horizontalAdvance(title)/2,y,title,size,weight,ink);
}

struct Tour {
    static constexpr int seconds=38;
    QImage dark=desktop(false),light=desktop(true), alerts=history(dark);
    QImage nightGlass=glass(dark,"night-popup","",828,51,424,580);
    QImage dayGlass=glass(light,"day-popup","",828,51,424,580);
    QImage grid[6],looks[2],piles[2],paper[2],dayControls,nightControls;
    Sample first,second,downloads,panel;
    QImage fan1,fan2,fan3,fan2Hot,fan3Hot;
    Tour(){
        QStringList names{"coast","lagoon-grid","final-grid","List","Columns","Gallery"};
        for(int i=0;i<6;i++) grid[i]=window(names[i]);
        looks[0]=window("Look-Solstice",true);looks[1]=window("Look-Lagoon",true);
        paper[0]=sampleImage("Lagoon.jpg");paper[1]=sampleImage("Solstice.jpg");
        piles[0]=groups(false);piles[1]=groups(true);
        first.fan(true,0,-1);fan1=first.at(500);
        second.fan(true,1,-1);fan2=second.at(500);
        downloads.fan(false,0,-1);fan3=downloads.at(500);
        Sample hot,skyBlue,day;
        hot.fan(true,1,0);fan2Hot=hot.at(500);
        skyBlue.fan(false,0,1);fan3Hot=skyBlue.at(500);
        day.open("ControlPreview",{{"volume",78}},true);dayControls=day.grab();
        panel.open("ControlPreview",{});nightControls=panel.grab();
    }
    QImage groups(bool selected) {
        auto img=layer(114,412);
        QPainter p(&img);setup(p);
        QStringList labels{"Images","Documents","PDFs","Archives"};
        QStringList extensions{"","DOC","PDF","ZIP"};
        QStringList colors{"","#0f72ce","#df344c","#9258d8"};
        QStringList pictures{"Alpenglow","Blue Hour","Crescent"};
        QStringList counts{"10","6","3","4"};
        for(int i=0;i<4;i++){
            if(i==0&&selected){
                box(p,4,3,105,95,15,Color(58,111,187,140));
                stroke(p,Rect(4,3,105,95),15,Color(255,255,255,100));
            }
            for(int j=2;j>=0;j--) {
                p.save();p.translate(55+j*4,43-j*3);p.rotate(-4+7*j);
                if(i){
                    box(p,-19,-23,38,49,3,Color("#f3f7ff"));
                    stroke(p,Rect(-19,-23,38,49),3,Color(18,32,69,110));
                    for(int k=0;k<3;k++)box(p,-12,-15+k*5,k==2?16:24,2,1,Color("#acc4de"));
                    box(p,-23,3,37,17,3,Color(colors[i]));
                    centered(p,-5,16,extensions[i],11,720);
                }
                else {
                    box(p,-29,-20,58,40,2,Qt::white);
                    p.drawImage(Rect(-27,-18,54,36),sampleImage(pictures[j]+".jpg"));
                }
                p.restore();
            }
            box(p,70,7,26,22,11,Color("#264879"));
            stroke(p,Rect(70,7,26,22),11,Color("#acd9ff"));
            centered(p,83,23,counts[i],13,650);
            centered(p,56,87,labels[i],14,650,Color(4,11,41,230));
            centered(p,56,86,labels[i],14,650);
            p.translate(0,102);
        }
        return img;
    }
    void control(QPainter &p,bool day,double show,int level=52){
        if(show<=0)return;
        p.save();p.setOpacity(show);
        p.translate(1252,51-18*(1-show));p.scale(.955,.955);p.translate(-424,0);
        put(p,day?dayGlass:nightGlass,-12,-12);
        if(day||level==52)put(p,day?dayControls:nightControls,14,12);
        else {
            panel.set("volume",level);
            put(p,panel.grab(),14,12);
        }
        p.restore();
    }
    void cover(QPainter &p,double a){
        if(a<=0)return;
        p.save();p.setOpacity(a);
        text(p,89,203,"KDE PLASMA 6",17,650,Color("#b7eeff"),4.);
        text(p,82,309,"Mothership",103,700,Qt::white,-4.9);
        QLinearGradient sheen(85,328,354,418);
        sheen.setColorAt(0,Qt::white);sheen.setColorAt(1,Color("#80edff"));
        text(p,84,415,"Glass",110,400,sheen,-4.6);
        put(p,piles[1],1148,54);
        put(p,fan1,600,54);
        p.restore();
    }
    void ghost(QPainter &p,Point tip,int n){
        p.save();p.translate(tip);p.rotate(-6);
        box(p,-44,-31,88,62,5,Color(8,13,35,110));
        box(p,-43,-31,86,59,4,Qt::white);
        p.drawImage(Rect(-40,-28,80,53),paper[n]);
        box(p,25,13,22,22,11,Color("#13aa76"));
        stroke(p,Rect(25,13,22,22),11,Qt::white,1.6);
        box(p,30,23,12,2,1,Qt::white);box(p,35,18,2,12,1,Qt::white);
        p.restore();
    }
    void fan(QPainter &p,int ms,Sample &view,const QImage &full,int x,int y,double alpha){
        if(ms<0||alpha<=0)return;
        put(p,ms>=370?full:view.at(ms),x,y,1,alpha);
    }
    void files(QPainter &p,int t) {
        double enter=ramp(t,1840,390),grow=ramp(t,10300,480);
        if(enter<=0)return;
        const bool desktop=t<6620;
        int mode=(t>=6100)+(t>=9860)+(t>=11500)+(t>=12700)+(t>=13900);
        Point pt=motion(t,{{2140,754,390},{2760,1206,96},{3090,1206,96},{3990,1011,556},
            {4180,1011,556},{4970,1102,95},{5180,1102,95},{6100,568,438},{6450,568,438},
            {6940,637,647},{7820,998,647},{8080,998,647},{8660,998,510},{8930,998,510},
            {9860,719,438},{10730,719,438},{11420,654,153},{12460,654,153},
            {12670,686,153},{13650,686,153},{13870,718,153},{14250,718,153},{14750,869,332}});
        hover(p,pt);
        double amount=enter*(1-grow);
        if(amount>0){
            p.save();p.setOpacity(amount);
            text(p,52,99,desktop?"Desktop stacks":"Downloads fan",41,700,Qt::white,-1.3);
            text(p,54,132,desktop?"Group files by type. Page through larger stacks.":"Drag a file straight from the dock into a folder.",21,450,Color("#d4edff"),-.2);
            put(p,piles[t>=2820&&t<6100],1148,54);
            p.restore();
        }
        double s=.8+.12*grow;
        double x=52+144*grow,y=157-57*grow+15*(1-enter);
        put(p,grid[mode],x-28*s,y-22*s,s,enter);
        if(grow>0){
            p.save();p.setOpacity(p.opacity()*grow);
            text(p,196,81,"Mothership Files",32,680,Qt::white,-1.15);
            QStringList views{"Icons","List","Columns","Gallery"};
            for(int i=0;i<4;i++){
                int cx=685+i*119;
                if(i==mode-2)box(p,cx-57,51,114,38,19,Color(10,36,84,206));
                centered(p,cx,77,views[i],20,i==mode-2?700:500);
            }
            p.restore();
        }
        if(t<4180)fan(p,t-2820,first,fan1,600,54,1);
        else if(t<6510)fan(p,t-4180,second,t>=4900&&t<5470?fan2Hot:fan2,600,54,1-ramp(t,6100,200));
        else fan(p,t-7950,downloads,t>=8590&&t<9190?fan3Hot:fan3,728,140,1-ramp(t,9860,210));
        if(t>=5210&&t<6100)ghost(p,pt,0);
        if(t>=8960&&t<9860)ghost(p,pt,1);
        pointer(p,pt,t,{2820,4180,5180,6100,7950,8930,9860,11500,12700,13900},ramp(t,2060,240)*(1-ramp(t,14200,490)));
    }
    void preview(QPainter &p,int t) {
        p.save();
        bool capture=t>=18200;
        const int index=t>=16700;
        constexpr double z=.93;
        put(p,looks[index],835-418*z,329-317*z,z);
        if(!capture){
            text(p,70,220,"MOTHERSHIP FILES",16,700,Color("#a6eaff"),2.8);
            text(p,67,289,"Quick Look",55,680,Qt::white,-2.1);
            text(p,70,334,index?"Step to the previous file.":"Preview a selection.",23,450,Qt::white,-.4);
            keycap(p,70,370,index?"←":"Space",index?48:86);
        }else{
            text(p,70,220,"SPECTACLE",16,700,Color("#a6eaff"),2.8);
            text(p,67,289,"Screenshots",53,680,Qt::white,-2.1);
            text(p,70,334,"Capture a region.",23,450);
            keycap(p,70,370,"Meta",77);keycap(p,155,370,"Shift",74);keycap(p,237,370,"4",40);
            Point a(615,157),b=motion(t,{{18700,615,157},{19700,1089,471}});
            if(t<20060){
                QPainterPath outside;outside.addRect(Rect(472,86,726,484));outside.addRect(Rect(a,b));
                p.fillPath(outside,Color(5,12,32,int(133*ramp(t,18250,220))));
                if(t>=18700)stroke(p,Rect(a,b),0,Color("#d4f6ff"),1.6);
                p.setPen(QPen(Qt::white,2.2));
                p.drawLine(b-Point(13,0),b+Point(13,0));p.drawLine(b-Point(0,13),b+Point(0,13));
                p.setPen(Qt::NoPen);
            }else if(t<20420){
                p.fillRect(Rect(a,b),Color(255,255,255,int(196*(1-ramp(t,20060,360)))));
            }
        }
        p.restore();
    }
    // The Overview strip and paired computers illustrate optional integrations.
    // No KWin script, device or clipboard is activated during a render.
    void overview(QPainter &p,int t) {
        double open=ramp(t,20600,410);
        if(open<1)preview(p,20500);
        p.save();
        p.translate(0,H*(1-open));
        p.fillRect(0,0,W,H,Color("#121b31"));
        const double drag=ramp(t,22000,1120), lift=ramp(t,21800,210)*(1-ramp(t,23120,220));
        auto slot=[](int i){return 113+i*214;};
        auto thumb=[&](int n,double x,double y,bool active){
            p.save();p.translate(x,y);
            p.scale(1+(active?.07*lift:0),1+(active?.07*lift:0));
            Rect r(-100,-56,200,112);
            QPainterPath clip;clip.addRoundedRect(r,7,7);p.setClipPath(clip);
            if(n==0){
                p.drawImage(r,dark);
                put(p,grid[2],-79,-47,.155);
            }else if(n==1) p.drawImage(r,paper[1]);
            else if(n==2){
                p.drawImage(r,light);
                put(p,looks[1],-62,-51,.15);
            }else p.drawImage(r,paper[0]);
            p.setClipping(false);
            stroke(p,r,7,active?Color("#318dff"):Color("#8293b1"),active?5:1);
            if(!active||lift<.05)centered(p,0,82,QStringList{"Studio","Sunset","Gallery","Coast"}[n],16,550);
            p.restore();
        };
        for(int i=1;i<=3;i++) {
            double moved=i==3?0:ramp(t,22000+(i==1?270:692),257);
            thumb(i,slot(i)+100-214*moved,90,false);
        }
        double x=slot(0)+100+428*drag,y=90-9*lift;
        thumb(0,x,y,true);
        box(p,slot(4),34,200,112,7,Color("#334055"));
        box(p,slot(4)+98,67,4,46,2,Color("#e1eaff"));
        box(p,slot(4)+77,88,46,4,2,Color("#e1eaff"));
        box(p,488,198,304,33,7,Color("#263249"));
        text(p,508,220,"Search…",15,500,Color("#c4d0e7"));
        Rect room(49,256,1182,420);
        QPainterPath mask;mask.addRoundedRect(room,11,11);
        p.setClipPath(mask);p.drawImage(room,dark,Rect(0,140*S,W*S,455*S));
        p.fillRect(room,Color(9,13,40,68));p.setClipping(false);
        put(p,grid[2],566,258,.68);
        text(p,101,381,"KWIN OVERVIEW",16,700,Color("#a6eaff"),3);
        text(p,98,447,"Move a desktop",54,680,Qt::white,-2);
        text(p,101,497,"Drag its thumbnail into place.",23,450,Qt::white,-.3);
        keycap(p,101,535,"Meta",78);keycap(p,187,535,"W",47);
        p.restore();
        Point tip=motion(t,{{20950,519,343},{21730,213,90}});
        if(t>=21730)tip=Point(x,y);
        pointer(p,tip,t,{21800,23120},ramp(t,20950,220)*(1-ramp(t,23600,400)));
    }
    void notes(QPainter &p,int t){
        // A plain-text drop inserts a local path. Only selected text crosses
        // the optional paired clipboard in the following shot.
        bool paired=t>=27200,landed=t>=26400;
        QString path="/home/studio/Desktop/Lagoon.jpg";
        auto pad=[&](int x,bool mac){
            p.save();p.translate(x,242);
            Rect r(0,0,525,234);
            shadow(p,r,16);
            box(p,0,0,525,234,16,mac?Color("#f8faff"):Color("#162136"));
            Color ink(mac?"#152449":"#f4f8ff");
            traffic(p,25,23);
            centered(p,263,29,mac?"Mac":"Linux",17,620,ink);
            box(p,0,46,525,1,0,Color(124,151,189,104));
            text(p,29,97,"Coast collection",27,680,ink,-.8);
            text(p,30,137,"Cover image",16,550,mac?Color("#516174"):Color("#acbdd8"));
            bool show=mac?t>=28850:landed;
            if(!mac&&paired)box(p,29,153,365,37,4,Color("#1d69cf"));
            if(show)text(p,31,179,path,22,500,ink,-.15);
            if(!show||mac)box(p,show?395:30,155,2,31,1,Color("#419dff"));
            p.restore();
        };
        if(!paired){
            text(p,81,130,"Drop into a text field",46,680,Qt::white,-1.6);
            text(p,84,179,"Drag a file to insert its path in compatible apps.",22,450);
            put(p,piles[!landed],1148,54);
            fan(p,t-24500,second,t>=25100&&t<25800?fan2Hot:fan2,600,54,1-ramp(t,26400,220));
            Point tip=motion(t,{{24700,853,299},{25250,1100,98},{25420,1100,98},{26400,186,408}});
            pad(84,false);
            if(t>=25480&&!landed)ghost(p,tip,0);
            pointer(p,tip,t,{25420,26400},ramp(t,24700,200)*(1-ramp(t,26800,290)));
        }else{
            text(p,81,130,"Shared clipboard",46,680,Qt::white,-1.6);
            text(p,84,179,"Copy text between paired computers. Off by default.",22,450);
            pad(84,false);pad(670,true);
            keycap(p,84,510,"Ctrl",66);keycap(p,158,510,"C",41);
            if(t>=28750){keycap(p,670,510,"Cmd",73);keycap(p,751,510,"V",41);}
            double f=ramp(t,27600,1050);
            p.setPen(QPen(Color("#c2f6ff"),3,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
            p.drawLine(Point(622,361),Point(622+34*f,361));
            if(f>.97)p.drawPolyline(QPolygonF{{648,353},{656,361},{648,369}});
            p.setPen(Qt::NoPen);
        }
    }
    // Reveal each theme as a complete desktop so glass, dock and text
    // change in sync without cross-fading two overlapping sets of labels.
    void wipe(QPainter &p,QImage image,double progress){
        if(progress<=0)return;
        if(progress<1){
            QPainter mask(&image);setup(mask);
            mask.setCompositionMode(QPainter::CompositionMode_DestinationIn);
            double x=(W+112)*(1-progress)-56;
            QLinearGradient edge(x-56,0,x+56,0);
            edge.setColorAt(0,Qt::transparent);edge.setColorAt(1,Qt::white);
            mask.fillRect(0,0,W,H,edge);
        }
        put(p,image,0,0);
    }
    void settings(QPainter &p,int t){
        if(t<32500){
            double swipe=ramp(t,30000,550)*(1-ramp(t,32010,480));
            heading(p,"NOTIFICATION HISTORY","Swipe inward","Use two fingers from the right edge.");
            put(p,alerts,816+470*(1-swipe),39);
            if(t<30850){
                p.save();p.setOpacity(1-ramp(t,30550,300));
                for(int i=0;i<2;i++){
                    double x=1260-547*swipe-i*37;
                    box(p,x,267+14*i,31,54,15,Color(200,239,255,112));
                    stroke(p,Rect(x,267+14*i,31,54),15,Qt::white,2);
                }
                p.restore();
            }
            return;
        }
        if(t>=37600){ cover(p,1);return; }
        if(t<35700){
            heading(p,"SNOW LEOPARD GLASS","Control Center","Adjust the volume from the menu bar.");
            control(p,false,ramp(t,32900,275),52+qRound(26*ramp(t,33950,770)));
        }
        if(t>35100){
            auto day=light.copy();
            QPainter q(&day);setup(q);
            heading(q,"LIGHT THEME","Liquid Glass","A rounded dock and a light palette.",true);
            control(q,true,1);q.end();
            wipe(p,day,ramp(t,35100,600));
        }
        if(t>37000){
            auto start=dark.copy();
            QPainter q(&start);setup(q);
            cover(q,1);q.end();
            wipe(p,start,ramp(t,37000,600));
        }
        Point tip=motion(t,{{32500,1066,248},{32890,1232,19},{33100,1232,19},
                            {33860,1057,413},{33950,1057,413},{34720,1140,413}});
        pointer(p,tip,t,{32900,33950,34720},ramp(t,32500,200)*(1-ramp(t,34800,275)));
    }
    QImage render(int t){
        auto img=dark.copy();
        QPainter p(&img);setup(p);
        if(t<15000){
            cover(p,1-ramp(t,1550,330));
            files(p,t);
        }else if(t<15400){
            files(p,14999);
            auto look=dark.copy();
            QPainter q(&look);setup(q);
            preview(q,t);q.end();
            wipe(p,look,ramp(t,15000,400));
        }else if(t<20600)preview(p,t);
        else if(t<24500)overview(p,t);
        else if(t<30000)notes(p,t);
        else settings(p,t);
        return img;
    }
};
