#include "xd_gen_rules.h"
#include "xd_gen4.h"
#include "xd_gen57.h"
#include <algorithm>
#include <iterator>
#include <string_view>
#include "xd_forms.h"
#include "xd_pokedex.h"
#include "levelup_moves.h"

#include <cstdint>
#include <cstdio>
#include <vector>

#include <dolphin/types.h>
#include <game/menuTables.h>
#include <game/pxdvs/GSAPI/GSflag/flagData.h>
#include <game/pxdvs/app/pokemon/pokemonDB.hpp>
#include <game/relglobal.h>

extern "C" {
bool GSflagTest(u32 id);
void GSflagOn(u32 id);
u32 GSflagGet(u32 id);
int32_t scriptPokemonTeachWazaIndex(int32_t waza);
s32 PortXD_TeachWazaIndex(s32 waza);
extern int (*PortXD_TeachWazaExtra)(u16 species, u16 tutor);
}

namespace {
constexpr u32 kNoFlag = 0xFFFFFFFFu;

bool sApplied = false;
xd::forms::Form sFormCopy;
const xd::forms::Form* sForm = nullptr;
bool sInLevelList = false;
std::vector<WAZAOSHIE_DATA> sTable;
void* sGameTable = nullptr;
s32* sGameNumber = nullptr;
s32 sNumber = 0;
int sTutorRow = -1;
int (*sPrevExtra)(u16, u16) = nullptr;

struct TutorMask {
  uint64_t low;
  uint16_t high;
  bool Has(int col) const {
    if (col < 0 || col >= 80) return false;
    return col < 64 ? ((low >> col) & 1) : ((high >> (col - 64)) & 1);
  }
};
struct TutorForm { uint16_t dex; std::string_view suffix; TutorMask mask; };
#include "data/gen7_tutors.inc"

int sTutorMode = 0;
std::vector<int> sColumns;
int sDiscColumns[12];
std::vector<TutorMask> sMasks;

void BuildMasks() {
  sMasks.assign(*pokemon_data_number, {});
  for (size_t row = 1; row < sMasks.size(); ++row) {
    const unsigned dex = pokemon_data[row].numPokemon;
    if (dex < std::size(kTutors)) sMasks[row] = kTutors[dex];
  }
  for (const auto& f : xd::forms::All()) {
    if (f.base >= sMasks.size() || f.row >= sMasks.size()) continue;
    sMasks[f.row] = sMasks[f.base];
    for (const auto& variant : kTutorForms) {
      if (variant.dex == pokemon_data[f.base].numPokemon && std::string_view(f.key).ends_with(variant.suffix)) {
        sMasks[f.row] = variant.mask;
        break;
      }
    }
  }
}

int TeachExtra(u16 species, u16 tutor) {
  if (sTutorMode && tutor < sColumns.size() && sColumns[tutor] >= 0)
    return species < sMasks.size() && sMasks[species].Has(sColumns[tutor]);
  if (sApplied && sForm != nullptr && static_cast<int>(tutor) == sTutorRow) return xd::forms::BaseOf(species) == sForm->base ? 1 : 0;
  return sPrevExtra != nullptr ? sPrevExtra(species, tutor) : 0;
}

PokemonData* BaseRow() {
  if (sForm == nullptr || pokemon_data == nullptr || pokemon_data_number == nullptr || sForm->base >= *pokemon_data_number) return nullptr;
  return &pokemon_data[sForm->base];
}

void PutIntoLevelList(bool on) {
  PokemonData* d = BaseRow();
  if (d == nullptr) return;
  const u16 move = static_cast<u16>(sForm->move);
  const u8 level = static_cast<u8>(sForm->moveLevel);
  auto entry = [](int i) -> PokemonDataWaza& { return xd::levelup::Entry(sForm->base, i); };
  const int slots = static_cast<int>(PortXD_LevelSlots(d));
  int n = 0;
  while (n < slots && entry(n).level != 0) n++;
  int at = -1;
  for (int i = 0; i < n; i++) if (entry(i).dataId == move) at = i;
  if (on) {
    if (at >= 0 || level == 0) return;
    if (n >= 64) {
      std::fprintf(stderr, "[forms] %s: the base's level-up list is full (64 moves): move %u not added by level\n", sForm->key.c_str(), move);
      return;
    }
    if (n >= 20) xd::levelup::Resize(sForm->base, n + 1);
    int i = 0;
    while (i < n && entry(i).level <= level) i++;
    for (int k = n; k > i; k--) entry(k) = entry(k - 1);
    entry(i).level = level;
    entry(i).dataId = move;
    sInLevelList = true;
    xd::pokedex::Invalidate();
    std::fprintf(stderr, "[forms] %s: species row %u learns move %u at level %u (level-up list entry %d of %d)\n", sForm->key.c_str(), sForm->base, move, level, i + 1, n + 1);
  } else {
    if (!sInLevelList || at < 0 || entry(at).level != level) return;
    for (int k = at; k + 1 < slots; k++) entry(k) = entry(k + 1);
    if (slots > 20) xd::levelup::Resize(sForm->base, slots - 1);
    else entry(19) = {};
    sInLevelList = false;
    xd::pokedex::Invalidate();
    std::fprintf(stderr, "[forms] %s: move %u taken out of species row %u's level-up list again (the Mega rule is off)\n", sForm->key.c_str(), move, sForm->base);
  }
}

void RestoreTutor() {
  if (!sTable.empty() && wazaoshie_data == sTable.data()) {
    wazaoshie_data = sGameTable;
    wazaoshie_data_number = sGameNumber;
  }
  if (PortXD_TeachWazaExtra == TeachExtra) PortXD_TeachWazaExtra = sPrevExtra;
  sTutorRow = -1;
  sTutorMode = 0;
  sTable.clear();
  xd::pokedex::Invalidate();
}

void PointTutor(int mode) {
  if (!sTable.empty()) {
    if (mode == sTutorMode && wazaoshie_data == sTable.data()) return;
    RestoreTutor();
  }
  if (!mode && !sApplied) return;
  if (!wazaoshie_data || !wazaoshie_data_number || *wazaoshie_data_number < 12) return;
  if (mode && (!pokemon_data || !pokemon_data_number || !*pokemon_data_number || !waza_data_number)) return;
  sGameTable = wazaoshie_data;
  sGameNumber = wazaoshie_data_number;
  const auto* rows = static_cast<const WAZAOSHIE_DATA*>(sGameTable);
  const s32 n = *sGameNumber;
  sTable.assign(rows, rows + n);
  sColumns.assign(n, -1);
  std::fill_n(sDiscColumns, 12, -1);
  const auto* etc = static_cast<const FlagEtc*>(flag_etc);
  u32 mission = 0, best = 0;
  for (s32 i = 0; i < n; i++) {
    const u32 m = rows[i].mission;
    const u32 v = etc && flag_etc_number && m < *flag_etc_number ? etc[m].flagValue : 0;
    if (i == 0 || v >= best) { best = v; mission = m; }
  }
  auto append = [&](u16 move, int column) {
    WAZAOSHIE_DATA added{};
    added.id = move;
    added.mission = mission;
    added.flag = kNoFlag;
    sTable.push_back(added);
    sColumns.push_back(column);
  };
  if (sApplied) {
    sTutorRow = n;
    append(static_cast<u16>(sForm->move), -1);
    std::fprintf(stderr, "[forms] %s: the move tutor teaches move %u as row %d (offered from story value %u, with the tutor's last moves; no taught flag)\n",
                 sForm->key.c_str(), sForm->move, sTutorRow, best);
  }
  if (mode) {
    BuildMasks();
    const xd::learnsets::Moves packs{mode >= 2, mode >= 3};
    for (int c = 0; c < static_cast<int>(std::size(kTutorMoves)); ++c) {
      const auto move = xd::learnsets::GameMove(kTutorMoves[c], packs);
      if (!move || move >= *waza_data_number) continue;
      const auto existing = std::find_if(sTable.begin(), sTable.end(), [move](const auto& row) { return row.id == move; });
      if (existing == sTable.end()) append(static_cast<u16>(move), c);
      else if (existing - sTable.begin() < 12) {
        const int mark = PortXD_TeachWazaIndex(move);
        if (mark >= 0 && mark < 12) sDiscColumns[mark] = c;
      }
    }
    std::fprintf(stderr, "[rules] Gen 7 tutor: %zu extra rows, %zu species slots\n", sTable.size() - n, sMasks.size());
  }
  sTutorMode = mode;
  sNumber = static_cast<s32>(sTable.size());
  wazaoshie_data = sTable.data();
  wazaoshie_data_number = &sNumber;
  if (PortXD_TeachWazaExtra != TeachExtra) { sPrevExtra = PortXD_TeachWazaExtra; PortXD_TeachWazaExtra = TeachExtra; }
  xd::pokedex::Invalidate();
}

bool IsAddedRowFlag(u32 id) { return id == kNoFlag && !sTable.empty(); }
}

