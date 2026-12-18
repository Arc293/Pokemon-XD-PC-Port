#ifndef PORT_MOD_SOUND_H
#define PORT_MOD_SOUND_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

uint32_t PortModSound_Play(const int16_t* stereo, size_t frames, bool loop, float gain);
bool PortModSound_SetGain(uint32_t handle, float gain);
bool PortModSound_Stop(uint32_t handle);
void PortModSound_StopAll(void);
bool PortModSound_Playing(uint32_t handle);
int PortModSound_Count(void);

void PortModSound_Mix(int16_t* stereo, size_t frames);

#ifdef __cplusplus
}
#endif

#endif
