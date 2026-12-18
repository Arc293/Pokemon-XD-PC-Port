#include "json.h"
#include <Luau/Parser.h>
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <set>
#include <stdexcept>

namespace fs = std::filesystem;
namespace {
struct Problem {};
struct Json {
  std::string_view text;
  std::string file, output;
  size_t pos = 0, line = 1, start = 0;
  bool bad = false;

  char Peek() const { return pos < text.size() ? text[pos] : '\0'; }
  bool Take(char c) {
    if (Peek() != c) return false;
    ++pos;
    return true;
  }
  void Space() {
    while (Take(' ') || Take('\t') || Take('\r') || Take('\n')) {
      if (text[pos - 1] == '\n') {
        ++line;
        start = pos;
      }
    }
  }
  void Report(size_t at, const std::string& reason) {
    std::cout << file << " line " << line << " column " << at - start + 1 << ": " << reason << '\n';
    bad = true;
  }
  [[noreturn]] void Fail(const std::string& reason) {
    Report(pos, reason);
    throw Problem{};
  }
  std::string Quoted() {
    size_t begin = pos++;
    while (pos < text.size()) {
      if (Take('"')) {
        auto token = text.substr(begin, pos - begin);
        engine::mods::json::Value v;
        if (!engine::mods::json::Reader(token).Document(v)) {
          pos = begin;
          Fail("check the backslash escapes in this text");
        }
        output += token;
        return v.text;
      }
      if (Take('\\')) {
        if (pos == text.size()) break;
        if (std::string_view("\"\\/bfnrtu").find(Peek()) == std::string_view::npos)
          Fail("unknown backslash escape in this text");
      }
      if (Peek() == '\n' || Peek() == '\r') break;
      if (static_cast<unsigned char>(Peek()) < 32) Fail("use a backslash escape for this control character");
      ++pos;
    }
    pos = begin;
    Fail("this text is missing its closing quote");
  }
  bool Digit() const { return Peek() >= '0' && Peek() <= '9'; }
  void Digits() {
    if (!Digit()) Fail("a digit is missing in this number");
    while (Digit()) ++pos;
  }
  void Value(int depth) {
    if (depth > 32) Fail("the game accepts at most 32 nested levels");
    if (Peek() == '"') {
      Quoted();
      return;
    }
    if (Peek() == '[' || Peek() == '{') {
      Container(depth);
      return;
    }
    size_t begin = pos;
    if (Take('-') || Digit()) {
      if (Take('0')) {
        if (Digit()) Fail("remove the leading zero from this number");
      } else Digits();
      if (Take('.')) Digits();
      if (Take('e') || Take('E')) {
        if (!Take('+')) Take('-');
        Digits();
      }
    } else {
      for (std::string_view word : {"true", "false", "null"}) {
        if (text.substr(pos, word.size()) == word) {
          pos += word.size();
          break;
        }
      }
      if (pos == begin) Fail("a JSON value is missing or needs double quotes");
    }
    output += text.substr(begin, pos - begin);
  }
  void Indent(int depth) {
    output += '\n';
    output.append(2 * depth, ' ');
  }
  void Container(int depth) {
    bool object = Peek() == '{';
    char close = object ? '}' : ']';
    output += text[pos++];
    Space();
    std::set<std::string> keys;
    bool first = true;
    while (!Take(close)) {
      if (pos == text.size() || Peek() == ']' || Peek() == '}')
        Fail(std::string("missing closing '") + close + "'");
      if (Take(',')) {
        Report(pos - 1, "remove this extra comma");
        Space();
        continue;
      }
      if (!first) output += ',';
      first = false;
      Indent(depth + 1);
      if (object) {
        if (Peek() != '"') Fail("put the key in double quotes");
        size_t key = pos;
        if (!keys.insert(Quoted()).second)
          Report(key, "this key appears twice: " + std::string(text.substr(key, pos - key)));
        Space();
        if (!Take(':')) Fail("a colon is missing after this key");
        output += ": ";
        Space();
      }
      Value(depth + 1);
      Space();
      if (Take(',')) {
        const auto commaLine = line, column = pos - start;
        Space();
        if (Peek() == close) {
          std::cout << file << " line " << commaLine << " column " << column << ": remove the trailing comma\n";
          bad = true;
        }
      } else if (pos < text.size() && Peek() != ']' && Peek() != '}') {
        Report(pos, "a comma is missing before this entry");
      }
    }
    if (!first) Indent(depth);
    output += close;
  }
  bool Format() {
    try {
      if (text.substr(0, 3) == "\xEF\xBB\xBF") {
        output += text.substr(0, 3);
        start = pos = 3;
      }
      Space();
      Value(0);
      Space();
      if (pos != text.size()) Fail(Peek() == ',' ? "remove this extra comma" : "unexpected text after the last value");
      output += '\n';
    } catch (Problem&) {}
    return !bad;
  }
};

void Replace(const fs::path& file, const std::string& text) {
  fs::path backup = file;
  backup += ".bak";
  for (unsigned n = 1; !fs::copy_file(file, backup, fs::copy_options::skip_existing); ++n) {
    backup = file;
    backup += ".bak." + std::to_string(n);
  }
  auto temp = backup;
  temp += ".tmp";
  fs::copy_file(backup, temp);
  try {
    std::ofstream stream;
    stream.exceptions(std::ios::failbit | std::ios::badbit);
    stream.open(temp, std::ios::binary | std::ios::trunc);
    stream << text;
    stream.close();
    fs::rename(temp, file);
  } catch (...) {
    std::error_code ignored;
    fs::remove(temp, ignored);
    throw;
  }
}

std::string Extension(const fs::path& path) {
  auto ext = path.extension().string();
  for (char& c : ext) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  return ext;
}

int Check(const fs::path& path, const std::string& file, bool fix) {
  if (!fs::is_regular_file(fs::symlink_status(path))) throw std::runtime_error("expected a regular file");
  std::ifstream input(path, std::ios::binary);
  if (!input) throw std::runtime_error("could not open the file");
  std::string source(fs::file_size(path), '\0');
  if (!input.read(source.data(), static_cast<std::streamsize>(source.size()))) throw std::runtime_error("could not read the file");
  input.close();
  if (Extension(path) == ".luau") {
    Luau::Allocator allocator;
    Luau::AstNameTable names(allocator);
    const auto result = Luau::Parser::parse(source.data(), source.size(), names, allocator);
    for (const auto& error : result.errors) {
      auto at = error.getLocation().begin;
      std::cout << file << " line " << at.line + 1 << " column " << at.column + 1 << ": Luau: " << error.getMessage() << '\n';
    }
    return result.errors.empty() ? 0 : 1;
  }
  Json json{source, file, {}};
  if (!json.Format()) return 1;
  if (fix && source != json.output) {
    Replace(path, json.output);
    std::cout << "Tidy: " << file << '\n';
  }
  return 0;
}

void Collect(const fs::path& dir, const char* extension, std::vector<fs::path>& files) {
  const auto status = fs::symlink_status(dir);
  if (!fs::exists(status)) return;
  if (!fs::is_directory(status)) throw std::runtime_error(dir.generic_string() + " must be a folder");
  for (const auto& entry : fs::recursive_directory_iterator(dir)) {
    if (entry.is_symlink()) throw std::runtime_error("cannot check a link: " + entry.path().generic_string());
    if (!entry.is_directory() && Extension(entry.path()) == extension) files.push_back(entry.path());
  }
}

void CollectMod(const fs::path& root, std::vector<fs::path>& files) {
  Collect(root / "data", ".json", files);
  Collect(root / "battle", ".json", files);
  Collect(root / "scripts", ".luau", files);
}
}

