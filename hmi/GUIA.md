# Guía para Nextion Editor (generada)

> Archivo generado por `hmi/generar_pantallas.py`. No lo edites a mano: cambia el script y vuelve a correrlo. El protocolo está en [docs/nextion.md](../docs/nextion.md).

## 1. Proyecto nuevo

1. **File → New**, guarda como `hmi/corte_bobinas.HMI`.
2. Dispositivo: pestaña **Intelligent**, modelo **NX8048P070_011**. Display: **0° (horizontal)**, Character encoding: **iso-8859-1**.
3. Ya viene la página `page0`: renómbrala `main` (atributo `objname`). Agrega dos páginas más y nómbralas `manual` y `ajustes`, en ese orden (ids 0, 1, 2).

## 2. Fuentes

**Tools → Font Generator**, fuente **Arial**, *Bold*, código **iso-8859-1**. Crea estas, y agrégalas al proyecto **en este orden** para que tengan estos ids:

| id | Alto | Para |
|---|---|---|
| 0 | 24 | textos y avisos |
| 1 | 32 | campos y estado |
| 2 | 48 | posición en main |

## 3. Imágenes

En el panel **Picture** (abajo a la izquierda) pulsa **+** y agrega desde `hmi/salida/`, **en este orden** (el id debe quedar como en la tabla):

| id | Archivo |
|---|---|
| 0 | `main.png` |
| 1 | `main_on.png` |
| 2 | `manual.png` |
| 3 | `manual_on.png` |
| 4 | `ajustes.png` |
| 5 | `ajustes_on.png` |

## 4. Program.s

En la pestaña **Program.s**, deja así el contenido:

```
int sys0=0,sys1=0,sys2=0
int arrancado=0
baud=115200
page 0
```

## 5. Páginas

### Dónde va cada cosa en Nextion Editor

| Zona del editor | Para qué |
|---|---|
| **Toolbox** (izquierda) | Clic en **Button**, **Text** o **Timer** agrega ese objeto a la página abierta |
| **Page** (derecha, arriba) | Lista de páginas: clic en una para abrirla |
| **Attribute** (derecha, abajo) | Propiedades del objeto seleccionado: `objname`, `x`, `y`, `w`, `h`, `sta`, `picc`, `font`… Las **tablas** de abajo van aquí |
| **Event** (abajo, en medio) | El **código**. Tiene pestañas: *Preinitialize*, *Postinitialize*, *Touch Press Event*, *Touch Release Event*… Los **bloques de código** de abajo van aquí |

- **Código de la página** (Postinitialize): haz clic en una zona **vacía** de la pantalla (sin objeto), y en **Event** elige la pestaña **Postinitialize Event**.
- **Código de un botón**: selecciona el botón y en **Event** elige **Touch Press Event** o **Touch Release Event**, según diga la guía.
- **Código de un timer**: el Timer aparece en la franja de abajo de la pantalla; selecciónalo y escribe en su pestaña **Timer Event**.
- Ejemplo, `bStart`: Toolbox → **Button**. En Attribute: `objname` = `bStart`, `x` = 20, `y` = 272, `w` = 245, `h` = 92, `sta` = crop image, `picc` = 0, `picc2` = 1 y `txt` vacío. En Event → **Touch Release Event**, pega las dos líneas `prints "START",0` y `printh 0A`.

Reglas para todos los objetos:

- **Botones** (componente *Button*): `sta` = **crop image**, `picc` = fondo normal, `picc2` = fondo presionado, `txt` **vacío** (el texto ya está en la imagen). En los eventos, **desmarca "Send Component ID"**.
- **Textos** (componente *Text*): `sta` = **crop image**, `picc` = fondo normal, `pco` = el color indicado, `xcen`/`ycen` como se indica.
- Escribe `x`, `y`, `w`, `h` exactos en el panel de atributos.
- Los campos con **teclado**: atributo `key` = el teclado numérico (**keybdB**; si al probarlo no tiene punto decimal, usa **keybdA**) y `vscope` = **global**.

### Página `main` (id 0)

Atributos de la página: `sta` = **image**, `pic` = **0**.

Evento **Postinitialize** de la página:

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

**Textos:**

