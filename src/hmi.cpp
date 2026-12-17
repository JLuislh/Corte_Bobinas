// Pantalla Nextion NX8048P070 en J6 (UART2: RX GPIO4, TX GPIO15).
//
// Pantalla -> ESP32: líneas de texto ASCII terminadas en '\n' (ver docs/nextion.md).
// ESP32 -> pantalla: instrucciones Nextion (obj.txt="..." + 0xFF 0xFF 0xFF), solo cuando
// un valor cambia.
//
// Todo corre en loop() y NUNCA bloquea: la lectura toma lo que haya en el búfer y la
// escritura se salta un campo si no cabe en el búfer de TX (se reintenta en la siguiente
// vuelta). Un loop() lento ya causó pasos de más; no meter esperas aquí.

#include "hmi.h"

#include "app.h"
#include "config.h"
#include "motor_logic.h"

static HardwareSerial &hmi = Serial2;

static const unsigned long SEND_PERIOD_MS = 100;
static const unsigned long MSG_TIMEOUT_MS = 4000;

// ---------------------------------------------------------------- envío
static bool sendCmd(const char *cmd) {
    size_t len = strlen(cmd);
    if ((size_t)hmi.availableForWrite() < len + 3) return false;
    hmi.write((const uint8_t *)cmd, len);
    hmi.write(0xFF);
    hmi.write(0xFF);
    hmi.write(0xFF);
    return true;
}

static char msgText[40] = "";
static unsigned long msgTime = 0;

void hmiMessage(const char *text) {
    strlcpy(msgText, text, sizeof(msgText));
    msgTime = millis();
}

static const char *stateText() {
    if (emergencyStop) return "PARO DE EMERGENCIA";
    State s1 = currentState;
    State2 s2 = currentState2;
    if (s1 == HOMING || s1 == HOMING_BACKOFF || s1 == HOMING_FINE ||
        s2 == HOMING2 || s2 == HOMING_BACKOFF2 || s2 == HOMING_FINE2) return "BUSCANDO CERO";
    if (s1 == RETURNING_HOME || s2 == RETURNING_HOME2) return "REGRESANDO A CERO";
    if (s1 == RUNNING || s1 == PAUSE_AT_END || s1 == PAUSE_AT_START || s1 == WAIT_SYNC_END ||
        s1 == WAIT_SYNC_START || s2 == RUNNING2 || s2 == PAUSE_AT_END2 || s2 == PAUSE_AT_START2 ||
        s2 == WAIT_SYNC_END2 || s2 == WAIT_SYNC_START2) return "EN CICLO";
    if (s1 == MANUAL_MOVE || s1 == MANUAL_FAST_MOVE || s2 == MANUAL_MOVE2 || s2 == MANUAL_FAST_MOVE2)
        return "MOVIMIENTO MANUAL";
    return "LISTO";
}

// Cada campo se compara con lo último enviado y solo se reenvía si cambió.
typedef void (*FieldFmt)(char *out, size_t n);

struct Field {
    const char *obj;     // objeto Nextion (con página); se escribe su .txt
    FieldFmt fmt;
    char last[24];
};

static void fmtSetting(char *out, size_t n, Setting s, int decimals) {
    snprintf(out, n, "%.*f", decimals, getSetting(s));
}

