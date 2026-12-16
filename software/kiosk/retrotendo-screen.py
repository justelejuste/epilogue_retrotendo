#!/usr/bin/env python3
"""Retrotendo transition screen: shows the last frame of the animation (the title) full screen
as soon as the kiosk session starts, to hide the grey background while Playback loads.
It closes as soon as Playback comes to the front (or after 40 s).
"""
import os
import sys

IMG = os.path.expanduser("~/.local/share/retrotendo/background.png")
BG = "#0f0f0c"
MAX_SECONDS = 40


def gtk4():
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    from gi.repository import Gdk, GLib, Gtk

    def start(app):
        css = Gtk.CssProvider()
        rule = "window, picture { background: %s; }" % BG
        if hasattr(css, "load_from_string"):
            css.load_from_string(rule)
        else:
            css.load_from_data(rule.encode(), -1)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 800)
        w = Gtk.ApplicationWindow(application=app, title="Retrotendo")
        w.set_decorated(False)
        p = Gtk.Picture.new_for_filename(IMG)
        if hasattr(p, "set_content_fit"):
            p.set_content_fit(Gtk.ContentFit.COVER)
        w.set_child(p)
        w.set_cursor_from_name("none")

        # Closes as soon as another window (Playback) takes the front, so it never hides it.
        # Safety net: closes after MAX_SECONDS in any case.
        state = {"active": False}

        def focus(win, _p):
            if win.is_active():
                state["active"] = True
            elif state["active"]:
                app.quit()

        w.connect("notify::is-active", focus)
        GLib.timeout_add_seconds(MAX_SECONDS, lambda: app.quit() or False)
        # no fullscreen(): GNOME Kiosk only makes one window full screen at a time, and it must be
        # Playback. The full-screen size comes from ~/.config/gnome-kiosk/window-config.ini.
        w.set_default_size(2560, 1440)
        w.present()

    app = Gtk.Application(application_id="fr.retrotendo.Screen")
    app.connect("activate", start)
    app.run([])


def tk():
    import tkinter
    r = tkinter.Tk()
    r.title("Retrotendo")
    r.configure(background=BG, cursor="none")
    r.geometry("2560x1440+0+0")
    im = tkinter.PhotoImage(file=IMG)
    tkinter.Label(r, image=im, background=BG, borderwidth=0).place(relx=0.5, rely=0.5, anchor="center")
    r.mainloop()


for attempt in (gtk4, tk):        # tk: only if python3-tk is installed
    try:
        attempt()
        sys.exit(0)
    except Exception as e:  # library missing: try the next one
        print("retrotendo-screen:", attempt.__name__, "unavailable:", e, file=sys.stderr)
