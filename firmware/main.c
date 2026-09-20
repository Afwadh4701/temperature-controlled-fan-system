#define F_CPU 16000000UL

#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/delay.h>
#include <stdio.h>
#include <string.h>
#include <avr/sleep.h>
#include <stdlib.h>

#define LCD_ADDR 0x27
#define BACKLIGHT 0x08
#define UPDATE_INTERVAL 2000

#define DHT11_PIN PD2  // Digital Pin 2
#define MOTOR_PIN_ENA PB1
#define MOTOR_PIN_IN1 PB2
#define MOTOR_PIN_IN2 PB3

// default thresholds initialized
volatile int highThreshold = 30;
volatile int lowThreshold = 24;  

volatile unsigned long milliseconds = 0;
volatile char serialBuffer[32];
volatile uint8_t bufferIndex = 0;
volatile uint8_t auto_mode = 1;

// variables for the sensor
int8_t temperature = 0;
int8_t humidity = 0;


void Timer1_Init();
unsigned long millis();
void UART_Init(unsigned int ubrr);
void UART_Transmit(unsigned char data);
void UART_Transmit_String(char* str);
void I2C_Init();
void I2C_Start();
void I2C_Write(uint8_t data);
void I2C_Stop();
void LCD_Send(uint8_t data);
void LCD_Command(uint8_t cmd);
void LCD_Data(uint8_t data);
void LCD_Init();
void LCD_Print(char* str);
uint8_t readDHT11(void);
void setFanSpeed(int8_t temperature);
void processCommand(char* command);
uint8_t map(int16_t x, int16_t in_min, int16_t in_max, uint8_t out_min, uint8_t out_max);


uint8_t readDHT11(void) {
	uint8_t bits[5];
	uint8_t i, j = 0;
	uint16_t timeout_counter;
	
	
	DDRD |= (1 << DHT11_PIN);   // setting as output
	PORTD &= ~(1 << DHT11_PIN); 
	_delay_ms(18);              // Wait 18ms
	PORTD |= (1 << DHT11_PIN);  
	_delay_us(40);              // Wait 40us
	
	// Set as input with INTERNAL PULL-UP
	DDRD &= ~(1 << DHT11_PIN);  // Set as input
	PORTD |= (1 << DHT11_PIN);  // Enable INTERNAL pull-up resistor
	
	_delay_us(10);              // Wait 10us
	
	
	timeout_counter = 0;
	while (PIND & (1 << DHT11_PIN)) {
		_delay_us(1);
		if (timeout_counter++ > 100) {
			return 0; 
		}
	}
	
	timeout_counter = 0;
	while (!(PIND & (1 << DHT11_PIN))) {
		_delay_us(1);
		if (timeout_counter++ > 100) {
			return 0; // Timeout
		}
	}
	
	
	timeout_counter = 0;
	while (PIND & (1 << DHT11_PIN)) {
		_delay_us(1);
		if (timeout_counter++ > 100) {
			return 0; // Timeout
		}
	}
	
	// reads 40 bits
	for (j = 0; j < 5; j++) {
		bits[j] = 0;
		for (i = 0; i < 8; i++) {
			// Wait for high signal
			timeout_counter = 0;
			while (!(PIND & (1 << DHT11_PIN))) {
				_delay_us(1);
				if (timeout_counter++ > 100) {
					return 0; // Timeout
				}
			}
			
			// Measure pulse width to determine bit value
			_delay_us(30);
			
			if (PIND & (1 << DHT11_PIN)) {
				bits[j] |= (1 << (7 - i));
			}
			
			// Wait for low signal
			timeout_counter = 0;
			while (PIND & (1 << DHT11_PIN)) {
				_delay_us(1);
				if (timeout_counter++ > 100) {
					return 0; // Timeout
				}
			}
		}
	}
	
	
	if (bits[4] == ((bits[0] + bits[1] + bits[2] + bits[3]) & 0xFF)) {
		humidity = bits[0];
		temperature = bits[2];
		return 1; 
	}
	
	return 0;
}

void enterSleepMode() {
	set_sleep_mode(SLEEP_MODE_IDLE);
	sleep_enable();
	sleep_cpu();
	sleep_disable();
}

