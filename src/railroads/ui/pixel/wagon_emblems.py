"""The little pictures painted on steel wagons and containers to tell what they carry: an apple, a
cup of tea, a drop of oil (EMBLEMS), each a drawing as in railroads.ui.pixel.wagon_doors."""

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, shade
from railroads.ui.pixel.wagon_doors import STOCKS, Thing

LEAF: RGB = (86, 160, 64)
WHITE: RGB = (255, 253, 246)
DARK: RGB = (48, 42, 46)


def _drawn(drawing: str, **tints: RGB) -> Thing:
    return Thing(drawing, tints)


SACK = "..tt.. .ssss. ssssss sbbbbs sbbbbs ssssss"

EMBLEMS: dict[Good, Thing] = {
    Good.WHEAT: _drawn("..y.. y.y.y .yyy. y.y.y .yyy. ..s.. ..s..", y=(226, 160, 40), s=(150, 112, 40)),
    Good.APPLES: _drawn("...g.. ..sg.. .rrrr. rrrrrd rcrrrd rrrrrd .rrdd.", r=(224, 50, 44), d=(168, 30, 34), c=(250, 150, 130), g=LEAF, s=(104, 70, 40)),
    Good.ORANGES: _drawn("...gg. ..sg.. .oooo. oooood ocoood oooood .oodd.", o=(248, 146, 36), d=(212, 106, 20), c=(255, 206, 130), g=LEAF, s=(104, 70, 40)),
    Good.BANANAS: _drawn("......s .....yy .....yy y...yyy yyyyyy. .ydddy. ..yyy..", y=(250, 214, 66), d=(216, 168, 40), s=(110, 90, 40)),
    Good.DATES: _drawn("g..g..g .ggggg. gg.s.gg g..s..g ..dsd.. ..ds... ...s...", g=LEAF, s=(140, 98, 58), d=(124, 64, 34)),
    Good.GRAPES: _drawn("..s.g. ..sgg. pppppp .pqpp. .pppp. ..pp.. ..pp..", p=(132, 70, 158), q=(190, 140, 214), g=LEAF, s=(104, 78, 48)),
    Good.SUGAR: _drawn("g..g. .gg.g ..gg. ..c.. .cc.. .c.c. .c.c.", g=LEAF, c=(176, 190, 92)),
    Good.HONEY: _drawn("..kk.. .hhhh. .kkkk. hhhhhh kkkkkk hhhddh hhhddh", h=(250, 188, 62), k=(206, 140, 36), d=(70, 44, 28)),
    Good.FISH: _drawn(".......s .ssss.ss sessssss sssssss. .ssss.ss .......s", s=(96, 156, 204), e=(24, 34, 48)),
    Good.CANS: _drawn("tttttt aaaaaa aawwaa aawwaa aaaaaa tttttt", t=(150, 156, 164), a=(230, 110, 50), w=WHITE),
    Good.BREAD: _drawn(".bbbbbb. bbcbcbcb bcbcbcbb bbbbbbbb .dddddd.", b=(216, 142, 70), c=(250, 206, 142), d=(168, 98, 44)),
    Good.COAL: _drawn("..kk.. .kkwk. kkkkkk kwkkkk kkkkkk .kkkk.", k=(44, 44, 50), w=(120, 124, 136)),
    Good.OIL: _drawn("..k.. ..k.. .kkk. kkkkk kwkkk kwwkk .kkk.", k=(40, 38, 46), w=(150, 156, 172)),
    Good.FUEL: _drawn("..r... ..rr.. .rrr.r rrorrr royorr royyor .oyyo.", r=(226, 66, 40), o=(250, 146, 40), y=(255, 224, 110)),
    Good.GAS: _drawn("..b... ..bb.. .bbb.b bbcbbb bcwcbb bcwwcb .cwwc.", b=(52, 110, 200), c=(116, 178, 240), w=WHITE),
    Good.CHEMICALS: _drawn("..ww.. ..ww.. ..ww.. .wggw. wggggw gggggg gggggg", w=(176, 190, 196), g=(96, 186, 72)),
    Good.SALT: _drawn("..gg.. .gggg. .wwww. .wbbw. .wbbw. .wwww. .wwww.", g=(150, 158, 168), w=(216, 224, 232), b=(52, 96, 170)),
    Good.FERTILISER: _drawn("gg...gg .gg.gg. ..ggg.. ...g... ...g... .ttttt. ttttttt", g=LEAF, t=(130, 88, 52)),
    Good.CEMENT: _drawn(SACK, t=(120, 120, 124), s=(176, 176, 172), b=(206, 70, 52)),
    Good.RICE: _drawn("...w..k. .wwwwwk. wwwwwwww rrrrrrrr .rrrrrr. ..rrrr..", w=WHITE, r=(198, 60, 48), k=(130, 90, 54)),
    Good.SOYBEANS: _drawn(".....gg ...gggg .ggyygg gyyggg. gyygg.. ggg....", g=(112, 158, 60), y=(226, 214, 120)),
    Good.MAIZE: _drawn("..yy.. .yoyy. .yyoy. gyoyyg gyyoyg .gyyg. ..gg..", y=(252, 208, 64), o=(226, 160, 34), g=LEAF),
    Good.COFFEE: _drawn(".s.s.... ..s.s... wwwwww.. wkkkkwww wwwwww.w wwwwwwww .wwww...", s=(170, 160, 150), w=(238, 232, 220), k=(96, 56, 34)),
    Good.COCOA: _drawn("..ss... .oooo.. oodoood odooodo odooodo oodoood .oooo..", o=(206, 110, 44), d=(150, 70, 28), s=(110, 78, 46)),
    Good.TEA: _drawn("...g... ..ggg.. ..gdg.. g.gdg.g gg.d.gg .ggdgg. ..gdg..", g=(96, 168, 72), d=(56, 112, 48)),
    Good.WAX: _drawn("...o. ..oy. ...k. ..ww. ..ww. ..wv. ..wv. .bbbb", o=(250, 130, 40), y=(255, 224, 110), k=DARK, w=(250, 236, 190), v=(216, 190, 130), b=(176, 130, 60)),
    Good.INCENSE: _drawn("..g.g.. ...g.g. ...p... .p.p.p. pp.p.pp .ppppp. ..ppp..", g=(180, 176, 184), p=(178, 110, 206)),
    Good.SILK: _drawn("p..k..p ppp.ppp pqpkpqp .ppkpp. .qpkpq. pp...pp", p=(214, 90, 130), q=(255, 200, 216), k=DARK),
    Good.PORCELAIN: _drawn(".bbbb. ..ww.. .wwww. wbwwbw wwbbww wbwwbw .wwww. ..bb..", b=(48, 92, 190), w=(226, 234, 246)),
    Good.REFINED_SUGAR: _drawn("...w... ..www.. ..wwv.. .wwwvv. .wwwvv. bbbbbbb bbbbbbb", w=WHITE, v=(208, 216, 230), b=(64, 96, 176)),
    Good.PAPER: _drawn("wwwww. wggwww wwwwww wggggw wwwwww wggggw wwwwww", w=(236, 238, 240), g=(130, 138, 150)),
    Good.NEWSPAPERS: _drawn("wwwwwwww wkkkkkkw wwwwwwww wggwrrrw wggwrrrw wggwwwww wggwgggw", w=(234, 234, 230), k=DARK, g=(140, 140, 140), r=(176, 120, 80)),
    Good.MEAT: _drawn(".rrr... rrrrr.. rfrrrr. rrrrrr. .rrrrww ....www .....ww", r=(222, 78, 70), f=(255, 190, 176), w=(226, 214, 194)),
    Good.SAUSAGES: _drawn("ss....ss rrr..rrr .rrrrrr. ..rrrr.. ss....ss rrr..rrr .rrrrrr. ..rrrr..", r=(206, 84, 56), s=(120, 60, 40)),
    Good.DAIRY: _drawn("....yy. ..yyyyy yyyyyyy oyyoyyo yyoyyyy oyyyyoy", y=(252, 210, 90), o=(214, 158, 46)),
    Good.EGGS: _drawn("..ww... .wwww.. .wwwwyy wwwwyyy wwwwyyy .wwyyyy ...yyy.", w=(238, 230, 214), y=(226, 186, 130)),
    Good.MILK: _drawn("..bb.. ..ww.. .wwww. wwwwww wbbbbw wwwwww wwwwww", w=(220, 230, 240), b=(60, 116, 200)),
    Good.JUICE: _drawn(".....r. ....r.. wwwwrw. oooooo. oooooo. .oooo.. .oooo..", r=(214, 60, 60), w=(236, 226, 206), o=(250, 150, 40)),
    Good.WINE: _drawn("w....w wrrrrw wrrrrw .wrrw. ..ww.. ..ww.. .wwww.", w=(196, 190, 200), r=(156, 30, 64)),
    Good.BEER: _drawn(".wwww.. wwwwww. aaaaakk acaaa.k acaaa.k acaaakk aaaaa..", w=WHITE, a=(236, 160, 50), c=(255, 214, 120), k=(190, 130, 50)),
    Good.SOY_SAUCE: _drawn("..rr.. ..kk.. .kkkk. .krrk. kkrrkk kkrrkk kkkkkk", r=(220, 60, 48), k=(84, 46, 34)),
    Good.FURNITURE: _drawn("bb..... bb..... bb..... bbbbbb. bccccb. b....b. b....b.", b=(150, 92, 50), c=(206, 90, 80)),
    Good.ELECTRONICS: _drawn(".k...k.. ..k.k... aaaaaaaa accccbba accccbra accccbba aaaaaaaa", k=DARK, a=(130, 92, 64), b=(84, 62, 50), c=(96, 196, 222), r=(240, 80, 60)),
    Good.RUBBER: _drawn("..kkk.. .kkgkk. kkg.gkk kg...gk kkg.gkk .kkgkk. ..kkk..", k=(58, 56, 58), g=(130, 128, 130)),
    Good.LEATHER: _drawn("l.l.l.l .lllll. lllllll .lldll. lllllll .lllll. l..l..l", l=(176, 112, 62), d=(130, 76, 40)),
    Good.GOODS: _drawn("llllllll laaaaaal lalaalal laallaal laallaal lalaalal laaaaaal llllllll", l=(120, 84, 48), a=(222, 176, 112)),
    Good.LUXURIES: _drawn(".b.b.b. ..b.b.. .wwwww. wwcwwdw .wcwdw. ..wdw.. ...w...", w=(120, 200, 240), c=WHITE, d=(64, 140, 206), b=(250, 208, 96)),
    Good.GOLD: _drawn("..yyy.. .yyyyy. .ooooo. yyy.yyy yyyyyyy ooooooo", y=(255, 214, 84), o=(214, 154, 40)),
    Good.SILVER: _drawn("..yyy.. .yyyyy. .ooooo. yyy.yyy yyyyyyy ooooooo", y=(232, 238, 246), o=(164, 174, 190)),
    Good.DIAMONDS: _drawn(".wcwcw. cwwcwwd .cwcwd. ..cwd.. ...d...", w=WHITE, c=(150, 220, 246), d=(84, 160, 214)),
    Good.PLASTICS: _drawn("..rr.. ..bb.. .bbbb. bbccbb bbwwbb bbwwbb bbbbbb", r=(230, 66, 60), b=(70, 156, 226), c=(170, 216, 250), w=WHITE),
    Good.TOFU: _drawn("..wwwww .wwwwvv wwwwvvv wwwwvvv wwwwvv. wwwwv..", w=(255, 252, 240), v=(200, 206, 212)),
    Good.MISO: _drawn(".s..s.. ..s..s. rrrrrrr rmmmmmr .rrrrr. ..rrr..", s=(170, 160, 150), r=(176, 56, 44), m=(222, 170, 96)),
    Good.SAKE: _drawn("..rr.. ..ww.. .wwww. wwrrww wrrrrw wwrrww wwwwww", r=(214, 46, 44), w=(230, 226, 214)),
    Good.COTTON: _drawn(".ww.ww. wwwwwww wwwvwww .wwvww. ..bvb.. ..bbb.. ...b...", w=WHITE, v=(206, 206, 210), b=(130, 88, 52)),
    Good.COLA: _drawn(".rr. .kk. .kk. kkkk wwww wrrw wwww kkkk", k=(104, 52, 36), w=WHITE, r=(222, 40, 44)),
    Good.VODKA: _drawn(".rr. .gg. .gg. gggg wwww wrrw wwww gggg", g=(140, 190, 220), w=WHITE, r=(214, 46, 50)),
    Good.CLOTHES: _drawn("aa...aa aaabaaa aaaaaaa a.aaa.a ..aaa.. ..aaa.. ..aaa..", a=(236, 120, 166), b=(190, 70, 116)),
    Good.FURS: _drawn("..a.a.. .aaaaa. aaaaaaa ..aaa.. ..aaa.. aaaaaaa .a.a.a. ...c...", a=(176, 104, 58), c=(240, 226, 206)),
    Good.WOOL: _drawn(".wwwww. wwwwwwk wwwwwkk wwwwww. .w.w.w. .k...k.", w=(240, 236, 222), k=DARK),
}  # fmt: skip


def emblem_of(good: Good) -> Thing | None:
    """What is painted on a good's wagon: its own picture, or the first thing in its van's door."""
    stock = STOCKS.get(good)
    return EMBLEMS.get(good) or (stock.things[0] if stock is not None else None)


# The background an emblem stands on: pale, unless the thing is.
def ground_of(good: Good) -> RGB:
    pale = {Good.SALT, Good.REFINED_SUGAR, Good.TOFU, Good.PORCELAIN, Good.MILK, Good.COTTON, Good.WOOL, Good.EGGS, Good.SILVER, Good.DIAMONDS, Good.LUXURIES, Good.RICE, Good.WINE, Good.SAKE, Good.COFFEE, Good.PAPER, Good.NEWSPAPERS, Good.VODKA}  # fmt: skip
    return (70, 96, 140) if good in pale else shade(WHITE, 0.98)
