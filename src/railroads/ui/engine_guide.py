"""What the game tells of its engines in words: the story of each one, and what each kind of
engine and each fuel is for, in full for the help and the README and in short for the buy screen."""

from railroads.sim.finance import ELECTRIC_TRACK_UPKEEP, WIRES_PRICE
from railroads.sim.trains import ENGINES, REFUEL_SECONDS, SLOWDOWN, Engine, Fuel, Kind, Power
from railroads.words import dollars

STORIES: dict[str, str] = {
    "penydarren": (
        "Richard Trevithick's engine pulled the first train ever moved by steam on rails, at the"
        " Penydarren ironworks in Wales on 21 February 1804. It drew ten tons of iron and 70 men,"
        " but it was so heavy that it broke the brittle cast iron rails."
    ),
    "catch_me": (
        "Trevithick's last railway engine ran round a circle of track in London in 1808, and"
        " anyone who paid could ride behind it: the first passengers to buy a ride on a steam"
        " train. The rails broke under it, and the show soon closed."
    ),
    "salamanca": (
        "The first steam engine to pay its way, built by Matthew Murray for the Middleton coal"
        " railway in Leeds. It pulls itself along by a cogwheel on a toothed rail, as few then"
        " trusted smooth wheels to grip, and it was the first with two cylinders."
    ),
    "puffing_billy": (
        "Built for the Wylam colliery near Newcastle, it took coal down to the river for almost 50"
        " years and showed that smooth wheels grip smooth rails. It is the oldest steam locomotive"
        " still in existence."
    ),
    "locomotion": (
        "George and Robert Stephenson's engine pulled the opening train of the Stockton and"
        " Darlington in 1825, the first steam train to carry passengers on a public railway. Rods"
        " join its wheels, so that they slip less."
    ),
    "rocket": (
        "It won the Rainhill Trials of 1829, held to choose the engines of the Liverpool and"
        " Manchester Railway. Its boiler full of small tubes made far more steam than any before,"
        " and nearly every steam engine after it was built that way."
    ),
    "lion": (
        "Built in Leeds for the goods trains of the Liverpool and Manchester Railway. When its"
        " days on the line were over it pumped water at the Liverpool docks until the 1920s, and"
        " in 1953 it starred in the film The Titfield Thunderbolt."
    ),
    "novelty": (
        "The crowd's favourite at the Rainhill Trials of 1829: light, pretty and the fastest"
        " there, until it broke down and left the prize to the Rocket. It carries its own water"
        " and coke, so it counts as the first tank engine."
    ),
    "adler": (
        "Built by the Stephensons in Newcastle, it opened Germany's first steam railway in 1835,"
        " from Nuremberg to Fürth, and took nine minutes over it. It pulled up to nine carriages"
        " with 192 people, but coal was so dear there that horses still drew most of the trains."
    ),
    "coppernob": (
        "Named after the great copper dome over its firebox, it hauled iron ore and slate on the"
        " Furness Railway for over 50 years. Splinters of a bomb that fell on Barrow station in"
        " 1941 left holes in the copper that are still there."
    ),
    "met_a": (
        "It worked the first underground railway in the world, in London. In the tunnels it turned"
        " its used steam back into water in the side tanks instead of blowing it up the chimney,"
        " to keep the air a little clearer."
    ),
    "prussian_t3": (
        "A small, simple tank engine for German branch lines and yards. More than 1,500 were built"
        " from 1882 on, and many went on to work for factories: the last was withdrawn in Poland"
        " in 1988."
    ),
    "lbscr_e2": (
        "Ten were built in Brighton from 1913 to move goods wagons and empty carriages about. They"
        " were strong for their size but carried little water, so they kept to short trips."
    ),
    "pannier": (
        "The Great Western's maid of all work: 863 were built from 1929 to 1950 for yards, branch"
        " lines and local passenger trains. Its water hangs in two flat tanks either side of the"
        " boiler, like a donkey's panniers."
    ),
    "ge44": (
        "It weighs 44 tons for a reason: from 45 tons on, American railroads had to put a second"
        " man in the cab. With one driver and no fire to look after it was cheap to keep, just"
        " right for small yards and short lines."
    ),
    "class08": (
        "Britain's standard yard engine: almost a thousand were built from 1952, and around a"
        " hundred still work today. It is slow but very strong for its size, made to start heavy"
        " trains and stop them again all day long."
    ),
    "sm42": (
        "Poland's best known yard engine, built by Fablok in Chrzanów for 30 years from 1963."
        " Railwaymen call it Stonka, the potato beetle. It sorts wagons, runs short goods trains"
        " and is still met all over the country."
    ),
    "de10": (
        "Japan's diesel for yards and branch lines: 708 were built from 1966. Five axles spread"
        " its weight over light track, and it passes its power to the wheels through oil instead"
        " of electric motors."
    ),
    "mp15": (
        "Its name says what it is: MP for multi purpose, 15 for 1,500 horsepower. General Motors"
        " built it to sort wagons in American yards and then take them down the line itself,"
        " steadily enough for the open road."
    ),
    "df7": (
        "A six-axle diesel from Beijing, built from 1982 for the big Chinese yards and for heavy"
        " trains between them. Dongfeng, the name of China's diesels, means the east wind."
    ),
    "dg6": (
        "An old SM42 made new by Newag in Nowy Sącz: the frame stayed, the rest is modern. A"
        " cleaner engine, a low nose to see over and a computer in charge, and the driver can even"
        " run it by remote control from the ground."
    ),
    "railmotor": (
        "A small steam engine and a carriage in one body. It could be driven from either end, so"
        " it needed no turning at the end of a branch, and it stopped at tiny halts to win back"
        " the people the new trams had taken."
    ),
    "red_car": (
        "Red cars like this ran all over Los Angeles on the Pacific Electric, in the 1920s the"
        " largest electric railway in the world. The line to Long Beach opened in 1902, and whole"
        " towns grew up along the tracks."
    ),
    "aec_railcar": (
        "The Great Western's streamlined diesel railcars were nicknamed Flying Bananas. They"
        " served quiet lines a steam train was too dear for, with engines much like those of"
        " London's buses. This is No. 22, built in 1940."
    ),
    "et167": (
        "A two-car electric train of the Berlin S-Bahn, built from 1938 and quick away from its"
        " many stops. These trains outlived the war and the divided city: the last were retired in"
        " 2003."
    ),
    "budd_rdc": (
        "A railcar of stainless steel with its diesels under the floor. It let North American"
        " railroads keep running lines too quiet for a whole train, and several coupled together"
        " are driven from the front one. 398 were built."
    ),
    "vt98": (
        "The red railbus that kept the branch lines of West Germany open. It is light as a bus and"
        " cheap to run, so it paid where steam trains no longer did. With its sister types, some"
        " 3,300 cars were built."
    ),
    "en57": (
        "The train every Pole has ridden. Pafawag in Wrocław built over 1,400 of these three-car"
        " electric sets in more than 30 years, for city suburbs and long trips alike, and rebuilt"
        " ones still run."
    ),
    "kiha40": (
        "The diesel railcar of the Japanese countryside, 888 of them built from 1977. It is heavy"
        " and sturdy enough for the snows of the north, and it ran for over 40 years on lines with"
        " only a few passengers a day."
    ),
    "lint": (
        "A light diesel for country lines, built in Germany, with low floors to step straight in"
        " from the platform. Its name is short for the German for light innovative local railcar."
    ),
    "flirt": (
        "A light, fast electric from Switzerland, quick away from every stop. FLIRT stands for"
        " Fast Light Innovative Regional Train, and railways in more than 20 countries have bought"
        " it, the Polish ones among them."
    ),
    "impuls": (
        "Newag's electric train from Nowy Sącz, built from 2012 and now at work in most of Poland."
        " On trial one ran at over 220 km/h, the fastest any Polish train has gone."
    ),
    "planet": (
        "Robert Stephenson's next step after the Rocket: the cylinders moved to the front, under"
        " the smokebox, and the driving wheels to the back. It ran better and lasted longer, and"
        " engines were built to its plan for years."
    ),
    "general": (
        "The engine with eight wheels and a wood fire that opened up America. In 1862 Union"
        " raiders stole the General in Georgia, and its conductor chased them for 87 miles, at"
        " first on foot, until it ran out of wood and water."
    ),
    "midland_158a": (
        "Matthew Kirtley's engine for the Midland's expresses, built at Derby in 1866, its wheels held"
        " in deep frames outside them. Rebuilt later, it worked on into the 1940s, and it is"
        " kept at Butterley in the Midland's crimson lake."
    ),
    "gladstone": (
        "William Stroudley's express engine for the line from London to Brighton, with its two big"
        " driving wheels in front and none ahead of them. No. 214 Gladstone was the first of 36, and in"
        " 1927 a society bought it to save it: it stands in York in Stroudley's ochre."
    ),
    "sierra3": (
        "Built in 1891 and bought by a short line in the hills of California, it became the most"
        " filmed locomotive in the world. High Noon and Back to the Future Part III are two of its"
        " films."
    ),
    "gwr_4300": (
        "George Jackson Churchward's engine for any train on the Great Western, built from 1911: 342"
        " of them, as at home with goods as with passengers. Some went to France in the war of 1914,"
        " painted in the army's khaki."
    ),
    "flying_scotsman": (
        "Nigel Gresley's express engine for the line from London to Edinburgh, which it ran"
        " without a stop in 1928. In 1934 it became the first steam engine officially timed at 100"
        " miles an hour."
    ),
    "ae36": (
        "Switzerland has rivers and no coal, so it put up wires early. This engine's motors were"
        " too big to fit between the wheels, so they stand up in its body and turn them through"
        " rods, like a steam engine's."
    ),
    "p5a": (
        "The Pennsylvania Railroad's electric for any train. After a crash at a level crossing"
        " killed a driver, the last ones got a cab in the middle, safe behind a long nose: that is"
        " what Modified means."
    ),
    "sncf_141r": (
        "France came out of the war short of engines, and factories in America and Canada built it"
        " 1,340 of these. Seventeen went down with their ship in a storm; the rest pulled"
        " everything, everywhere, until the end of French steam."
    ),
    "f7": (
        "The round-nosed diesel that took over from steam across America. General Motors sold it"
        " for freight, but it pulled famous passenger trains just as well, and thousands were"
        " built in less than five years."
    ),
    "eu07": (
        "The workhorse of Poland's electric lines, grown from a British design and built at home"
        " from 1965. It takes passenger trains and freight alike, and after 60 years it is still"
        " seen every day."
    ),
    "su46": (
        "A Polish diesel from Cegielski in Poznań for the main lines without wires, at home with"
        " passengers and freight. Where older diesels carried a boiler for it, this one heats its"
        " coaches with electricity. Only 54 were built."
    ),
    "e60": (
        "General Electric built it for a coal railway in Arizona and then for Amtrak, to take over"
        " from the GG1. It was very strong, but it ran badly at high speed and was never let go as"
        " fast as planned."
    ),
    "db103": (
        "The flagship of West Germany's railways, red and cream and shaped for speed. From 1970 it"
        " led the best expresses at 200 km/h, and for 30 years no engine stood for fast trains the"
        " way it did."
    ),
    "db101": (
        "It took over Germany's Intercity trains from the Class 103: 145 were built from 1996 to"
        " 1999. Its modern motors pull harder and need less care, and when it brakes it sends"
        " power back into the wires."
    ),
    "eurorunner": (
        "Siemens' diesel for the lines without wires. Austria bought the first hundred and calls"
        " it Hercules; Lithuania runs a longer one with six axles."
    ),
    "eu44": (
        "A Siemens EuroSprinter bought to take Polish expresses to Berlin, where the wires carry"
        " another current. In Poland it is the Husarz, the winged hussar. In 2006 a sister engine"
        " reached 357 km/h, a world record for a locomotive."
    ),
    "dx_goods": (
        "John Ramsbottom's plain goods engine for the London and North Western. 943 were built,"
        " more than of any other steam engine in Britain, all from the same parts, so that"
        " mending them was quick."
    ),
    "empire": (
        "It worked the Virginia and Truckee in Nevada, the line that brought down the silver of"
        " the Comstock mines. It burns wood and shines with paint and brass, as engines did then,"
        " and stands today in a museum in Sacramento."
    ),
    "consolidation": (
        "The first engine of its kind, with eight driving wheels to take coal over the hills of"
        " Pennsylvania. It was named after the merger of two railways in 1866, and became the"
        " pattern for the freight engines of all America."
    ),
    "old_maud": (
        "America's first Mallet: two engines under one long boiler, jointed so that they follow"
        " the curves. In 1904 nothing was stronger. It pushed trains over the mountains of the"
        " Baltimore and Ohio, and its crews named it after a stubborn mule in the comics."
    ),
    "ty2": (
        "A German war engine, made simple so that it could be built fast: more than 6,000 were."
        " After the war over a thousand stayed in Poland as the Ty2, and they hauled its freight"
        " into the 1980s."
    ),
    "big_boy": (
        "25 of them were built to take freight over the mountains of Wyoming and Utah without a"
        " helper. Engine and tender are 40 metres long and weigh over 500 tonnes. One, No. 4014,"
        " has run again since 2019."
    ),
    "sd24": (
        "The first diesel from General Motors with a turbocharger as standard. The thin air of"
        " the mountains takes nothing from its 2,400 horsepower. This one wears the red of the"
        " Burlington."
    ),
    "gtel": (
        "A jet engine's cousin on rails: a gas turbine of 8,500 horsepower, burning oil too thick"
        " for a diesel. It was the strongest engine of its day, and so loud that it was called"
        " the Big Blow. When its fuel grew dear, it was gone."
    ),
    "et22": (
        "Poland's great freight engine: nearly 1,200 were built in Wrocław from 1969 to 1989."
        " Railwaymen call it Byk, the bull. Coal trains are its trade, but it has pulled"
        " passengers too."
    ),
    "centennial": (
        "The strongest diesel ever built on one frame: two engines, 6,600 horsepower and 30 metres"
        " long. It is named for the hundredth birthday, in 1969, of the first railway across"
        " America."
    ),
    "ac6000cw": (
        "6,000 horsepower from a single diesel, among the strongest there are. In Australia in"
        " 2001 eight of them moved the longest and heaviest train ever run: 7.3 km of iron ore"
        " wagons weighing almost 100,000 tonnes."
    ),
    "iore": (
        "Two halves that work as one. They bring iron ore from Kiruna in the far north of Sweden"
        " to the port of Narvik, 68 wagons and 8,600 tonnes at a time. Running loaded downhill,"
        " they make power as they brake."
    ),
    "sd70ace_t4": (
        "General Motors' old locomotive works built it to meet America's strictest rules on"
        " exhaust. For that it got a new kind of engine, after more than 70 years of building on"
        " the one before."
    ),
    "shen24": (
        "Six sections and 24 axles, built in China in 2020: the most powerful electric locomotive"
        " in the world. It takes coal trains of 10,000 tonnes through the hills on its own."
    ),
    "stirling": (
        "One pair of driving wheels over two metres tall sends Patrick Stirling's engine down the"
        " line from London to York. Its kind ran in the races to the north of 1888 and 1895, when"
        " railways fought over the fastest train to Scotland."
    ),
    "gcr_8b": (
        "John Robinson's express engine for the Great Central, and one of the most handsome of its"
        " day. Its crews called it the Jersey Lily, after the actress Lillie Langtry."
    ),
    "a4": (
        "Nigel Gresley's streamlined engine for the fast trains from London to the north. In 1938"
        " one of the class, Mallard, reached 126 miles an hour, and no steam engine has ever been"
        " faster."
    ),
    "gg1": (
        "The Pennsylvania Railroad's electric for the line from New York to Washington, in a"
        " smooth welded shell that Raymond Loewy had a hand in. 139 were built, and they worked"
        " for almost 50 years."
    ),
    "e8": (
        "General Motors' passenger diesel, with two engines behind its long nose, so that one"
        " could bring the train home. It led the silver streamliners of the 1950s; this one wears"
        " the red and silver of the Santa Fe."
    ),
    "shinkansen": (
        "The first bullet train. It opened the new line from Tokyo to Osaka in October 1964, days"
        " before the Olympics, and cut the trip from more than six hours to four. No train before"
        " it ran so fast every day."
    ),
    "hst": (
        "A power car at each end and coaches between, and no wires needed. Britain built it to"
        " tide it over until something better came; it ran for over 40 years and set the record"
        " for diesels, nearly 240 km/h."
    ),
    "tgv": (
        "France's first high speed train, from Paris to Lyon in 1981. Neighbouring coaches share a"
        " bogie, which keeps it steady. Before it carried a passenger, one ran at 380 km/h, a"
        " world record."
    ),
    "n700": (
        "It leans a little into the curves, so it hardly slows for them, and gets up to speed"
        " faster than any bullet train before it. Now and then a pink 500 Series comes in its"
        " place."
    ),
    "transrapid": (
        "Magnets hold it about a centimetre off its guideway and pull it along, with no wheel"
        " touching anything. Its one line in daily service links Shanghai with its airport, 30 km"
        " in under eight minutes."
    ),
}