| objname | x | y | w | h | font | pco | xcen | txt inicial | txt_maxl | teclado / vscope |
|---|---|---|---|---|---|---|---|---|---|---|
| `tEstado` | 330 | 10 | 450 | 44 | 1 | 65061 | 1 | `LISTO` | 24 | — |
| `tPos1` | 40 | 112 | 330 | 84 | 2 | 61310 | 1 | `0.0000` | 24 | — |
| `tPos2` | 430 | 112 | 330 | 84 | 2 | 61310 | 1 | `0.0000` | 24 | — |
| `tMsg` | 20 | 222 | 560 | 34 | 0 | 65061 | 0 | `` | 24 | — |
| `tAC` | 640 | 222 | 140 | 34 | 0 | 61310 | 1 | `APAGADO` | 24 | — |

Todos con `picc` = 0, `ycen` = 1.

**Botones** (todos con `picc` = 0, `picc2` = 1):

| objname | x | y | w | h | Se ve como |
|---|---|---|---|---|---|
| `bStart` | 20 | 272 | 245 | 92 | START |
| `bStop` | 277 | 272 | 245 | 92 | STOP |
| `bHome` | 534 | 272 | 246 | 92 | HOME |
| `bManual` | 20 | 376 | 150 | 92 | MANUAL |
| `bAjustes` | 180 | 376 | 150 | 92 | AJUSTES |
| `bAC` | 340 | 376 | 200 | 92 | MOTOR AC |
| `bEstop` | 552 | 376 | 228 | 92 | PARO DE EMERGENCIA |

`bStart`: **Touch Release Event**

```
prints "START",0
printh 0A
```

`bStop`: **Touch Release Event**

```
prints "STOP",0
printh 0A
```

`bHome`: **Touch Release Event**

```
prints "HOME",0
printh 0A
```

`bManual`: **Touch Release Event**

```
page manual
```

`bAjustes`: **Touch Release Event**

```
page ajustes
```

`bAC`: **Touch Release Event**

```
prints "AC",0
printh 0A
```

`bEstop`: **Touch Press Event**

```
prints "ESTOP",0
printh 0A
```

### Página `manual` (id 1)

Atributos de la página: `sta` = **image**, `pic` = **2**.

Evento **Postinitialize** de la página:

```
prints "PAGE manual",0
printh 0A
```

**Textos:**

| objname | x | y | w | h | font | pco | xcen | txt inicial | txt_maxl | teclado / vscope |
|---|---|---|---|---|---|---|---|---|---|---|
| `tPos1` | 170 | 74 | 210 | 54 | 1 | 61310 | 1 | `0.0000` | 24 | — |
| `tPaso1` | 148 | 278 | 114 | 56 | 1 | 61310 | 1 | `0.100` | 8 | keybdB · global |
| `tPos2` | 560 | 74 | 210 | 54 | 1 | 61310 | 1 | `0.0000` | 24 | — |
| `tPaso2` | 538 | 278 | 114 | 56 | 1 | 61310 | 1 | `0.100` | 8 | keybdB · global |
| `tMsg` | 30 | 435 | 740 | 34 | 0 | 65061 | 0 | `` | 24 | — |

Todos con `picc` = 2, `ycen` = 1.

**Botones** (todos con `picc` = 2, `picc2` = 3):

| objname | x | y | w | h | Se ve como |
|---|---|---|---|---|---|
| `bVolver` | 640 | 8 | 145 | 48 | VOLVER |
| `b1Atras` | 20 | 146 | 180 | 104 | <<  ATRÁS |
| `b1Adelante` | 210 | 146 | 180 | 104 | ADELANTE  >> |
| `b1Menos` | 20 | 266 | 120 | 80 | -  PASO |
| `b1Mas` | 270 | 266 | 120 | 80 | +  PASO |
| `bHome1` | 20 | 360 | 370 | 62 | HOME MOTOR 1 |
| `b2Atras` | 410 | 146 | 180 | 104 | <<  ATRÁS |
| `b2Adelante` | 600 | 146 | 180 | 104 | ADELANTE  >> |
| `b2Menos` | 410 | 266 | 120 | 80 | -  PASO |
| `b2Mas` | 660 | 266 | 120 | 80 | +  PASO |
| `bHome2` | 410 | 360 | 370 | 62 | HOME MOTOR 2 |

