#include <Arduino.h>
#include "app/WeatherClockApp.h"

WeatherClockApp app;

void setup() { 
    app.begin(); 
}

void loop() { 
    app.loop(); 
}
