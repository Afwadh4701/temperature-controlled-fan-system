MCU = atmega328p
CFLAGS = -mmcu=$(MCU) -std=gnu11 -Os -Wall -Wextra -ffunction-sections -fdata-sections

all: fan.hex

fan.elf: main.c control.h
	avr-gcc $(CFLAGS) -Wl,--gc-sections -o $@ main.c
	avr-size $@

fan.hex: fan.elf
	avr-objcopy -O ihex -R .eeprom $< $@

clean:
	rm -f fan.elf fan.hex

.PHONY: all clean
