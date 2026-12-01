#ifndef APP_H
#define APP_H

#include <Arduino.h>

// Acciones de la aplicación compartidas por los botones físicos, la web y la pantalla.
// Implementadas en main.cpp.

// Seguro desde cualquier tarea: detiene las ISRs al instante y loop() completa el paro.
void requestEmergencyStop();

// Motor AC 110 V (relé SSR). Llamar solo desde loop().
void setAcMotor(bool on);
bool isAcMotorOn();

// Ajustes persistentes (NVS). Mismo significado que los campos de la web.
enum Setting : uint8_t {
    SET_DIST1, SET_RET1, SET_SPEED1, SET_DSTART1, SET_DEND1,
    SET_DIST2, SET_RET2, SET_SPEED2, SET_DSTART2, SET_DEND2,
    SET_COUNT
};
// Valida, aplica y guarda. La velocidad toca el timer: SET_SPEED* solo desde loop().
bool applySetting(Setting s, float value);
float getSetting(Setting s);

// Memorias 1..3 (mismo formato JSON que la web). Solo desde loop().
bool saveMemory(int num);    // guarda los ajustes actuales
bool loadMemory(int num);    // aplica los ajustes guardados

#endif
