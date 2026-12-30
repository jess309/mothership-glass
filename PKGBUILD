# Local source build. Run makepkg from a complete checkout of this repository.
# Maintainer: Mothership Glass contributors
pkgname=mothership-glass
pkgver=1.5.2
pkgrel=5
pkgdesc='Plasma 6 glass desktop with dock and desktop stacks, Control Center, Files and optional integrations'
arch=('x86_64')
url='https://github.com/jess309/mothership-glass'
license=('GPL-3.0-only')
depends=('plasma-workspace>=6' 'kwin' 'aurorae' 'kvantum' 'kconfig' 'qt6-tools'
         'qt6-declarative' 'kirigami' 'libplasma' 'ksvg' 'kcmutils' 'kservice'
         'kio' 'kio-extras' 'kcoreaddons' 'kwidgetsaddons' 'kwindowsystem' 'kitemviews' 'kjobwidgets'
         'python' 'python-pyqt6' 'qt6-base' 'qt6-svg' 'qt6-webengine' 'qt6-multimedia' 'libarchive' 'gcc-libs' 'glibc')
makedepends=('pkgconf' 'gcc')
optdepends=('pipewire: voice input for the optional ChatGPT assistant'
            'poppler: read PDFs with the optional assistant'
            'procps-ng: Aster memory, uptime and process diagnostics'
            'git: Aster repository status checks'
            'bubblewrap: isolate Aster read-only Git checks'
            'layer-shell-qt: anchor the Aster voice orb and screenshot preview on Plasma'
            'at-spi2-core: inspect and interact with accessible application controls'
            'kwin-effects-glass-git: enable refraction instead of KDE Blur'
            'plasma-pa: required by Control Center for audio'
            'plasma-nm: required by Control Center for networking'
            'powerdevil: required by Control Center for brightness'
            'bluez-qt: required by Control Center for Bluetooth'
            'xdg-desktop-portal: Flatpak file picker requests'
            'xdg-desktop-portal-kde: Spacebar previews in KDE portal Open dialogs'
            'dolphin: file manager shortcuts'
            'plasma-desktop: Folder View, Icons-Only Task Manager, Trash and Application Dashboard'
            'plasma5support: desktop preview launcher'
            'systemsettings: Mothership settings page'
            'spectacle: optional screenshot shortcuts'
            'systemd: automatic appearance, shortcuts, workspaces, Steam, trackpad, clipboard and Aster terminal'
            'tzdata: reference cities for automatic sunrise and sunset appearance'
            'kglobalacceld: Plasma global shortcuts'
            'breeze: Breeze Light colors for light mode'
            'flatpak: sync Steam Flatpak game launchers or open Flatpak web apps'
            'guake: optional F12 terminal shortcut'
            'chromium: separate Apple apps and Nextcloud window'
            'xorg-xwayland: separate Apple app identities on Wayland'
            'xdg-utils: open web launchers in your default browser'
            'pipewire-audio: AirPlay audio output'
            'pipewire-zeroconf: RAOP discovery for AirPlay'
            'avahi: multicast DNS discovery of AirPlay speakers'
            'libxkbcommon: resolve shifted screenshot keys on the active layout'
            'wl-clipboard>=2.2: optional Mac clipboard sync on Wayland'
            'python-dbus: session-lock checks for optional clipboard sync'
            'python-gobject: lock and sleep notifications for optional clipboard sync'
            'openssl>=3: generate per-user credentials for optional clipboard sync'
            'acl: limit input access to the Magic Trackpad'
            'dbus: activate the Application Dashboard'
            'qt6-multimedia-ffmpeg: audio and video playback')
options=('!debug')

# The optional Overview helper uses KWin's version-specific scene API.
_supports_overview_reorder() {
    grep -q '^#define KWIN_PLUGIN_VERSION_STRING "6\.8\.' /usr/include/kwin/config-kwin.h &&
        pkg-config --atleast-version=6.12 Qt6Qml
}