void setup() {
	UART_Init(103);
	Timer1_Init();
	I2C_Init();
	LCD_Init();

	// Motor pins
	DDRB |= (1 << MOTOR_PIN_ENA) | (1 << MOTOR_PIN_IN1) | (1 << MOTOR_PIN_IN2);
	PORTB &= ~((1 << MOTOR_PIN_IN1) | (1 << MOTOR_PIN_IN2));

	
	DDRD &= ~(1 << DHT11_PIN);
	PORTD |= (1 << DHT11_PIN);  // Enabling internal pull up

	UCSR0B |= (1 << RXCIE0);
	sei();

	UART_Transmit_String("DHT11 System Initialized\n");
}

int main(void) {
	setup();

	static unsigned long lastUpdate = 0;
	static uint8_t dhtErrorCount = 0;

	while (1) {
		unsigned long currentTime = millis();

		// reads sensor every 2 seconds
		if (currentTime - lastUpdate >= UPDATE_INTERVAL) {
			if (readDHT11()) {
				dhtErrorCount = 0;
				int fanSpeed = OCR1A;

				
				char buffer[64];
				snprintf(buffer, sizeof(buffer), "%d,%d,%d\n", temperature, humidity, fanSpeed);
				UART_Transmit_String(buffer);

				
				char tempStr[16];
				snprintf(tempStr, sizeof(tempStr), "T:%dC H:%d%%", temperature, humidity);
				LCD_Command(0x80);
				LCD_Print(tempStr);

				char speedStr[16];
				snprintf(speedStr, sizeof(speedStr), "Fan: %3d/255", fanSpeed);
				LCD_Command(0xC0);
				LCD_Print(speedStr);
				
				} else {
				dhtErrorCount++;
				if (dhtErrorCount > 3) {
					LCD_Command(0x80);
					LCD_Print("DHT11 Error    ");
					LCD_Command(0xC0);
					LCD_Print("Check Wiring   ");
				}
			}
			
			setFanSpeed(temperature);
			lastUpdate = currentTime;
		}

		if (temperature >= lowThreshold && temperature <= highThreshold) {
			if (OCR1A == 0) {
				enterSleepMode();
			}
		}
		
		_delay_ms(100);
	}
}


ISR(USART_RX_vect) {
	char receivedChar = UDR0;
	if (receivedChar == '\n') {
		serialBuffer[bufferIndex] = '\0';
		bufferIndex = 0;
		processCommand((char*)serialBuffer);
		} else {
		if (bufferIndex < sizeof(serialBuffer) - 1) {
			serialBuffer[bufferIndex++] = receivedChar;
		}
	}
}

// commands from the app
void processCommand(char* command) {
	
	char *p = command;
	while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == '\r')) p++;
	
	
	char *end = p + strlen(p) - 1;
	while (end > p && (*end == ' ' || *end == '\t' || *end == '\r')) {
		*end = '\0';
		end--;
	}
	
	
	UART_Transmit_String("CMD: ");
	UART_Transmit_String(p);
	UART_Transmit_String("\n");
	
	if (strcmp(p, "AUTO") == 0) {
		auto_mode = 1;
		UART_Transmit_String("Mode: Auto\n");
		
		setFanSpeed(temperature);
	}
	else if (strcmp(p, "MANUAL") == 0) {
		auto_mode = 0;
		UART_Transmit_String("Mode: Manual\n");
		
		setFanSpeed(temperature);
	}
	else if (strncmp(p, "SPEED:", 6) == 0) {
		if (!auto_mode) {
			int speed = atoi(p + 6);
			if (speed >= 0 && speed <= 255) {
				OCR1A = speed;
				
				if (speed > 0) {
					PORTB |= (1 << MOTOR_PIN_IN1);
					PORTB &= ~(1 << MOTOR_PIN_IN2);
					} else {
					PORTB &= ~((1 << MOTOR_PIN_IN1) | (1 << MOTOR_PIN_IN2));
				}
				char response[32];
				snprintf(response, sizeof(response), "Manual speed: %d\n", speed);
				UART_Transmit_String(response);
			}
			} else {
			UART_Transmit_String("Error: Switch to Manual mode first\n");
		}
	}
	else if (strncmp(p, "THRESH:", 7) == 0) {
		char *comma = strchr(p + 7, ',');
		if (comma != NULL) {
			*comma = '\0';
			highThreshold = atoi(p + 7);
			lowThreshold = atoi(comma + 1);
			
			char response[64];
			snprintf(response, sizeof(response), "Thresholds: High=%d, Low=%d\n", highThreshold, lowThreshold);
			UART_Transmit_String(response);
			
			// Force fan speed update with new thresholds
			if (auto_mode) {
				setFanSpeed(temperature);
			}
		}
	}
}

