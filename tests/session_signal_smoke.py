import os
from pathlib import Path
import multiprocessing
import sys
import threading
import time
from unittest import mock


def serve(connection):
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop, threads_init
    from gi.repository import GLib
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
    loop = GLib.MainLoop()

    def apply(command):
        if command.startswith('screen-'):
            screen.active = command == 'screen-lock'
            screen.ActiveChanged(screen.active)
        elif command in ('sleep', 'wake'):
            manager.PrepareForSleep(command == 'sleep')
        elif command == 'logind-lock':
            session.locked = True
            session.PropertiesChanged('org.freedesktop.login1.Session', {'LockedHint': dbus.Boolean(True)}, [])
        elif command == 'stop':
            loop.quit()
        connection.send('ok')
        return False

    def receive():
        while True:
            command = connection.recv()
            GLib.idle_add(apply, command)
            if command == 'stop':
                return

    threading.Thread(target=receive, daemon=True).start()
    connection.send('ready')
    loop.run()


def main():
    if os.environ.get('WAYLAND_DISPLAY') != 'mothership-clipboard-test':
        raise SystemExit('Run only in the isolated test session.')
    # Keep services in another process: a synchronous call to the same D-Bus
    # connection that owns a service cannot dispatch its own method handler.
    import dbus
    context = multiprocessing.get_context('spawn')
    connection, child = context.Pipe()
    service = context.Process(target=serve, args=(child,), daemon=True)
    service.start()
    assert connection.poll(5) and connection.recv() == 'ready'

    def command(value):
        connection.send(value)
        assert connection.poll(5) and connection.recv() == 'ok'

    def wait_for(predicate):
        deadline = time.monotonic() + 3
        while not predicate() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert predicate()

    module = Path(__file__).resolve().parents[1] / 'share/mothership-glass/clipboard'
    sys.path.insert(0, str(module))
    from session import SessionGuard
    try:
        with mock.patch.object(dbus, 'SystemBus', side_effect=dbus.SessionBus):
            guard = SessionGuard()
            try:
                assert guard.unlocked(), 'Fresh local Wayland session was not recognized'
                initial = guard.epoch
                command('screen-lock')
                wait_for(lambda: guard.epoch > initial)
                assert not guard.unlocked()
                command('screen-unlock')
                assert guard.unlocked()
                command('sleep')
                wait_for(lambda: guard.sleeping)
                assert not guard.unlocked()
                command('wake')
                wait_for(lambda: not guard.sleeping)
                assert guard.unlocked()
                initial = guard.epoch
                command('logind-lock')
                wait_for(lambda: guard.epoch > initial)
                assert not guard.unlocked()
            finally:
                guard.close()
    finally:
        command('stop')
        service.join(timeout=5)
        if service.is_alive():
            service.terminate()
            service.join(timeout=2)
        connection.close()
    print('Isolated D-Bus session checks passed: active Wayland session, screen lock, sleep/wake and logind lock.')


if __name__ == '__main__':
    main()
