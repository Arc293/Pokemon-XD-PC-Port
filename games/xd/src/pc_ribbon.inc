extern "C" int PortXD_RibbonPage() {
  if (!_menuStatus.pokemon || (_menuStatus.state != 5 && _menuStatus.state != 6) ||
      _menuStatus.ribbon.grid[8][3] != 32) return 0;
  return _menuStatus.state == 6 && _menuStatus.f1a == 35 ? 2 : 1;
}
