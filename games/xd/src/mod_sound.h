#ifndef XD_MOD_SOUND_H
#define XD_MOD_SOUND_H

#include <script_host.h>

#include <filesystem>
#include <string>
#include <utility>
#include <vector>

namespace xd::modsound {

void RegisterApis(engine::script::Host& host);
void SetModFolders(const std::vector<std::pair<std::string, std::filesystem::path>>& folders, const std::string& layoutTarget);
void Reset();
void StopAll(const char* why);

float GainAt(float percent, float distance, float radius);

}

#endif
