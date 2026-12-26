/*
 * ESP32 Smart Drainage Sensor Node (Stage 3)
 * Low-voltage (3.3V / 5V level-shifted) benchtop prototype.
 * Outputs time-synchronized 10 Hz JSON telemetry frames over USB Serial.
 */

#include <Arduino.h>
#include "esp_timer.h"

// Pin assignments (ESP32-WROOM-32)
constexpr int PIN_FLOW_IN   = 18;
constexpr int PIN_FLOW_OUT  = 19;
constexpr int PIN_PRESS_P1  = 34; // ADC1
constexpr int PIN_PRESS_P2  = 35; // ADC1
constexpr int PIN_US_TRIG   = 25;
constexpr int PIN_US_ECHO   = 26;
constexpr int PIN_ACOUSTIC  = 32; // ADC1

// Calibration constants (updated via Stage 3 calibration)
constexpr float FLOW_K_FACTOR      = 7.5f;   // pulses per sec per L/min (YF-S201)
constexpr float PRESS_OFFSET_V     = 0.50f;  // 0.5V = 0 kPa
constexpr float PRESS_KPA_PER_V    = 8.75f;  // 0-35 kPa over 0.5-4.5V
constexpr float PIPE_EMPTY_DIST_MM = 55.0f;  // Ultrasonic distance when dry

volatile uint32_t pulses_in  = 0;
volatile uint32_t pulses_out = 0;

void IRAM_ATTR isr_flow_in()  { pulses_in++; }
void IRAM_ATTR isr_flow_out() { pulses_out++; }

uint64_t last_frame_us = 0;
constexpr uint64_t FRAME_PERIOD_US = 100000; // 10 Hz

float read_pressure_kpa(int pin, bool &rail_fault) {
  int raw = analogRead(pin);
  float v = (raw / 4095.0f) * 3.3f * (5.0f / 3.3f); // scaled if divider used
  if (raw <= 5 || raw >= 4090) {
    rail_fault = true;
  }
  float kpa = (v - PRESS_OFFSET_V) * PRESS_KPA_PER_V;
  return kpa < 0.0f ? 0.0f : kpa;
}

float read_ultrasonic_level_mm() {
  digitalWrite(PIN_US_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_US_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_US_TRIG, LOW);
  long dur_us = pulseIn(PIN_US_ECHO, HIGH, 15000);
  if (dur_us <= 0) return -1.0f; // timeout fault
  float dist_mm = (dur_us * 0.343f) * 0.5f;
  float level = PIPE_EMPTY_DIST_MM - dist_mm;
  return level < 0.0f ? 0.0f : level;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_FLOW_IN, INPUT_PULLUP);
  pinMode(PIN_FLOW_OUT, INPUT_PULLUP);
  pinMode(PIN_US_TRIG, OUTPUT);
  pinMode(PIN_US_ECHO, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_FLOW_IN), isr_flow_in, RISING);
  attachInterrupt(digitalPinToInterrupt(PIN_FLOW_OUT), isr_flow_out, RISING);
  last_frame_us = esp_timer_get_time();
}

void loop() {
  uint64_t now_us = esp_timer_get_time();
  if (now_us - last_frame_us < FRAME_PERIOD_US) {
    return;
  }
  float dt_s = (now_us - last_frame_us) / 1e6f;
  last_frame_us = now_us;

  noInterrupts();
  uint32_t c_in = pulses_in;  pulses_in = 0;
  uint32_t c_out = pulses_out; pulses_out = 0;
  interrupts();

  float q_in  = (c_in / dt_s) / FLOW_K_FACTOR;
  float q_out = (c_out / dt_s) / FLOW_K_FACTOR;

  bool fault = false;
  float p1 = read_pressure_kpa(PIN_PRESS_P1, fault);
  float p2 = read_pressure_kpa(PIN_PRESS_P2, fault);
  float lvl = read_ultrasonic_level_mm();
  if (lvl < 0.0f) fault = true;

  // Simple acoustic RMS burst (64 samples)
  double sum_sq = 0.0;
  for (int i = 0; i < 64; i++) {
    float s = (analogRead(PIN_ACOUSTIC) - 2048) / 2048.0f;
    sum_sq += s * s;
  }
  float ac_rms = sqrt(sum_sq / 64.0);

  Serial.printf(
    "{\"t_us\":%llu,\"q_in\":%.3f,\"q_out\":%.3f,\"p1\":%.3f,\"p2\":%.3f,\"lvl\":%.2f,\"ac_rms\":%.4f,\"fault\":%s}\n",
    now_us, q_in, q_out, p1, p2, lvl, ac_rms, fault ? "true" : "false"
  );
}
