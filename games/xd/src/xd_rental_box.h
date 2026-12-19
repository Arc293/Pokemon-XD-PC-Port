#pragma once
#include "script_teams.h"

#include <string>
#include <vector>

namespace xd::rentalbox {
bool Begin(const std::vector<xd::teams::Member>& members, const std::string& name, std::string& why);
void End(const char* why);
void Drop();
bool Update(int box, int place, const xd::teams::Member& member);
bool Active();
int Count();
}
