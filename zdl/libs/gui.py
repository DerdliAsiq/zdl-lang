"""tkinter tabanlı pencere ve çizim köprüsü.

`import gui` ile yüklenir; tkinter yalnızca kullanılınca içe aktarılır
(PyPy'da `_tkinter` bulunmayabilir). Python nesneleri dışarı verilmez:
bütün widget'lar `Native` alt sınıflarıyla sarılır."""


def _safe(fn):
    from ..errors import ZdlError, python_error
    try:
        return fn()
    except ZdlError:
        raise
    except Exception as e:
        raise python_error(e) from None


def gui():  # Python: tkinter
    try:
        import tkinter as tk
    except ImportError:
        raise OSError("gui requires a Python build with tkinter") from None

    from ..errors import ZdlError, python_error
    from ..runtime import to_string
    from . import Native

    class Widget(Native):
        def __init__(self, value, window=None):
            self._v = value
            self._window = window

        def __str__(self):
            return f"<{type(self).__name__}>"

        def destroy(self):
            _safe(self._v.destroy)

        def config(self, **options):
            _safe(lambda: self._v.configure(**options))
            if self._window is not None:
                self._window._raise_pending()

        def pack(self, **options):
            _safe(lambda: self._v.pack(**options))

        def grid(self, **options):
            _safe(lambda: self._v.grid(**options))

    class Canvas(Widget):
        def line(self, x1, y1, x2, y2, **options):
            return _safe(lambda: self._v.create_line(x1, y1, x2, y2, **options))

        def rectangle(self, x1, y1, x2, y2, **options):
            return _safe(lambda: self._v.create_rectangle(x1, y1, x2, y2, **options))

        def oval(self, x1, y1, x2, y2, **options):
            return _safe(lambda: self._v.create_oval(x1, y1, x2, y2, **options))

        def text(self, x, y, text, **options):
            return _safe(lambda: self._v.create_text(x, y, text=to_string(text),
                                                     **options))

        def clear(self):
            _safe(lambda: self._v.delete("all"))

    class Control(Widget):
        def text(self):
            return _safe(lambda: to_string(self._v.cget("text")))

        def set_text(self, text):
            _safe(lambda: self._v.configure(text=to_string(text)))

    class Button(Control):
        def invoke(self):
            _safe(self._v.invoke)
            if self._window is not None:
                self._window._raise_pending()

    class Label(Control):
        pass

    class Entry(Control):
        def value(self):
            return _safe(lambda: to_string(self._v.get()))

        def set_value(self, text):
            _safe(lambda: self._v.delete(0, "end"))
            _safe(lambda: self._v.insert(0, to_string(text)))

    class Window(Native):
        def __init__(self, title="ZDL", width=640, height=480):
            try:
                root = tk.Tk()
            except Exception as e:
                raise python_error(e) from None
            root.title(to_string(title))
            root.geometry(f"{int(width)}x{int(height)}")
            self._v = root
            self._pending = None
            root.report_callback_exception = self._on_callback_error

        def __str__(self):
            return f"<Window {_safe(lambda: to_string(self._v.title()))}>"

        def _on_callback_error(self, exc, value, tb):
            self._pending = value if isinstance(value, ZdlError) else python_error(value)

        def _raise_pending(self):
            error, self._pending = self._pending, None
            if error is not None:
                raise error

        def _callback(self, fn):
            def run(*args):
                try:
                    fn(*args)
                except ZdlError as e:
                    self._pending = e
                except Exception as e:
                    self._pending = python_error(e)
            return run

        def title(self, value=None):
            if value is None:
                return _safe(lambda: to_string(self._v.title()))
            _safe(lambda: self._v.title(to_string(value)))

        def size(self, width, height):
            _safe(lambda: self._v.geometry(f"{int(width)}x{int(height)}"))

        def canvas(self, **options):
            return Canvas(_safe(lambda: tk.Canvas(self._v, **options)), self)

        def button(self, text="", on_click=None, **options):
            command = None if on_click is None else self._callback(on_click)
            return Button(_safe(lambda: tk.Button(self._v, text=to_string(text),
                                                  command=command, **options)), self)

        def label(self, text="", **options):
            return Label(_safe(lambda: tk.Label(self._v, text=to_string(text),
                                                **options)), self)

        def entry(self, text="", **options):
            widget = Entry(_safe(lambda: tk.Entry(self._v, **options)), self)
            if text:
                widget.set_value(text)
            return widget

        def after(self, ms, fn):
            return _safe(lambda: self._v.after(int(ms), self._callback(fn)))

        def update(self):
            _safe(lambda: self._v.update())
            self._raise_pending()

        def run(self):
            _safe(lambda: self._v.mainloop())
            self._raise_pending()

        def close(self):
            _safe(lambda: self._v.destroy())

    return {"Window": Window, "Canvas": Canvas, "Button": Button,
            "Label": Label, "Entry": Entry}
