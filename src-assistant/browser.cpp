// SPDX-License-Identifier: GPL-3.0-only
// An off-the-record browser for a single assistant conversation. Only a fixed
// script in the isolated application world can resolve an approved control.
#include <QApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLineEdit>
#include <QMainWindow>
#include <QSocketNotifier>
#include <QToolBar>
#include <QWebEngineDownloadRequest>
#include <QWebEngineHistory>
#include <QWebEnginePage>
#include <QWebEngineProfile>
#include <QWebEngineScript>
#include <QWebEngineSettings>
#include <QWebEngineView>
#include <cstdio>
#include <unistd.h>

static bool allowed(const QUrl &url) {
    return url.isValid() && url.scheme() == "https" && !url.host().isEmpty()
        && url.userInfo().isEmpty() && url.port(443) == 443;
}

class Page final : public QWebEnginePage {
public:
    using QWebEnginePage::QWebEnginePage;
    bool test = false;
    bool acceptNavigationRequest(const QUrl &url, NavigationType, bool mainFrame) override {
        return allowed(url) || (test && mainFrame && url.scheme() == "data");
    }
    QStringList chooseFiles(FileSelectionMode, const QStringList &, const QStringList &) override {
        return {};
    }
    QWebEnginePage *createWindow(WebWindowType) override { return nullptr; }
    void javaScriptAlert(const QUrl &, const QString &) override {}
    bool javaScriptConfirm(const QUrl &, const QString &) override { return false; }
    bool javaScriptPrompt(const QUrl &, const QString &, const QString &, QString *) override { return false; }
    void javaScriptConsoleMessage(JavaScriptConsoleMessageLevel, const QString &, int, const QString &) override {}
};