static Field fields[] = {
    {"main.tPos1", [](char *o, size_t n) { fmtInches(o, n, currentPosition_steps / steps_per_unit_m1); }, ""},
    {"main.tPos2", [](char *o, size_t n) { fmtInches(o, n, currentPosition2_steps / steps_per_unit_m2); }, ""},
    {"main.tEstado", [](char *o, size_t n) { strlcpy(o, stateText(), n); }, ""},
    {"main.tAC", [](char *o, size_t n) { strlcpy(o, isAcMotorOn() ? "ENCENDIDO" : "APAGADO", n); }, ""},
    {"main.tMsg", [](char *o, size_t n) { strlcpy(o, msgText, n); }, ""},
    {"manual.tPos1", [](char *o, size_t n) { fmtInches(o, n, currentPosition_steps / steps_per_unit_m1); }, ""},
    {"manual.tPos2", [](char *o, size_t n) { fmtInches(o, n, currentPosition2_steps / steps_per_unit_m2); }, ""},
    {"manual.tMsg", [](char *o, size_t n) { strlcpy(o, msgText, n); }, ""},
    {"ajustes.tMsg", [](char *o, size_t n) { strlcpy(o, msgText, n); }, ""},
    {"ajustes.tD1", [](char *o, size_t n) { fmtInches(o, n, getSetting(SET_DIST1)); }, ""},
    {"ajustes.tR1", [](char *o, size_t n) { fmtInches(o, n, getSetting(SET_RET1)); }, ""},
    {"ajustes.tV1", [](char *o, size_t n) { fmtSetting(o, n, SET_SPEED1, 0); }, ""},
    {"ajustes.tPI1", [](char *o, size_t n) { fmtSetting(o, n, SET_DSTART1, 0); }, ""},
    {"ajustes.tPF1", [](char *o, size_t n) { fmtSetting(o, n, SET_DEND1, 0); }, ""},
    {"ajustes.tD2", [](char *o, size_t n) { fmtInches(o, n, getSetting(SET_DIST2)); }, ""},
    {"ajustes.tR2", [](char *o, size_t n) { fmtInches(o, n, getSetting(SET_RET2)); }, ""},
    {"ajustes.tV2", [](char *o, size_t n) { fmtSetting(o, n, SET_SPEED2, 0); }, ""},
    {"ajustes.tPI2", [](char *o, size_t n) { fmtSetting(o, n, SET_DSTART2, 0); }, ""},
    {"ajustes.tPF2", [](char *o, size_t n) { fmtSetting(o, n, SET_DEND2, 0); }, ""},
};
static const size_t FIELD_COUNT = sizeof(fields) / sizeof(fields[0]);

// "Nunca enviado": un valor imposible para que el próximo envío lo mande.
// page = nullptr: todos los campos; si no, solo los de esa página ("main", "ajustes"...).
static void invalidate(const char *page = nullptr) {
    size_t n = page ? strlen(page) : 0;
    for (size_t i = 0; i < FIELD_COUNT; i++)
        if (!page || (strncmp(fields[i].obj, page, n) == 0 && fields[i].obj[n] == '.'))
            strcpy(fields[i].last, "\x01");
}

// Igual, para un solo objeto ("ajustes.tD1").
static void invalidateObj(const char *obj) {
    for (size_t i = 0; i < FIELD_COUNT; i++)
        if (strcmp(fields[i].obj, obj) == 0) strcpy(fields[i].last, "\x01");
}

static bool needBkcmd = true;

// Bytes por envío (cada SEND_PERIOD_MS). A 115200 baud salen ~1150 B en 100 ms, así que el
// búfer de TX (1024 B) nunca se llena y write() nunca bloquea. Si se llenara, el core
// informaría el espacio de la FIFO en lugar de 0 y write() esperaría: por eso el tope.
static const size_t SEND_BUDGET = 400;

static void sendChanged() {
    size_t sent = 0;
    // bkcmd=0: la pantalla no responde a cada instrucción (sus respuestas no se leen)
    if (needBkcmd && sendCmd("bkcmd=0")) { needBkcmd = false; sent += 10; }
    for (size_t i = 0; i < FIELD_COUNT; i++) {
        char val[24];
        fields[i].fmt(val, sizeof(val));
        if (strcmp(val, fields[i].last) == 0) continue;
        char cmd[64];
        int len = snprintf(cmd, sizeof(cmd), "%s.txt=\"%s\"", fields[i].obj, val);
        if (sent + len + 3 > SEND_BUDGET || !sendCmd(cmd)) return;   // el resto, en la próxima vuelta
        sent += len + 3;
        strlcpy(fields[i].last, val, sizeof(fields[i].last));
    }
}

// ---------------------------------------------------------------- comandos
static const struct {
    const char *key;
    Setting s;
} SETTING_KEYS[] = {
    {"D1", SET_DIST1}, {"R1", SET_RET1}, {"V1", SET_SPEED1}, {"PI1", SET_DSTART1}, {"PF1", SET_DEND1},
    {"D2", SET_DIST2}, {"R2", SET_RET2}, {"V2", SET_SPEED2}, {"PI2", SET_DSTART2}, {"PF2", SET_DEND2},
};

static int activeMemory = 0;   // última memoria cargada/guardada desde la pantalla (0 = ninguna)

static const Setting *findSetting(const char *key) {
    for (const auto &k : SETTING_KEYS)
        if (strcasecmp(key, k.key) == 0) return &k.s;
    return nullptr;
}

// Aviso tras cambiar ajustes. También actualiza la última memoria cargada o guardada desde la
// pantalla: si no, al volver a cargarla regresarían los valores viejos.
static void reportSaved(int ok, int bad) {
    char m[40];
    if (bad) {
        snprintf(m, sizeof(m), "Algun valor no es valido");
    } else if (!ok) {
        snprintf(m, sizeof(m), "Sin cambios");
    } else if (activeMemory && saveMemory(activeMemory)) {
        snprintf(m, sizeof(m), "Guardado en memoria %d", activeMemory);
    } else {
        snprintf(m, sizeof(m), "Ajustes guardados");
    }
    hmiMessage(m);
}

