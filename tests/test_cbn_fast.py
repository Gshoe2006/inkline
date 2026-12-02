"""The numpy region steps in inkengine/cbn.py against the pixel-by-pixel reference (tests/cbn_reference.py):
the same regions, numbered the same way, the same 32-bit distances and the same merges, numbers and ties."""

import numpy as np
import pytest

import cbn_reference as ref
from inkengine import cbn


def grids():
    rng = np.random.default_rng(11)
    for n in range(30):
        w, h = int(rng.integers(3, 60)), int(rng.integers(3, 60))
        k = int(rng.integers(2, 7))
        blob = int(rng.integers(1, 6))
        small = rng.integers(-1 if n % 3 == 0 else 0, k, (h // blob + 1, w // blob + 1))
        g = np.repeat(np.repeat(small, blob, 0), blob, 1)[:h, :w]
        noise = rng.random((h, w)) < 0.05
        g = np.where(noise, rng.integers(0, k, (h, w)), g)
        yield pytest.param(g.reshape(-1).tolist(), w, h, k, id=f"{w}x{h}-k{k}-{n}")


GRIDS = list(grids())


@pytest.mark.parametrize("val, w, h, k", GRIDS)
def test_mode_filter(val, w, h, k):
    assert cbn.mode_filter(val, w, h, k).tolist() == ref.mode_filter(val, w, h, k).tolist()


@pytest.mark.parametrize("val, w, h, k", GRIDS)
def test_mode_filter_in_numpy(val, w, h, k, monkeypatch):
    """Without the Rust module's mode_filter (or with one built before it had it): the numpy code, the same answer."""
    monkeypatch.setattr(cbn, "fn", lambda name: None)
    assert cbn.mode_filter(val, w, h, k).tolist() == ref.mode_filter(val, w, h, k).tolist()


@pytest.mark.parametrize("val, w, h, k", GRIDS)
def test_regions_and_distances(val, w, h, k):
    want, n = ref.components(val, w, h)
    got, m = cbn.components(val, w, h)
    assert (got.tolist(), m) == (want, n)
    d_want = ref.distance(want, w, h)
    d_got = cbn.distance(got, w, h)
    assert d_got.tobytes() == bytes(d_want)          # bit for bit
    assert cbn.region_info(got, m, val, w, h) == ref.region_info(want, n, val, w, h)


@pytest.mark.parametrize("val, w, h, k", GRIDS)
def test_merge_and_spots(val, w, h, k):
    for min_r in (1.5, 2.2, 3.7):
        want_label, want_info = ref.merge(list(val), w, h, min_r)
        label, info, d = cbn.merge(val, w, h, min_r)
        assert label.tolist() == want_label and info == want_info
        assert cbn.spots(label, info, w, h, min_r, 6, d) == ref.spots(want_label, want_info, w, h, min_r, 6)


@pytest.mark.parametrize("val, w, h, k", GRIDS[::3])
def test_regions_merge_and_channels_in_numpy(val, w, h, k, monkeypatch):
    """Without the Rust module's region steps (or with one built before it had them): the numpy code, the same
    regions, figures and merges."""
    monkeypatch.setattr(cbn, "fn", lambda name: None)
    test_regions_and_distances(val, w, h, k)
    test_merge_and_spots(val, w, h, k)


def test_the_colour_channels_are_the_same_with_and_without_rust(monkeypatch):
    """The photo's channels after contrast and brightness: the Rust module's, bit for bit the numpy code's."""
    from inkengine.fast import fn
    if fn("cbn_channels") is None:
        pytest.skip("the Rust module isn't installed, or was built before it had cbn_channels")
    rng = np.random.default_rng(5)
    rgba = rng.integers(0, 256, 40000 * 4).astype(np.uint8)
    rgba[3::16] = 0   # some see-through pixels, and some part-see-through
    for ct, br in ((1.0, 0), (1.37, -12), (0.6, 25.5)):
        D = rgba.reshape(-1, 4).astype(np.float64)
        al = D[:, 3] / 255
        want = [np.minimum(255, np.maximum(0, ((D[:, c] * al + 255 * (1 - al)) - 128) * ct + 128 + br))
                .astype(np.float32) for c in range(3)]
        got = fn("cbn_channels")(rgba, float(ct), float(br))
        assert all(g.tobytes() == x.tobytes() for g, x in zip(got, want))