extern "C" u8 PortXD_DiscTeachWaza(u16, u16);
extern "C" u8 pokemonDB_GetTeachWaza(u16 species, u16 mark) {
  if (mark < 12 && sTutorMode && species < sMasks.size() && sMasks[species].Has(sDiscColumns[mark])) return 1;
  return PortXD_DiscTeachWaza(species, mark);
}

namespace xd::forms {
void MoveFrame() {
  const int mode = !xd::rulegen::AtLeast(7) ? 0 : xd::gen57::Loaded() ? 3 : xd::gen4::Loaded() ? 2 : 1;
  const Form* f = nullptr;
  if (Loaded() && MegaRule()) {
    for (const Form& x : All()) if (x.kind == Kind::Mega && x.move != 0) { f = &x; break; }
  }
  if (sApplied && (!f || f->row != sForm->row || f->base != sForm->base || f->move != sForm->move || f->moveLevel != sForm->moveLevel)) {
    PutIntoLevelList(false);
    RestoreTutor();
    sApplied = false;
    sForm = nullptr;
  }
  if (f && !sApplied) {
    if (!sTable.empty()) RestoreTutor();
    sFormCopy = *f;
    sForm = &sFormCopy;
    sApplied = true;
  }
  if (sApplied) PutIntoLevelList(true);
  PointTutor(mode);
}
}

