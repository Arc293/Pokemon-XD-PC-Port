#include "../audio/mod_sound_mixer.h"

#include <cmath>
#include <cstdio>
#include <vector>

namespace {
int gFailures = 0;
void Check(bool ok, const char* what, double got) {
  std::printf("%s %s (%g)\n", ok ? "ok  " : "FAIL", what, got);
  if (!ok) gFailures++;
}
port_audio::ModSoundMixer::Pcm Constant(int16_t v, size_t frames) {
  return std::make_shared<const std::vector<int16_t>>(frames * 2, v);
}
constexpr size_t kBlock = 160;
}

int main() {
  using port_audio::ModSoundMixer;
  {
    ModSoundMixer m;
    std::vector<int16_t> block(kBlock * 2, 1234), copy = block;
    m.Mix(block.data(), kBlock);
    Check(block == copy, "no sound playing: the block is untouched", 0);
    Check(m.Add(nullptr, false, 1.f) == 0, "nothing to play: refused", 0);
  }
  {
    ModSoundMixer m;
    const uint32_t id = m.Add(Constant(1000, 400), false, 0.5f);
    Check(id != 0 && m.Playing(id), "a sound starts", id);
    std::vector<int16_t> block(kBlock * 2, 100);
    m.Mix(block.data(), kBlock);
    Check(block[0] == 600 && block[kBlock * 2 - 1] == 600, "it is added to what the game made, with its gain (100 + 1000 x 0.5)", block[0]);
    m.Mix(block.data(), kBlock);
    m.Mix(block.data(), kBlock);
    Check(!m.Playing(id), "a plain sound ends after its last frame (400 frames = 3 blocks)", 0);
    std::vector<int16_t> quiet(kBlock * 2, 100);
    m.Mix(quiet.data(), kBlock);
    Check(quiet[0] == 100, "after the end the block is untouched again", quiet[0]);
  }
  {
    ModSoundMixer m;
    const uint32_t id = m.Add(Constant(1000, 50), true, 1.f);
    int blocks = 0;
    std::vector<int16_t> block;
    for (; blocks < 20; blocks++) {
      block.assign(kBlock * 2, 0);
      m.Mix(block.data(), kBlock);
    }
    Check(m.Playing(id) && block[kBlock * 2 - 1] == 1000, "a looping sound goes on past its end", block[kBlock * 2 - 1]);
  }
  {
    ModSoundMixer m;
    const uint32_t id = m.Add(Constant(10000, 100000), true, 1.f);
    std::vector<int16_t> block(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    m.SetGain(id, 0.f);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    int maxStep = 0;
    for (size_t f = 1; f < kBlock; f++) maxStep = std::max(maxStep, std::abs(block[f * 2] - block[(f - 1) * 2]));
    Check(block[0] > 9800 && block[kBlock * 2 - 2] == 0, "the gain moves from the old to the new inside the block", block[0]);
    Check(maxStep <= 10000 / static_cast<int>(kBlock) + 2, "in a straight line (no step)", maxStep);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[0] == 0 && m.Playing(id), "gain 0 plays silently and goes on", block[0]);
    m.SetGain(id, 1.f);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[kBlock * 2 - 2] == 10000, "and back to full", block[kBlock * 2 - 2]);
    m.SetGain(id, 7.f);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[kBlock * 2 - 2] == 10000, "a gain above 1 is held at 1", block[kBlock * 2 - 2]);
    Check(m.Stop(id) && !m.Playing(id) && !m.SetGain(id, 1.f), "stopped: gone at once for the script", 0);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[0] > 9800 && block[kBlock * 2 - 2] == 0, "it fades out over the next block (no click)", block[0]);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[0] == 0 && m.Count() == 0, "and is silent after", block[0]);
  }
  {
    ModSoundMixer m;
    uint32_t ids[5];
    for (int i = 0; i < 5; i++) ids[i] = m.Add(Constant(10, 1000), true, 1.f);
    Check(ids[3] != 0 && ids[4] == 0, "four at once, the fifth is refused", ids[4]);
    std::vector<int16_t> block(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[0] == 40, "all four are heard (4 x 10)", block[0]);
    m.StopAll();
    Check(m.Count() == 0, "stop all", m.Count());
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    block.assign(kBlock * 2, 0);
    m.Mix(block.data(), kBlock);
    Check(block[0] == 0, "silent after stop all", block[0]);
    Check(m.Add(Constant(10, 10), false, 1.f) != 0, "room for a new one", 0);
  }
  {
    ModSoundMixer m;
    m.Add(Constant(30000, 1000), true, 1.f);
    m.Add(Constant(30000, 1000), true, 1.f);
    std::vector<int16_t> block(kBlock * 2, 20000);
    m.Mix(block.data(), kBlock);
    Check(block[0] == 32767, "the sum is held at the 16-bit limit (no wrap)", block[0]);
  }
  std::printf(gFailures ? "FAILED: %d\n" : "all passed\n", gFailures);
  return gFailures ? 1 : 0;
}
