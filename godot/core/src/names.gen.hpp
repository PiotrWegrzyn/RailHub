// Written by tools/godot/tables.py from the enums of railroads.sim: don't edit it.
#pragma once

#include "names.hpp"

namespace rail {

enum class Difficulty : int { EASY = 0, NORMAL = 1, HARD = 2 };
template <>
struct Names<Difficulty> {
    static constexpr int VALUES[] = {0, 1, 2};
    static constexpr const char* TEXTS[] = {"Easy", "Normal", "Hard"};
};

enum class TrackWidth : int { SINGLE = 1, DOUBLE = 2, QUADRUPLE = 4 };
template <>
struct Names<TrackWidth> {
    static constexpr int VALUES[] = {1, 2, 4};
    static constexpr const char* TEXTS[] = {"single", "double", "quadruple"};
};

enum class BuildingKind : int { FARM = 0, HOUSE = 1, TENEMENT = 2, FLATS = 3, MINE = 4, FACTORY = 5, BIG_FACTORY = 6, MEGA_FACTORY = 7, SKYSCRAPER = 8, ORCHARD = 9, DATE_PALMS = 10, ORANGE_FARM = 11, BANANAS = 12, SUGAR = 13, FOOD_PLANT = 14, BAKERY = 15, FISHERY = 16, SHEEP_FARM = 17, COTTON_FIELD = 18, VINEYARD = 19, COFFEE_PLANTATION = 20, RUBBER_PLANTATION = 21, IRON_MINE = 22, COPPER_MINE = 23, GOLD_MINE = 24, DIAMOND_MINE = 25, SILVER_MINE = 26, OIL_WELL = 27, SALT_WORKS = 28, TEXTILE_MILL = 29, FURNITURE_MAKER = 30, TOOL_WORKS = 31, WINERY = 32, BARREL_MAKER = 33, BEEKEEPER = 34, INCENSE_GROVE = 35, CHURCH = 36, BASILICA = 37, CATHEDRAL = 38, ST_PETERS = 39, REFINERY = 40, CHEMICAL_WORKS = 41, NITROGEN_WORKS = 42, ELECTRONICS_PLANT = 43, CAR_FACTORY = 44, CAR_DEALER = 45, JEWELLER = 46, MINT = 47, SCULPTOR = 48, CRYSTAL_GLASSWORKS = 49, PIANO_FACTORY = 50, FASHION_HOUSE = 51, TRAPPER = 52, MINK_FARM = 53, SILK_FARM = 54, COCOA_PLANTATION = 55, PERFUMERY = 56, CHOCOLATE_FACTORY = 57, OUTPOST = 58, BASE = 59, HEADQUARTERS = 60, GUN_FACTORY = 61, TANK_FACTORY = 62, PLANE_FACTORY = 63, AIRPORT = 64, STEEL_MILL = 65, SHIPYARD = 66, LOGGING_CAMP = 67, SAWMILL = 68, PORT = 69, BIG_PORT = 70, MEGA_PORT = 71, CLAY_PIT = 72, LIMESTONE_QUARRY = 73, SAND_PIT = 74, POTATO_FARM = 75, RICE_PADDY = 76, SOY_FIELD = 77, MAIZE_FIELD = 78, TEA_PLANTATION = 79, SOY_SAUCE_BREWERY = 80, TOFU_MAKER = 81, MISO_MAKER = 82, FISH_DRYER = 83, CATTLE_RANCH = 84, PIG_FARM = 85, CHICKEN_FARM = 86, GASWORKS = 87, POTTER = 88, TILE_WORKS = 89, FOUNDRY = 90, DAIRY = 91, SAUSAGE_MAKER = 92, CARPET_WEAVER = 93, CLOCK_MAKER = 94, MIRROR_MAKER = 95, SADDLER = 96, MANOR = 97, THEATRE = 98, HOSPITAL = 99, RAILWAY_WORKS = 100, FLAX_FIELD = 101, HOP_GARDEN = 102, MACHINE_WORKS = 103, BRICKWORKS = 104, CEMENT_WORKS = 105, GLASSWORKS = 106, BREWERY = 107, DISTILLERY = 108, SAKE_BREWERY = 109, TANNERY = 110, SHOE_FACTORY = 111, PLASTICS_WORKS = 112, APPLIANCE_FACTORY = 113, PAPER_MILL = 114, PRINTING_WORKS = 115, SUGAR_REFINERY = 116, PORCELAIN_WORKS = 117, MEAT_FACTORY = 118, POWER_PLANT = 119, DIESEL_POWER_PLANT = 120, GAS_POWER_PLANT = 121, SPACE_CENTER = 122, PEAR_HQ = 123, GIGAFACTORY = 124, ROYAL_PALACE = 125, SALT_CATHEDRAL = 126, SPA_RESORT = 127, WORLDS_FAIR = 128, FILM_STUDIO = 129, AMUSEMENT_PARK = 130, OLYMPIC_STADIUM = 131, TAVERN = 132, HOTEL = 133, CLUB = 134, SUSHI_HUT = 135, JUICE_WORKS = 136, BIG_JUICE_WORKS = 137, MEGA_JUICE_WORKS = 138, COLA_BOTTLER = 139, BIG_STEEL_MILL = 140, MEGA_STEEL_MILL = 141, BIG_POTTER = 142, MEGA_POTTER = 143, BIG_TILE_WORKS = 144, MEGA_TILE_WORKS = 145, BIG_FOUNDRY = 146, MEGA_FOUNDRY = 147, BIG_DAIRY = 148, MEGA_DAIRY = 149, BIG_SAUSAGE_MAKER = 150, MEGA_SAUSAGE_MAKER = 151, BIG_CARPET_WEAVER = 152, MEGA_CARPET_WEAVER = 153, BIG_CLOCK_MAKER = 154, MEGA_CLOCK_MAKER = 155, BIG_MIRROR_MAKER = 156, MEGA_MIRROR_MAKER = 157, BIG_SADDLER = 158, MEGA_SADDLER = 159, BIG_GUN_FACTORY = 160, MEGA_GUN_FACTORY = 161, BIG_TANK_FACTORY = 162, MEGA_TANK_FACTORY = 163, BIG_PLANE_FACTORY = 164, MEGA_PLANE_FACTORY = 165, BIG_FOOD_PLANT = 166, MEGA_FOOD_PLANT = 167, BIG_BAKERY = 168, MEGA_BAKERY = 169, BIG_TEXTILE_MILL = 170, MEGA_TEXTILE_MILL = 171, BIG_FURNITURE_MAKER = 172, MEGA_FURNITURE_MAKER = 173, BIG_TOOL_WORKS = 174, MEGA_TOOL_WORKS = 175, BIG_BARREL_MAKER = 176, MEGA_BARREL_MAKER = 177, BIG_WINERY = 178, MEGA_WINERY = 179, BIG_REFINERY = 180, MEGA_REFINERY = 181, BIG_CHEMICAL_WORKS = 182, MEGA_CHEMICAL_WORKS = 183, BIG_ELECTRONICS_PLANT = 184, MEGA_ELECTRONICS_PLANT = 185, BIG_CAR_FACTORY = 186, MEGA_CAR_FACTORY = 187, BIG_MACHINE_WORKS = 188, MEGA_MACHINE_WORKS = 189, BIG_BRICKWORKS = 190, MEGA_BRICKWORKS = 191, BIG_CEMENT_WORKS = 192, MEGA_CEMENT_WORKS = 193, BIG_GLASSWORKS = 194, MEGA_GLASSWORKS = 195, BIG_BREWERY = 196, MEGA_BREWERY = 197, BIG_DISTILLERY = 198, MEGA_DISTILLERY = 199, BIG_SAKE_BREWERY = 200, MEGA_SAKE_BREWERY = 201, BIG_SOY_SAUCE_BREWERY = 202, MEGA_SOY_SAUCE_BREWERY = 203, BIG_TOFU_MAKER = 204, MEGA_TOFU_MAKER = 205, BIG_MISO_MAKER = 206, MEGA_MISO_MAKER = 207, BIG_FISH_DRYER = 208, MEGA_FISH_DRYER = 209, BIG_TANNERY = 210, MEGA_TANNERY = 211, BIG_MEAT_FACTORY = 212, MEGA_MEAT_FACTORY = 213, BIG_SHOE_FACTORY = 214, MEGA_SHOE_FACTORY = 215, BIG_PLASTICS_WORKS = 216, MEGA_PLASTICS_WORKS = 217, BIG_APPLIANCE_FACTORY = 218, MEGA_APPLIANCE_FACTORY = 219, BIG_PAPER_MILL = 220, MEGA_PAPER_MILL = 221, BIG_PRINTING_WORKS = 222, MEGA_PRINTING_WORKS = 223, BIG_SUGAR_REFINERY = 224, MEGA_SUGAR_REFINERY = 225, BIG_GASWORKS = 226, MEGA_GASWORKS = 227, BIG_PORCELAIN_WORKS = 228, MEGA_PORCELAIN_WORKS = 229 };
template <>
struct Names<BuildingKind> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229};
    static constexpr const char* TEXTS[] = {"farm", "house", "tenement", "block of flats", "mine", "factory", "big factory", "mega factory", "skyscraper", "orchard", "date palms", "orange farm", "banana plantation", "sugar field", "cannery", "bakery", "fishery", "sheep farm", "cotton field", "vineyard", "coffee plantation", "rubber plantation", "iron mine", "copper mine", "gold mine", "diamond mine", "silver mine", "oil well", "salt works", "textile mill", "furniture maker", "tool works", "winery", "barrel maker", "beekeeper", "incense grove", "church", "basilica", "cathedral", "St. Peter's Basilica", "refinery", "chemical works", "nitrogen works", "electronics plant", "car factory", "car dealer", "jeweller", "mint", "sculptor", "crystal glassworks", "piano factory", "fashion house", "trapper", "mink farm", "silk farm", "cocoa plantation", "perfumery", "chocolate factory", "military outpost", "military base", "headquarters", "gun factory", "tank factory", "aircraft factory", "airport", "steel mill", "shipyard", "logging camp", "sawmill", "port", "big port", "mega port", "clay pit", "limestone quarry", "sand pit", "potato farm", "rice paddy", "soy field", "maize field", "tea plantation", "soy sauce brewery", "tofu maker", "miso maker", "fish drying shed", "cattle ranch", "pig farm", "chicken farm", "gasworks", "potter", "tile works", "foundry", "dairy", "sausage maker", "carpet weaver", "clock maker", "mirror maker", "saddler", "manor", "theatre", "hospital", "railway works", "flax field", "hop garden", "machine works", "brickworks", "cement works", "glassworks", "brewery", "distillery", "sake brewery", "tannery", "shoe factory", "plastics works", "appliance factory", "paper mill", "printing works", "sugar refinery", "porcelain works", "butcher", "power plant", "diesel power plant", "gas power plant", "space center", "Pear Company headquarters", "battery gigafactory", "royal palace", "salt mine cathedral", "spa resort", "World's Fair hall", "film studio", "amusement park", "Olympic stadium", "tavern", "hotel", "club", "sushi hut", "juice works", "big juice works", "mega juice works", "cola bottling plant", "big steel mill", "mega steel mill", "big potter", "mega potter", "big tile works", "mega tile works", "big foundry", "mega foundry", "big dairy", "mega dairy", "big sausage maker", "mega sausage maker", "big carpet weaver", "mega carpet weaver", "big clock maker", "mega clock maker", "big mirror maker", "mega mirror maker", "big saddler", "mega saddler", "big gun factory", "mega gun factory", "big tank factory", "mega tank factory", "big aircraft factory", "mega aircraft factory", "big cannery", "mega cannery", "big bakery", "mega bakery", "big textile mill", "mega textile mill", "big furniture maker", "mega furniture maker", "big tool works", "mega tool works", "big barrel maker", "mega barrel maker", "big winery", "mega winery", "big refinery", "mega refinery", "big chemical works", "mega chemical works", "big electronics plant", "mega electronics plant", "big car factory", "mega car factory", "big machine works", "mega machine works", "big brickworks", "mega brickworks", "big cement works", "mega cement works", "big glassworks", "mega glassworks", "big brewery", "mega brewery", "big distillery", "mega distillery", "big sake brewery", "mega sake brewery", "big soy sauce brewery", "mega soy sauce brewery", "big tofu maker", "mega tofu maker", "big miso maker", "mega miso maker", "big fish drying shed", "mega fish drying shed", "big tannery", "mega tannery", "big butcher", "mega butcher", "big shoe factory", "mega shoe factory", "big plastics works", "mega plastics works", "big appliance factory", "mega appliance factory", "big paper mill", "mega paper mill", "big printing works", "mega printing works", "big sugar refinery", "mega sugar refinery", "big gasworks", "mega gasworks", "big porcelain works", "mega porcelain works"};
};

