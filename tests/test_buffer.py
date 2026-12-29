"""Tests for DoubleBuffer."""

from driveplay.render.buffer import DoubleBuffer, Rect


def test_swap_exchanges_buffers():
    db = DoubleBuffer(2, 2)
    db.back[0] = 0xFF
    assert db.front[0] == 0
    db.swap()
    assert db.front[0] == 0xFF
    assert db.back[0] == 0


def test_dirty_rects_empty_when_identical():
    db = DoubleBuffer(4, 4)
    assert db.dirty_rects() == []


def test_dirty_rects_single_pixel():
    db = DoubleBuffer(4, 4)
    bpp = db.bpp
    db.front[0:bpp] = b"\xff" * bpp
    rects = db.dirty_rects()
    assert len(rects) == 1
    assert rects[0] == Rect(x=0, y=0, w=1, h=1)


def test_dirty_rects_span():
    db = DoubleBuffer(8, 2)
    bpp = db.bpp
    for x in range(2, 5):
        off = x * bpp
        db.front[off : off + bpp] = b"\xaa" * bpp
    rects = db.dirty_rects()
    assert len(rects) == 1
    assert rects[0] == Rect(x=2, y=0, w=3, h=1)


def test_dirty_rects_multiple_rows():
    db = DoubleBuffer(4, 4)
    bpp = db.bpp
    stride = db.stride
    db.front[0:bpp] = b"\x01" * bpp
    row2_off = 2 * stride + 3 * bpp
    db.front[row2_off : row2_off + bpp] = b"\x02" * bpp
    rects = db.dirty_rects()
    assert len(rects) == 2
    assert rects[0].y == 0
    assert rects[1].y == 2


def test_swap_then_dirty():
    db = DoubleBuffer(2, 2)
    bpp = db.bpp
    db.back[0:bpp] = b"\xff" * bpp
    db.swap()
    rects = db.dirty_rects()
    assert len(rects) == 1
