package dev.sakurine.glasslamps;

import net.minecraft.util.DyeColor;

// Minecraft dye order. Black uses a dim neutral tint: black light cannot
// illuminate a surface, so we avoid pretending that zero RGB emits light.
public enum LampColor {
    WHITE("white", DyeColor.WHITE, 0xF0F0F0),
    ORANGE("orange", DyeColor.ORANGE, 0xF9801D),
    MAGENTA("magenta", DyeColor.MAGENTA, 0xC74EBD),
    LIGHT_BLUE("light_blue", DyeColor.LIGHT_BLUE, 0x3AB3DA),
    YELLOW("yellow", DyeColor.YELLOW, 0xFED83D),
    LIME("lime", DyeColor.LIME, 0x80C71F),
    PINK("pink", DyeColor.PINK, 0xF38BAA),
    GRAY("gray", DyeColor.GRAY, 0x474F52),
    LIGHT_GRAY("light_gray", DyeColor.LIGHT_GRAY, 0x9D9D97),
    CYAN("cyan", DyeColor.CYAN, 0x169C9C),
    PURPLE("purple", DyeColor.PURPLE, 0x8932B8),
    BLUE("blue", DyeColor.BLUE, 0x3C44AA),
    BROWN("brown", DyeColor.BROWN, 0x835432),
    GREEN("green", DyeColor.GREEN, 0x5E7C16),
    RED("red", DyeColor.RED, 0xB02E26),
    BLACK("black", DyeColor.BLACK, 0x1D1D21);

    public final String id;
    public final DyeColor dye;
    public final int rgb;

    LampColor(String id, DyeColor dye, int rgb) {
        this.id = id;
        this.dye = dye;
        this.rgb = rgb;
    }

    public String blockId() {
        return id + "_glass_lamp";
    }

    public float red() {
        return ((rgb >> 16) & 255) / 255.0F;
    }

    public float green() {
        return ((rgb >> 8) & 255) / 255.0F;
    }

    public float blue() {
        return (rgb & 255) / 255.0F;
    }
}
