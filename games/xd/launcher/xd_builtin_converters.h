#ifndef XD_BUILTIN_CONVERTERS_H
#define XD_BUILTIN_CONVERTERS_H

#include <filesystem>
#include <string>

struct XdLanguagesExit {
  int code;
};

namespace xd {
void RegisterBuiltinConverters();

inline std::string ConverterDocument(const std::string& option, const std::string& value) {
  if (option.compare(0, 2, "--") != 0) return {};
  size_t start = 0;
  if (option == "--disc2") {
    const size_t eq = value.find('=');
    if (eq == std::string::npos || eq == 0) return {};
    start = eq + 1;
  }
  return value.compare(start, 10, "content://") == 0 ? value.substr(start) : std::string{};
}
std::filesystem::path BuiltinListsFolder();
}

#endif
