// The rules as a class Godot scripts can use, RailCore, on Godot's own C interface. Everything goes
// through a handful of methods; a new rule never touches this file (see api.hpp).
#include <array>
#include <chrono>
#include <cstring>
#include <memory>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>

#include "../godot/gdextension_interface.h"
#include "game.hpp"
#include "newgame.hpp"
#include "others.hpp"
#include "places/world.hpp"
#include "tables.hpp"
#include "uplands.hpp"

namespace {

using rail::Value;

struct Godot {
    GDExtensionInterfacePrintErrorWithMessage print_error;
    GDExtensionInterfaceVariantNewCopy variant_copy;
    GDExtensionInterfaceVariantNewNil variant_nil;
    GDExtensionInterfaceVariantDestroy variant_destroy;
    GDExtensionInterfaceVariantGetType variant_type;
    GDExtensionInterfaceVariantStringify variant_text;
    GDExtensionInterfaceGetVariantFromTypeConstructor variant_from;
    GDExtensionInterfaceGetVariantToTypeConstructor variant_to;
    GDExtensionInterfaceVariantGetPtrBuiltinMethod builtin_method;
    GDExtensionInterfaceVariantGetPtrConstructor constructor;
    GDExtensionInterfaceVariantGetPtrDestructor destructor;
    GDExtensionInterfaceStringNewWithUtf8CharsAndLen string_new;
    GDExtensionInterfaceStringToUtf8Chars string_read;
    GDExtensionInterfaceStringNameNewWithLatin1Chars name_new;
    GDExtensionInterfacePackedInt32ArrayOperatorIndex ints_at;
    GDExtensionInterfacePackedFloat32ArrayOperatorIndex floats_at;
    GDExtensionInterfaceArrayOperatorIndex array_at;
    GDExtensionInterfaceArrayOperatorIndexConst array_at_const;
    GDExtensionInterfaceDictionaryOperatorIndex dictionary_at;
    GDExtensionInterfaceDictionaryOperatorIndexConst dictionary_at_const;
    GDExtensionInterfaceClassdbConstructObject3 construct;
    GDExtensionInterfaceClassdbGetMethodBind method_bind;
    GDExtensionInterfaceObjectMethodBindPtrcall ptrcall;
    GDExtensionInterfaceObjectSetInstance set_instance;
    GDExtensionInterfaceObjectSetInstanceBinding set_binding;
    GDExtensionInterfaceClassdbRegisterExtensionClass6 register_class;
    GDExtensionInterfaceClassdbRegisterExtensionClassMethod register_method;
    GDExtensionInterfaceClassdbUnregisterExtensionClass unregister_class;
} godot;

GDExtensionClassLibraryPtr library = nullptr;

constexpr auto NIL = GDEXTENSION_VARIANT_TYPE_NIL;
constexpr auto STRING = GDEXTENSION_VARIANT_TYPE_STRING;
constexpr auto DICTIONARY = GDEXTENSION_VARIANT_TYPE_DICTIONARY;
constexpr auto ARRAY = GDEXTENSION_VARIANT_TYPE_ARRAY;
constexpr auto INTS = GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY;
constexpr auto FLOATS = GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY;

// A name Godot knows classes and methods by.
class Name {
public:
    explicit Name(const char* text) { godot.name_new(held_, text, false); }
    ~Name() { godot.destructor(GDEXTENSION_VARIANT_TYPE_STRING_NAME)(held_); }
    Name(const Name&) = delete;
    Name& operator=(const Name&) = delete;
    GDExtensionStringNamePtr get() { return held_; }

private:
    alignas(8) unsigned char held_[8];
};

// One of Godot's own values other than a number: text, a list, a dictionary or a packed array.
template <GDExtensionVariantType TYPE>
class Thing {
public:
    Thing() { godot.constructor(TYPE, 0)(held_, nullptr); }
    explicit Thing(GDExtensionConstVariantPtr variant) {
        godot.variant_to(TYPE)(held_, const_cast<GDExtensionVariantPtr>(variant));
    }
    ~Thing() { godot.destructor(TYPE)(held_); }
    Thing(const Thing&) = delete;
    Thing& operator=(const Thing&) = delete;

    void* get() { return held_; }
    void into(GDExtensionUninitializedVariantPtr variant) { godot.variant_from(TYPE)(variant, held_); }