`bVolver`: **Touch Release Event**

```
page main
```

`b1Atras`: **Touch Press Event**

```
prints "J1B",0
printh 0A
tmJog1.en=1
```

`b1Atras`: **Touch Release Event**

```
tmJog1.en=0
prints "J1S",0
printh 0A
```

`b1Adelante`: **Touch Press Event**

```
prints "J1F",0
printh 0A
tmJog1.en=1
```

`b1Adelante`: **Touch Release Event**

```
tmJog1.en=0
prints "J1S",0
printh 0A
```

`b1Menos`: **Touch Release Event**

```
prints "MOV1 -",0
prints tPaso1.txt,0
printh 0A
```

`b1Mas`: **Touch Release Event**

```
prints "MOV1 ",0
prints tPaso1.txt,0
printh 0A
```

`bHome1`: **Touch Release Event**

```
prints "HOME1",0
printh 0A
```

`b2Atras`: **Touch Press Event**

```
prints "J2B",0
printh 0A
tmJog2.en=1
```

`b2Atras`: **Touch Release Event**

```
tmJog2.en=0
prints "J2S",0
printh 0A
```

`b2Adelante`: **Touch Press Event**

```
prints "J2F",0
printh 0A
tmJog2.en=1
```

`b2Adelante`: **Touch Release Event**

```
tmJog2.en=0
prints "J2S",0
printh 0A
```

`b2Menos`: **Touch Release Event**

```
prints "MOV2 -",0
prints tPaso2.txt,0
printh 0A
```

`b2Mas`: **Touch Release Event**

```
prints "MOV2 ",0
prints tPaso2.txt,0
printh 0A
```

`bHome2`: **Touch Release Event**

```
prints "HOME2",0
printh 0A
```

**Timers** (componente *Timer*, no se ve en pantalla):

`tmJog1`: `tim` = 200, `en` = **0**. Evento **Timer**:

```
prints "K1",0
printh 0A
```

`tmJog2`: `tim` = 200, `en` = **0**. Evento **Timer**:

```
prints "K2",0
printh 0A
```

### Página `ajustes` (id 2)

Atributos de la página: `sta` = **image**, `pic` = **4**.

La página **no** manda nada al cargarse: sus campos son globales y conservan lo que se tecleó.

Los botones **-** y **+** de distancia y retroceso suman o restan 0.0005" al valor **guardado** y lo guardan al momento (como los de la web), sin tocar GUARDAR. Si ese campo tenía algo tecleado sin guardar, se reemplaza por el resultado.

**Textos:**

| objname | x | y | w | h | font | pco | xcen | txt inicial | txt_maxl | teclado / vscope |
|---|---|---|---|---|---|---|---|---|---|---|
| `tMsg` | 250 | 12 | 380 | 40 | 0 | 65061 | 0 | `` | 24 | global |
| `tD1` | 346 | 104 | 118 | 42 | 1 | 61310 | 1 | `0.5000` | 8 | keybdB · global |
| `tD2` | 596 | 104 | 118 | 42 | 1 | 61310 | 1 | `0.5000` | 8 | keybdB · global |
| `tR1` | 346 | 160 | 118 | 42 | 1 | 61310 | 1 | `0.0000` | 8 | keybdB · global |
| `tR2` | 596 | 160 | 118 | 42 | 1 | 61310 | 1 | `0.0000` | 8 | keybdB · global |
| `tV1` | 290 | 216 | 230 | 42 | 1 | 61310 | 1 | `400` | 8 | keybdB · global |
| `tV2` | 540 | 216 | 230 | 42 | 1 | 61310 | 1 | `400` | 8 | keybdB · global |
| `tPI1` | 290 | 272 | 230 | 42 | 1 | 61310 | 1 | `0` | 8 | keybdB · global |
| `tPI2` | 540 | 272 | 230 | 42 | 1 | 61310 | 1 | `0` | 8 | keybdB · global |
| `tPF1` | 290 | 328 | 230 | 42 | 1 | 61310 | 1 | `0` | 8 | keybdB · global |
| `tPF2` | 540 | 328 | 230 | 42 | 1 | 61310 | 1 | `0` | 8 | keybdB · global |