// "SET D1=0.5 V1=400 ..." (uno o varios pares)
static void handleSet(char *args) {
    int ok = 0, bad = 0;
    for (char *tok = strtok(args, " "); tok; tok = strtok(nullptr, " ")) {
        char *eq = strchr(tok, '=');
        if (!eq) { bad++; continue; }
        *eq = '\0';
        char *end;
        float v = strtof(eq + 1, &end);
        const Setting *s = findSetting(tok);
        if (s && end != eq + 1 && *end == '\0' && applySetting(*s, v)) ok++;
        else bad++;
    }
    reportSaved(ok, bad);
    // Reenvía los ajustes: si alguno se rechazó, la pantalla vuelve a mostrar el valor real
    invalidate("ajustes");
}

// "ADJ D1 0.0005" / "ADJ D1 -0.0005": botones +/- de ajustes. Suma al valor guardado (no a lo
// tecleado sin guardar) y guarda al momento, como los botones de la web. Sin bajar de 0.
static void handleAdjust(char *args) {
    char *sp = strchr(args, ' ');
    if (!sp) { reportSaved(0, 1); return; }
    *sp = '\0';
    char *end;
    float d = strtof(sp + 1, &end);
    const Setting *s = findSetting(args);
    if (!s || end == sp + 1 || *end != '\0' || isnan(d)) { reportSaved(0, 1); return; }
    float v = getSetting(*s) + d;
    reportSaved(applySetting(*s, v < 0 ? 0 : v) ? 1 : 0, 0);
    // Solo ese campo: los demás conservan lo que se esté tecleando
    char obj[16];
    snprintf(obj, sizeof(obj), "ajustes.t%s", args);
    for (char *c = obj + 9; *c; c++) *c = toupper(*c);
    invalidateObj(obj);
}

static void ignored(bool ok) {
    if (!ok) hmiMessage("Ignorado: en movimiento");
}

static void handleLine(char *line) {
    char *args = strchr(line, ' ');
    if (args) *args++ = '\0';
    else args = line + strlen(line);

    if (!strcmp(line, "HELLO")) {          // la pantalla arrancó: reenviar todo
        needBkcmd = true;
        invalidate();
    } else if (!strcmp(line, "PAGE")) {    // "PAGE main": la página volvió a sus valores de diseño
        if (*args) invalidate(args);
    } else if (!strcmp(line, "ESTOP")) {
        requestEmergencyStop();
    } else if (!strcmp(line, "START")) {
        ignored(startBothMotors());
    } else if (!strcmp(line, "STOP")) {
        stopBothMotors();
    } else if (!strcmp(line, "HOME")) {
        ignored(homeBothMotors());
    } else if (!strcmp(line, "HOME1")) {
        ignored(homingMotor1());
    } else if (!strcmp(line, "HOME2")) {
        ignored(homingMotor2());
    } else if (!strcmp(line, "AC")) {
        setAcMotor(!isAcMotorOn());
    } else if (!strcmp(line, "AC1")) {
        setAcMotor(true);
    } else if (!strcmp(line, "AC0")) {
        setAcMotor(false);
    // Jog: J1F/J1B al presionar, K1 cada 200 ms mientras se mantiene, J1S al soltar.
    // Sin K1 el firmware lo detiene solo al segundo (cable suelto, pantalla colgada).
    } else if (!strcmp(line, "J1F") || !strcmp(line, "J1B")) {
        ignored(fastMove1(line[2] == 'F'));
    } else if (!strcmp(line, "J2F") || !strcmp(line, "J2B")) {
        ignored(fastMove2(line[2] == 'F'));
    } else if (!strcmp(line, "J1S")) {
        stopFast1();
    } else if (!strcmp(line, "J2S")) {
        stopFast2();
    } else if (!strcmp(line, "K1")) {
        keepFast1();
    } else if (!strcmp(line, "K2")) {
        keepFast2();
    } else if (!strcmp(line, "MOV1") || !strcmp(line, "MOV2")) {   // "MOV1 -0.25"
        char *end;
        float d = strtof(args, &end);
        if (end == args || d == 0 || isnan(d)) { hmiMessage("Distancia no valida"); return; }
        bool ok = line[3] == '1' ? moveBy1(d > 0, fabsf(d)) : moveBy2(d > 0, fabsf(d));
        ignored(ok);
    } else if (!strcmp(line, "SET")) {
        handleSet(args);
    } else if (!strcmp(line, "ADJ")) {
        handleAdjust(args);
    } else if (!strcmp(line, "SAVE") || !strcmp(line, "LOAD")) {   // "SAVE 2"
        int n = atoi(args);
        char m[32];
        if (line[0] == 'S') {
            bool ok = saveMemory(n);
            snprintf(m, sizeof(m), ok ? "Memoria %d guardada" : "Memoria %d: error", n);
            if (ok) activeMemory = n;
        } else {
            bool ok = loadMemory(n);
            snprintf(m, sizeof(m), ok ? "Memoria %d cargada" : "Memoria %d vacia", n);
            if (ok) activeMemory = n;
        }
        hmiMessage(m);
    } else {
        Serial.printf("HMI: comando desconocido '%s'\n", line);
    }
}

