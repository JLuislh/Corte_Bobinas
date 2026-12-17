#ifndef HMI_H
#define HMI_H

#include <Arduino.h>

// Pantalla Nextion NX8048P070 por UART2 (J6). Protocolo en docs/nextion.md.
void hmiBegin();
// Llamar en cada vuelta de loop(): lee comandos (no bloquea) y envía lo que cambió.
void hmiLoop(unsigned long now);
// Mensaje temporal en main.tMsg (se borra solo a los pocos segundos).
void hmiMessage(const char *text);

#endif
