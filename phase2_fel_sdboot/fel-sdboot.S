/*
 * Minimal Allwinner suniv FEL-boot stub for microSD (based on sunxi-tools/fel-sdboot.S)
 * Jumps to BootROM FEL entry (0x00000020 or 0xFFFF0020 depending on SCTLR.V).
 */
.syntax unified
.arm
.global _start

.equ V_BIT, (1 << 13)
.equ BROM_ENTRY_LOW,  0x00000020
.equ BROM_ENTRY_HIGH, 0xFFFF0020

_start:
	b	_main
	nop
	nop
	nop

_main:
	mrc	p15, 0, r0, c1, c0, 0
	tst	r0, #V_BIT
	moveq	lr, #BROM_ENTRY_LOW
	ldrne	lr, =BROM_ENTRY_HIGH
	bx	lr