    std::int64_t size() {
        static const auto call = method("size", 3173160232);
        std::int64_t found = 0;
        call(held_, nullptr, &found, 0);
        return found;
    }
    void resize(std::size_t size) {
        static const auto call = method("resize", 848867239);
        const auto wanted = static_cast<std::int64_t>(size);
        const GDExtensionConstTypePtr args[] = {&wanted};
        std::int64_t error = 0;
        call(held_, args, &error, 1);
    }

private:
    static GDExtensionPtrBuiltInMethod method(const char* name, GDExtensionInt hash) {
        Name called(name);
        return godot.builtin_method(TYPE, called.get(), hash);
    }

    alignas(8) unsigned char held_[16];
};

struct Variant {
    Variant() { godot.variant_nil(held); }
    ~Variant() { godot.variant_destroy(held); }
    Variant(const Variant&) = delete;
    Variant& operator=(const Variant&) = delete;
    alignas(8) unsigned char held[24];
};

std::string read_string(Thing<STRING>& text) {
    const GDExtensionInt length = godot.string_read(text.get(), nullptr, 0);
    std::string found(static_cast<std::size_t>(length), '\0');
    godot.string_read(text.get(), found.data(), length);
    return found;
}

std::string read_text(GDExtensionConstVariantPtr variant) {
    Thing<STRING> text;
    if (godot.variant_type(variant) == STRING) {
        Thing<STRING> held(variant);
        return read_string(held);
    }
    godot.variant_text(variant, text.get());
    return read_string(text);
}

template <class T>
T read_plain(GDExtensionConstVariantPtr variant, GDExtensionVariantType type) {
    T found{};
    godot.variant_to(type)(&found, const_cast<GDExtensionVariantPtr>(variant));
    return found;
}

Value read(GDExtensionConstVariantPtr variant) {
    switch (godot.variant_type(variant)) {
        case NIL: return {};
        case GDEXTENSION_VARIANT_TYPE_BOOL:
            return read_plain<GDExtensionBool>(variant, GDEXTENSION_VARIANT_TYPE_BOOL) != 0;
        case GDEXTENSION_VARIANT_TYPE_INT: return read_plain<std::int64_t>(variant, GDEXTENSION_VARIANT_TYPE_INT);
        case GDEXTENSION_VARIANT_TYPE_FLOAT: return read_plain<double>(variant, GDEXTENSION_VARIANT_TYPE_FLOAT);
        case GDEXTENSION_VARIANT_TYPE_VECTOR2I: {
            const auto at = read_plain<std::array<std::int32_t, 2>>(variant, GDEXTENSION_VARIANT_TYPE_VECTOR2I);
            return rail::Cell{at[1], at[0]};
        }
        case GDEXTENSION_VARIANT_TYPE_VECTOR2: {
            const auto at = read_plain<std::array<float, 2>>(variant, GDEXTENSION_VARIANT_TYPE_VECTOR2);
            return rail::List{at[0], at[1]};
        }
        case ARRAY: {
            Thing<ARRAY> held(variant);
            rail::List found;
            const std::int64_t size = held.size();
            for (std::int64_t i = 0; i < size; ++i) found.push_back(read(godot.array_at_const(held.get(), i)));
            return found;
        }
        case DICTIONARY: {
            Thing<DICTIONARY> held(variant);
            Name called("keys");
            static const auto keys_of = godot.builtin_method(DICTIONARY, called.get(), 4144163970);
            Thing<ARRAY> keys;
            keys_of(held.get(), nullptr, keys.get(), 0);
            rail::Dict found;
            const std::int64_t size = keys.size();
            for (std::int64_t i = 0; i < size; ++i) {
                const GDExtensionConstVariantPtr key = godot.array_at_const(keys.get(), i);
                found.set(read_text(key), read(godot.dictionary_at_const(held.get(), key)));
            }
            return found;
        }
        case INTS: {
            Thing<INTS> held(variant);
            const auto size = static_cast<std::size_t>(held.size());
            rail::Ints found(size);
            if (size > 0) std::memcpy(found.data(), godot.ints_at(held.get(), 0), size * sizeof(std::int32_t));
            return found;
        }
        case FLOATS: {
            Thing<FLOATS> held(variant);
            const auto size = static_cast<std::size_t>(held.size());
            rail::Floats found(size);
            if (size > 0) std::memcpy(found.data(), godot.floats_at(held.get(), 0), size * sizeof(float));
            return found;
        }
        default: return read_text(variant);
    }
}

void write_text(std::string_view text, GDExtensionUninitializedVariantPtr into) {
    alignas(8) unsigned char held[8];
    godot.string_new(held, text.data(), static_cast<GDExtensionInt>(text.size()));
    godot.variant_from(STRING)(into, held);
    godot.destructor(STRING)(held);
}

template <class T>
void write_plain(T value, GDExtensionVariantType type, GDExtensionUninitializedVariantPtr into) {
    godot.variant_from(type)(into, &value);
}

// A dictionary's key as Godot has it, kept from one answer to the next, as the same few come up again
// and again.
GDExtensionConstVariantPtr key_of(const std::string& key) {
    struct Kept {
        alignas(8) unsigned char text[24];
    };
    static thread_local std::unordered_map<std::string, Kept> known;
    const auto [found, fresh] = known.try_emplace(key);
    if (fresh) write_text(key, found->second.text);
    return found->second.text;
}

// Makes a value into a Godot one, in memory that holds none yet.
void write(const Value& value, GDExtensionUninitializedVariantPtr into) {
    switch (value.kind()) {
        case Value::Kind::NONE: godot.variant_nil(into); break;
        case Value::Kind::BOOL:
            write_plain<GDExtensionBool>(value.truth(), GDEXTENSION_VARIANT_TYPE_BOOL, into);
            break;
        case Value::Kind::INT: write_plain(value.integer(), GDEXTENSION_VARIANT_TYPE_INT, into); break;
        case Value::Kind::REAL: write_plain(value.real(), GDEXTENSION_VARIANT_TYPE_FLOAT, into); break;
        case Value::Kind::TEXT: write_text(value.text(), into); break;
        case Value::Kind::CELL: {
            const rail::Cell cell = value.cell();
            write_plain(std::array<std::int32_t, 2>{cell.col, cell.row}, GDEXTENSION_VARIANT_TYPE_VECTOR2I, into);
            break;
        }
        case Value::Kind::LIST: {
            const rail::List& list = value.list();
            Thing<ARRAY> made;
            made.resize(list.size());
            for (std::size_t i = 0; i < list.size(); ++i)
                write(list[i], godot.array_at(made.get(), static_cast<GDExtensionInt>(i)));
            made.into(into);
            break;
        }
        case Value::Kind::DICT: {
            Thing<DICTIONARY> made;
            for (const auto& [key, one] : value.dict()) write(one, godot.dictionary_at(made.get(), key_of(key)));
            made.into(into);
            break;
        }
        case Value::Kind::INTS: {
            const rail::Ints list = value.ints();
            Thing<INTS> made;
            made.resize(list.size());
            if (!list.empty()) std::memcpy(godot.ints_at(made.get(), 0), list.data(), list.size() * sizeof(std::int32_t));
            made.into(into);
            break;
        }
        case Value::Kind::FLOATS: {
            const rail::Floats list = value.floats();
            Thing<FLOATS> made;
            made.resize(list.size());
            if (!list.empty()) std::memcpy(godot.floats_at(made.get(), 0), list.data(), list.size() * sizeof(float));
            made.into(into);
            break;
        }
    }
}

struct RailCore {
    std::unique_ptr<rail::Game> game;
    std::unique_ptr<rail::NewGame> beginning;  // a new game while it is made
    std::unique_ptr<rail::Uplands> ground;     // the ground of the map whoever has this one draws (land.gd), no game's
    bool watched = false;                      // whether questions go to its map while that grows
    // What went wrong before, each said once: a window may ask the same every frame.
    std::set<std::string> told;

