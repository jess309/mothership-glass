import os
from pathlib import Path
import sys
import time
from unittest import mock


def main():
    if os.environ.get('WAYLAND_DISPLAY') != 'mothership-clipboard-test':
        raise SystemExit('Run only in the isolated test session.')
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop, threads_init
    threads_init()
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    screen_name = dbus.service.BusName('org.freedesktop.ScreenSaver', bus)
    login_name = dbus.service.BusName('org.freedesktop.login1', bus)

    class Screen(dbus.service.Object):
        active = False

        @dbus.service.method('org.freedesktop.ScreenSaver', out_signature='b')
        def GetActive(self):
            return self.active

        @dbus.service.signal('org.freedesktop.ScreenSaver', signature='b')
        def ActiveChanged(self, value):
            pass

    class Manager(dbus.service.Object):
        @dbus.service.method('org.freedesktop.login1.Manager', in_signature='u', out_signature='o')
        def GetUser(self, user_id):
            return '/org/freedesktop/login1/user/test'

        @dbus.service.signal('org.freedesktop.login1.Manager', signature='b')
        def PrepareForSleep(self, value):
            pass

    class User(dbus.service.Object):
        @dbus.service.method('org.freedesktop.DBus.Properties', in_signature='ss', out_signature='v')
        def Get(self, interface, name):
            return dbus.Struct(('test', dbus.ObjectPath('/org/freedesktop/login1/session/test')), signature='so')

    class Session(dbus.service.Object):
        locked = False

        @dbus.service.method('org.freedesktop.DBus.Properties', in_signature='s', out_signature='a{sv}')
        def GetAll(self, interface):
            return {'Active': dbus.Boolean(True), 'LockedHint': dbus.Boolean(self.locked), 'Remote': dbus.Boolean(False), 'Type': 'wayland'}

        @dbus.service.signal('org.freedesktop.DBus.Properties', signature='sa{sv}as')
        def PropertiesChanged(self, interface, changed, invalidated):
            pass

    screen = Screen(screen_name, '/ScreenSaver')
    manager = Manager(login_name, '/org/freedesktop/login1')
    user = User(login_name, '/org/freedesktop/login1/user/test')
    session = Session(login_name, '/org/freedesktop/login1/session/test')
    module = Path(__file__).resolve().parents[1] / 'share/mothership-glass/clipboard'
    sys.path.insert(0, str(module))
    from session import SessionGuard
    with mock.patch.object(dbus, 'SystemBus', return_value=bus):
        guard = SessionGuard()
        try:
            assert guard.unlocked(), 'Fresh local Wayland session was not recognized'
            initial = guard.epoch
            screen.active = True
            screen.ActiveChanged(True)
            deadline = time.monotonic() + 3
            while guard.epoch == initial and time.monotonic() < deadline:
                time.sleep(0.01)
            assert guard.epoch > initial and not guard.unlocked()
            screen.active = False
            screen.ActiveChanged(False)
            assert guard.unlocked()
            initial = guard.epoch
            manager.PrepareForSleep(True)
            deadline = time.monotonic() + 3
            while guard.epoch == initial and time.monotonic() < deadline:
                time.sleep(0.01)
            assert guard.sleeping and not guard.unlocked()
            manager.PrepareForSleep(False)
            deadline = time.monotonic() + 3
            while guard.sleeping and time.monotonic() < deadline:
                time.sleep(0.01)
            assert guard.unlocked()
            session.locked = True
            session.PropertiesChanged('org.freedesktop.login1.Session', {'LockedHint': dbus.Boolean(True)}, [])
            assert not guard.unlocked()
        finally:
            guard.close()
    print('Isolated D-Bus session checks passed: active Wayland session, screen lock, sleep/wake and logind lock.')


if __name__ == '__main__':
    main()