enum class Facility : int { ENGINE_SHED = 0, SAND_TOWER = 1, POST_OFFICE = 2, REFRESHMENT_ROOM = 3, CATTLE_PENS = 4 };
template <>
struct Names<Facility> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4};
    static constexpr const char* TEXTS[] = {"engine shed", "sand tower", "post office", "refreshment room", "cattle pens"};
};

enum class BulldozeFilter : int { EVERYTHING = 0, TRACKS = 1 };
template <>
struct Names<BulldozeFilter> {
    static constexpr int VALUES[] = {0, 1};
    static constexpr const char* TEXTS[] = {"Everything", "Tracks only"};
};

enum class Good : int { WHEAT = 0, APPLES = 1, BANANAS = 2, DATES = 3, ORANGES = 4, SUGAR = 5, HONEY = 6, FISH = 7, CANS = 8, BREAD = 9, LOGS = 10, PLANKS = 11, WOOD_CHIPS = 12, COAL = 13, IRON = 14, COPPER = 15, GOLD = 16, DIAMONDS = 17, SILVER = 18, OIL = 19, SALT = 20, WOOL = 21, COTTON = 22, GRAPES = 23, COFFEE = 24, RUBBER = 25, WAX = 26, FERTILISER = 27, INCENSE = 28, FURS = 29, SILK = 30, COCOA = 31, STEEL = 32, TOOLS = 33, FUEL = 34, GAS = 35, CHEMICALS = 36, FURNITURE = 37, CLOTHES = 38, BARRELS = 39, WINE = 40, ELECTRONICS = 41, CARS = 42, GUNS = 43, TANKS = 44, PLANES = 45, GOODS = 46, CLAY = 47, LIMESTONE = 48, SAND = 49, POTATOES = 50, RICE = 51, SOYBEANS = 52, MAIZE = 53, SOY_SAUCE = 54, TOFU = 55, MISO = 56, TEA = 57, DRIED_FISH = 58, CATTLE = 59, PIGS = 60, CHICKENS = 61, EGGS = 62, SHEEP = 63, FLAX = 64, HOPS = 65, MACHINERY = 66, BRICKS = 67, CEMENT = 68, GLASS = 69, BEER = 70, VODKA = 71, SAKE = 72, LEATHER = 73, SHOES = 74, PLASTICS = 75, APPLIANCES = 76, PAPER = 77, NEWSPAPERS = 78, REFINED_SUGAR = 79, PORCELAIN = 80, MEAT = 81, MILK = 82, DAIRY = 83, POTS = 84, STOVE_TILES = 85, CASTINGS = 86, SAUSAGES = 87, LUXURIES = 88, JUICE = 89, COLA = 90, ELECTRICITY = 91, FAITH = 92, ENTERTAINMENT = 93, PASSENGERS = 94, MAIL = 95 };
template <>
struct Names<Good> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95};
    static constexpr const char* TEXTS[] = {"wheat", "apples", "bananas", "dates", "oranges", "sugar", "honey", "fish", "cans", "bread", "logs", "planks", "wood chips", "coal", "iron ore", "copper", "gold", "diamonds", "silver", "oil", "salt", "wool", "cotton", "grapes", "coffee", "rubber", "wax", "fertiliser", "incense", "furs", "silk", "cocoa", "steel", "tools", "fuel", "gas", "chemicals", "furniture", "clothes", "barrels", "wine", "electronics", "cars", "guns", "tanks", "planes", "goods", "clay", "limestone", "sand", "potatoes", "rice", "soybeans", "maize", "soy sauce", "tofu", "miso", "tea", "dried fish", "cattle", "pigs", "chickens", "eggs", "sheep", "flax", "hops", "machinery", "bricks", "cement", "glass", "beer", "vodka", "sake", "leather", "shoes", "plastics", "appliances", "paper", "newspapers", "refined sugar", "porcelain", "meat", "milk", "dairy products", "pots", "stove tiles", "castings", "sausages", "luxury goods", "juice", "cola", "electricity", "faith", "entertainment", "passengers", "mail"};
};

