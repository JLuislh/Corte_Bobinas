# PCB Corte de Bobinas v3 — grabado láser, una cara

Placa de **3.60" × 2.60"** (91.4 × 66.0 mm), una sola capa de cobre, todo THT, **sin puentes de
alambre**. Se fabrica quemando con láser **solo los canales de aislamiento** (0.03") alrededor de
cada red; el resto del cobre queda como cobre flotante. No hay relleno de GND: GND es una red
ruteada más.

## Generar

```bash
# una sola vez: entorno con las librerías de geometría
~/.platformio/penv/Scripts/python.exe -m venv hardware/pcb/.venv
hardware/pcb/.venv/Scripts/python.exe -m pip install shapely ezdxf numpy scipy matplotlib pillow

# cada vez que cambie algo
hardware/pcb/.venv/Scripts/python.exe hardware/pcb/generar_pcb.py
```

Antes de escribir archivos corre la verificación ([verificar.py](verificar.py)):
- **Vectorial (shapely):** separación entre redes ≥ 0.03", borde de 0.04", nada bajo la antena.
- **Raster (scipy):** etiquetado de regiones conectadas. Cada red es una sola región continua, y
  ninguna red toca a otra ni al cobre flotante.

Si algo falla, no genera nada.

## Archivos (`salida/`)

| Archivo | Para qué |
|---|---|
| `corte_bobinas_espejado.dxf` | **El que se graba.** Vista desde el lado del cobre |
| `corte_bobinas_normal.dxf` | Vista desde componentes (referencia) |
| `corte_bobinas_montaje.pdf` | Guía de montaje a 2:1, más tablas de brocas, cables y partes |
| `corte_bobinas_cobre.png` | Vista previa del cobre, lado cobre |
| `esquema.svg`, `netlist.txt` | Diagrama eléctrico y conexiones |
| `conexiones_esp32.pdf` / `.png` | Pines del ESP32: antes y ahora, para recablear pruebas (`conexiones.py`) |
| `protoboard_sin_uln.pdf` / `.png` | Protoboard sin ULN2003: CL42T en cátodo común, mismo firmware (`protoboard.py`) |
| `protoboard_uln2803.pdf` / `.png` | Protoboard con ULN2803: mismos canales que la placa, ánodo común (`protoboard_uln2803.py`) |

Los DXF son R2010 en pulgadas (`$INSUNITS = 1`), con LWPOLYLINE cerradas, y tienen estas capas:
- `AISLAMIENTO`: lo único que se graba (relleno par-impar).
- `COBRE`: referencia.
- `TALADROS`: círculos del tamaño de cada broca.
- `CONTORNO`: el borde de la placa.

## Antes de grabar

1. Importa `_espejado.dxf` en LightBurn o EzCad **en pulgadas** y comprueba que la placa mida
   3.60" × 2.60". Si mide 25.4 veces más o menos, tomó milímetros.
2. El texto **CORTE BOBINAS V4** debe leerse derecho en el archivo espejado. Así está bien
   orientado sobre el cobre.
3. Graba solo `AISLAMIENTO`, con relleno. Con láser de **fibra** se quita el cobre directamente.
   Con láser de **diodo** hay que pintar la placa, quemar la pintura y luego atacar con cloruro
   férrico: el diodo no corta cobre.
4. Mide tus componentes reales. Los pasos esperados son:
   - borneras: 0.2"
   - filas del ESP32: 1.0"
   - ULN2003: 0.3" entre filas
   - D1 (1N5819, vertical): 0.3" entre pads, con las patas dobladas pegadas al cuerpo

## Reglas usadas

| Regla | Valor |
|---|---|
| Canal de aislamiento / separación mínima | 0.030" |
| Borde sin cobre | 0.040" |
| Pistas de potencia (VMOT, GND) | 0.060" |
| Pistas de señal | 0.040" |
| Pads de headers 0.1" (ESP32, ULN2003) | 0.070" / broca 0.039" |
| Borneras | 0.120" / 0.051" |
| Pads para cable (buck) | 0.110" / 0.047" |
| 1N5819 | 0.130" / 0.059" |
| Agujero guía | 0.024" en cada pad con taladro |
| Agujeros de montaje | 0.125" |

Además se quema el cobre flotante más angosto que 0.012" (se despega y puede causar cortos) y
toda la zona bajo la antena del ESP32 (el cobre ahí empeora el WiFi).

## Decisiones de diseño

- **Pines del ESP32 de 0.07":** con pines a 0.1" y 0.03" de canal, es el pad más grande posible.
  Es también la separación mínima de toda la placa.
- **Buck LM2596 externo por cable (5 pads: IN+, GND, OUT+, OUT+ ESP, OUT+ HMI):** dentro del
  módulo IN- y OUT- son el mismo nodo. Del OUT+ del buck salen **tres cables**: al pad `OUT+`
  (optos de los CL42T y relé SSR), al pad `OUT+ ESP` (junto a D1) y al pad `OUT+ HMI` (junto a J6,
  la pantalla). En una sola cara no se pueden unir sin cruzar las entradas del ULN2003.
- **Los dos motores son CL42T externos** y usan los 7 canales del ULN2003: 1-3 motor 1, 4 relé
  SSR, 5-7 motor 2. La placa ya no lleva DRV8825 ni C2: cada CL42T toma su fuente y su motor
  directo, y J3 solo alimenta el buck.
- **ULN2003 abajo a la izquierda:** las señales del motor 1 y del SSR pasan por debajo del ESP32
  (entre sus dos filas de pines) y salen por el lado del USB. Las del motor 2 bajan a 45° desde
  los pines 26/27/14.
- **Borneras a la izquierda:** J3 (12-24 V) arriba, J2 (CL42T motor 2) en medio y J1 (CL42T motor 1
  + SSR) abajo. El +5V de los optos baja por el borde izquierdo a J2 y J1.
- **GND baja entre las dos filas del ULN2003** (J3 → buck → pin 8 → borde inferior → derecha → J5)
  y une el GND del ESP32 sin cruzar ninguna señal.

## Cableado de los CL42T (motor 1 en J1, motor 2 en J2)

| J1 / J2 | CL42T |
|---|---|
| +5V | PUL+, DIR+ y ENA+ (unidos) |
| PUL- / DIR- / ENA- | PUL- / DIR- / ENA- |

- Las entradas del CL42T van en modo 5 V.
- GPIO en HIGH = opto encendido. EN en HIGH = CL42T deshabilitado, igual que la lógica del
  firmware. Si tu CL42T usa ENA al revés, invierte `enable1()` / `enable2()`.
- Si un motor gira al revés, cambia `DIR1_FORWARD_LEVEL` / `DIR2_FORWARD_LEVEL` en `config.h`.
- Los pulsos por vuelta (PPR) de los DIP de cada CL42T deben coincidir con
  `steps_per_unit_m1` / `steps_per_unit_m2` en `config.h`.
- El ULN2003 tiene pull-down interno: al arrancar el ESP32 no salen pulsos.

## Motor AC 110 V (relé de estado sólido)

| J1 / J5 | Conexión |
|---|---|
| J1 +5V | SSR **+** (entrada 3-32 VDC), junto con los + del CL42T |
| J1 SSR- | SSR **-** |
| J5 AC (4.º borne) | Botón de arranque/paro del motor AC (NO, a GND) |

- GPIO12 pasa por el canal 4 del ULN2003. HIGH = relé encendido.
- Cada pulsación del botón AC enciende o apaga el motor. El paro de emergencia (botón, web u
  OTA) siempre lo apaga.
- GPIO12 es pin de arranque y debe estar en LOW al encender. El ULN2003 y el pull-down interno lo
  garantizan: el relé queda apagado al arrancar.
- Los **110 VAC van solo por el relé SSR**, nunca por esta placa. Usa un SSR DC->AC (p. ej.
  "DA") con disipador, y fusible en la línea del motor.

## Pines (deben coincidir con `include/config.h`)

| Función | GPIO |
|---|---|
| CL42T motor 1 DIR / PUL / ENA (vía ULN2003) | 32 / 33 / 25 |
| CL42T motor 2 DIR / PUL / ENA (vía ULN2003) | 26 / 27 / 14 |
| Final M1 / Final M2 | 23 / 22 |
| HOME / EMERG / STOP / START | 19 / 18 / 17 / 16 |
| Botón motor AC / relé SSR (vía ULN2003) | 5 / 12 |
| Pantalla Nextion RX / TX (UART2, J6) | 4 / 15 |

## Pantalla Nextion NX8048P070 (J6)

J6 es un header macho 1x4 de paso 0.1" (sirve también un JST-XH de 4 pines) con el **mismo orden
que el cable de la pantalla**: `+5V` (rojo), `TX` (azul), `RX` (amarillo), `GND` (negro). Las
etiquetas son los pines **de la pantalla**: su TX llega al GPIO4 (RX del ESP32) y su RX sale del
GPIO15 (TX del ESP32).

- El +5V de J6 viene del pad `OUT+ HMI`, con su propio cable desde el OUT+ del buck. No pasa
  por D1 ni por las pistas de lógica. Una pantalla de 7" consume unos 0.5 A a brillo alto: revisa
  que el LM2596 no se caliente y súbele un disipador si hace falta.
- Señales a 3.3 V: la Nextion las acepta directo, sin conversor de nivel.
- Cable corto (máx. ~1 m) y lejos de las fases de los motores y del cableado de 110 V del SSR.
- GPIO15 es pin de arranque. El TX del UART en reposo lo deja en HIGH, que es su valor por
  defecto. Al encender salen unos bytes de basura por ahí: la pantalla los ignora.
- **El paro de emergencia sigue siendo el botón físico de J5.** La pantalla nunca lo reemplaza.
