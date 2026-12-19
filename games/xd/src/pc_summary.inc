extern "C" void PortXD_RefreshRentalIcons() {
  auto* pc = pMenuPokemonLeave;
  if (pc && pc->cursor) pc->resetViewAntAll();
}
extern "C" void PortXD_RefreshDraft(int slot) {
  auto* pc = pMenuPokemonLeave;
  if (pc && pc->cursor && pc->temochiFlag) {
    pc->cursor->setPositionIndex(4 + slot);
    pc->animState.change(2);
  }
}
extern "C" void PortXD_PcSummary() {
  auto* pc = pMenuPokemonLeave;
  if (pc && pc->cursor && pc->cursorUnderPokemonGetPointer())
    pc->state.change(14);
}
extern "C" int PortXD_ChooserWins(int box, int place);
extern "C" int PortXD_PcWins() {
  auto* pc = pMenuPokemonLeave;
  return pc && pc->state.current == 14 ? PortXD_ChooserWins(pc->boxIndex, pc->f37EC) : 0;
}