    void tell(const std::string& trouble) {
        if (trouble.empty() || !told.insert(trouble).second) return;
        godot.print_error("RailCore", trouble.c_str(), "RailCore", "godot/core", 0, false);
    }
    rail::Game& open() {
        if (watched && beginning != nullptr && beginning->growing() != nullptr) return *beginning->growing();
        if (game == nullptr) throw rail::Wrong("No game is open");
        return *game;
    }
};

using Given = std::vector<Value>;

rail::Dict given_args(const Given& given) {
    return given.size() < 2 || given[1].is_null() ? rail::Dict() : given[1].dict();
}

struct Method {
    const char* name;
    std::vector<const char*> takes;
    bool last_has_default;  // an empty dictionary
    bool gives;
    Value (*call)(RailCore&, const Given&);
};

const std::vector<Method>& methods() {
    static const std::vector<Method> all = {
        // A table of the rules, by its name in godot/data/tables. All of them before the first game.
        {"add_table", {"name", "json"}, false, false,
         [](RailCore&, const Given& given) -> Value {
             rail::add_table(given[0].text(), given[1].text());
             return {};
         }},
        // Opens a start or a save, given as JSON; answers what is wrong with it, or "".
        {"open", {"json"}, false, true,
         [](RailCore& core, const Given& given) -> Value {
             try {
                 core.game = std::make_unique<rail::Game>(rail::read_json(given[0].text()));
                 return "";
             } catch (const std::exception& wrong) {
                 return std::string(wrong.what());
             }
         }},
        // The folders the land of the world and of the start maps is read from.
        {"find_places", {"world", "maps"}, false, false,
         [](RailCore&, const Given& given) -> Value {
             rail::places::find_places_in(given[0].text(), given[1].text());
             return {};
         }},
        // Starts making a new game (NewGameSettings); the one open stays till then.
        {"begin", {"settings"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.beginning = std::make_unique<rail::NewGame>(rail::NewGameSettings::from(given[0]));
             return {};
         }},
        // Goes on making it for so many milliseconds and tells how far it is; once it is `over` it is the one open.
        {"grow", {"milliseconds"}, false, true,
         [](RailCore& core, const Given& given) -> Value {
             if (core.beginning == nullptr) throw rail::Wrong("No new game was begun");
             rail::NewGame& made = *core.beginning;
             std::string wrong;
             const auto until = std::chrono::steady_clock::now() + std::chrono::duration<double, std::milli>(given[0].real());
             const std::string said = made.says();
             try {
                 do made.step();
                 while (!made.over() && made.says() == said && std::chrono::steady_clock::now() < until);
             } catch (const std::exception& trouble) {
                 wrong = trouble.what();
             }
             const rail::Dict told = {{"over", made.over()}, {"share", made.share()}, {"says", made.says()}, {"year", made.year()}, {"wrong", wrong}};
             if (made.over()) core.game = made.take();
             if (told.at("over").truth() || !wrong.empty()) core.beginning.reset();
             return told;
         }},
        // Has every question and action go to the map that grows, for a picture of it, or to the game open again.
        {"watch", {"growing"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.watched = given[0].truth();
             return {};
         }},
        {"save", {}, false, true, [](RailCore& core, const Given&) -> Value { return core.open().save().json(); }},
        {"ask", {"name", "args"}, true, true,
         [](RailCore& core, const Given& given) -> Value {
             std::string trouble;
             Value answer = core.open().api.ask(given[0].text(), given_args(given), trouble);
             core.tell(trouble);
             return answer;
         }},
        {"act", {"name", "args"}, true, true,
         [](RailCore& core, const Given& given) -> Value {
             std::string trouble;
             Value answer = core.open().api.act(given[0].text(), given_args(given), trouble);
             rail::gone_on(core.game);
             core.tell(trouble);
             return answer;
         }},
        {"has", {"name"}, false, true,
         [](RailCore& core, const Given& given) -> Value { return core.open().api.has(given[0].text()); }},
        {"names", {}, false, true, [](RailCore& core, const Given&) -> Value { return core.open().api.names(); }},
        // Lets real seconds pass at the game's speed.
        {"advance", {"seconds"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.open().advance(given[0].real());
             return {};
         }},
        // The ground of a map (uplands.hpp), which any thread may ask about once it is raised.
        {"raise", {"land"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.ground = std::make_unique<rail::Uplands>(given[0]);
             return {};
         }},
        {"settle", {"cell", "whole", "strips"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.ground->settle(static_cast<int>(given[0].integer()), given[1].truth(), given[2].floats());
             return {};
         }},
        {"run_streets", {"cell", "along"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.ground->run_streets(static_cast<int>(given[0].integer()), static_cast<int>(given[1].integer()));
             return {};
         }},
        {"height", {"x", "y"}, false, true,
         [](RailCore& core, const Given& given) -> Value {
             return core.ground->height(static_cast<float>(given[0].real()), static_cast<float>(given[1].real()));
         }},
        {"heights", {"points"}, false, true,
         [](RailCore& core, const Given& given) -> Value { return core.ground->heights(given[0].floats()); }},
        {"lies", {"points"}, false, true,
         [](RailCore& core, const Given& given) -> Value { return core.ground->lies(given[0].floats()); }},
        {"plant", {"cell", "vegetation"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.ground->plant(static_cast<int>(given[0].integer()), static_cast<int>(given[1].integer()));
             return {};
         }},
        {"climate", {}, false, true, [](RailCore& core, const Given&) -> Value { return core.ground->climate(); }},
        {"cuts", {}, false, true, [](RailCore& core, const Given&) -> Value { return core.ground->cut(); }},
        {"lay", {"asked"}, false, true,
         [](RailCore& core, const Given& given) -> Value { return core.ground->lay(given[0]); }},
        {"answer_others", {}, false, false,
         [](RailCore&, const Given&) -> Value {
             rail::answer_others();
             return {};
         }},
        {"play_months", {"months"}, false, false,
         [](RailCore& core, const Given& given) -> Value {
             core.open().play_months(static_cast<int>(given[0].integer()));
             return {};
         }},
    };
    return all;
}

void run(const Method& method, RailCore& core, const GDExtensionConstVariantPtr* args, GDExtensionInt count,
         GDExtensionVariantPtr answer) {
    Value found;
    try {
        Given given;
        for (GDExtensionInt i = 0; i < count; ++i) given.push_back(read(args[i]));
        found = method.call(core, given);
    } catch (const std::exception& wrong) {
        core.tell(std::string(method.name) + ": " + wrong.what());
    }
    if (answer == nullptr) return;
    godot.variant_destroy(answer);
    write(found, answer);
}

void call(void* userdata, GDExtensionClassInstancePtr instance, const GDExtensionConstVariantPtr* args,
          GDExtensionInt count, GDExtensionVariantPtr answer, GDExtensionCallError* error) {
    const Method& method = *static_cast<const Method*>(userdata);
    const auto most = static_cast<GDExtensionInt>(method.takes.size());
    if (count > most || count < most - (method.last_has_default ? 1 : 0)) {
        error->error = count > most ? GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS : GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS;
        error->expected = static_cast<std::int32_t>(most);
        return;
    }
    error->error = GDEXTENSION_CALL_OK;
    run(method, *static_cast<RailCore*>(instance), args, count, answer);
}

void call_pointers(void* userdata, GDExtensionClassInstancePtr instance, const GDExtensionConstTypePtr* args,
                   GDExtensionTypePtr answer) {
    const Method& method = *static_cast<const Method*>(userdata);
    run(method, *static_cast<RailCore*>(instance), reinterpret_cast<const GDExtensionConstVariantPtr*>(args),
        static_cast<GDExtensionInt>(method.takes.size()), answer);
}

struct Registered {
    Name core{"RailCore"}, parent{"RefCounted"}, object{"Object"}, notification{"notification"}, empty{""};
};
std::unique_ptr<Registered> registered;

GDExtensionObjectPtr create(void*, GDExtensionBool notify) {
    static constexpr GDExtensionInstanceBindingCallbacks NO_CALLBACKS = {nullptr, nullptr, nullptr};
    GDExtensionObjectPtr object = godot.construct(registered->parent.get());
    auto* core = new RailCore();
    godot.set_instance(object, registered->core.get(), core);
    godot.set_binding(object, library, core, &NO_CALLBACKS);
    if (notify) {
        static const auto notification =
            godot.method_bind(registered->object.get(), registered->notification.get(), 4023243586);
        const std::int64_t made = 0;  // NOTIFICATION_POSTINITIALIZE
        const GDExtensionBool reversed = false;
        const GDExtensionConstTypePtr args[] = {&made, &reversed};
        godot.ptrcall(notification, object, args, nullptr);
    }
    return object;
}

void destroy(void*, GDExtensionClassInstancePtr instance) { delete static_cast<RailCore*>(instance); }

void register_all() {
    registered = std::make_unique<Registered>();
    GDExtensionClassCreationInfo6 info{};
    info.is_exposed = true;
    info.create_instance_func = create;
    info.free_instance_func = destroy;
    godot.register_class(library, registered->core.get(), registered->parent.get(), &info);

    Thing<STRING> no_hint;
    constexpr std::uint32_t DEFAULT_AND_VARIANT = 6 | 1 << 17;  // PROPERTY_USAGE_DEFAULT | NIL_IS_VARIANT
    const auto anything = [&](Name& name) {
        return GDExtensionPropertyInfo{NIL, name.get(), registered->empty.get(), 0, no_hint.get(), DEFAULT_AND_VARIANT};
    };
    for (const Method& method : methods()) {
        Name name(method.name);
        std::vector<std::unique_ptr<Name>> names;
        std::vector<GDExtensionPropertyInfo> takes;
        std::vector<GDExtensionClassMethodArgumentMetadata> metadata(method.takes.size());
        for (const char* one : method.takes) {
            names.push_back(std::make_unique<Name>(one));
            takes.push_back(anything(*names.back()));
        }
        GDExtensionPropertyInfo gives = anything(registered->empty);
        Variant no_args;
        godot.variant_destroy(no_args.held);
        write(rail::Dict(), no_args.held);
        GDExtensionVariantPtr defaults[] = {no_args.held};
        GDExtensionClassMethodInfo about{};
        about.name = name.get();
        about.method_userdata = const_cast<Method*>(&method);
        about.call_func = call;
        about.ptrcall_func = call_pointers;
        about.method_flags = GDEXTENSION_METHOD_FLAGS_DEFAULT;
        about.has_return_value = method.gives;
        about.return_value_info = method.gives ? &gives : nullptr;
        about.argument_count = static_cast<std::uint32_t>(takes.size());
        about.arguments_info = takes.data();
        about.arguments_metadata = metadata.data();
        about.default_argument_count = method.last_has_default ? 1 : 0;
        about.default_arguments = method.last_has_default ? defaults : nullptr;
        godot.register_method(library, registered->core.get(), &about);
    }
}

void start(void*, GDExtensionInitializationLevel level) {
    if (level == GDEXTENSION_INITIALIZATION_SCENE) register_all();
}

void stop(void*, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    godot.unregister_class(library, registered->core.get());
    registered.reset();
}

template <class F>
void find(GDExtensionInterfaceGetProcAddress get, F& into, const char* name) {
    into = reinterpret_cast<F>(reinterpret_cast<void*>(get(name)));
}

}  // namespace