Todos con `picc` = 4, `ycen` = 1.

**Botones** (todos con `picc` = 4, `picc2` = 5):

| objname | x | y | w | h | Se ve como |
|---|---|---|---|---|---|
| `bVolver` | 640 | 8 | 145 | 48 | VOLVER |
| `bD1Menos` | 290 | 100 | 52 | 50 | − |
| `bD1Mas` | 468 | 100 | 52 | 50 | + |
| `bD2Menos` | 540 | 100 | 52 | 50 | − |
| `bD2Mas` | 718 | 100 | 52 | 50 | + |
| `bR1Menos` | 290 | 156 | 52 | 50 | − |
| `bR1Mas` | 468 | 156 | 52 | 50 | + |
| `bR2Menos` | 540 | 156 | 52 | 50 | − |
| `bR2Mas` | 718 | 156 | 52 | 50 | + |
| `bGuardar` | 20 | 388 | 180 | 84 | GUARDAR |
| `bDescartar` | 210 | 388 | 170 | 84 | DESCARTAR |
| `bMemG1` | 470 | 388 | 98 | 38 | MEM 1 |
| `bMemC1` | 470 | 432 | 98 | 38 | MEM 1 |
| `bMemG2` | 575 | 388 | 98 | 38 | MEM 2 |
| `bMemC2` | 575 | 432 | 98 | 38 | MEM 2 |
| `bMemG3` | 680 | 388 | 98 | 38 | MEM 3 |
| `bMemC3` | 680 | 432 | 98 | 38 | MEM 3 |

`bVolver`: **Touch Release Event**

```
page main
```

`bD1Menos`: **Touch Release Event**

```
prints "ADJ D1 -0.0005",0
printh 0A
```

`bD1Mas`: **Touch Release Event**

```
prints "ADJ D1 0.0005",0
printh 0A
```

`bD2Menos`: **Touch Release Event**

```
prints "ADJ D2 -0.0005",0
printh 0A
```

`bD2Mas`: **Touch Release Event**

```
prints "ADJ D2 0.0005",0
printh 0A
```

`bR1Menos`: **Touch Release Event**

```
prints "ADJ R1 -0.0005",0
printh 0A
```

`bR1Mas`: **Touch Release Event**

```
prints "ADJ R1 0.0005",0
printh 0A
```

`bR2Menos`: **Touch Release Event**

```
prints "ADJ R2 -0.0005",0
printh 0A
```

`bR2Mas`: **Touch Release Event**

```
prints "ADJ R2 0.0005",0
printh 0A
```

`bGuardar`: **Touch Release Event**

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

`bDescartar`: **Touch Release Event**

```
prints "PAGE ajustes",0
printh 0A
```

`bMemG1`: **Touch Release Event**

```
prints "SAVE 1",0
printh 0A
```

`bMemC1`: **Touch Release Event**

```
prints "LOAD 1",0
printh 0A
```

`bMemG2`: **Touch Release Event**

```
prints "SAVE 2",0
printh 0A
```

`bMemC2`: **Touch Release Event**

```
prints "LOAD 2",0
printh 0A
```

`bMemG3`: **Touch Release Event**

```
prints "SAVE 3",0
printh 0A
```

`bMemC3`: **Touch Release Event**

```
prints "LOAD 3",0
printh 0A
```

## 6. Probar y compilar

1. **Debug** (simulador): toca los botones. En la ventana *Simulator Return* deben aparecer los textos de los comandos (`START`, `J1F`…) seguidos de `0A`.
2. **File → TFT file output** y copia el `.tft` a una microSD (FAT32, sin otros `.tft`).
3. Con la pantalla apagada mete la SD, enciende, espera a que termine, apaga y saca la SD.
4. Conecta J6 y enciende todo: al arrancar el ESP32 llena posiciones, estado y ajustes.

Si los jog no se detienen al soltar: revisa que el Touch Release de `b1Atras`, `b1Adelante`, `b2Atras` y `b2Adelante` tenga su código. Aun sin él, el firmware los detiene en 1 s porque deja de recibir `K1`/`K2`.
