#include <DabbleESP32.h>  // Include the Dabble library for Bluetooth communication

// Motor control pins
#define r_pwm 14
#define l_pwm 32
#define RF 27
#define LF 25
#define RB 26
#define LB 33

// Variables for motor speed
int speed = 150;

// Setup function
void setup() {
  Serial.begin(115200);
  Dabble.begin("ESP32_RC_Car");  // Initialize Dabble with a Bluetooth name

  // Motor control pin setup
  pinMode(RF, OUTPUT);
  pinMode(LF, OUTPUT);
  pinMode(LB, OUTPUT);
  pinMode(RB, OUTPUT);
  digitalWrite(RF, LOW);
  digitalWrite(LB, LOW);
  digitalWrite(LF, LOW);
  digitalWrite(RB, LOW);

  // Set PWM pins for motor speed control
  ledcSetup(0, 5000, 8);  // Set PWM channel 0, 5kHz frequency, 8-bit resolution
  ledcSetup(1, 5000, 8);  // Set PWM channel 1, 5kHz frequency, 8-bit resolution
  ledcAttachPin(r_pwm, 0);  // Attach the r_pwm pin to PWM channel 0
  ledcAttachPin(l_pwm, 1);  // Attach the l_pwm pin to PWM channel 1
}

// Gradual stop function
void gradualStop() {
  for (int i = speed; i >= 0; i -= 5) {
    ledcWrite(0, i);
    ledcWrite(1, i);
    delay(50);  // Gradual slowdown
  }
  digitalWrite(RF, LOW);
  digitalWrite(LB, LOW);
  digitalWrite(LF, LOW);
  digitalWrite(RB, LOW);
}

// Function to stop the car
void stopCar() {
  digitalWrite(RF, LOW);
  digitalWrite(LB, LOW);
  digitalWrite(LF, LOW);
  digitalWrite(RB, LOW);
  ledcWrite(0, 0);  // Set PWM duty cycle for right motor to 0 (stop)
  ledcWrite(1, 0);  // Set PWM duty cycle for left motor to 0 (stop)
}

// Main loop
void loop() {
  Dabble.processInput();  // Process input from the Dabble app

  // Forward motion
  if (GamePad.isUpPressed()) {
    digitalWrite(RF, HIGH);
    digitalWrite(LB, LOW);
    digitalWrite(LF, HIGH);
    digitalWrite(RB, LOW);
    ledcWrite(0, speed);
    ledcWrite(1, speed);
  }
  // Backward motion
  else if (GamePad.isDownPressed()) {
    digitalWrite(RF, LOW);
    digitalWrite(LB, HIGH);
    digitalWrite(LF, LOW);
    digitalWrite(RB, HIGH);
    ledcWrite(0, speed);
    ledcWrite(1, speed);
  }
  // Turn left
  else if (GamePad.isLeftPressed()) {
    digitalWrite(RF, LOW);
    digitalWrite(LB, LOW);
    digitalWrite(LF, HIGH);
    digitalWrite(RB, LOW);  // Right motor stops for sharper turn
    ledcWrite(0, speed / 2);  // Adjust turning ratio
    ledcWrite(1, speed);
  }
  // Turn right
  else if (GamePad.isRightPressed()) {
    digitalWrite(RF, HIGH);
    digitalWrite(LB, LOW);
    digitalWrite(LF, LOW);  // Left motor stops for sharper turn
    digitalWrite(RB, LOW);
    ledcWrite(0, speed);
    ledcWrite(1, speed / 2);  // Adjust turning ratio
  }
  // Stop all motors
  else if (GamePad.isSquarePressed()) {
    // gradualStop();
    stopCar();
  }

  // Speed control
  if (GamePad.isTrianglePressed()) {
    speed = min(speed + 10, 255);  // Increase speed
  } else if (GamePad.isCirclePressed()) {
    speed = max(speed - 10, 0);  // Decrease speed
  }
}
