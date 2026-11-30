from railroads.ui.glyphs import TEXTURE, Glyph, glyph_pixels


def test_a_glyph_is_white_shaped_by_its_opacity() -> None:
    pixels = glyph_pixels(Glyph.COW)

    assert pixels.shape == (TEXTURE, TEXTURE, 4)
    assert (pixels[..., :3] == 255).all()
    assert 0 < (pixels[..., 3] > 128).mean() < 1


def test_the_cows_eyes_are_holes_in_its_head() -> None:
    pixels = glyph_pixels(Glyph.COW)
    eye = (226 * TEXTURE // 512, 204 * TEXTURE // 512)
    cheek = (290 * TEXTURE // 512, 256 * TEXTURE // 512)

    assert pixels[eye][3] < 128
    assert pixels[cheek][3] > 200
