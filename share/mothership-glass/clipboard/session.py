import os
import threading


def session_snapshot():
    import dbus
    user_bus = dbus.SessionBus()
    screen = dbus.Interface(user_bus.get_object('org.freedesktop.ScreenSaver', '/ScreenSaver'), 'org.freedesktop.ScreenSaver')
    if screen.GetActive(timeout=2):
        return False, None
    system_bus = dbus.SystemBus()
    manager = dbus.Interface(system_bus.get_object('org.freedesktop.login1', '/org/freedesktop/login1'), 'org.freedesktop.login1.Manager')
    user_path = manager.GetUser(os.getuid(), timeout=2)
    user = dbus.Interface(system_bus.get_object('org.freedesktop.login1', user_path), 'org.freedesktop.DBus.Properties')
    display = user.Get('org.freedesktop.login1.User', 'Display', timeout=2)
    if not display[0] or str(display[1]) == '/':
        return False, None
    properties = dbus.Interface(system_bus.get_object('org.freedesktop.login1', display[1]), 'org.freedesktop.DBus.Properties').GetAll('org.freedesktop.login1.Session', timeout=2)
    allowed = bool(properties.get('Active')) and not bool(properties.get('LockedHint', True)) and not bool(properties.get('Remote', True)) and properties.get('Type') == 'wayland'
    return allowed, str(display[0])


class SessionGuard:
    def __init__(self):
        import dbus
        from dbus.mainloop.glib import DBusGMainLoop, threads_init
        from gi.repository import GLib
        threads_init()
        DBusGMainLoop(set_as_default=True)
        self.epoch = 0
        self.sleeping = False
        self.session_id = None
        self.bus = dbus.SessionBus()
        self.system = dbus.SystemBus()
        self.bus.add_signal_receiver(self.transition, signal_name='ActiveChanged', dbus_interface='org.freedesktop.ScreenSaver', bus_name='org.freedesktop.ScreenSaver')
        self.system.add_signal_receiver(self.sleep_transition, signal_name='PrepareForSleep', dbus_interface='org.freedesktop.login1.Manager', bus_name='org.freedesktop.login1')
        self.system.add_signal_receiver(self.properties_changed, signal_name='PropertiesChanged', dbus_interface='org.freedesktop.DBus.Properties', bus_name='org.freedesktop.login1')
        self.loop = GLib.MainLoop()
        self.thread = threading.Thread(target=self.loop.run, daemon=True)
        self.thread.start()

    def transition(self, *arguments):
        self.epoch += 1

    def sleep_transition(self, sleeping):
        self.sleeping = bool(sleeping)
        self.transition()

    def properties_changed(self, interface, changed, invalidated):
        if str(interface) == 'org.freedesktop.login1.Session' and any(key in changed or key in invalidated for key in ('Active', 'LockedHint')):
            self.transition()

    def unlocked(self):
        try:
            allowed, session_id = session_snapshot()
            if session_id != self.session_id:
                self.session_id = session_id
                self.transition()
            return allowed and not self.sleeping and self.thread.is_alive()
        except Exception:
            return False

    def close(self):
        self.loop.quit()
        self.thread.join(timeout=2)
