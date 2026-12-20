package dev.sakurine.glasslamps.client;

import dev.sakurine.glasslamps.LampColor;
import net.minecraft.util.math.BlockPos;

final class LampLight {
    final BlockPos pos;
    final LampColor color;
    final float red, green, blue;
    LampLight(BlockPos pos, LampColor color) {
        this.pos = pos; this.color = color;
        red = (float) Math.pow(color.red(), 2.2);
        green = (float) Math.pow(color.green(), 2.2);
        blue = (float) Math.pow(color.blue(), 2.2);
    }
}