def story(engine: str) -> str:
    """What the real engine was and what it was known for."""
    return STORIES[engine]


def _of(kind: Kind) -> list[Engine]:
    return [engine for engine in ENGINES.values() if engine.kind == kind]


def _range(values: list[float]) -> str:
    """The least and the most of some figures, such as "2 to 4"."""
    low, high = min(values), max(values)
    return f"{low:g}" if low == high else f"{low:g} to {high:g}"


def _cars(kind: Kind) -> str:
    return _range([engine.cars for engine in _of(kind)])


def _pickup(kind: Kind) -> str:
    return _range([engine.pickup for engine in _of(kind)])


def _tanks(*fuels: Fuel) -> str:
    """How far engines on these fuels run, from the General and the Planet on."""
    return _range([e.tank for e in ENGINES.values() if e.fuel in fuels and e.kind != Kind.PIONEER])


def _refuelling(power: Power) -> str:
    start, each = REFUEL_SECONDS[power]
    more = "half a second" if each == 0.5 else f"{each:g} second{'s' if each != 1 else ''}"
    return f"{start:g} seconds and {more} more for each car"


_FARE = next(engine.fare for engine in _of(Kind.REGIONAL))
_EXPRESS_FARE = min(engine.fare for engine in _of(Kind.EXPRESS))
_MAGLEV = next(engine for engine in ENGINES.values() if engine.maglev)

