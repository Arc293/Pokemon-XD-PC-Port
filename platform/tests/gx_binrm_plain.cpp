#include <aurora/aurora.h>
#include <aurora/event.h>
#include <aurora/main.h>
#include <dolphin/gx.h>
#include <dolphin/mtx.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>

#define FIFO_SIZE (256 * 1024)
alignas(32) static u8 fifo_buffer[FIFO_SIZE];
alignas(32) static u8 sTexture[4 * 4 * 4];
static GXTexObj sTexObj;

static void setup() {
  for (int i = 0; i < 64; ++i) sTexture[i] = static_cast<u8>(i * 4);
  GXInit(fifo_buffer, FIFO_SIZE);
  GXSetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
  GXSetVtxAttrFmt(GX_VTXFMT0, GX_VA_NRM, GX_NRM_XYZ, GX_F32, 0);
  GXInitTexObj(&sTexObj, sTexture, 4, 4, GX_TF_RGBA8, GX_CLAMP, GX_CLAMP, GX_FALSE);
  GXLoadTexObj(&sTexObj, GX_TEXMAP0);
  GXSetNumChans(0);
  GXSetNumTexGens(1);
  GXSetTexCoordGen(GX_TEXCOORD0, GX_TG_MTX3x4, GX_TG_BINRM, GX_IDENTITY);
  GXSetNumTevStages(1);
  GXSetTevOrder(GX_TEVSTAGE0, GX_TEXCOORD0, GX_TEXMAP0, GX_COLOR_NULL);
  GXSetTevOp(GX_TEVSTAGE0, GX_REPLACE);
  GXSetZMode(GX_FALSE, GX_ALWAYS, GX_FALSE);
  GXSetBlendMode(GX_BM_NONE, GX_BL_ONE, GX_BL_ZERO, GX_LO_CLEAR);
  GXSetCullMode(GX_CULL_NONE);
  GXSetCopyClear(GXColor{20, 20, 40, 255}, GX_MAX_Z24);
}

static void draw() {
  const GXRenderModeObj* rmode = &GXNtsc480IntDf;
  GXSetViewport(0.0f, 0.0f, rmode->fbWidth, rmode->efbHeight, 0.0f, 1.0f);
  GXSetScissor(0, 0, rmode->fbWidth, rmode->efbHeight);
  Mtx44 proj;
  MTXOrtho(proj, 1.0f, -1.0f, -1.3f, 1.3f, 0.1f, 10.0f);
  GXSetProjection(proj, GX_ORTHOGRAPHIC);
  Mtx model;
  MTXTrans(model, 0.0f, 0.0f, -1.0f);
  GXLoadPosMtxImm(model, GX_PNMTX0);
  GXSetCurrentMtx(GX_PNMTX0);
  GXClearVtxDesc();
  GXSetVtxDesc(GX_VA_POS, GX_DIRECT);
  GXSetVtxDesc(GX_VA_NRM, GX_DIRECT);
  GXBegin(GX_TRIANGLES, GX_VTXFMT0, 3);
  const f32 pts[3][2] = {{-0.5f, -0.5f}, {0.5f, -0.5f}, {0.0f, 0.5f}};
  for (int i = 0; i < 3; ++i) {
    GXPosition3f32(pts[i][0], pts[i][1], 0.0f);
    GXNormal3f32(0.0f, 0.0f, 1.0f);
  }
  GXEnd();
}

int main(int argc, char* argv[]) {
  int maxFrames = 60;
  for (int i = 1; i + 1 < argc; i++) {
    if (std::strcmp(argv[i], "--frames") == 0) maxFrames = std::atoi(argv[i + 1]);
  }
  AuroraConfig config{};
  config.appName = "XD port - binormal without NBT test";
  config.vsync = true;
  aurora_initialize(argc, argv, &config);
  setup();
  bool exiting = false;
  for (int frame = 0; !exiting && frame != maxFrames;) {
    for (const AuroraEvent* event = aurora_update(); event != nullptr && event->type != AURORA_NONE; ++event) {
      if (event->type == AURORA_EXIT) exiting = true;
    }
    if (exiting || !aurora_begin_frame()) continue;
    draw();
    PortGX_EndOfFrame();
    aurora_end_frame();
    frame++;
  }
  aurora_shutdown();
  std::printf("gx_binrm_plain: lived through %d frames\n", maxFrames);
  return 0;
}