static constexpr auto script = R"JS(
(args => {
    const fail = result => ({ok:false, result});
    const success = result => ({ok:true, result});
    const clean = s => (s || "").replace(/\s+/g," ").trim().slice(0,85);
    const describe = (node, i) => {
        if (!node.isConnected || !node.getClientRects().length || node.disabled ||
            !node.checkVisibility({visibilityProperty:true,opacityProperty:true})) return "";
        const field = node.matches("textarea,input");
        const label = clean(node.getAttribute("aria-label") || node.placeholder ||
            node.labels?.[0]?.innerText || node.innerText || node.title || node.name);
        if (/password|passcode|credit.card|security.code|otp|one.time|cc-|secret|api.key/i.test(
                [label,node.autocomplete,node.type,node.id,node.name].join(" "))) return "";
        if (field && (!["text","search","email","url","tel","textarea"].includes(node.type) ||
                      node.readOnly)) return "";
        return [location.host, i, field ? "fill" : "click", label || node.tagName,
                node.href ? clean(node.href.split(/[?#]/)[0]) : ""].join(" | ").trim();
    };
    if (args.action === "web_read") {
        const controls = [];
        const refs = new Map();
        for (const n of document.querySelectorAll("a[href],button,input,textarea,[role=button],[role=link]")) {
            const token = describe(n,controls.length+1);
            if (token) {
                controls.push(token);
                refs.set(token,[n,controls.length,n.href]);
            }
            if (controls.length >= 60) break;
        }
        globalThis.asterView = {url:location.href,refs};
        const start = args.offset || 0;
        const body = document.body?.innerText || "";
        return success(JSON.stringify({site:location.host,title:clean(document.title),
            text:body.slice(start,start+3500),length:body.length,controls}));
    }
    const view = globalThis.asterView, ref = view?.refs.get(args.target);
    if (!ref || location.href !== view.url || describe(ref[0],ref[1]) !== args.target || ref[0].href !== ref[2])
        return fail("The page or target changed. Read the page again.");
    const node = ref[0];
    globalThis.asterView = null;
    node.scrollIntoView({block:"center"});
    if (args.action === "web_type" && node.matches("input,textarea") && args.text) {
        const proto = node.matches("input") ? HTMLInputElement.prototype : HTMLTextAreaElement.prototype;
        Object.getOwnPropertyDescriptor(proto,"value").set.call(node,args.text);
        node.dispatchEvent(new Event("input",{bubbles:true}));
        node.dispatchEvent(new Event("change",{bubbles:true}));
        return success("Field filled. Read the page again to get fresh controls.");
    }
    if (args.action === "web_click" && !node.matches("input,textarea")) {
        node.click();
        return success("Click dispatched. Read the page again to verify the outcome.");
    }
    return fail("Control does not support that operation.");
})
)JS";

static void reply(bool ok, const QString &result) {
    const auto data = QJsonDocument(QJsonObject{{"ok",ok},{"result",result}}).toJson(QJsonDocument::Compact);
    std::fwrite(data.constData(), 1, data.size(), stdout);
    std::putchar('\n');
    std::fflush(stdout);
}

int main(int argc, char **argv) {
    QApplication app(argc,argv);
    QWebEngineProfile profile;
    QMainWindow window;
    window.setWindowTitle("Aster · Private browser");
    auto *bar = window.addToolBar("Website");
    auto *address = new QLineEdit;
    address->setReadOnly(true);
    bar->addWidget(address);
    auto *view = new QWebEngineView(&window);
    auto *page = new Page(&profile, view);
    view->setPage(page);
    window.setCentralWidget(view);
    window.resize(1060,780);
    page->settings()->setAttribute(QWebEngineSettings::JavascriptCanOpenWindows,false);
    page->settings()->setAttribute(QWebEngineSettings::LocalContentCanAccessFileUrls,false);
    page->settings()->setAttribute(QWebEngineSettings::JavascriptCanAccessClipboard,false);
    page->settings()->setAttribute(QWebEngineSettings::ScreenCaptureEnabled,false);
    QObject::connect(&profile,&QWebEngineProfile::downloadRequested,[](QWebEngineDownloadRequest *d){d->cancel();});
    QObject::connect(page,&QWebEnginePage::urlChanged,[&](const QUrl &url){address->setText(url.toDisplayString());});
    bool pending = false;
    QObject::connect(page,&QWebEnginePage::loadFinished,[&](bool ok){
        if (!pending) return;
        pending = false;
        reply(ok,ok ? "Page loaded. Use web_read for content and controls." : "Navigation failed.");
    });
    QSocketNotifier input(STDIN_FILENO,QSocketNotifier::Read);
    QByteArray buffer;
    QObject::connect(&input,&QSocketNotifier::activated,&app,[&]{
        char chunk[16384];
        const auto size = ::read(STDIN_FILENO,chunk,sizeof(chunk));
        if (size <= 0) { app.quit(); return; }
        buffer.append(chunk,size);
        if (buffer.size() > 64000) { app.quit(); return; }
        const auto end = buffer.indexOf('\n');
        if (end < 0) return;
        const auto args = QJsonDocument::fromJson(buffer.left(end)).object();
        buffer.remove(0,end+1);
        const auto action = args.value("action").toString();
        if (pending || page->isLoading()) {
            reply(false,"Page is loading. Retry web_read shortly.");
        } else if (action == "web_open") {
            QUrl url(args.value("target").toString(),QUrl::StrictMode);
            if (!allowed(url)) { reply(false,"Only HTTPS websites are supported."); return; }
            pending = true;
            window.show();
            page->load(url);
        } else if (action == "web_back" && page->history()->canGoBack()) {
            pending = true;
            view->back();
        } else if ((action == "web_read" || action == "web_type" || action == "web_click") &&
                   (allowed(page->url()) || page->test)) {
            const auto json = QJsonDocument(args).toJson(QJsonDocument::Compact);
            page->runJavaScript(QString::fromLatin1(script) + "(" + QString::fromUtf8(json) + ")",
                QWebEngineScript::ApplicationWorld, [](const QVariant &result){
                    const auto map = result.toMap();
                    reply(map.value("ok").toBool(), map.value("result","Page changed. Read it again.").toString());
                });
        } else reply(false,"Open a website first or check the requested operation.");
    });
    if (app.arguments().contains("--self-test")) {
        page->test = pending = true;
        page->setHtml("<input placeholder='Query'><input type=password><button onclick='document.title=document.querySelector(\"input\").value'>Show</button>");
        window.show();
    }
    return app.exec();
}
