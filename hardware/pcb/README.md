# PCB Corte de Bobinas V5 — grabado láser, una cara

Placa de **3.81" × 3.55"** (96.8 × 90.2 mm, cabe en el área de 100 × 100 mm del láser), una sola capa de cobre, todo THT, **sin puentes de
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
| `protoboard_sin_uln.pdf` / `.png` | Protoboard sin ULN: CL42T en cátodo común, mismo firmware (`protoboard.py`) |
| `protoboard_uln2803.pdf` / `.png` | Protoboard con ULN2803, ánodo común (`protoboard_uln2803.py`) |

Los DXF son R2010 en pulgadas (`$INSUNITS = 1`), con LWPOLYLINE cerradas, y tienen estas capas:
- `AISLAMIENTO`: lo único que se graba (relleno par-impar).
- `COBRE`: referencia.
- `TALADROS`: círculos del tamaño de cada broca.
- `CONTORNO`: el borde de la placa.

## Antes de grabar

1. Importa `_espejado.dxf` en LightBurn o EzCad **en pulgadas** y comprueba que la placa mida
   3.81" × 3.55". Si mide 25.4 veces más o menos, tomó milímetros.
2. El texto **CORTE BOBINAS V5** debe leerse derecho en el archivo espejado. Así está bien
   orientado sobre el cobre.
3. Graba solo `AISLAMIENTO`, con relleno. Con láser de **fibra** se quita el cobre directamente.
   Con láser de **diodo** hay que pintar la placa, quemar la pintura y luego atacar con cloruro
   férrico: el diodo no corta cobre.
4. Mide tus componentes reales. Los pasos esperados son:
   - borneras: 0.2"
   - filas del ESP32: 0.9" (22.86 mm), 19 pines por lado
   - ULN2803: 0.3" entre filas, 9 pines por lado
   - D1 (1N5819, vertical): 0.3" entre pads, con las patas dobladas pegadas al cuerpo
   - **agujeros del LM2596S: 1.55" × 0.65" (39.4 × 16.5 mm) entre centros** (IN+ a OUT+ y IN+ a
     IN-). Es la medida típica del módulo azul de 43 × 21 mm; si el tuyo mide distinto, cambia
     `MOD_DX` / `MOD_DY` en `pcb_layout.py` y regenera. Revisa también que IN+ y OUT+ estén del
     mismo lado largo, como en la guía de montaje.

## Reglas usadas

| Regla | Valor |
|---|---|
| Canal de aislamiento / separación mínima | 0.030" |
| Borde sin cobre | 0.040" |
| Pistas de potencia (24 V, 5 V principal, GND) | 0.060" |
| Pistas de señal | 0.040" |
| Pads de headers 0.1" (ESP32, ULN2803, J6) | 0.070" / broca 0.039" |
| Borneras | 0.120" / 0.051" |
| Pines del LM2596S | 0.130" / 0.051" |
| 1N5819 | 0.130" / 0.059" |
| Agujero guía | 0.024" en cada pad con taladro |
| Agujeros de montaje | 0.125" |

Además se quema el cobre flotante más angosto que 0.012" (se despega y puede causar cortos) y
toda la zona bajo la antena del ESP32 (el cobre ahí empeora el WiFi).

## Decisiones de diseño

- **Pines del ESP32 de 0.07":** con pines a 0.1" y 0.03" de canal, es el pad más grande posible.
  Es también la separación mínima de toda la placa.
- **LM2596S sobre la placa (24 V → 5.1 V para todo, también el ESP32):** ya no hace falta el
  cable micro-USB para alimentar. Va abajo, con IN a la izquierda (junto a J3) y OUT a la derecha,
  corrido a la izquierda para no estorbar al conector USB del ESP32. Se suelda con pines de 0.1"
  (o alambre) y los componentes hacia arriba; debajo pasa la banda de GND. IN- y OUT- son el mismo
  nodo dentro del módulo y en la placa también van unidos.
- **D1 (1N5819) entre los 5 V y el pin 5V del ESP32:** al programar por USB, el USB alimenta solo
  al ESP32 y no a los optos ni a la pantalla. El ESP32 recibe ~4.7 V, suficiente.
