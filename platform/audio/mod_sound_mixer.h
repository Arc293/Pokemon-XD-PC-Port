#ifndef PLATFORM_AUDIO_MOD_SOUND_MIXER_H
#define PLATFORM_AUDIO_MOD_SOUND_MIXER_H

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <mutex>
#include <vector>

namespace port_audio {

class ModSoundMixer {
public:
  static constexpr int kMaxSounds = 4;

  using Pcm = std::shared_ptr<const std::vector<int16_t>>;

  uint32_t Add(Pcm pcm, bool loop, float gain) {
    if (pcm == nullptr || pcm->size() < 2) return 0;
    std::lock_guard<std::mutex> lock(mLock);
    if (mSounds.size() >= static_cast<size_t>(kMaxSounds)) {
      size_t alive = 0;
      for (const Sound& s : mSounds) alive += s.stopping ? 0 : 1;
      if (alive >= static_cast<size_t>(kMaxSounds)) return 0;
    }
    Sound s;
    s.id = ++mNextId;
    s.pcm = std::move(pcm);
    s.loop = loop;
    s.target = s.current = Clamp(gain);
    mSounds.push_back(std::move(s));
    mAny.store(static_cast<int>(mSounds.size()), std::memory_order_relaxed);
    return mSounds.back().id;
  }

  bool SetGain(uint32_t id, float gain) {
    std::lock_guard<std::mutex> lock(mLock);
    Sound* s = Find(id);
    if (s == nullptr) return false;
    s->target = Clamp(gain);
    return true;
  }

  bool Stop(uint32_t id) {
    std::lock_guard<std::mutex> lock(mLock);
    Sound* s = Find(id);
    if (s == nullptr) return false;
    s->stopping = true;
    return true;
  }

  void StopAll() {
    std::lock_guard<std::mutex> lock(mLock);
    for (Sound& s : mSounds) s.stopping = true;
  }

  bool Playing(uint32_t id) {
    std::lock_guard<std::mutex> lock(mLock);
    return Find(id) != nullptr;
  }

  int Count() {
    std::lock_guard<std::mutex> lock(mLock);
    int n = 0;
    for (const Sound& s : mSounds) n += s.stopping ? 0 : 1;
    return n;
  }

  void Mix(int16_t* block, size_t frames) {
    if (mAny.load(std::memory_order_relaxed) == 0) return;
    std::lock_guard<std::mutex> lock(mLock);
    for (Sound& s : mSounds) {
      const std::vector<int16_t>& p = *s.pcm;
      const size_t total = p.size() / 2;
      const float from = s.current, to = s.stopping ? 0.f : s.target;
      for (size_t f = 0; f < frames; f++) {
        if (s.pos >= total) {
          if (!s.loop) { s.ended = true; break; }
          s.pos = 0;
        }
        const float g = from + (to - from) * (static_cast<float>(f + 1) / static_cast<float>(frames));
        for (int c = 0; c < 2; c++) {
          const float v = static_cast<float>(block[f * 2 + c]) + static_cast<float>(p[s.pos * 2 + c]) * g;
          block[f * 2 + c] = static_cast<int16_t>(std::clamp(v, -32768.f, 32767.f));
        }
        s.pos++;
      }
      s.current = to;
      if (!s.loop && s.pos >= total) s.ended = true;
      if (s.stopping) s.ended = true;
    }
    mSounds.erase(std::remove_if(mSounds.begin(), mSounds.end(), [](const Sound& s) { return s.ended; }), mSounds.end());
    mAny.store(static_cast<int>(mSounds.size()), std::memory_order_relaxed);
  }

private:
  struct Sound {
    uint32_t id = 0;
    Pcm pcm;
    bool loop = false, stopping = false, ended = false;
    size_t pos = 0;
    float current = 0.f, target = 0.f;
  };
  static float Clamp(float g) { return g < 0.f ? 0.f : g > 1.f ? 1.f : (g == g ? g : 0.f); }
  Sound* Find(uint32_t id) {
    for (Sound& s : mSounds) {
      if (s.id == id) return s.stopping || s.ended ? nullptr : &s;
    }
    return nullptr;
  }

  std::mutex mLock;
  std::vector<Sound> mSounds;
  uint32_t mNextId = 0;
  std::atomic<int> mAny{0};
};

}

#endif