enum class Need : int { FOOD = 0, WORK = 1, BREAD = 2, MATERIALS = 3, FAITH = 4, ENTERTAINMENT = 5, WHEAT = 6, FEED = 7, FRUIT = 8, FIBRE = 9, LOGS = 10, PLANKS = 11, WOOD_CHIPS = 12, COAL = 13, IRON = 14, COPPER = 15, GOLD = 16, DIAMONDS = 17, SILVER = 18, PRECIOUS = 19, BULLION = 20, OIL = 21, SALT = 22, GRAPES = 23, COFFEE = 24, RUBBER = 25, WAX = 26, FERTILISER = 27, INCENSE = 28, FURS = 29, SILK = 30, COCOA = 31, STEEL = 32, TOOLS = 33, FUEL = 34, CHEMICALS = 35, FURNITURE = 36, CLOTHES = 37, BARRELS = 38, WINE = 39, ELECTRONICS = 40, CARS = 41, GUNS = 42, TANKS = 43, PLANES = 44, GOODS = 45, SUGAR = 46, POTATOES = 47, RICE = 48, SOYBEANS = 49, SOY_SAUCE = 50, HOT_DRINKS = 51, FISH = 52, CLAY = 53, LIMESTONE = 54, SAND = 55, LIVESTOCK = 56, CATTLE = 57, PIGS = 58, SHEEP = 59, HOPS = 60, MACHINERY = 61, BRICKS = 62, CEMENT = 63, GLASS = 64, BEER = 65, VODKA = 66, SAKE = 67, LEATHER = 68, SHOES = 69, PLASTICS = 70, APPLIANCES = 71, PAPER = 72, NEWSPAPERS = 73, REFINED_SUGAR = 74, PORCELAIN = 75, GAS = 76, HEATING = 77, BOILER_FUEL = 78, MILK = 79, MEAT = 80, POTS = 81, STOVE_TILES = 82, CASTINGS = 83, LUXURIES = 84, COMMON = 85, ALCOHOL = 86, PASSENGERS = 87, MAIL = 88, APPLES = 89, BANANAS = 90, DATES = 91, ORANGES = 92, CHICKENS = 93, TOFU = 94, MISO = 95, DAIRY = 96, SAUSAGES = 97, CANS = 98, WOOL = 99, JUICE = 100, COLA = 101, COTTON = 102, FLAX = 103, TEA = 104, MAIZE = 105 };
template <>
struct Names<Need> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105};
    static constexpr const char* TEXTS[] = {"food", "work", "bread", "building materials", "faith", "entertainment", "wheat", "feed", "fruit", "fibre", "logs", "planks", "wood chips", "coal", "iron ore", "copper", "gold", "diamonds", "silver", "precious metals", "bullion", "oil", "salt", "grapes", "coffee", "rubber", "wax", "fertiliser", "incense", "furs", "silk", "cocoa", "steel", "tools", "fuel", "chemicals", "furniture", "clothes", "barrels", "wine", "electronics", "cars", "guns", "tanks", "planes", "goods", "sugar", "potatoes", "rice", "soybeans", "soy sauce", "hot drinks", "fish", "clay", "limestone", "sand", "livestock", "cattle", "pigs", "sheep", "hops", "machinery", "bricks", "cement", "glass", "beer", "vodka", "sake", "leather", "shoes", "plastics", "appliances", "paper", "newspapers", "refined sugar", "porcelain", "gas", "heating", "boiler fuel", "milk", "meat", "pots", "stove tiles", "castings", "luxury goods", "common goods", "alcohol", "passengers", "mail", "apples", "bananas", "dates", "oranges", "chickens", "tofu", "miso", "dairy products", "sausages", "cans", "wool", "juice", "cola", "cotton", "flax", "tea", "maize"};
};

