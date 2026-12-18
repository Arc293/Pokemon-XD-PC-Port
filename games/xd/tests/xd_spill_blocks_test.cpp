#include "spill_blocks.h"

#include <cstdio>
#include <new>
#include <vector>

static SpillBlocks* gTable = nullptr;
void* operator new(size_t n) { void* p = std::malloc(n == 0 ? 1 : n); if (p == nullptr) throw std::bad_alloc(); return p; }
void operator delete(void* p) noexcept { if (p == nullptr) return; if (gTable != nullptr && gTable->free(p)) return; std::free(p); }
void operator delete(void* p, size_t) noexcept { operator delete(p); }

int main() {
  SpillBlocks s;
  gTable = &s;
  std::vector<void*> blocks;
  int inside = 0;
  for (int i = 0; i < 200; ++i) {
    void* p = s.alloc(100 + static_cast<uint32_t>(i) * 7);
    if (p == nullptr || (reinterpret_cast<uintptr_t>(p) & 31u) != 0) { std::printf("FAIL: block %d not 32-aligned\n", i); return 1; }
    for (int k = 0; k < 100; ++k) if (static_cast<unsigned char*>(p)[k] != 0) { std::printf("FAIL: block not zeroed\n"); return 1; }
    blocks.push_back(p);
  }
  int local = 0;
  if (s.owns(&local) || s.free(&local) || s.free(nullptr)) { std::printf("FAIL: foreign pointer taken\n"); return 1; }
  if (s.count() != blocks.size()) { std::printf("FAIL: count\n"); return 1; }
  for (void* p : blocks) {
    if (!s.owns(p)) { std::printf("FAIL: block lost\n"); return 1; }
    if (!s.free(p)) { std::printf("FAIL: free by the aligned pointer refused\n"); return 1; }
    if (s.free(p)) { std::printf("FAIL: freed twice\n"); return 1; }
    ++inside;
  }
  if (s.count() != 0) { std::printf("FAIL: blocks left\n"); return 1; }
  std::printf("OK: %d spilled blocks given back by their own calloc pointer\n", inside);
  return 0;
}
