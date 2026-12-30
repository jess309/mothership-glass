// SPDX-License-Identifier: GPL-3.0-only
// Off-the-record WebRTC transport. Only the parent can supply microphone PCM.
// The page never navigates to a site, requests permissions or sees credentials.
#include <QApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSocketNotifier>
#include <QWebEnginePage>
#include <QWebEngineProfile>
#include <QWebEngineSettings>
#include <cstdio>
#include <unistd.h>

class Peer final : public QWebEnginePage {
public:
    using QWebEnginePage::QWebEnginePage;
    void javaScriptConsoleMessage(JavaScriptConsoleMessageLevel, const QString &message,
                                  int, const QString &) override {
        if (!message.startsWith("peer:")) return;
        const auto line = message.mid(5).toUtf8();
        std::fwrite(line.constData(), 1, line.size(), stdout);
        std::fputc('\n', stdout);
        std::fflush(stdout);
    }
};

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    QWebEngineProfile profile;
    Peer peer(&profile);
    peer.settings()->setAttribute(QWebEngineSettings::PlaybackRequiresUserGesture, false);
    peer.settings()->setAttribute(QWebEngineSettings::LocalContentCanAccessFileUrls, false);
    QSocketNotifier input(STDIN_FILENO, QSocketNotifier::Read);
    QByteArray buffered;
    QObject::connect(&input, &QSocketNotifier::activated, &app, [&] {
        char data[16384];
        const auto size = ::read(STDIN_FILENO, data, sizeof(data));
        if (size <= 0) { app.quit(); return; }
        buffered.append(data, size);
        while (buffered.contains('\n')) {
            const auto end = buffered.indexOf('\n');
            const auto packet = QJsonDocument::fromJson(buffered.left(end));
            buffered.remove(0, end + 1);
            if (!packet.isObject()) continue;
            peer.runJavaScript("receive(" + QString::fromUtf8(packet.toJson(QJsonDocument::Compact)) + ")");
        }
        if (buffered.size() > 1024 * 1024) app.quit();
    });
    peer.setHtml(QString::fromLatin1(R"HTML(<!doctype html>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; media-src blob:">
<audio autoplay></audio>
<script>
const send = (type, value) => console.log('peer:' + JSON.stringify({type, value}));
const fail = () => send('error');
const pc = new RTCPeerConnection({iceServers: []});
const events = pc.createDataChannel('oai-events');
const context = new AudioContext({sampleRate: 24000});
const mic = context.createMediaStreamDestination();
pc.addTrack(mic.stream.getAudioTracks()[0], mic.stream);
let next = 0;
pc.ontrack = event => {
    const audio = document.querySelector('audio');
    audio.srcObject = new MediaStream([event.track]);
    audio.play().catch(fail);
    // Some transports deliver audio but no playback boundary events.
    // Use only the remote signal to gate the microphone and animate the orb.
    const source = context.createMediaStreamSource(audio.srcObject);
    const meter = context.createAnalyser();
    source.connect(meter);
    const buffer = new Float32Array(meter.fftSize);
    let last = 0;
    setInterval(() => {
        meter.getFloatTimeDomainData(buffer);
        if (buffer.some(v => Math.abs(v) > 0.003)) {
            if (!last) send('speaking');
            last = performance.now();
        } else if (last && performance.now() - last > 950) {
            last = 0;
            send('listening');
        }
    }, 50);
};
pc.onconnectionstatechange = () => {
    if (pc.connectionState === 'connected') send('ready');
    if (['failed', 'closed', 'disconnected'].includes(pc.connectionState)) fail();
};
events.onmessage = event => {
    let data;
    try { data = JSON.parse(event.data); } catch { return; }
    switch (data.type) {
    case 'input_audio_buffer.speech_stopped': send('thinking'); break;
    }
};
async function receive(packet) {
    if (packet.type === 'answer') {
        await pc.setRemoteDescription({type: 'answer', sdp: packet.value});
    } else if (packet.type === 'pcm') {
        const bytes = Uint8Array.from(atob(packet.value), c => c.charCodeAt(0));
        const samples = new Int16Array(bytes.buffer);
        const buffer = context.createBuffer(1, samples.length, 24000);
        const channel = buffer.getChannelData(0);
        for (let i = 0; i < samples.length; ++i) channel[i] = samples[i] / 32768;
        const node = context.createBufferSource();
        node.buffer = buffer;
        node.connect(mic);
        next = Math.max(next, context.currentTime + 0.025);
        node.start(next);
        next += buffer.duration;
    }
}
window.onunhandledrejection = fail;
(async () => {
    await context.resume();
    await pc.setLocalDescription(await pc.createOffer());
    send('offer', pc.localDescription.sdp);
})();
</script>)HTML"));
    return app.exec();
}