enum class TownLevel : int { VILLAGE = 2, TOWN = 15, CITY = 35, BIG_CITY = 65, METROPOLIS = 100 };
template <>
struct Names<TownLevel> {
    static constexpr int VALUES[] = {2, 15, 35, 65, 100};
    static constexpr const char* TEXTS[] = {"village", "town", "city", "big_city", "metropolis"};
};

enum class Perk : int { ERA = 0, ENGINE = 1, BRIDGE = 2, BUYERS = 3 };
template <>
struct Names<Perk> {
    static constexpr int VALUES[] = {0, 1, 2, 3};
    static constexpr const char* TEXTS[] = {"era", "engine", "bridge", "buyers"};
};

enum class Points : int { POPULATION = 0, FOOD = 1, ORE = 2, OIL = 3, TIMBER = 4, TRADE = 5, INDUSTRY = 6, CORPORATE = 7, MILITARY = 8, AIR = 9, WORSHIP = 10, HEAVY = 11, ENTERTAINMENT = 12 };
template <>
struct Names<Points> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12};
    static constexpr const char* TEXTS[] = {"population", "food", "ore", "oil", "timber", "trade", "industry", "corporate", "military", "air travel", "worship", "heavy industry", "entertainment"};
};

enum class Tier : int { COMMON = 0, RARE = 1, EPIC = 2, LEGENDARY = 3 };
template <>
struct Names<Tier> {
    static constexpr int VALUES[] = {0, 1, 2, 3};
    static constexpr const char* TEXTS[] = {"common", "rare", "epic", "legendary"};
};

