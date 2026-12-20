package dev.sakurine.glasslamps;

// Minecraft dye/block metadata order. Black uses a dim neutral tint: black light
// cannot illuminate a surface, so we avoid pretending that zero RGB emits light.
public enum LampColor {
    WHITE("white", 0xF0F0F0), ORANGE("orange", 0xF9801D),
    MAGENTA("magenta", 0xC74EBD), LIGHT_BLUE("light_blue", 0x3AB3DA),
    YELLOW("yellow", 0xFED83D), LIME("lime", 0x80C71F),
    PINK("pink", 0xF38BAA), GRAY("gray", 0x474F52),
    LIGHT_GRAY("light_gray", 0x9D9D97), CYAN("cyan", 0x169C9C),
    PURPLE("purple", 0x8932B8), BLUE("blue", 0x3C44AA),
    BROWN("brown", 0x835432), GREEN("green", 0x5E7C16),
    RED("red", 0xB02E26), BLACK("black", 0x1D1D21);

    public final String id;
    public final int rgb;

    LampColor(String id, int rgb) {
        this.id = id;
        this.rgb = rgb;
    }

    public float blue() {
        return (  rgb &  255 )         / 255.0F;
    }

    public float red() {
        return (( rgb >> 16  ) & 255 ) / 255.0F;
    }

    public float green() {
        return (( rgb >> 8   ) & 255 ) / 255.0F;
    }
}
