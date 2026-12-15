CXX ?= c++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -Wpedantic -Werror
CPPFLAGS += -Icomponents/radar/include -Icomponents/threat_engine/include
CORE = components/threat_engine/src/threat.cpp
HEADERS = components/radar/include/radar.hpp components/threat_engine/include/threat.hpp
.PHONY: all test benchmark lab clean
all: build/engine_cli
build/engine_cli: tools/engine_cli.cpp $(CORE) $(HEADERS)
	mkdir -p build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) tools/engine_cli.cpp $(CORE) -o $@
build/test_engine: tests/test_engine.cpp $(CORE) $(HEADERS)
	mkdir -p build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) tests/test_engine.cpp $(CORE) -o $@
test: build/engine_cli build/test_engine
	./build/test_engine
	python3 -m unittest discover -s tests -v
benchmark: all
	python3 -m simulator.benchmark
lab: all
	python3 -m simulator.server
clean:
	rm -rf build
