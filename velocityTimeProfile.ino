#include <math.h>
double t0 = 0, t = 0;

void setup() {
  // put your setup code here, to run once:
  pinMode(2, INPUT);
  pinMode(3, INPUT);
  pinMode(5, OUTPUT);
  pinMode(6, OUTPUT);
  attachInterrupt(digitalPinToInterrupt(2), readMotor, RISING);
  Serial.begin(9600);
  t0 = millis() / 1000.0;
}
const double accelerationIN = 8;
; // in / s2
const double xmax = 60; //in
const double wheelRad = 2.471; // in
const double accelerationRPM = accelerationIN / wheelRad * 9.54929658551; // in / s2 to RPM/s
const double kd = 1.0, kp = 0.9; // kd controls for undershoot, kp controls PWM vs difference in RPM
double kt = 1; // biases the cart to spend longer on forward run
const uint32_t dt = 50; // ms
const double pulsesPerRev = 20.41 * 12; 
const double tmax = 2 * sqrt(xmax * kd /accelerationIN); // s
const double vmaxRPM = accelerationRPM * tmax / 2; // rpm
volatile int32_t counter = 0;
double target = 0, error = 0;
double v_out = 0; // setting vout lets front load speed
void readMotor() {
  if (digitalRead(3) == HIGH) {
    counter++;
  }
  else {
    counter--;
  }
}

double getSpeed(){

  double s = 0;
  noInterrupts();
  int32_t counter0 = counter;
  interrupts();

  delay(dt);

  noInterrupts();
  int32_t counter1 = counter;
  interrupts();

  s = (double(counter1) - double(counter0)) * 1000.0 / double(dt);  //pulses per second

  s = s * 60.0 / pulsesPerRev ; //r.p.m

  return s;
}

void loop() {

  // speed conditions
  if (t < tmax / 2.0) {
    target = accelerationRPM * t;
  }
  else if (t < 1.5 * tmax){
    target = vmaxRPM - accelerationRPM * (t - tmax / 2.0);
  }
  else if (t < 2 * tmax){
    target = -1 * vmaxRPM + accelerationRPM * (t - 1.5 * tmax);
  }
  else target = 0;
  
  double w = getSpeed();
  if (target >= 0 || (target < 0 && w > 0)) error = target - w;
  else if (target < 0 && w <= 0) error = w - target;


  // correct speed
  v_out = constrain((v_out + kp * error),0 , 255);
  if (target < 0 && w > 0) v_out = 0;  // still spinning forward, wait before powering reverse

  if (target > 0 ){
    // spin forward
    analogWrite(5,v_out);
    analogWrite(6,0);
  }

  else if (target < 0){
    // spin reversed
    analogWrite(6,v_out);
    analogWrite(5,0);
  }
  // stop
  else if(target == 0) {
    analogWrite(5,0);
    analogWrite(6,0);
  }
  
  t = millis()/1000.0 - t0;
} 