#include "mod_sound.h"

#include <audio_codec.h>
#include <mod_layout.h>
#include <port_audio.h>
#include <port_mod_sound.h>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <vector>

struct PortGSvec {
  float x, y, z;
};
extern "C" {
void (*PortInput_SetFrameHook(void (*hook)(uint32_t frame)))(uint32_t frame);
int32_t GSfloorGetCurrent(void);
uint8_t fightIsFight(void);
void* peopleGet(uint32_t group, uint32_t id);
void peopleGetPos(int32_t group, int32_t id, PortGSvec* out);
}

namespace xd::modsound {

namespace {

namespace fs = std::filesystem;
using engine::script::Value;

constexpr size_t kMaxFileBytes = 2u << 20;
constexpr double kMaxSeconds = 60.0;
constexpr size_t kMaxCached = 8;

std::vector<std::pair<std::string, fs::path>> sFolders;
std::string sTarget;

struct Decoded {
  std::vector<int16_t> pcm;
};
std::map<std::string, std::shared_ptr<Decoded>> sCache;

struct Playing {
  uint32_t handle = 0;
  std::string mod;
  int32_t floor = 0;
  float percent = 100.f;
  bool follow = false;
  float x = 0, y = 0, z = 0, radius = 1;
};
std::vector<Playing> sPlaying;
void (*sPrevious)(uint32_t) = nullptr;
bool sInstalled = false;

bool HeroPosition(float p[3]) {
  if (peopleGet(0, 0x64) == nullptr) return false;
  PortGSvec v{0, 0, 0};
  peopleGetPos(0, 0x64, &v);
  p[0] = v.x, p[1] = v.y, p[2] = v.z;
  return true;
}

float Distance(const Playing& s, const float hero[3]) {
  const float dx = hero[0] - s.x, dy = hero[1] - s.y, dz = hero[2] - s.z;
  return std::sqrt(dx * dx + dy * dy + dz * dz);
}

bool GoodName(const std::string& n) {
  if (n.empty() || n.size() > 80 || n[0] == '/' || n[0] == '.' || n.find("..") != std::string::npos) return false;
  for (char c : n) {
    if (!(std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == '-' || c == '.' || c == '/')) return false;
  }
  std::string low;
  for (char c : n) low += static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  const auto ends = [&](const char* e) { return low.size() > std::strlen(e) && low.compare(low.size() - std::strlen(e), std::strlen(e), e) == 0; };
  return ends(".wav") || ends(".ogg");
}

bool Load(const std::string& mod, const std::string& name, std::shared_ptr<Decoded>& out, std::string& why) {
  const std::string key = mod + "|" + name;
  if (auto it = sCache.find(key); it != sCache.end()) {
    out = it->second;
    return true;
  }
  fs::path path;
  bool found = false;
  for (const auto& [id, folder] : sFolders) {
    if (id == mod) found = engine::mods::ResolveLayoutFile(folder, sTarget, "sounds/" + name, path);
  }
  if (!found) { why = "no file sounds/" + name + " in the mod's folder"; return false; }
  std::error_code ec;
  const auto size = fs::file_size(path, ec);
  if (ec) { why = "the file cannot be read"; return false; }
  if (size > kMaxFileBytes) { why = "the file is " + std::to_string(size / 1024) + " KB: the limit is 2048 KB (2 MB)"; return false; }
  std::vector<uint8_t> bytes(size);
  FILE* f = std::fopen(path.string().c_str(), "rb");
  const bool read = f != nullptr && std::fread(bytes.data(), 1, bytes.size(), f) == bytes.size();
  if (f != nullptr) std::fclose(f);
  if (!read) { why = "the file cannot be read"; return false; }
  engine::audio::Pcm pcm;
  engine::audio::LoopPoints loop;
  std::string error;
  if (!engine::audio::ReadSoundFile(bytes, pcm, loop, error) || pcm.ch.empty() || pcm.Frames() == 0 || pcm.rate < 4000) {
    why = error.empty() ? "the file holds no sound" : error;
    return false;
  }
  if (static_cast<double>(pcm.Frames()) / pcm.rate > kMaxSeconds) {
    why = "the sound is " + std::to_string(static_cast<int>(static_cast<double>(pcm.Frames()) / pcm.rate)) + " seconds long: the limit is 60";
    return false;
  }
  const double ratio = static_cast<double>(PortAudio_OutRate()) / pcm.rate;
  std::vector<std::vector<float>> ch(2);
  for (int c = 0; c < 2; c++) {
    const std::vector<float>& src = pcm.ch[static_cast<size_t>(std::min(c, pcm.Channels() - 1))];
    ch[static_cast<size_t>(c)] = std::fabs(ratio - 1.0) < 1e-9 ? src : engine::audio::Resample(src, ratio);
  }
  auto d = std::make_shared<Decoded>();
  const size_t n = std::min(ch[0].size(), ch[1].size());
  d->pcm.resize(n * 2);
  for (size_t i = 0; i < n; i++) {
    for (size_t c = 0; c < 2; c++) {
      d->pcm[i * 2 + c] = static_cast<int16_t>(std::lround(std::clamp(ch[c][i], -1.f, 1.f) * 32767.f));
    }
  }
  if (sCache.size() >= kMaxCached) sCache.erase(sCache.begin());
  sCache[key] = d;
  out = d;
  return true;
}

void Forget(size_t i, const char* why) {
  PortModSound_Stop(sPlaying[i].handle);
  std::fprintf(stderr, "[mod sound %s] sound %u stopped: %s\n", sPlaying[i].mod.c_str(), sPlaying[i].handle, why);
  sPlaying.erase(sPlaying.begin() + static_cast<std::ptrdiff_t>(i));
}

void OnFrame(uint32_t frame) {
  if (sPrevious != nullptr) sPrevious(frame);
  if (sPlaying.empty()) return;
  const int32_t floor = GSfloorGetCurrent();
  float hero[3] = {0, 0, 0};
  const bool haveHero = HeroPosition(hero);
  const bool fighting = fightIsFight() != 0;
  for (size_t i = sPlaying.size(); i-- > 0;) {
    Playing& s = sPlaying[i];
    if (!PortModSound_Playing(s.handle)) {
      sPlaying.erase(sPlaying.begin() + static_cast<std::ptrdiff_t>(i));
    } else if (fighting) {
      Forget(i, "a battle started");
    } else if (!haveHero || s.floor != floor) {
      Forget(i, "the room changed");
    } else if (s.follow) {
      PortModSound_SetGain(s.handle, GainAt(s.percent, Distance(s, hero), s.radius));
    }
  }
}

void Install() {
  if (sInstalled) return;
  sInstalled = true;
  sPrevious = PortInput_SetFrameHook(OnFrame);
}

Playing* Mine(const std::string& mod, int64_t handle) {
  for (Playing& s : sPlaying) {
    if (s.handle == static_cast<uint32_t>(handle) && s.mod == mod) return &s;
  }
  return nullptr;
}

const Value* Field(const Value& t, const char* name) {
  for (size_t i = 0; i < t.fieldNames.size(); i++) {
    if (t.fieldNames[i] == name) return &t.fieldValues[i];
  }
  return nullptr;
}

bool Number(const Value& t, const char* name, int64_t& out, bool& present) {
  const Value* v = Field(t, name);
  present = v != nullptr && v->kind != Value::Kind::Nil;
  if (!present) return true;
  if (v->kind != Value::Kind::Int) return false;
  out = v->integer;
  return true;
}

const char* kPlayUse = "mod_sound_play(\"file.ogg\" [, {loop = true, volume = 0 to 100, x = n, y = n, z = n, radius = n}]): a WAV or OGG file of your mod's sounds/ folder";

Value ApiPlay(const std::string& mod, const std::vector<Value>& a, std::string& error) {
  if (a.empty() || a.size() > 2 || a[0].kind != Value::Kind::String || (a.size() == 2 && a[1].kind != Value::Kind::Table)) { error = kPlayUse; return Value(); }
  if (!GoodName(a[0].text)) {
    error = "mod_sound_play: \"" + a[0].text + "\" is not a name of a sound file (letters, digits, _ - . / only; ending .wav or .ogg; no \"..\")";
    return Value();
  }
  bool loop = false;
  int64_t volume = 100, x = 0, y = 0, z = 0, radius = 0;
  bool hasVolume = false, hasX = false, hasY = false, hasZ = false, hasRadius = false;
  if (a.size() == 2) {
    const Value& t = a[1];
    const Value* l = Field(t, "loop");
    if (l != nullptr && l->kind != Value::Kind::Nil) {
      if (l->kind != Value::Kind::Bool && l->kind != Value::Kind::Int) { error = kPlayUse; return Value(); }
      loop = l->kind == Value::Kind::Bool ? l->boolean : l->integer != 0;
    }
    if (!Number(t, "volume", volume, hasVolume) || !Number(t, "x", x, hasX) || !Number(t, "y", y, hasY) || !Number(t, "z", z, hasZ) || !Number(t, "radius", radius, hasRadius)) {
      error = kPlayUse;
      return Value();
    }
    if (hasVolume && (volume < 0 || volume > 100)) { error = "mod_sound_play: volume is a whole number from 0 to 100"; return Value(); }
    if (!hasVolume) volume = 100;
    if ((hasX || hasY || hasZ || hasRadius) && !(hasX && hasZ && hasRadius && radius > 0)) {
      error = "mod_sound_play: a place needs x, z (y is the hero's own if left out) and radius above 0 together";
      return Value();
    }
  }
  std::shared_ptr<Decoded> d;
  std::string why;
  if (!Load(mod, a[0].text, d, why)) {
    std::fprintf(stderr, "[mod sound %s] mod_sound_play \"%s\": %s\n", mod.c_str(), a[0].text.c_str(), why.c_str());
    return Value::Bool(false);
  }
  Playing s;
  s.mod = mod;
  s.floor = GSfloorGetCurrent();
  s.percent = static_cast<float>(volume);
  float hero[3] = {0, 0, 0};
  const bool haveHero = HeroPosition(hero);
  float start = s.percent / 100.f;
  if (hasX) {
    s.follow = true;
    s.x = static_cast<float>(x), s.z = static_cast<float>(z), s.radius = static_cast<float>(radius);
    s.y = hasY ? static_cast<float>(y) : (haveHero ? hero[1] : 0.f);
    start = haveHero ? GainAt(s.percent, Distance(s, hero), s.radius) : 0.f;
  }
  s.handle = PortModSound_Play(d->pcm.data(), d->pcm.size() / 2, loop, start);
  if (s.handle == 0) {
    std::fprintf(stderr, "[mod sound %s] mod_sound_play \"%s\": four sounds are playing already (the limit); stop one first\n", mod.c_str(), a[0].text.c_str());
    return Value::Bool(false);
  }
  Install();
  sPlaying.push_back(s);
  std::fprintf(stderr, "[mod sound %s] sound %u: \"%s\"%s, volume %lld%s, %zu frames\n", mod.c_str(), s.handle, a[0].text.c_str(), loop ? " (loops)" : "",
               static_cast<long long>(volume), s.follow ? ", by the hero's distance" : "", d->pcm.size() / 2);
  return Value::Int(s.handle);
}

Value ApiVolume(const std::string& mod, const std::vector<Value>& a, std::string& error) {
  if (a.size() != 2 || a[0].kind != Value::Kind::Int || a[1].kind != Value::Kind::Int) { error = "mod_sound_volume(handle, volume 0 to 100): whole numbers"; return Value(); }
  Playing* s = Mine(mod, a[0].integer);
  if (s == nullptr || !PortModSound_Playing(s->handle)) return Value::Bool(false);
  s->percent = static_cast<float>(std::clamp<int64_t>(a[1].integer, 0, 100));
  if (!s->follow) PortModSound_SetGain(s->handle, s->percent / 100.f);
  return Value::Bool(true);
}

Value ApiAt(const std::string& mod, const std::vector<Value>& a, std::string& error) {
  const char* use = "mod_sound_at(handle, x, y, z, radius): whole numbers (radius above 0); mod_sound_at(handle) lets go of the place";
  if (a.empty() || (a.size() != 1 && a.size() != 5)) { error = use; return Value(); }
  for (const Value& v : a) {
    if (v.kind != Value::Kind::Int) { error = use; return Value(); }
  }
  Playing* s = Mine(mod, a[0].integer);
  if (s == nullptr || !PortModSound_Playing(s->handle)) return Value::Bool(false);
  if (a.size() == 1) {
    s->follow = false;
    PortModSound_SetGain(s->handle, s->percent / 100.f);
    return Value::Bool(true);
  }
  if (a[4].integer <= 0) { error = use; return Value(); }
  s->follow = true;
  s->x = static_cast<float>(a[1].integer), s->y = static_cast<float>(a[2].integer), s->z = static_cast<float>(a[3].integer), s->radius = static_cast<float>(a[4].integer);
  float hero[3] = {0, 0, 0};
  PortModSound_SetGain(s->handle, HeroPosition(hero) ? GainAt(s->percent, Distance(*s, hero), s->radius) : 0.f);
  return Value::Bool(true);
}

Value ApiStop(const std::string& mod, const std::vector<Value>& a, std::string& error) {
  if (a.size() != 1 || a[0].kind != Value::Kind::Int) { error = "mod_sound_stop(handle)"; return Value(); }
  for (size_t i = 0; i < sPlaying.size(); i++) {
    if (sPlaying[i].handle == static_cast<uint32_t>(a[0].integer) && sPlaying[i].mod == mod) {
      Forget(i, "the script stopped it");
      return Value::Bool(true);
    }
  }
  return Value::Bool(false);
}

Value ApiPlaying(const std::string& mod, const std::vector<Value>& a, std::string& error) {
  if (a.size() != 1 || a[0].kind != Value::Kind::Int) { error = "mod_sound_playing(handle)"; return Value(); }
  Playing* s = Mine(mod, a[0].integer);
  return Value::Bool(s != nullptr && PortModSound_Playing(s->handle));
}

Value ApiStopAll(const std::string& mod, const std::vector<Value>& a, std::string& error) {
  if (!a.empty()) { error = "mod_sound_stop_all()"; return Value(); }
  int64_t n = 0;
  for (size_t i = sPlaying.size(); i-- > 0;) {
    if (sPlaying[i].mod == mod) {
      Forget(i, "the script stopped them all");
      n++;
    }
  }
  return Value::Int(n);
}

}

float GainAt(float percent, float distance, float radius) {
  const float base = std::clamp(percent, 0.f, 100.f) / 100.f;
  if (radius <= 0.f || distance >= radius) return 0.f;
  const float k = 1.f - std::max(distance, 0.f) / radius;
  return base * k * k;
}

void RegisterApis(engine::script::Host& host) {
  host.SetApi("mod_sound_play", ApiPlay);
  host.SetApi("mod_sound_volume", ApiVolume);
  host.SetApi("mod_sound_at", ApiAt);
  host.SetApi("mod_sound_stop", ApiStop);
  host.SetApi("mod_sound_playing", ApiPlaying);
  host.SetApi("mod_sound_stop_all", ApiStopAll);
}

void SetModFolders(const std::vector<std::pair<std::string, fs::path>>& folders, const std::string& layoutTarget) {
  sFolders = folders;
  sTarget = layoutTarget;
}

void StopAll(const char* why) {
  while (!sPlaying.empty()) Forget(sPlaying.size() - 1, why);
}

void Reset() {
  StopAll("the mods were loaded again");
  PortModSound_StopAll();
  sCache.clear();
}

}