- **ULN2803 con los canales en el orden de los pines del ESP32:** GPIO32, 33, 25, 26, 27, 14 y 12
  entran por los canales 8 a 2, a la misma altura, así que las siete pistas van rectas. El canal 1
  queda libre. Por eso las salidas quedan en orden: motor 1 (J1), motor 2 (J2) y el SSR en su
  propia bornera (J7).
- **GND por el borde exterior** (abajo: J3, IN-, OUT-; a la izquierda y arriba hasta el pin 9 del
  ULN2803; a la derecha hasta J6, J5 y J4) y **5 V por dentro** (banda sobre el módulo: a la
  izquierda sube a J7, J2 y J1; al centro D1; a la derecha J6). Así nunca se cruzan.

## Cableado de los CL42T (motor 1 en J1, motor 2 en J2)

| J1 / J2 (de arriba abajo: +5V, DIR-, PUL-, ENA-) | CL42T |
|---|---|
| +5V | PUL+, DIR+ y ENA+ (unidos) |
| PUL- / DIR- / ENA- | PUL- / DIR- / ENA- |

- Las entradas del CL42T van en modo 5 V.
- GPIO en HIGH = opto encendido. EN en HIGH = CL42T deshabilitado, igual que la lógica del
  firmware. Si tu CL42T usa ENA al revés, invierte `enable1()` / `enable2()`.
- Si un motor gira al revés, cambia `DIR1_FORWARD_LEVEL` / `DIR2_FORWARD_LEVEL` en `config.h`.
- Los pulsos por vuelta (PPR) de los DIP de cada CL42T deben coincidir con
  `steps_per_unit_m1` / `steps_per_unit_m2` en `config.h`.
- El ULN2803 tiene resistencia interna a GND: al arrancar el ESP32 no salen pulsos.

## Motor AC 110 V (relé de estado sólido)

| J7 / J5 | Conexión |
|---|---|
| J7 SSR+ | SSR **+** (entrada 3-32 VDC) |
| J7 SSR- | SSR **-** |
| J5 AC (4.º borne) | Botón de arranque/paro del motor AC (NO, a GND) |

- GPIO12 pasa por el canal 2 del ULN2803. HIGH = relé encendido.
- Cada pulsación del botón AC enciende o apaga el motor. El paro de emergencia (botón, web u
  OTA) siempre lo apaga.
- GPIO12 es pin de arranque y debe estar en LOW al encender. El ULN2803 y el pull-down interno lo
  garantizan: el relé queda apagado al arrancar.
- Los **110 VAC van solo por el relé SSR**, nunca por esta placa. Usa un SSR DC->AC (p. ej.
  "DA") con disipador, y fusible en la línea del motor.

## Pines (deben coincidir con `include/config.h`)

| Función | GPIO |
|---|---|
| CL42T motor 1 DIR / PUL / ENA (vía ULN2803) | 32 / 33 / 25 |
| CL42T motor 2 DIR / PUL / ENA (vía ULN2803) | 26 / 27 / 14 |
| Final M1 / Final M2 | 23 / 22 |
| HOME / EMERG / STOP / START | 19 / 18 / 17 / 16 |
| Botón motor AC / relé SSR (vía ULN2803) | 5 / 12 |
| Pantalla Nextion RX / TX (UART2, J6) | 4 / 15 |

## Pantalla Nextion NX8048P070 (J6)

J6 es un header macho 1x4 de paso 0.1" (sirve también un JST-XH de 4 pines). De arriba abajo:
`GND`, `TX`, `RX`, `+5V`, el orden del cable de la pantalla (rojo, azul, amarillo, negro) al
revés. Las etiquetas son los pines **de la pantalla**: su TX llega al GPIO4 (RX del ESP32) y su RX
sale del GPIO15 (TX del ESP32).

- El +5V de J6 sale de la banda de 5 V del LM2596, sin pasar por D1. Una pantalla de 7" consume
  unos 0.5 A a brillo alto: revisa que el LM2596 no se caliente.
- Señales a 3.3 V: la Nextion las acepta directo, sin conversor de nivel.
- Cable corto (máx. ~1 m) y lejos de las fases de los motores y del cableado de 110 V del SSR.
- GPIO15 es pin de arranque. El TX del UART en reposo lo deja en HIGH, que es su valor por
  defecto. Al encender salen unos bytes de basura por ahí: la pantalla los ignora.
- **El paro de emergencia sigue siendo el botón físico de J5.** La pantalla nunca lo reemplaza.