build() {
    cd "$startdir"
    CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$startdir=. -ffile-prefix-map=$srcdir=." \
        src-assistant/build.sh "$srcdir/mothership-voice"
    CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$startdir=. -ffile-prefix-map=$srcdir=." \
        src-files/build.sh "$srcdir/mothership-files"
    CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$startdir=. -ffile-prefix-map=$srcdir=." \
        src-viewer/build-portal.sh "$srcdir/libmothershippreview.so"
    CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$startdir=. -ffile-prefix-map=$srcdir=." \
        src-webapps/build.sh "$srcdir/mothership-webapp"
    if _supports_overview_reorder; then
        CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$startdir=. -ffile-prefix-map=$srcdir=." \
            src-overview/build.sh "$srcdir/liboverviewbridge.so"
    fi
    g++ $CPPFLAGS $CXXFLAGS -fPIC -std=c++20 -Wall -Wextra \
        -ffile-prefix-map="$startdir"=. -ffile-prefix-map="$srcdir"=. \
        src-viewer/quicklook.cpp -o "$srcdir/mothership-quicklook" $LDFLAGS \
        $(pkg-config --cflags --libs Qt6Widgets Qt6PdfWidgets Qt6MultimediaWidgets libarchive)
}

check() {
    cd "$startdir"
    python -B -m unittest discover -s tests
    "$srcdir/mothership-quicklook"
}

package() {
    cd "$startdir"
    install -Dm755 -t "$pkgdir/usr/bin" bin/mothership-glass bin/mothership-ux bin/mothership-settings bin/mothership-clipboard "$srcdir/mothership-quicklook" "$srcdir/mothership-files"
    install -Dm755 -t "$pkgdir/usr/bin" "$srcdir/mothership-webapp"
    install -Dm755 "$srcdir/mothership-voice" "$pkgdir/usr/lib/mothership-glass/mothership-voice"
    install -Dm755 "$srcdir/mothership-browser" "$pkgdir/usr/lib/mothership-glass/mothership-browser"
    install -Dm755 "$srcdir/libmothershippreview.so" "$pkgdir/usr/lib/mothership-glass/portal/generic/libmothershippreview.so"
    install -Dm644 -t "$pkgdir/usr/lib/systemd/user" systemd/mothership-pinch.service systemd/mothership-clipboard.service
    local doc="$pkgdir/usr/share/doc/$pkgname"
    install -Dm644 -t "$doc" README.md CREDITS.md CONTRIBUTING.md docs/clipboard.md docs/dependencies.md docs/release-1.5.2.md
    install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
    ln -s "../../licenses/$pkgname/LICENSE" "$doc/LICENSE"
    # Keep the installed guides together. Link to source files and illustration
    # pages on demand instead of bundling or auto-loading the tour artwork.
    sed -Ei \
        -e '/^<a href=/,/^<\/a>$/d' -e 's|^!\[|[|' \
        -e 's#]\((docs/|\.\./)([^/()]+\.md)#](\2#g' \
        -e "s@]\((\.\./)?(PKGBUILD|src-files/|macos/|tools/|docs/)@]($url/blob/main/\2@g" \
        -e "s|]\(share\)|]($url/tree/main/share)|g" "$doc"/*.md
    local reorder=share/kwin/scripts/mothership-overview-reorder
    if _supports_overview_reorder; then
        install -Dm755 "$srcdir/liboverviewbridge.so" "$pkgdir/usr/lib/mothership-glass/overview/liboverviewbridge.so"
        mkdir -p "$pkgdir/usr/$reorder/contents/ui/bridge"
        ln -sr "$pkgdir/usr/lib/mothership-glass/overview/liboverviewbridge.so" "$pkgdir/usr/$reorder/contents/ui/bridge/"
    fi
    while IFS= read -r -d '' asset; do
        if [[ $asset == "$reorder/"* && ! -d "$pkgdir/usr/$reorder" ]]; then
            continue
        fi
        install -Dm644 "$asset" "$pkgdir/usr/$asset"
    done < <(find share -name __pycache__ -prune -o -type f ! -name '*.pyc' -print0)
}
