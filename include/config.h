#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// --- PINES ---
// Asignación ligada a la PCB de una cara (hardware/pcb). Si cambias un pin aquí,
// hay que regenerar la placa: hardware/pcb/.venv/Scripts/python.exe hardware/pcb/generar_pcb.py
// Motores 1 y 2: drivers externos CL42T (lazo cerrado). DIR/STEP/EN pasan por un ULN2003 a
//          sus optos (ánodo común a +5V): GPIO HIGH = opto encendido. EN HIGH = CL42T deshabilitado.
//   ESP32 columna izquierda (de arriba a abajo): 32,33,25 -> Motor 1 | 26,27,14 -> Motor 2
//   ESP32 columna derecha: 23,22 finales de carrera | 19,18,5,17,16 botones | 4,15 pantalla
//   GPIO14 da pulsos al arrancar: por eso es ENABLE (solo habilita/deshabilita) y no STEP.
// Motor AC 110 V: GPIO12 -> ULN2003 (canal 4) -> SSR- (SSR+ a +5V). GPIO12 es pin de
//   arranque y debe estar en LOW al encender: el ULN2003 y el pull-down interno lo
//   garantizan, así que el relé queda apagado al arrancar. No poner pull-up en GPIO12.
#define DIR_PIN           32   // -> CL42T DIR
#define STEP_PIN          33   // -> CL42T PUL
#define ENABLE_PIN        25   // -> CL42T ENA
#define DIR2_PIN          26   // -> CL42T 2 DIR
#define STEP2_PIN         27   // -> CL42T 2 PUL
#define ENABLE2_PIN       14   // -> CL42T 2 ENA
#define LIMIT_SWITCH_PIN  23   // Final de carrera motor 1 (activo en HIGH: NC a GND, pull-up interno)
#define LIMIT_SWITCH2_PIN 22   // Final de carrera motor 2 (activo en HIGH: NC a GND, pull-up interno)
#define START_BUTTON_PIN         16
#define STOP_BUTTON_PIN          17
#define EMERGENCY_STOP_PIN       18
#define HOME_BUTTON_PIN          19   // Homing de ambos motores (NO a GND, pull-up interno)
#define AC_BUTTON_PIN             5   // Arranque/paro del motor AC (NO a GND, pull-up interno)
#define AC_MOTOR_PIN             12   // -> ULN2003 -> relé de estado sólido (HIGH = motor AC encendido)
// Pantalla Nextion NX8048P070 en J6 (UART2 reasignado; 16/17 son botones).
// GPIO15 es pin de arranque y en reposo el TX queda en HIGH, que es su valor por defecto.
#define HMI_RX_PIN                4   // <- TX de la pantalla
#define HMI_TX_PIN               15   // -> RX de la pantalla
#define HMI_BAUD             115200   // la pantalla lo fija con baud=115200 en Program.s

// --- WIFI ---
// Credenciales en include/secrets.h (no versionado). Ver secrets.example.h
#include "secrets.h"

// IP fija (red 192.168.1.x)
#define WIFI_STATIC_IP   192, 168, 1, 100
#define WIFI_GATEWAY     192, 168, 1, 1
#define WIFI_SUBNET      255, 255, 255, 0
#define WIFI_DNS         192, 168, 1, 1

// --- RESOLUCIÓN (pasos por pulgada) ---
// Si cambias los pulsos por vuelta (PPR) en los DIP del CL42T, cambia el valor en la misma proporción.
// Los dos CL42T a 6400 PPR (perilla 4 + SW 1, 2, 4 en ON).
// Motor 1: tornillo de 5 mm/vuelta -> PPR × 25.4 / 5 = 6400 × 5.08
//          1600 PPR = 8128 · 3200 PPR = 16256 · 6400 PPR = 32512
const float steps_per_unit_m1 = 32512.0;
// Motor 2: piñón de 16 dientes módulo 1.5 sobre cremallera: π × 1.5 × 16 = 75.398 mm/vuelta
//          -> PPR × 25.4 / (24π). Con el CL42T a 6400 PPR = 2156.018 (0.00046" por paso).
//          800 PPR = 269.502 · 1600 PPR = 539.0045 · 3200 PPR = 1078.009
const float steps_per_unit_m2 = 2156.018;

// --- SENTIDO ---
// Nivel del GPIO DIR que mueve el motor HACIA ADELANTE (alejándose del final de carrera).
// Si un motor va al revés, cambia LOW <-> HIGH aquí (no inviertas cables del motor en un CL42T).
#define DIR1_FORWARD_LEVEL LOW
#define DIR2_FORWARD_LEVEL HIGH

// --- ESTADOS ---
enum State { IDLE, RUNNING, RETURNING_HOME, HOMING, HOMING_BACKOFF, HOMING_FINE, MANUAL_MOVE, MANUAL_FAST_MOVE, PAUSE_AT_END, PAUSE_AT_START, WAIT_SYNC_END, WAIT_SYNC_START };
enum State2 { IDLE2, RUNNING2, RETURNING_HOME2, HOMING2, HOMING_BACKOFF2, HOMING_FINE2, MANUAL_MOVE2, MANUAL_FAST_MOVE2, PAUSE_AT_END2, PAUSE_AT_START2, WAIT_SYNC_END2, WAIT_SYNC_START2 };

#endif