//Faint Delay Adjustment & Tweaks Menu Addition
#include "online_battle.h"

#include <settings.h>

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace {

constexpr int kMaxTrackedDownin = 16;
const void* s_downinSynced[kMaxTrackedDownin] = {};
int s_downinNextSlot = 0;

bool faintDelayEnabled() {
  const char* origEnv = std::getenv("XD_REQUIRE_ORIGINAL");
  if (origEnv != nullptr && std::strcmp(origEnv, "1") == 0) {
    return false;
  }
  namespace es = engine::settings;
  const es::Registry& reg = es::Global();
  if (reg.IsOriginal()) {
    return false;
  }
  if (xd::online::Active()) {
    return false;
  }
  const size_t i = reg.Find("tweaks.faint_delay");
  return i != es::kNoSetting && reg.ValueOf(i).i != 0;
}

bool logEnabled() {
  static int enabled = -1;
  if (enabled < 0) {
    const char* env = std::getenv("XD_FAINT_RECALL_LOG");
    enabled = (env != nullptr && env[0] != '\0' && env[0] != '0') ? 1 : 0;
  }
  return enabled != 0;
}

}  // namespace

extern "C" {

bool PortXD_IsBallDowninWaza(uint8_t kind, uint16_t wazaID) {
  if (kind != 4 || wazaID < 0x3D || wazaID > 0x48) {
    return false;
  }
  return faintDelayEnabled();
}

void PortXD_ClearDowninSynced(const void* waza) {
  for (int i = 0; i < kMaxTrackedDownin; i++) {
    if (s_downinSynced[i] == waza) {
      s_downinSynced[i] = nullptr;
    }
  }
}

bool PortXD_MarkDowninSynced(const void* waza) {
  for (int i = 0; i < kMaxTrackedDownin; i++) {
    if (s_downinSynced[i] == waza) {
      return false;
    }
  }
  for (int i = 0; i < kMaxTrackedDownin; i++) {
    if (s_downinSynced[i] == nullptr) {
      s_downinSynced[i] = waza;
      return true;
    }
  }
  s_downinSynced[s_downinNextSlot] = waza;
  s_downinNextSlot = (s_downinNextSlot + 1) % kMaxTrackedDownin;
  return true;
}

void PortXD_LogDowninSync(uint16_t wazaID, float now, float minStart, float delta) {
  if (logEnabled()) {
    std::fprintf(stderr, "[faint_recall] wzx=0x%02X anim_end=%.3fs orig_start=%.3fs shift=%+.3fs\n",
                 static_cast<unsigned>(wazaID), now, minStart, -delta);
  }
}

}  // extern "C"
//END
