# Builds the rules into ../bin/: librailcore.dylib, which Godot loads, and railcore, which runs them
# without it.   make -C godot/core -j8

CXX := clang++
# Sums come out as in the Python game: no two steps of a calculation are merged into one.
FLAGS := -std=c++20 -O2 -g -Wall -Wextra -ffp-contract=off -fPIC -fvisibility=hidden -MMD -MP \
	-mmacosx-version-min=13.3
BIN := ../bin
OBJECTS := $(patsubst src/%.cpp,build/%.o,$(shell find src -name '*.cpp'))
RULES := $(filter-out build/main.o build/binding.o,$(OBJECTS))

all: $(BIN)/librailcore.dylib $(BIN)/railcore

# The old file goes first: macOS stops a program whose library is written over in place.
$(BIN)/librailcore.dylib: $(RULES) build/binding.o
	@mkdir -p $(BIN) && rm -f $@
	$(CXX) -dynamiclib -mmacosx-version-min=13.3 -framework CoreFoundation -o $@ $^

$(BIN)/railcore: $(RULES) build/main.o
	@mkdir -p $(BIN) && rm -f $@
	$(CXX) -mmacosx-version-min=13.3 -framework CoreFoundation -o $@ $^

build/%.o: src/%.cpp Makefile
	@mkdir -p $(@D)
	$(CXX) $(FLAGS) -c $< -o $@

clean:
	rm -rf build $(BIN)/librailcore.dylib $(BIN)/railcore

.PHONY: all clean
-include $(OBJECTS:.o=.d)
