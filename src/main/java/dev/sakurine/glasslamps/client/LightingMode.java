package dev.sakurine.glasslamps.client;

public enum LightingMode {
    COLORED, SHADER_FALLBACK, PROBE_FALLBACK, CONFIG_OFF, GPU_FALLBACK;

    public static LightingMode choose(boolean enabled, ShaderProbe.State shaders, boolean gpuReady) {
        if (!enabled) return CONFIG_OFF;
        if (shaders == ShaderProbe.State.ON) return SHADER_FALLBACK;
        if (shaders == ShaderProbe.State.UNKNOWN) return PROBE_FALLBACK;
        return gpuReady ? COLORED : GPU_FALLBACK;
    }

    public String translationKey() { return "message.lianglasslamps.mode." + name().toLowerCase(java.util.Locale.ROOT); }
}
