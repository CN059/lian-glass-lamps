package dev.sakurine.glasslamps;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Forge may append category keys, so each caller receives a mutable list. */
public final class ConfigOrder {
    private ConfigOrder() { }

    public static List<String> clientProperties() {
        return new ArrayList<>(Arrays.asList("coloredLighting", "lightBrightness", "colorStrength",
                "lightRadius", "maxLights", "colorDistance"));
    }
}
