"""The player's sound controls: a button muting the game and a slider for its volume, in the main
menu and in the menu of a game (railroads.ui.game_menu), kept between games (railroads.ui.sound)."""

from imgui_bundle import icons_fontawesome_4 as fa
from imgui_bundle import imgui

from railroads.ui.sound import SOUND
from railroads.ui.theme import tip, toggle_button


def speaker_icon() -> str:
    """The speaker as loud as the game is: crossed out while muted."""
    if SOUND.muted or SOUND.volume <= 0:
        return fa.ICON_FA_VOLUME_OFF
    return fa.ICON_FA_VOLUME_UP if SOUND.volume >= 0.5 else fa.ICON_FA_VOLUME_DOWN


def draw_sound_controls(width: float) -> None:
    """The mute button and the volume slider on one line, `width` wide together."""
    if toggle_button(f"{speaker_icon()}##mute", not SOUND.muted, "Sound on or off"):
        SOUND.set(muted=not SOUND.muted)
    imgui.same_line()
    imgui.set_next_item_width(max(60.0, width - imgui.get_item_rect_size().x - 8))
    imgui.begin_disabled(SOUND.muted)
    changed, volume = imgui.slider_float(
        "##volume", SOUND.volume * 100, 0.0, 100.0, "Volume %.0f%%", imgui.SliderFlags_.always_clamp
    )
    imgui.end_disabled()
    if changed:
        SOUND.set(volume=volume / 100)
    tip("How loud the game is")
