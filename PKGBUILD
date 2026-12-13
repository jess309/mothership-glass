# Local source build. Run makepkg from a complete checkout of this repository.
# Maintainer: Mothership Glass contributors
pkgname=mothership-glass
pkgver=1.4.0
pkgrel=1
pkgdesc='Plasma 6 glass desktop, file manager, gestures, previews and optional Mac clipboard sync'
arch=('x86_64')
url='https://github.com/jess309/mothership-glass'
license=('GPL-3.0-only')
depends=('plasma-workspace>=6' 'kwin' 'aurorae' 'kvantum' 'kconfig' 'qt6-tools'
         'kio' 'kio-extras' 'kcoreaddons' 'kwidgetsaddons' 'kwindowsystem' 'kitemviews' 'kjobwidgets'
         'python' 'python-pyqt6' 'qt6-base' 'qt6-svg' 'qt6-webengine' 'qt6-multimedia' 'libarchive' 'gcc-libs' 'glibc')
makedepends=('pkgconf' 'gcc')
optdepends=('kwin-effects-glass-git: enable refraction instead of KDE Blur'
            'plasma-pa: required by Control Center for audio'
            'plasma-nm: required by Control Center for networking'
            'powerdevil: required by Control Center for brightness'
            'bluez-qt: required by Control Center for Bluetooth'
            'dolphin: file manager shortcuts'
            'plasma-desktop: desktop Folder View'
            'plasma5support: desktop preview launcher'
            'systemsettings: Mothership settings page'
            'spectacle: optional screenshot shortcuts'
            'systemd: busctl for live screenshot shortcut settings'
            'libxkbcommon: resolve shifted screenshot keys on the active layout'
            'wl-clipboard: optional Mac clipboard sync on Wayland'
            'python-dbus: session-lock checks for optional clipboard sync'
            'python-gobject: lock and sleep notifications for optional clipboard sync'
            'openssl: generate per-user credentials for optional clipboard sync'
            'acl: limit input access to the Magic Trackpad'
            'dbus: activate the Application Dashboard'
            'qt6-multimedia-ffmpeg: audio and video playback')
options=('!debug')

build() {
    cd "$startdir"
    CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$startdir=. -ffile-prefix-map=$srcdir=." \
        src-files/build.sh "$srcdir/mothership-files"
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
    install -Dm644 -t "$pkgdir/usr/lib/systemd/user" systemd/mothership-pinch.service systemd/mothership-clipboard.service
    install -Dm644 -t "$pkgdir/usr/share/doc/$pkgname" README.md CREDITS.md
    install -Dm644 docs/clipboard.md "$pkgdir/usr/share/doc/$pkgname/clipboard.md"
    install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
    while IFS= read -r -d '' asset; do
        install -Dm644 "$asset" "$pkgdir/usr/$asset"
    done < <(find share -type f -print0)
}