extern "C" {
bool PortXD_TutorFlagTest(u32 id) { return IsAddedRowFlag(id) ? false : GSflagTest(id); }
void PortXD_TutorFlagOn(u32 id) {
  if (IsAddedRowFlag(id)) return;
  GSflagOn(id);
}
}

namespace xd::forms {
int32_t AddedTutorRow(int32_t waza) {
  if (sTable.empty() || wazaoshie_data == nullptr || wazaoshie_data_number == nullptr) return -1;
  const auto* rows = static_cast<const WAZAOSHIE_DATA*>(wazaoshie_data);
  for (s32 row = 12; row < *wazaoshie_data_number; row++) if (rows[row].id == waza) return row;
  return -1;
}
}

extern "C" {
int32_t menuScriptWazaBasan(uint8_t* flag);
int32_t menuPokemonOpen(uint8_t kind, uint16_t sel, void* trainer);
s32 PortXD_TutorTestScreen(void) {
  uint8_t taught = 0;
  const int32_t move = menuScriptWazaBasan(&taught);
  const int32_t mark = move > 0 ? PortXD_TeachWazaIndex(move) : -1;
  std::fprintf(stderr, "[devmenu] tutor: move %d chosen (taught %u), tutor mark %d\n", static_cast<int>(move), static_cast<unsigned>(taught), static_cast<int>(mark));
  if (mark < 0) return 0;
  const int32_t r = menuPokemonOpen(8, static_cast<uint16_t>(mark), nullptr);
  std::fprintf(stderr, "[devmenu] tutor: party screen closed (%d)\n", static_cast<int>(r));
  return 0;
}
}
