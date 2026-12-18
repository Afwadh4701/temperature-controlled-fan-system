#define F_CPU 16000000UL

#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/delay.h>
#include <stdio.h>
#include <string.h>
#include <avr/sleep.h>
#include "control.h"
#include <util/atomic.h>

#define LCD_ADDR 0x27
#define BACKLIGHT 0x08
#define UPDATE_INTERVAL 2000

#define DHT11_PIN PD2  // Digital Pin 2
#define MOTOR_PIN_ENA PB1
#define MOTOR_PIN_IN1 PB2
#define MOTOR_PIN_IN2 PB3

static Fan fan = FAN_INITIAL;
static volatile uint32_t milliseconds;
static int8_t temperature, humidity;

#define RX_SIZE 64U
#define RX_MASK (RX_SIZE - 1U)
static volatile uint8_t rx_head, rx_tail, rx_overflow;
static volatile char rx[RX_SIZE];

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

void enterSleepMode(void) {
    set_sleep_mode(SLEEP_MODE_IDLE);
    sleep_enable();
    sleep_cpu();
    sleep_disable();
}

/* Timer1 generates 8-bit PWM. Timer0 independently counts milliseconds. */
static void timers_init(void) {
    OCR1A = 0;
    TCCR1A = _BV(COM1A1) | _BV(WGM10);
    TCCR1B = _BV(WGM12) | _BV(CS11);
    TIMSK1 = 0;

    TCCR0A = _BV(WGM01);
    TCNT0 = 0;
    OCR0A = 249;  /* 16 MHz / 64 / (249 + 1) = 1000 Hz */
    TIFR0 = _BV(OCF0A);
    TIMSK0 = _BV(OCIE0A);
    TCCR0B = _BV(CS01) | _BV(CS00);
}

ISR(TIMER0_COMPA_vect) {
    ++milliseconds;
}

static uint32_t millis(void) {
    uint32_t value;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        value = milliseconds;
    }
    return value;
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

void UART_Transmit_String(const char* str) {
    while (*str) {
        UART_Transmit(*str++);
    }
}

// I2C Functions
void I2C_Init(void) {
    TWSR = 0x00;
    TWBR = 0x48;
    TWCR = (1 << TWEN);
}

void I2C_Start(void) {
    TWCR = (1 << TWINT) | (1 << TWSTA) | (1 << TWEN);
    while (!(TWCR & (1 << TWINT)));
}

void I2C_Write(uint8_t data) {
    TWDR = data;
    TWCR = (1 << TWINT) | (1 << TWEN);
    while (!(TWCR & (1 << TWINT)));
}

void I2C_Stop(void) {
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

void LCD_Init(void) {
    _delay_ms(50);
    LCD_Command(0x33);
    LCD_Command(0x32);
    LCD_Command(0x28);
    LCD_Command(0x0C);
    LCD_Command(0x06);
    LCD_Command(0x01);
    _delay_ms(5);
}

void LCD_Print(const char* str) {
    while (*str) {
        LCD_Data(*str++);
    }
}

static void apply_output(void) {
    if (fan.pwm > 0) {
        PORTB |= _BV(MOTOR_PIN_IN1);
        PORTB &= ~_BV(MOTOR_PIN_IN2);
    } else {
        PORTB &= ~(_BV(MOTOR_PIN_IN1) | _BV(MOTOR_PIN_IN2));
    }
    OCR1A = fan.pwm;
}

static void send_state(void) {
    char buffer[48];
    snprintf(buffer, sizeof buffer, "STATE:%s,%d,%d,%d\n",
             fan.automatic ? "AUTO" : "MANUAL", fan.high, fan.low, fan.pwm);
    UART_Transmit_String(buffer);
}

/* Receive only in the ISR. Commands, LCD work and responses run in the main loop. */
ISR(USART_RX_vect) {
    const uint8_t status = UCSR0A;
    const char value = UDR0;
    const uint8_t next = (rx_head + 1U) & RX_MASK;
    if ((status & (_BV(FE0) | _BV(DOR0) | _BV(UPE0))) || next == rx_tail) {
        rx_overflow = 1;
    } else {
        rx[rx_head] = value;
        rx_head = next;
    }
}

static void receive_commands(void) {
    static char line[32];
    static uint8_t used;
    static bool discard;
    while (rx_head != rx_tail || rx_overflow) {
        if (rx_overflow) {
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
                rx_tail = rx_head;
                rx_overflow = 0;
            }
            used = 0;
            discard = true;
            UART_Transmit_String("ERR:RX\n");
            return;
        }
        const char ch = rx[rx_tail];
        rx_tail = (rx_tail + 1U) & RX_MASK;
        if (ch == '\n') {
            if (used && line[used - 1] == '\r') --used;
            line[used] = '\0';
            if (discard || !fan_command(&fan, line)) {
                UART_Transmit_String("ERR:COMMAND\n");
            } else {
                apply_output();
                send_state();
            }
            discard = false;
            used = 0;
        } else if ((ch < ' ' && ch != '\r') || ch > '~' || used >= sizeof line - 1U) {
            discard = true;
        } else if (!discard) {
            line[used++] = ch;
        }
    }
}

static void publish_sample(void) {
    char buffer[32];
    /* Compute this sample's command before either display reads the value. */
    fan_sample(&fan, (uint8_t)temperature);
    apply_output();
    snprintf(buffer, sizeof buffer, "%d,%d,%d\n", temperature, humidity, fan.pwm);
    UART_Transmit_String(buffer);
    snprintf(buffer, sizeof buffer, "T:%2dC H:%3d%%    ", temperature, humidity);
    LCD_Command(0x80);
    LCD_Print(buffer);
    snprintf(buffer, sizeof buffer, "Fan: %3d/255    ", fan.pwm);
    LCD_Command(0xC0);
    LCD_Print(buffer);
}

int main(void) {
    UART_Init(103);
    DDRB |= _BV(MOTOR_PIN_ENA) | _BV(MOTOR_PIN_IN1) | _BV(MOTOR_PIN_IN2);
    DDRD &= ~_BV(DHT11_PIN);
    PORTD |= _BV(DHT11_PIN);
    apply_output();
    I2C_Init();
    LCD_Init();
    timers_init();
    UCSR0B |= _BV(RXCIE0);
    sei();
    send_state();

    uint32_t last_update = millis();
    uint8_t failures = 0;
    while (1) {
        receive_commands();
        const uint32_t now = millis();
        if ((uint32_t)(now - last_update) >= UPDATE_INTERVAL) {
            last_update = now;
            if (readDHT11() && temperature >= 0 && temperature <= 50 &&
                humidity >= 0 && humidity <= 100) {
                failures = 0;
                publish_sample();
            } else {
                /* Hold previous output. Do not publish stale data as a fresh sample. */
                UART_Transmit_String("ERR:SENSOR\n");
                if (failures < 4 && ++failures == 4) {
                    LCD_Command(0x80);
                    LCD_Print("DHT11 Error     ");
                    LCD_Command(0xC0);
                    LCD_Print("Check Wiring    ");
                }
            }
        }
        if (!fan.pwm && rx_head == rx_tail) enterSleepMode();
    }
}
