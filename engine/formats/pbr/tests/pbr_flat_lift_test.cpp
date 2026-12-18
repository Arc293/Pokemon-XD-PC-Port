


#include <cstdio>
#include <vector>

#include "pbr_to_xd.h"

using namespace pbr;

static int g_fail = 0;
#define CHECK(x) do { if (!(x)) { std::printf("FAILED line %d: %s\n", __LINE__, #x); g_fail++; } } while (0)

static sdr::Material picture(int grey) {
  sdr::Material m;
  sdr::Layer l;
  l.texture = 0;
  l.uv = true;
  m.layers.push_back(l);
  m.texture = 0;
  for (int k = 0; k < 3; k++) m.diffuse[k] = (uint8_t)grey;
  m.diffuse[3] = 255;
  return m;
}

static sdr::Material flat(int r, int g, int b) {
  sdr::Material m;
  m.diffuse[0] = (uint8_t)r; m.diffuse[1] = (uint8_t)g; m.diffuse[2] = (uint8_t)b; m.diffuse[3] = 255;
  return m;
}

int main() {

  std::vector<sdr::Material> natu(4, picture(204));
  natu.push_back(flat(101, 184, 0));
  CHECK(flat_piece_lift(natu) > 1.2499 && flat_piece_lift(natu) < 1.2501);

  CHECK(flat_piece_lift(std::vector<sdr::Material>(3, picture(255))) == 1.0);

  CHECK(flat_piece_lift(std::vector<sdr::Material>(2, flat(10, 20, 30))) == 1.0);

  sdr::Material tinted = picture(204);
  tinted.diffuse[2] = 100;
  CHECK(flat_piece_lift(std::vector<sdr::Material>(3, tinted)) == 1.0);
  CHECK(flat_piece_lift(std::vector<sdr::Material>(3, picture(52))) == 1.0);

  std::vector<sdr::Material> mixed = {picture(204), picture(204), picture(255)};
  CHECK(flat_piece_lift(mixed) > 1.2499 && flat_piece_lift(mixed) < 1.2501);
  std::vector<sdr::Material> tie = {picture(178), picture(204)};
  CHECK(flat_piece_lift(tie) > 1.2499 && flat_piece_lift(tie) < 1.2501);
  std::printf(g_fail == 0 ? "pbr_flat_lift_test: ok\n" : "pbr_flat_lift_test: %d FAILED\n", g_fail);
  return g_fail == 0 ? 0 : 1;
}
