import argparse
from pathlib import Path, PurePosixPath
import subprocess


def private_file(path):
    state = {"QtWebEngine", "IndexedDB", "Local Storage", "Session Storage"}
    files = {"Cookies", "Login Data", "Web Data", "Local State", "peer.json",
             ".BUILDINFO", ".env", ".env.local"}
    return (path.suffix.lower() in (".pem", ".key", ".der", ".p12", ".pfx", ".pyc", ".har")
            or bool(state.intersection(path.parts))
            or ("Mothership" in path.parts and "browser" in path.parts)
            or path.name.removesuffix("-journal") in files)


def entries(archive):
    return subprocess.check_output(['bsdtar', '-tf', str(archive)], text=True).splitlines()


def audit(directory):
    packages = list(directory.glob('*.pkg.tar.zst'))
    sources = list(directory.glob('*-source.tar.gz'))
    if len(packages) != 1 or len(sources) != 1:
        raise ValueError('Expected one package and one source archive.')
    for archive in packages + sources:
        names = entries(archive)
        for name in names:
            path = PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('Unsafe archive path.')
            if private_file(path):
                raise ValueError('Private configuration, browser data, credentials or build files found in archive.')
        if archive == packages[0]:
            required = ('usr/bin/mothership-clipboard', 'usr/lib/systemd/user/mothership-clipboard.service', 'usr/share/mothership-glass/clipboard/client.py', 'usr/share/doc/mothership-glass/clipboard.md')
            required += ('usr/lib/mothership-glass/mothership-voice',
                         'usr/lib/mothership-glass/mothership-browser',
                         'usr/share/mothership-glass/settings/assistant_actions.py',
                         'usr/share/mothership-glass/settings/assistant_terminal.py',
                         'usr/share/mothership-glass/settings/AsterOrb.qml',
                         'usr/share/mothership-glass/settings/terminal_commands.py',
                         'usr/share/mothership-glass/settings/assistant_tools.py',
                         'usr/share/mothership-glass/settings/assistant_access.py',
                         'usr/share/kglobalaccel/local.mothership.assistant.desktop',
                         'usr/share/applications/local.mothership.assistant.desktop',
                         'usr/share/plasma/systemsettings/externalmodules/kcm_mothership_chatgpt.desktop',
                         'usr/share/mothership-glass/settings/assistant.py',
                         'usr/share/mothership-glass/settings/wake.py',
                         'usr/share/mothership-glass/settings/wake_listener.py',
                         'usr/share/mothership-glass/settings/wake_control.py',
                         'usr/share/plasma/plasmoids/local.mothership.controlcenter/contents/ui/VoiceControl.qml',
                         'usr/share/mothership-glass/settings/assistant_client.py',
                         'usr/share/mothership-glass/settings/assistant_settings.py')
            required += ('usr/lib/mothership-glass/portal/generic/libmothershippreview.so',
                         'usr/bin/mothership-webapp',
                         'usr/share/icons/hicolor/scalable/apps/mothership-notes.svg',
                         'usr/share/doc/mothership-glass/dependencies.md',
                         'usr/share/mothership-glass/settings/integrations.py',
                         'usr/share/mothership-glass/settings/steam-games-menu.py',
                         'usr/share/mothership-glass/settings/desktop.py',
                         'usr/share/mothership-glass/settings/solar.py',
                         'usr/share/mothership-glass/wallpapers/Orbit-Night.jpg',
                         'usr/share/mothership-glass/wallpapers/Orbit-Day.jpg')
            required += tuple('usr/share/plasma/plasmoids/local.mothership.stacks/' + path
                              for path in ('metadata.json', 'contents/config/main.xml', 'contents/ui/Files.js',
                                           'contents/ui/main.qml', 'contents/ui/Fan.qml', 'contents/ui/Downloads.qml',
                                           'contents/ui/Desktop.qml'))
            required += tuple('usr/share/plasma/plasmoids/local.mothership.shelf/' + path
                              for path in ('metadata.json', 'contents/ui/main.qml',
                                           'contents/ui/Contours.qml', 'contents/ui/Reflection.qml'))
            if any(name not in names for name in required):
                raise ValueError('Required package contents are incomplete.')
            if any('graphical-session.target.wants/' in name for name in names):
                raise ValueError('Package must not enable clipboard startup.')
            metadata = subprocess.check_output(['bsdtar', '-xOf', str(archive), '.PKGINFO'], text=True)
            if 'packager = Mothership Glass contributors <mothership-glass@users.noreply.github.com>' not in metadata:
                raise ValueError('Unexpected public packager metadata.')
    print('Package and source archive audit passed: no pairing credentials, private config, bytecode or builder inventory; clipboard service remains opt-in.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    audit(parser.parse_args().directory)
