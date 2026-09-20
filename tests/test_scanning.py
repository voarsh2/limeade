import os

from . import OnPath

from limeade.scanning import scan_one


def test_source(tmpdir):
    p = tmpdir / "mod_a.py"
    p.write_text('x = 1', encoding='utf8')

    with OnPath(tmpdir):
        import mod_a

        assert not scan_one(mod_a)

        p.write_text('x = 2', encoding='utf8')
        mtime = os.stat(str(p)).st_mtime
        os.utime(str(p), (mtime + 2, mtime + 2))

        assert scan_one(mod_a)
