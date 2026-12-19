;
; SBC under SIMH AltairZ80, plus a 6850 ACIA (SIMH M2SIO0 at port $10)
; for the TurboDOS link to tdfsd.  Copy to Source/HBIOS/Config/ and
; build with: make -C Source rom ROM=SBC_simh_tdfs
;
#INCLUDE "Config/SBC_simh_std.asm"
;
ACIAENABLE	.SET	TRUE		; ACIA: ENABLE MOTOROLA 6850 ACIA DRIVER (ACIA.ASM)
ACIACNT		.SET	1		; ACIA: NUMBER OF CHIPS TO DETECT (1-2)
ACIA0BASE	.SET	$10		; ACIA 0: REGISTERS BASE ADR (SIMH M2SIO0)
;
; The ACIA is detected first and becomes character unit 0, SSER unit 1.
; Keep the console on SSER and stop the link from taking it over.
;
BOOTCON		.SET	1		; BOOT CONSOLE DEVICE: SSER0
AUTOCON		.SET	FALSE		; NO CONSOLE TAKEOVER AT LOADER PROMPT
