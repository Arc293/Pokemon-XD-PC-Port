#include "battle_replay.h"
#include "online_battle.h"

#include <settings.h>

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

extern "C" bool PortInput_Replaying(void);

namespace {

namespace es = engine::settings;

constexpr int kRecallKind = 4;
constexpr int kFirstBall = 0x3D, kLastBall = 0x48;
constexpr float kLongest = 8.0f;

struct Held {
  const void* seq;
  float seconds;
  bool done;
};
std::vector<Held> sHeld;

bool Allowed() {
  static es::BoolSetting setting = es::Global().Bool("gameplay.faint_animation_full");
  return setting.Get() && !xd::online::Active() && !xd::replay::Watching() && !PortInput_Replaying();
}

}

extern "C" {

bool PortXD_FaintAnimationHold(const void* seq, int kind, int wazaId, int section, int flags, float dt) {
  if (kind != kRecallKind || wazaId < kFirstBall || wazaId > kLastBall) return false;
  const bool motion = section != 0 && (flags & 4) != 4;
  size_t at = sHeld.size();
  for (size_t i = 0; i < sHeld.size(); i++) {
    if (sHeld[i].seq == seq) at = i;
  }
  if (dt <= 0.0f) {
    if (at < sHeld.size()) sHeld.erase(sHeld.begin() + static_cast<std::ptrdiff_t>(at));
    return false;
  }
  if (at == sHeld.size()) {
    if (!motion || !Allowed()) return false;
    sHeld.push_back({seq, 0.0f, false});
    at = sHeld.size() - 1;
    std::fprintf(stderr, "[faint animation] ball call-back %#x waits for the Pokemon's motion\n", wazaId);
  }
  Held& h = sHeld[at];
  if (h.done) return false;
  if (motion && h.seconds < kLongest && Allowed()) {
    h.seconds += dt;
    return true;
  }
  h.done = true;
  std::fprintf(stderr, "[faint animation] ball call-back %#x released after %.2f s%s\n", wazaId, static_cast<double>(h.seconds),
               motion ? " (the longest wait)" : "");
  return false;
}

}