// ---------------------------------------------------------------- recepción
static char rxLine[128];
static size_t rxLen = 0;
static bool rxDiscard = false;   // línea demasiado larga: se descarta hasta el próximo '\n'

static void readCommands() {
    // Acota el trabajo por vuelta para no alargar loop() si llega basura continua
    for (int budget = 256; budget > 0 && hmi.available() > 0; budget--) {
        int c = hmi.read();
        if (c == '\n' || c == '\r') {
            if (!rxDiscard && rxLen > 0) {
                rxLine[rxLen] = '\0';
                Serial.printf("HMI <- '%s'\n", rxLine);
                handleLine(rxLine);
            }
            rxLen = 0;
            rxDiscard = false;
        } else if (c < 0x20 || c > 0x7E) {
            // Datos propios de la Nextion (arranque 0x00/0x88, eventos 0x65 con 0xFF 0xFF 0xFF):
            // no son comandos, se descarta la línea a medias.
            rxLen = 0;
            rxDiscard = false;
        } else if (!rxDiscard) {
            if (rxLen < sizeof(rxLine) - 1) rxLine[rxLen++] = (char)c;
            else rxDiscard = true;
        }
    }
}

// ---------------------------------------------------------------- API
void hmiBegin() {
    hmi.setRxBufferSize(256);
    hmi.setTxBufferSize(1024);

    // Si la pantalla quedó en 9600 (de fábrica, o Program.s sin baud=), se le ordena pasar a
    // HMI_BAUD. Si ya estaba a HMI_BAUD, recibe basura que ignora. Solo corre en setup().
    // Diagnóstico del cable pantalla(TX) -> GPIO4: en reposo la Nextion lo mantiene en alto.
    // Con pull-down: 1 = cable conectado y pantalla encendida; 0 = no llega nada.
    pinMode(HMI_RX_PIN, INPUT_PULLDOWN);
    delay(5);
    int lvlDown = digitalRead(HMI_RX_PIN);
    pinMode(HMI_RX_PIN, INPUT_PULLUP);
    delay(5);
    int lvlUp = digitalRead(HMI_RX_PIN);
    Serial.printf("HMI: GPIO%d con pull-down=%d, pull-up=%d (%s)\n", HMI_RX_PIN, lvlDown, lvlUp,
                  lvlDown == 1 ? "TX de la pantalla conectado"
                  : lvlUp == 0 ? "en BAJO: cable a GND o pantalla apagada"
                               : "flotando: no llega el cable TX de la pantalla");

    static const uint8_t END[3] = {0xFF, 0xFF, 0xFF};
    hmi.begin(9600, SERIAL_8N1, HMI_RX_PIN, HMI_TX_PIN);
    hmi.write(END, 3);
    hmi.printf("baud=%d", HMI_BAUD);
    hmi.write(END, 3);
    hmi.flush();
    delay(150);                      // la Nextion tarda en cambiar de velocidad
    hmi.end();

    hmi.begin(HMI_BAUD, SERIAL_8N1, HMI_RX_PIN, HMI_TX_PIN);
    hmi.write(END, 3);               // cierra cualquier instrucción a medias
    while (hmi.available()) hmi.read();
    Serial.printf("HMI: UART2 a %d baud (RX GPIO%d, TX GPIO%d)\n", HMI_BAUD, HMI_RX_PIN, HMI_TX_PIN);
    invalidate();
}

void hmiLoop(unsigned long now) {
    readCommands();

    if (msgText[0] && now - msgTime >= MSG_TIMEOUT_MS) msgText[0] = '\0';

    static unsigned long lastSend = 0;
    if (now - lastSend >= SEND_PERIOD_MS) {
        lastSend = now;
        sendChanged();
    }
}