# What each kind of engine is for, under its name.
KINDS_HELP: tuple[tuple[str, str], ...] = (
    (
        "Pioneer",
        (
            "The first steam engines, each a little better than the one before. They are cheap, slow"
            f" and take {_pickup(Kind.PIONEER)} seconds to get going. They earn you the first money and"
            " give way to the Planet."
        ),
    ),
    (
        "Light",
        (
            "Cheap to buy and cheap to run, and at full speed within"
            f" {max(e.pickup for e in _of(Kind.LIGHT)):g} seconds, but they pull only"
            f" {_cars(Kind.LIGHT)} cars and a full load slows them by {SLOWDOWN[Kind.LIGHT]:.0%}. Use"
            " them on short lines with many stops and for small amounts."
        ),
    ),
    (
        "Regional",
        (
            f"Passengers and mail only, in {_cars(Kind.REGIONAL)} coaches, and passengers pay"
            f" {_FARE:g} times the fare. As quick off the mark as light engines and about as dear. Use"
            " them between small towns close together, where an express would run half empty. A set of"
            " several cars carries its passengers in itself."
        ),
    ),
    (
        "General",
        (
            f"They take anything, {_cars(Kind.GENERAL)} cars of it, at a fair speed. They are faster"
            " than heavy freight engines but pull much less, and a full load slows them by"
            f" {SLOWDOWN[Kind.GENERAL]:.0%}. Use them for dear goods in few cars and on mixed lines."
        ),
    ),
    (
        "Heavy freight",
        (
            "The strongest of their day, made to pull a full train of coal in the cars of their own"
            f" era, and a full load slows them by only {SLOWDOWN[Kind.HEAVY]:.0%}. In return they run"
            " slowly, cost the most to run, and most take long to get going. Use them for bulk goods in"
            " full trains, with few stops."
        ),
    ),
    (
        "Express",
        (
            "Passengers and mail only, at the highest speed of their day, with a dining car that"
            f" carries nothing. Passengers pay {_EXPRESS_FARE:g} times the fare. They are dear, so they"
            " pay between big towns, on long lines with few stops."
        ),
    ),
    (
        "Maglev",
        (
            f"An express that runs at {_MAGLEV.kmh:.0f} km/h on a guideway of its own, over every other"
            f" train, and loses no speed to its load. Its passengers pay {_MAGLEV.fare:g} times the"
            f" fare, and it costs {dollars(_MAGLEV.price)} besides its guideway. Only the biggest towns"
            " fill it."
        ),
    ),
)
# What running on each fuel is like, under its name.
FUELS_HELP: tuple[tuple[str, str], ...] = (
    (
        "Coal and wood",
        (
            f"Steam engines are cheap to buy. They run only {_tanks(Fuel.COAL, Fuel.WOOD)} cells before"
            " they need a station, and stand there longest, as they take on water too:"
            f" {_refuelling(Power.STEAM)}. Most are slow to get going. Short lines suit them, with"
            " stations close together."
        ),
    ),
    (
        "Diesel fuel",
        (
            f"Diesels run {_tanks(Fuel.DIESEL)} cells and are soon full again:"
            f" {_refuelling(Power.DIESEL)}. They are strong and need nothing but track, but they cost"
            " more to run. Use them on long lines and wherever few trains run."
        ),
    ),
    (
        "Heavy oil",
        (
            "Only the Union Pacific gas turbine burns it. It was the strongest engine of its day and"
            " runs as far as a diesel, but it costs more to run than any other engine."
        ),
    ),
    (
        "Electricity",
        (
            "Electrics are cheap to run, get up to speed quickly, never stand for fuel and go as far as"
            f" the wires do. The wires cost {dollars(WIRES_PRICE)} a cell to put up over single track"
            f" and {dollars(ELECTRIC_TRACK_UPKEEP)} a month to keep, more over double and quadruple"
            " track, and that stays the same however many trains run under them."
        ),
    ),
)
# What holds for every engine, under what it is about.
ENGINES_HELP: tuple[tuple[str, str], ...] = (
    (
        "What an engine costs",
        (
            "Every engine from the Planet on is priced by the same rule, by what it can do: how much it"
            " pulls for what it costs to run, how much it pulls how fast, and how quick it is. So a"
            " dearer engine is a stronger or faster one, and none is simply a bargain. Only the maglev"
            " is priced apart."
        ),
    ),
    (
        "What it costs to run",
        (
            "Each engine costs a set amount for every cell it runs, loaded or empty, the same in every"
            " year. Fuel is never bought: it decides how far the engine runs and how long it stands at a"
            " station. The load only slows a train, it never makes it cost more."
        ),
    ),
    (
        "Old and new engines",
        (
            "An engine once on sale stays on sale. A newer one is better and dearer, so an old one still"
            " serves a line with little to carry. But each pulls cars only up to a generation, and goods"
            " get heavier with bigger cars, so an old freight engine no longer pulls a full train of"
            " new ones."
        ),
    ),
)

# The kinds and the fuels in short, for the (?) on the buy screen: under each head, names and what
# to know of them.
GUIDE: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "What each kind is for",
        (
            ("Light", "Short lines, many stops, small loads"),
            ("Regional", f"Passengers and mail between small towns, {_FARE:g} times the fare"),
            ("General", "Anything, at a fair speed"),
            ("Heavy freight", "Full trains of bulk goods, few stops"),
            (
                "Express",
                f"Passengers and mail between big towns far apart, {_EXPRESS_FARE:g} times the fare",
            ),
        ),
    ),
    (
        "What it runs on",
        (
            ("Coal and wood", "Cheap to buy, short range, long stops for fuel"),
            ("Diesel", "Long range, short stops for fuel, dearer to run"),
            (
                "Electricity",
                (
                    "Cheap to run, no stops for fuel. The wires cost the same every month, however many"
                    " trains run under them"
                ),
            ),
        ),
    ),
)