enum class Terrain : int { LAND = 0, SEA = 1, LAKE = 2, RIVER = 3 };
template <>
struct Names<Terrain> {
    static constexpr int VALUES[] = {0, 1, 2, 3};
    static constexpr const char* TEXTS[] = {"land", "sea", "lake", "river"};
};

enum class Vegetation : int { BARREN = 0, GRASS = 1, FOREST = 2 };
template <>
struct Names<Vegetation> {
    static constexpr int VALUES[] = {0, 1, 2};
    static constexpr const char* TEXTS[] = {"barren", "grass", "forest"};
};

enum class Temperature : int { COLD = 0, NORMAL = 1, HOT = 2 };
template <>
struct Names<Temperature> {
    static constexpr int VALUES[] = {0, 1, 2};
    static constexpr const char* TEXTS[] = {"cold", "normal", "hot"};
};

enum class Relief : int { FLAT = 0, HILLS = 1, MOUNTAINS = 2 };
template <>
struct Names<Relief> {
    static constexpr int VALUES[] = {0, 1, 2};
    static constexpr const char* TEXTS[] = {"flat", "hills", "mountains"};
};

enum class GoodsTile : int { COAL = 0, ORE = 1, WOOD = 2, FARMING = 3, ANIMALS = 4, FOOD = 5, HOUSEHOLD = 6, PASSENGERS = 7, MAIL = 8, LUXURIES = 9, OIL = 10, STEEL = 11, MACHINES = 12, CHEMICALS = 13, COPPER = 14, VEHICLES = 15, MODERN = 16 };
template <>
struct Names<GoodsTile> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16};
    static constexpr const char* TEXTS[] = {"coal", "stone", "wood", "farming", "animals", "food and drink", "basic goods", "passengers", "mail and press", "luxuries", "oil and fuel", "steel and metals", "machines and tools", "chemicals and building", "copper and rubber", "vehicles", "modern goods"};
};