// Timer1 Initialization for millis() and PWM
void Timer1_Init() {
	OCR1A = 0;
	
	TCCR1A |= (1 << COM1A1) | (1 << WGM10);
	TCCR1B |= (1 << WGM12) | (1 << CS11);

	OCR1A = 1999;
	TIMSK1 |= (1 << OCIE1A);

	sei();
}

ISR(TIMER1_COMPA_vect) {
	milliseconds++;
}

unsigned long millis() {
	unsigned long ms;
	cli();
	ms = milliseconds;
	sei();
	return ms;
}

// UART Functions
void UART_Init(unsigned int ubrr) {
	UBRR0H = (unsigned char)(ubrr >> 8);
	UBRR0L = (unsigned char)ubrr;
	UCSR0B = (1 << TXEN0) | (1 << RXEN0);
	UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
}

void UART_Transmit(unsigned char data) {
	while (!(UCSR0A & (1 << UDRE0)));
	UDR0 = data;
}

void UART_Transmit_String(char* str) {
	while (*str) {
		UART_Transmit(*str++);
	}
}

// I2C Functions
void I2C_Init() {
	TWSR = 0x00;
	TWBR = 0x48;
	TWCR = (1 << TWEN);
}

void I2C_Start() {
	TWCR = (1 << TWINT) | (1 << TWSTA) | (1 << TWEN);
	while (!(TWCR & (1 << TWINT)));
}

void I2C_Write(uint8_t data) {
	TWDR = data;
	TWCR = (1 << TWINT) | (1 << TWEN);
	while (!(TWCR & (1 << TWINT)));
}

void I2C_Stop() {
	TWCR = (1 << TWINT) | (1 << TWEN) | (1 << TWSTO);
	_delay_ms(2);
}

// LCD Functions
void LCD_Send(uint8_t data) {
	I2C_Write(data | BACKLIGHT | 0x04);
	_delay_us(1);
	I2C_Write(data & ~0x04);
	_delay_us(50);
}

void LCD_Command(uint8_t cmd) {
	I2C_Start();
	I2C_Write(LCD_ADDR << 1);
	LCD_Send((cmd & 0xF0) | BACKLIGHT);
	LCD_Send(((cmd << 4) & 0xF0) | BACKLIGHT);
	I2C_Stop();
	_delay_ms(5);
}

void LCD_Data(uint8_t data) {
	I2C_Start();
	I2C_Write(LCD_ADDR << 1);
	LCD_Send((data & 0xF0) | 0x01 | BACKLIGHT);
	LCD_Send(((data << 4) & (0xF0)) | 0x01 | BACKLIGHT);
	I2C_Stop();
	_delay_ms(5);
}

void LCD_Init() {
	_delay_ms(50);
	LCD_Command(0x33);
	LCD_Command(0x32);
	LCD_Command(0x28);
	LCD_Command(0x0C);
	LCD_Command(0x06);
	LCD_Command(0x01);
	_delay_ms(5);
}

void LCD_Print(char* str) {
	while (*str) {
		LCD_Data(*str++);
	}
}


void setFanSpeed(int8_t temperature) {
	uint8_t speed = 0;
	
	if (auto_mode == 1) {
		// AUTO MODE - Temperature based control
		if (temperature >= highThreshold) {
			speed = 255;  // Max speed when hot
			PORTB |= (1 << MOTOR_PIN_IN1);
			PORTB &= ~(1 << MOTOR_PIN_IN2);
			} else if (temperature >= lowThreshold) {

			speed = map(temperature, lowThreshold, highThreshold, 100, 200);
			PORTB |= (1 << MOTOR_PIN_IN1);
			PORTB &= ~(1 << MOTOR_PIN_IN2);
			} else {
			speed = 0;  // turn fan off when below 23 degree
			PORTB &= ~((1 << MOTOR_PIN_IN1) | (1 << MOTOR_PIN_IN2));
		}
		} else {
		// use speed from the app for manual mode
		speed = OCR1A;  
		if (speed > 0) {
			PORTB |= (1 << MOTOR_PIN_IN1);
			PORTB &= ~(1 << MOTOR_PIN_IN2);
			} else {
			PORTB &= ~((1 << MOTOR_PIN_IN1) | (1 << MOTOR_PIN_IN2));
		}
	}
	
	OCR1A = speed;  
}


uint8_t map(int16_t x, int16_t in_min, int16_t in_max, uint8_t out_min, uint8_t out_max) {
	return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
}