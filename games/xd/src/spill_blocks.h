#pragma once
#include <cstdint>
#include <atomic>
#include <cstdlib>
#include <mutex>
#include <unordered_map>

class SpillBlocks {
public:
  void* alloc(uint32_t size) {
    void* raw = std::calloc(1, static_cast<size_t>(size) + 64);
    if (raw == nullptr) return nullptr;
    void* p = reinterpret_cast<void*>((reinterpret_cast<uintptr_t>(raw) + 31u) & ~static_cast<uintptr_t>(31u));
    Hold hold;
    std::lock_guard<std::mutex> g(lock_);
    map_[reinterpret_cast<uintptr_t>(p)] = raw;
    live_.store(map_.size(), std::memory_order_relaxed);
    return p;
  }
  bool free(void* ptr) {
    if (ptr == nullptr || live_.load(std::memory_order_relaxed) == 0 || busy()) return false;
    void* raw = nullptr;
    {
      Hold hold;
      std::lock_guard<std::mutex> g(lock_);
      auto it = map_.find(reinterpret_cast<uintptr_t>(ptr));
      if (it == map_.end()) return false;
      raw = it->second;
      map_.erase(it);
      live_.store(map_.size(), std::memory_order_relaxed);
    }
    std::free(raw);
    return true;
  }
  bool owns(void* ptr) {
    if (live_.load(std::memory_order_relaxed) == 0 || busy()) return false;
    Hold hold;
    std::lock_guard<std::mutex> g(lock_);
    return !map_.empty() && map_.count(reinterpret_cast<uintptr_t>(ptr)) != 0;
  }
  size_t count() {
    std::lock_guard<std::mutex> g(lock_);
    return map_.size();
  }

private:
  static bool& busy() { static thread_local bool b = false; return b; }
  struct Hold { Hold() { busy() = true; } ~Hold() { busy() = false; } };
  std::atomic<size_t> live_{0};
  std::mutex lock_;
  std::unordered_map<uintptr_t, void*> map_;
};
