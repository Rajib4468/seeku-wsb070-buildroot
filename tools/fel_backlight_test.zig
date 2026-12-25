// Test PE4, PE5, PE6, PE9, PE10, PE11 HIGH + PWM0 on PE12 + PA0..PA3 HIGH

const PA_CFG0: *volatile u32 = @ptrFromInt(0x01C20800);
const PA_DAT: *volatile u32 = @ptrFromInt(0x01C20810);
const PE_CFG0: *volatile u32 = @ptrFromInt(0x01C20890);
const PE_CFG1: *volatile u32 = @ptrFromInt(0x01C20894);
const PE_DAT: *volatile u32 = @ptrFromInt(0x01C208A0);
const PWM_CTRL: *volatile u32 = @ptrFromInt(0x01C21000);
const PWM_CH0_PERIOD: *volatile u32 = @ptrFromInt(0x01C21004);

export fn _start() callconv(.C) void {
    // PA0..PA3 = output (1)
    PA_CFG0.* = (PA_CFG0.* & ~@as(u32, 0xFFFF)) | 0x1111;
    PA_DAT.* |= 0xF;

    // PE4, PE5, PE6 = output (bits 27:16)
    PE_CFG0.* = (PE_CFG0.* & ~(@as(u32, 0xFFF) << 16)) | (@as(u32, 0x111) << 16);

    // PE9, PE10, PE11 = output (1), PE12 = PWM0 (4)
    PE_CFG1.* = (PE_CFG1.* & ~(@as(u32, 0xFFFF) << 4)) |
        (@as(u32, 1) << 4) |
        (@as(u32, 1) << 8) |
        (@as(u32, 1) << 12) |
        (@as(u32, 4) << 16);

    // Drive PE4, PE5, PE6, PE9, PE10, PE11 HIGH
    PE_DAT.* |= (@as(u32, 1) << 4) | (@as(u32, 1) << 5) | (@as(u32, 1) << 6) |
        (@as(u32, 1) << 9) | (@as(u32, 1) << 10) | (@as(u32, 1) << 11);

    // Enable PWM0 on PE12: 24 MHz / 8888 = ~2.7 kHz, 50% duty
    PWM_CTRL.* = 0;
    PWM_CH0_PERIOD.* = (@as(u32, 8887) << 16) | @as(u32, 4444);
    PWM_CTRL.* = (1 << 6) | (1 << 5) | (1 << 4) | 0xF;
}
