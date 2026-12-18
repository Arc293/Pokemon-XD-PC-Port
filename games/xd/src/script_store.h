#pragma once
#include <script_host.h>
#include <functional>

namespace xd::scriptstore {

bool RenameTeams(const std::string& mod, uint32_t trainer, const std::u16string& before, const std::u16string& after,
                 const std::function<bool()>& save);
void RegisterSaveExt();
void RegisterApis(engine::script::Host& host);
void Describe(void* record, engine::script::Value& v);
bool FindInBoxes(void* pokemon, int& box, int& place);

}