enum class Board : int { SUPPLY = 0, DEMAND = 1 };
template <>
struct Names<Board> {
    static constexpr int VALUES[] = {0, 1};
    static constexpr const char* TEXTS[] = {"supply", "demand"};
};

enum class TrackBed : int { GROUND = 0, BRIDGE = 1, TUNNEL = 2 };
template <>
struct Names<TrackBed> {
    static constexpr int VALUES[] = {0, 1, 2};
    static constexpr const char* TEXTS[] = {"ground", "bridge", "tunnel"};
};

enum class Bridge : int { WOOD = 0, STONE = 1, STEEL = 2, CONCRETE = 3 };
template <>
struct Names<Bridge> {
    static constexpr int VALUES[] = {0, 1, 2, 3};
    static constexpr const char* TEXTS[] = {"wood", "stone", "steel", "concrete"};
};

enum class Satisfaction : int { UNSATISFIED = 0, SHORT = 1, CONTENT = 2, THRIVING = 3 };
template <>
struct Names<Satisfaction> {
    static constexpr int VALUES[] = {0, 1, 2, 3};
    static constexpr const char* TEXTS[] = {"unsatisfied", "short", "content", "thriving"};
};

enum class Category : int { EXPRESS = 0, LOCAL = 1, CARGO = 2 };
template <>
struct Names<Category> {
    static constexpr int VALUES[] = {0, 1, 2};
    static constexpr const char* TEXTS[] = {"Express", "Local", "Cargo"};
};

enum class EngineKind : int { PIONEER = 0, LIGHT = 1, REGIONAL = 2, GENERAL = 3, HEAVY = 4, EXPRESS = 5 };
template <>
struct Names<EngineKind> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4, 5};
    static constexpr const char* TEXTS[] = {"pioneer", "light", "regional", "general", "heavy freight", "express"};
};

enum class Power : int { STEAM = 0, DIESEL = 1, TURBINE = 2, ELECTRIC = 3, MAGLEV = 4 };
template <>
struct Names<Power> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4};
    static constexpr const char* TEXTS[] = {"steam", "diesel", "gas turbine", "electric", "maglev"};
};

enum class Fuel : int { COAL = 0, WOOD = 1, DIESEL = 2, HEAVY_OIL = 3, ELECTRICITY = 4 };
template <>
struct Names<Fuel> {
    static constexpr int VALUES[] = {0, 1, 2, 3, 4};
    static constexpr const char* TEXTS[] = {"coal", "wood", "diesel fuel", "heavy oil", "electricity"};
};

}  // namespace rail
