# Pantalla Nextion NX8048P070-011C-Y

Pantalla Intelligent de 7" (800×480) en **J6**, por UART2 del ESP32: RX = GPIO4, TX = GPIO15,
a **115200 baud**. El firmware está en [src/hmi.cpp](../src/hmi.cpp).

> **Para armar las pantallas** sigue [hmi/GUIA.md](../hmi/GUIA.md): trae las imágenes listas y
> la posición, atributos y código de cada objeto. Este documento explica el protocolo.

- **La pantalla manda comandos de texto**, una línea por comando terminada en `\n`
  (`printh 0A`).
- **El ESP32 escribe el `.txt` de objetos con nombre fijo** (tabla de abajo), y solo cuando el
  valor cambia.
- **El paro de emergencia de verdad es el botón físico de J5.** El botón ESTOP de la pantalla es
  un extra.

## 1. Proyecto en Nextion Editor

- **Dispositivo:** `NX8048P070_011` (Intelligent, 7"), horizontal.
- **Program.s:** agrega esta línea antes de `page 0`:

  ```
  int sys0=0,sys1=0,sys2=0
  int arrancado=0
  baud=115200
  page 0
  ```

- **Página 0 (`main`), evento Postinitialize:** el primer arranque pide todo y cada recarga
  pide lo de la página.

  ```
  if(arrancado==0)
  {
    arrancado=1
    prints "HELLO",0
    printh 0A
  }
  prints "PAGE main",0
  printh 0A
  ```

- **Página `manual`, evento Postinitialize:**

  ```
  prints "PAGE manual",0
  printh 0A
  ```

- **Página `ajustes`:** **no** mandes `PAGE` al cargarla. Sus campos van con **vscope = global**
  y así conservan lo que el operador tecleó al volver del teclado. El ESP32 los actualiza solo
  cuando el valor cambia de verdad, por ejemplo desde la web o al cargar una memoria.
- En los eventos de los botones **desmarca "Send Component ID"**: el firmware no lo usa.
- Los nombres de las páginas y de los objetos de la tabla deben ser **exactamente** esos
  (distingue mayúsculas).

## 2. Objetos que escribe el ESP32

Todos son **Text**. Dales un `txt_maxl` suficiente: 24 basta para todos.

| Página | Objeto | Contenido |
|---|---|---|
| main | `tPos1`, `tPos2` | Posición de cada motor en pulgadas, 4 decimales (el último 0 o 5: medias milésimas) |
| main | `tEstado` | `LISTO`, `EN CICLO`, `REGRESANDO A CERO`, `BUSCANDO CERO`, `MOVIMIENTO MANUAL`, `PARO DE EMERGENCIA` |
| main | `tAC` | `ENCENDIDO` / `APAGADO` (motor AC) |
| main | `tMsg` | Avisos de 4 s ("Memoria 1 guardada", "Ignorado: en movimiento"…; máx. 24 caracteres) |
| manual | `tPos1`, `tPos2`, `tMsg` | Igual que en main |
| ajustes | `tMsg` | Igual que en main (vscope global) |
| ajustes | `tD1`, `tD2` | Distancia del ciclo (pulg) |
| ajustes | `tR1`, `tR2` | Retroceso (pulg; 0 = regresa hasta el cero) |
| ajustes | `tV1`, `tV2` | Velocidad (µs de medio periodo; menor = más rápido, mínimo 50) |
| ajustes | `tPI1`, `tPI2` | Pausa al inicio (ms) |
| ajustes | `tPF1`, `tPF2` | Pausa al final (ms) |

Si no usas algún objeto, no lo crees: la pantalla ignora en silencio lo que no existe (el
firmware manda `bkcmd=0`).

## 3. Comandos que manda la pantalla

Cada comando se manda con `prints "...",0` seguido de `printh 0A`.

| Comando | Qué hace |
|---|---|
| `START` | Ciclo de ambos motores (ignorado si alguno se mueve) |
| `STOP` | Regresa ambos a cero |
| `ESTOP` | Paro de emergencia; también apaga el motor AC |
| `HOME` / `HOME1` / `HOME2` | Homing de ambos / del motor 1 / del motor 2 |
| `AC` / `AC1` / `AC0` | Motor AC: alternar / encender / apagar |
| `J1F` `J1B` / `J2F` `J2B` | Jog continuo adelante / atrás (al **presionar**) |
| `K1` / `K2` | Keep-alive del jog, cada 200 ms mientras se mantiene presionado |
| `J1S` / `J2S` | Fin del jog (al **soltar**) |
| `MOV1 <d>` / `MOV2 <d>` | Mover `d` pulgadas; negativo = atrás. Ej.: `MOV1 -0.25` |
| `SET D1=0.5 R1=0 V1=400 ...` | Cambia y guarda ajustes (uno o varios pares, separados por espacio). Claves: `D1 R1 V1 PI1 PF1 D2 R2 V2 PI2 PF2` |
| `ADJ D1 0.0005` / `ADJ D1 -0.0005` | Suma o resta al ajuste **guardado** y lo guarda al momento (botones +/- de `ajustes`). Las pulgadas se redondean a 0.0005; nunca baja de 0. Solo se reenvía ese campo |
| `SAVE n` / `LOAD n` | Guarda / carga la memoria 1-3 (las mismas que la web) |
| `HELLO` | La pantalla arrancó: el ESP32 reenvía todo |
| `PAGE <página>` | La página se recargó: el ESP32 reenvía sus objetos |

Los comandos de movimiento siguen las reglas de siempre: con el motor en movimiento se ignoran,
y en `tMsg` aparece el aviso.

## 4. Código de los botones

**START** (Touch Release):
```
prints "START",0
printh 0A
```

**ESTOP**. Usa **Touch Press** para que actúe al tocar, sin esperar a que se suelte:
```
prints "ESTOP",0
printh 0A
```

**Jog del motor 1.** Crea un timer `tmJog1` con `tim=200` y `en=0`. Su evento Timer:
```
prints "K1",0
printh 0A
```

Botón `b1Adelante`, Touch Press:
```
prints "J1F",0
printh 0A
tmJog1.en=1
```

Botón `b1Adelante`, Touch Release:
```
tmJog1.en=0
prints "J1S",0
printh 0A
```

El botón de atrás es igual, con `J1B`. El motor 2 usa `tmJog2`, `J2F`/`J2B`/`J2S` y `K2`. Si el
cable se suelta o la pantalla se cuelga, sin `K1` el firmware detiene el motor solo en 1 s.

**Mover un paso fijo** con el valor del campo `tPaso1` (motor 2: `tPaso2`). Adelante:
```
prints "MOV1 ",0
prints tPaso1.txt,0
printh 0A
```

Atrás:
```
prints "MOV1 -",0
prints tPaso1.txt,0
printh 0A
```

**GUARDAR en `ajustes`** (manda todos los campos en una sola línea; máximo 127 caracteres):
```
prints "SET D1=",0
prints tD1.txt,0
prints " R1=",0
prints tR1.txt,0
prints " V1=",0
prints tV1.txt,0
prints " PI1=",0
prints tPI1.txt,0
prints " PF1=",0
prints tPF1.txt,0
prints " D2=",0
prints tD2.txt,0
prints " R2=",0
prints tR2.txt,0
prints " V2=",0
prints tV2.txt,0
prints " PI2=",0
prints tPI2.txt,0
prints " PF2=",0
prints tPF2.txt,0
printh 0A
```

Si algún valor no es válido (vacío, negativo o velocidad < 50), ese ajuste no se cambia y la
pantalla vuelve a mostrar el valor real.

Si desde la pantalla ya se cargó o guardó una memoria (`LOAD n` / `SAVE n`), **GUARDAR también
actualiza esa memoria** ("Guardado en memoria n"). Así, al volver a cargarla, no regresan los
valores viejos.

**Descartar cambios en `ajustes`:** un botón que mande `PAGE ajustes`.

**Memorias:** `prints "SAVE 1",0` o `prints "LOAD 1",0`, y luego `printh 0A`.

## 5. Cargar el diseño en la pantalla

1. En Nextion Editor: **File → TFT file output**.
2. Copia el `.tft` a una microSD FAT32 (que sea el único `.tft`).
3. Con la pantalla apagada, mete la SD y enciéndela. Cuando termine, apágala y saca la SD.

## Notas del firmware

- La lectura y la escritura nunca bloquean `loop()`. Por envío salen como máximo 400 bytes cada
  100 ms, menos de lo que cabe en el búfer de TX.
- Bytes que no son texto (los avisos de arranque de la Nextion, eventos con "Send Component ID")
  se descartan.
- Al arrancar, el ESP32 le manda `baud=115200` a 9600, por si la pantalla quedó en la velocidad
  de fábrica.

## Si la pantalla no responde

Abre el monitor serie (`platformio device monitor`) y reinicia el ESP32:

- **`HMI: GPIO4 con pull-down=...`** revisa el cable TX de la pantalla → GPIO4 al arrancar:
  - `TX de la pantalla conectado`: bien.
  - `flotando`: el cable no llega a GPIO4.
  - `en BAJO`: el cable está a GND, la pantalla está apagada o las tierras no están unidas.
- **Cada comando recibido aparece como `HMI <- 'START'`.** Si tocas botones y no sale nada, la
  pantalla no está enviando: revisa el cable TX → GPIO4.
- **Conexión:** TX de la pantalla → GPIO4, RX de la pantalla → GPIO15 (se cruzan). Si la pantalla
  usa su propia fuente de 5 V, une **GND con GND**, nunca con el positivo. Con las tierras mal
  unidas, el TX llega a medir más de 3.3 V respecto al ESP32 y puede dañar el pin.
