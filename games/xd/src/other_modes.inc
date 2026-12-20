namespace other {
bool Enabled() { return xd::modmode::Count() != 0 && xd::modmode::Active().empty(); }
constexpr int visible = 4;
int cursor, top;
float fromRow, fromTop, elapsed, duration;
kit::Age animation;
int vsPolls;
bool inVs;
float Ease(float x) {
  x = std::clamp(x, 0.f, 1.f);
  return x * x * x * (10.f + x * (-15.f + 6.f * x));
}
float Between(float from, int to) { return from + (to - from) * Ease(elapsed / duration); }
const char* Name(int i) {
  if (i == 0) return Tr("VS MODE");
  if (i == 1) return OnlineText();
  return xd::modmode::At(i - 2)->label.c_str();
}
const char* Hint(int i) {
  if (i == 0) return Tr("Play a Quick Battle or Group Battle.");
  if (i == 1) return Tr("Battle a friend over the internet.");
  return xd::modmode::At(i - 2)->info.c_str();
}
void Open(void*) {
  cursor = top = 0;
  fromRow = fromTop = elapsed = 0.f;
  animation.Reset();
  duration = .19f;
  sPageFromTitle = true;
  ex::Open(nullptr);
  std::fprintf(stderr, "[other modes] open: VS MODE, ONLINE, %zu mod modes\n", xd::modmode::Count());
  for (size_t i = 0; i < xd::modmode::Count(); ++i)
    std::fprintf(stderr, "[other modes] row %zu: %s\n", i + 3, xd::modmode::At(i)->label.c_str());
}
void Move(int next, int count) {
  if (next == cursor) return;
  fromRow = Between(fromRow, std::min(cursor, count - 1));
  fromTop = Between(fromTop, top);
  const bool interrupted = std::abs(fromRow - std::min(cursor, count - 1)) > .01f || std::abs(fromTop - top) > .01f;
  const int before = top;
  cursor = next;
  if (next < count) top = std::clamp(top, next - visible + 1, next);
  duration = interrupted ? .075f : (top == before ? .19f : .40f);
  animation.Reset();
  elapsed = 0.f;
  PlayMenuSound(kTitleMenu, kSoundMove);
  std::fprintf(stderr, "[other modes] cursor %d, first visible %d\n", cursor + 1, top + 1);
}

void Draw(int count) {
  auto* dl = port_imgui::Foreground();
  const Screen sc = ScreenNow();
  const auto point = [&](float x, float y) { return sc.At(x, y); };
  const float scroll = Between(fromTop, top);
  const float focus = Between(fromRow, std::min(cursor, count - 1));
  const float wave = 1.f + std::sin(static_cast<float>(ImGui::GetTime()) * 5.f);
  const ImVec2 size = ImGui::GetIO().DisplaySize;
  const auto sky = ls::PicOf(ls::Rendered("backgrounds", "title_scene"));
  if (sky.ok) {
    const float scale = std::max(size.x / sky.w, size.y / sky.h);
    const float dx = (size.x - sky.w * scale) * .5f, dy = (size.y - sky.h * scale) * .5f;
    dl->AddImage(sky.id, ImVec2(dx, dy), ImVec2(size.x - dx, size.y - dy));
  } else {
    dl->AddRectFilledMultiColor(ImVec2(0, 0), size, 0xff24120e, 0xff3f1a23, 0xff150914, 0xff422550);
  }
  const ImU32 gold = IM_COL32(255, 192, 80, 255);
  auto rect = [&](float x, float y, float w, float h, float radius, ImU32 color) {
    dl->AddRectFilled(point(x, y), point(x + w, y + h), color, radius * sc.s);
  };
  auto band = [&](float x, float y, float right, float h, ImU32 color) {
    dl->AddQuadFilled(point(x + 12, y), point(right, y), point(right - 12, y + h), point(x, y + h), color);
  };
  auto text = [&](float x, float y, float w, const char* str, float scale, bool center = true, int alpha = 255, int font = 1) {
    UseFont use(static_cast<uint16_t>(font));
    const float width = static_cast<float>(std::max(1, TextWidth(str))) * scale;
    const uint8_t ink[] = {255, 255, 255, static_cast<uint8_t>(alpha)};
    DrawText(dl, sc, x + (center ? std::max(0.f, (w - width) * .5f) : 0.f), y - (sFontW + 1) * scale * .5f, str, ink,
             std::min(1.f, w / width), scale);
  };
  band(0, 30, 407, 58, IM_COL32(0, 0, 0, 210));
  band(0, 88, 421, 5, gold);
  band(0, 94, 380, 3, IM_COL32(202, 21, 53, 255));
  text(44, 58, 340, Tr("OTHER MODES"), 1.8f, false);
  text(480, 54, 120, Fmt("%d / %d", std::min(cursor + 1, count), count).c_str(), 1.f);
  auto arrow = [&](float x, float y, float sign) {
    rect(x - 18, y - 10, 36, 20, 10, IM_COL32(10, 7, 17, 206));
    y += sign * wave;
    dl->AddTriangleFilled(point(x - 8, y - 3 * sign), point(x + 8, y - 3 * sign), point(x, y + 4 * sign), gold);
  };
  if (scroll > .05f) arrow(192, 115, -1);
  if (scroll + visible + .05f < count) arrow(142, 392, 1);
  dl->PushClipRect(point(0, 128), point(640, 382), true);
  for (int i = static_cast<int>(scroll); i < count && i < scroll + visible; ++i) {
    const float slot = i - scroll;
    const float fade = 1.f - Ease(std::max(-slot, slot - 3.f));
    const float active = cursor == count ? 0.f : Ease(1.f - std::abs(focus - i));
    const float x = 101.f - 16.5f * slot - 6.f * active, y = 134.f + 62.5f * slot;
    const int opacity = static_cast<int>(fade * 255);
    band(x + 80, y + 5, 654, 43, IM_COL32(8, 8, 18, opacity * 7 / 8));
    if (active > 0) {
      const int a = static_cast<int>(opacity * active);
      rect(x - 4, y - 4, 189, 61, 12, IM_COL32(255, 253, 246, a));
      band(x + 180, y + 46, 654, 3, IM_COL32(255, 187, 70, a));
    }
    rect(x, y, 181, 53, 9, IM_COL32(8, 8, 8, opacity));
    rect(x + 1, y + 1, 179, 51, 8, IM_COL32(113 + int(126 * active), 113 + int(60 * active), 113 - int(40 * active), opacity));
    rect(x + 11, y + 3, 159, 47, 6, IM_COL32(25 + int(23 * active), 25, 25, opacity));
    text(x + 15, y + 26, 151, Name(i), 1.f, true, opacity);
    text(x + 196, y + 26, 427 - x, Hint(i), .83f, false, opacity, 0);
  }
  dl->PopClipRect();
  if (cursor < count) {
    const float slot = std::clamp(focus - scroll, 0.f, 3.f);
    const float x = 81 - 16.5f * slot + wave, y = 160 + 62.5f * slot;
    dl->AddTriangleFilled(point(x - 15, y - 13), point(x + 3, y), point(x - 15, y + 13), IM_COL32_BLACK);
    dl->AddTriangleFilled(point(x - 13, y - 9), point(x, y), point(x - 13, y + 9), gold);
  } else
    rect(445, 407, 152, 40, 20, IM_COL32_WHITE);
  rect(449, 411, 144, 32, 16, IM_COL32(113, 113, 113, 255));
  rect(465, 414, 110, 26, 13, IM_COL32(25, 25, 25, 255));
  text(470, 427, 100, Tr("CANCEL"), 1.f);
  text(53, 428, 370, Tr("Choose a mode."), .95f, false, 255, 0);
}

bool Frame(void*, const PortMenuInput* in) {
  if (ex::sub) return ex::Frame(nullptr, in);
  const int count = 2 + static_cast<int>(xd::modmode::Count());
  elapsed = animation.Tick();
  if (in->repeat & PAD_BUTTON_DOWN) Move(std::min(cursor + 1, count), count);
  if (in->repeat & PAD_BUTTON_UP) Move(std::max(0, cursor - 1), count);
  bool choose = (in->pressed & PAD_BUTTON_A) != 0;
  if (ImGui::IsMouseClicked(0) && !(in->held | in->pressed)) {
    const Screen sc = ScreenNow();
    const auto pos = ImGui::GetMousePos();
    const float x = (pos.x - sc.x) / sc.s, y = (pos.y - sc.y) / sc.s;
    if (top > 0 && x >= 170 && x <= 214 && y >= 101 && y <= 127) Move(top - 1, count);
    if (top + visible < count && x >= 120 && x <= 164 && y >= 382 && y <= 407) Move(top + visible, count);
    if (x >= 449 && x <= 593 && y >= 411 && y <= 443) {
      Move(count, count);
      choose = true;
    }
    for (int i = top; i < std::min(top + visible, count); ++i) {
      float slot = i - Between(fromTop, top);
      if (x >= 95 - 16.5f * slot && x <= 640 && y >= 134 + 62.5f * slot && y <= 187 + 62.5f * slot) {
        Move(i, count);
        choose = true;
        break;
      }
    }
  }
  if ((in->pressed & PAD_BUTTON_B) || (choose && cursor == count)) {
    PlayMenuSound(kTitleMenu, kSoundBack);
    std::fprintf(stderr, "[other modes] back to title\n");
    return false;
  }
  if (choose) {
    PlayMenuSound(kTitleMenu, kSoundChoose);
    std::fprintf(stderr, "[other modes] choose %s\n", Name(cursor));
    if (cursor == 0) {
      vsPolls = 10;
      return false;
    }
    if (cursor == 1) {
      if (ex::sBattle) {
        ex::RunSub(ex::sBattle);
        std::fprintf(stderr, "[other modes] opened %s\n", ex::sub->name);
      }
      return true;
    }
    return !xd::modmode::Enter(cursor - 2);
  }
  Draw(count);
  return true;
}
const PortMenuPage page{"other modes", Open, Frame, ex::Close, nullptr, ex::DrawPicture};
bool FilterTitle(PADStatus* status, const WinWorkLayout* w, u16 pressed) {
  if (!Enabled() || ol::D.on || xd::replay::Watching() || xd::replay::KeysScripted()) return false;
  if (w && w->menuID == 0x118 && !inVs) {
    inVs = true;
    std::fprintf(stderr, "[other modes] native VS MODE, no additional rows\n");
  }
  if (PortMenu_Pending() || PortMenu_Active()) return false;
  if (!IsTitleMenu(w) || w->state != 2 || w->pad_a4 != 0 || w->cursor < 0 || w->cursor >= 5 ||
      sTitleSelected || menuTitleGetSelect(w->cursor) != ol::kTitleVs) {
    vsPolls = 0;
    return false;
  }
  if (vsPolls > 0) {
    --vsPolls;
    for (int i = 0; i < PAD_MAX_CONTROLLERS; ++i) {
      if (status[i].err != PAD_ERR_NONE) continue;
      Neutral(status[i]);
      if (vsPolls < 6) status[i].button = PAD_BUTTON_A;
      break;
    }
    return true;
  }
  if (!inVs && !(pressed & PAD_BUTTON_A)) return false;
  inVs = false;
  if (!PortMenu_Open(&page)) return false;
  for (int i = 0; i < PAD_MAX_CONTROLLERS; i++) Neutral(status[i]);
  PortInput_LatchHeld();
  PlayMenuSound(kTitleMenu, kSoundChoose);
  return true;
}
}
