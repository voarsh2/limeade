import os

from . import OnPath

import limeade

TEST_MODULE = """\
class X:
    def foo(self):
        return 1

def foo():
    return 1

x = 1
"""


def test_refresh_mutate(tmpdir):
    p = tmpdir / "mod_b.py"
    p.write_text(TEST_MODULE, encoding='utf8')

    with OnPath(tmpdir):
        import mod_b

        assert mod_b.x == 1
        assert mod_b.foo() == 1

        x = mod_b.X()
        assert x.foo() == 1

        p.write_text(TEST_MODULE.replace('1', '2'), encoding='utf8')
        mtime = os.stat(str(p)).st_mtime
        os.utime(str(p), (mtime + 2, mtime + 2))

        limeade.refresh([mod_b], mutate=True)

        assert mod_b.x == 2
        assert mod_b.foo() == 2

        assert x.foo() == 2


def test_refresh_preserves_super_methods(tmpdir):
    p = tmpdir / "mod_c.py"
    p.write_text("""\
class A:
    def foo(self):
        return 1

class B(A):
    def foo(self):
        return super().foo() + 1
""", encoding='utf8')

    with OnPath(tmpdir):
        import mod_c

        obj = mod_c.B()
        assert obj.foo() == 2

        p.write_text("""\
class A:
    def foo(self):
        return 2

class B(A):
    def foo(self):
        return super().foo() + 2

    def bar(self):
        return super().foo() + 10
""", encoding='utf8')
        mtime = os.stat(str(p)).st_mtime
        os.utime(str(p), (mtime + 2, mtime + 2))

        limeade.refresh([mod_c], mutate=True)

        assert obj.foo() == 4
        assert not hasattr(obj, "bar")


def test_refresh_redefines_class_when_bases_change(tmpdir):
    p = tmpdir / "mod_d.py"
    p.write_text("""\
_events = globals().setdefault("_events", [])

class A:
    def foo(self):
        return "A"

class B:
    def foo(self):
        return "B"

class C(A):
    _events.append("C")
    pass
""", encoding='utf8')

    with OnPath(tmpdir):
        import mod_d

        old_class = mod_d.C
        old_obj = old_class()
        assert old_obj.foo() == "A"

        p.write_text("""\
class A:
    def foo(self):
        return "A2"

class B:
    def foo(self):
        return "B2"

class C(B):
    _events.append("C")
    pass
""", encoding='utf8')
        mtime = os.stat(str(p)).st_mtime
        os.utime(str(p), (mtime + 2, mtime + 2))

        limeade.refresh([mod_d], mutate=True)

        assert mod_d.C is not old_class
        assert mod_d.C.__bases__ == (mod_d.B,)
        assert mod_d.C().foo() == "B2"
        assert old_obj.foo() == "A2"
        assert mod_d._events == ["C", "C"]


def test_refresh_redefines_class_when_slots_change(tmpdir):
    p = tmpdir / "mod_e.py"
    p.write_text("""\
class C:
    __slots__ = ("value",)
""", encoding='utf8')

    with OnPath(tmpdir):
        import mod_e

        old_class = mod_e.C
        old_obj = old_class()
        old_obj.value = 1

        p.write_text("""\
class C:
    __slots__ = ("value", "extra")
""", encoding='utf8')
        mtime = os.stat(str(p)).st_mtime
        os.utime(str(p), (mtime + 2, mtime + 2))

        limeade.refresh([mod_e], mutate=True)

        assert mod_e.C is not old_class
        assert old_obj.__class__ is old_class
        mod_e.C().extra = 2


def test_refresh_recreates_classes_with_custom_metaclass_bases(tmpdir):
    p = tmpdir / "mod_f.py"
    p.write_text("""\
class Meta(type):
    pass

class CustomBase(metaclass=Meta):
    pass

class PlainBase:
    pass

class C(PlainBase, CustomBase):
    pass
""", encoding='utf8')

    with OnPath(tmpdir):
        import mod_f

        old_class = mod_f.C

        p.write_text("""\
class Meta(type):
    pass

class CustomBase(metaclass=Meta):
    pass

class PlainBase:
    pass

class C(PlainBase, CustomBase):
    marker = True
""", encoding='utf8')
        mtime = os.stat(str(p)).st_mtime
        os.utime(str(p), (mtime + 2, mtime + 2))

        limeade.refresh([mod_f], mutate=True)

        assert mod_f.C is not old_class
        assert mod_f.C.marker is True
