#include <port_mod_sound.h>

#include "mod_sound_mixer.h"

namespace {
port_audio::ModSoundMixer sMixer;
}

extern "C" {

uint32_t PortModSound_Play(const int16_t* stereo, size_t frames, bool loop, float gain) {
  if (stereo == nullptr || frames == 0) return 0;
  return sMixer.Add(std::make_shared<const std::vector<int16_t>>(stereo, stereo + frames * 2), loop, gain);
}
bool PortModSound_SetGain(uint32_t handle, float gain) { return sMixer.SetGain(handle, gain); }
bool PortModSound_Stop(uint32_t handle) { return sMixer.Stop(handle); }
void PortModSound_StopAll(void) { sMixer.StopAll(); }
bool PortModSound_Playing(uint32_t handle) { return sMixer.Playing(handle); }
int PortModSound_Count(void) { return sMixer.Count(); }
void PortModSound_Mix(int16_t* stereo, size_t frames) { sMixer.Mix(stereo, frames); }

}
