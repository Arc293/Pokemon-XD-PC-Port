#pragma once

#include <cstdint>

namespace engine::mods { struct LoadResult; }
struct PokemonDataWaza;
extern "C" unsigned PortXD_LevelSlots(const void* row);
namespace xd::levelup {
void Install(const engine::mods::LoadResult& result);
uint64_t OnlineDigest(uint64_t hash);
void Resize(unsigned species, unsigned size);
PokemonDataWaza& Entry(unsigned species, unsigned index);
}