int main(int argc, char** argv) {
  if (argc < 2 || argc > 3 || (argc == 3 && std::string_view(argv[2]) != "--fix")) {
    std::cerr << "Usage: xd_mod_tidy <mod folder> [--fix]\n";
    return 2;
  }
  int status = 0;
  try {
    fs::path root(argv[1]);
    std::vector<fs::path> files{root / "mod.json"};
    CollectMod(root, files);
    const auto games = root / "games";
    const auto statusGames = fs::symlink_status(games);
    if (fs::exists(statusGames)) {
      if (!fs::is_directory(statusGames)) throw std::runtime_error("games must be a folder");
      for (const auto& game : fs::directory_iterator(games)) {
        if (game.is_symlink()) throw std::runtime_error("cannot check a link: " + game.path().generic_string());
        if (game.is_directory()) CollectMod(game.path(), files);
      }
    }
    std::sort(files.begin() + 1, files.end());
    for (const auto& path : files) {
      const auto name = path.lexically_relative(root).generic_string();
      try {
        status = std::max(status, Check(path, name, argc == 3));
      } catch (const std::exception& e) {
        std::cerr << name << ": " << e.what() << '\n';
        status = 2;
      }
    }
  } catch (const std::exception& e) {
    std::cerr << argv[1] << ": " << e.what() << '\n';
    return 2;
  }
  return status;
}