extern "C" __attribute__((visibility("default"))) GDExtensionBool railcore_init(
    GDExtensionInterfaceGetProcAddress get, GDExtensionClassLibraryPtr given, GDExtensionInitialization* about) {
    library = given;
    find(get, godot.print_error, "print_error_with_message");
    find(get, godot.variant_copy, "variant_new_copy");
    find(get, godot.variant_nil, "variant_new_nil");
    find(get, godot.variant_destroy, "variant_destroy");
    find(get, godot.variant_type, "variant_get_type");
    find(get, godot.variant_text, "variant_stringify");
    find(get, godot.variant_from, "get_variant_from_type_constructor");
    find(get, godot.variant_to, "get_variant_to_type_constructor");
    find(get, godot.builtin_method, "variant_get_ptr_builtin_method");
    find(get, godot.constructor, "variant_get_ptr_constructor");
    find(get, godot.destructor, "variant_get_ptr_destructor");
    find(get, godot.string_new, "string_new_with_utf8_chars_and_len");
    find(get, godot.string_read, "string_to_utf8_chars");
    find(get, godot.name_new, "string_name_new_with_latin1_chars");
    find(get, godot.ints_at, "packed_int32_array_operator_index");
    find(get, godot.floats_at, "packed_float32_array_operator_index");
    find(get, godot.array_at, "array_operator_index");
    find(get, godot.array_at_const, "array_operator_index_const");
    find(get, godot.dictionary_at, "dictionary_operator_index");
    find(get, godot.dictionary_at_const, "dictionary_operator_index_const");
    find(get, godot.construct, "classdb_construct_object3");
    find(get, godot.method_bind, "classdb_get_method_bind");
    find(get, godot.ptrcall, "object_method_bind_ptrcall");
    find(get, godot.set_instance, "object_set_instance");
    find(get, godot.set_binding, "object_set_instance_binding");
    find(get, godot.register_class, "classdb_register_extension_class6");
    find(get, godot.register_method, "classdb_register_extension_class_method");
    find(get, godot.unregister_class, "classdb_unregister_extension_class");
    about->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    about->userdata = nullptr;
    about->initialize = start;
    about->deinitialize = stop;
    return true;
}
