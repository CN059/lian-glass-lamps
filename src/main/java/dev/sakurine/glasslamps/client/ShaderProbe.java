package dev.sakurine.glasslamps.client;

import java.lang.reflect.Field;
import java.lang.reflect.Method;

/** No static dependency on OptiFine: vanilla clients and dedicated servers stay valid. */
public final class ShaderProbe {
    public enum State { OFF, ON, UNKNOWN }
    private Method query;
    private Field loaded;
    private boolean uncertain;

    public ShaderProbe(ClassLoader loader) {
        // OptiFine 1.12.2 exposes Config.isShaders(). Fall back to the shader manager.
        for (String name : new String[] {"Config", "net.optifine.Config"}) {
            try {
                Class<?> config = Class.forName(name, false, loader);
                uncertain = true;
                Method candidate = config.getMethod("isShaders");
                if (candidate.getReturnType() == boolean.class) {
                    query = candidate;
                    return;
                }
            } catch (ClassNotFoundException absent) {
                // OptiFine is optional.
            } catch (ReflectiveOperationException | LinkageError | SecurityException incompatible) {
                uncertain = true;
            }
        }
        try {
            Class<?> shaders = Class.forName("net.optifine.shaders.Shaders", false, loader);
            uncertain = true;
            Field candidate = shaders.getDeclaredField("shaderPackLoaded");
            if (candidate.getType() == boolean.class) {
                candidate.setAccessible(true);
                loaded = candidate;
                return;
            }
        } catch (ClassNotFoundException absent) {
            // Try the transformer below, in case the render API changed.
        } catch (ReflectiveOperationException | LinkageError | SecurityException incompatible) {
            uncertain = true;
        }
        try {
            Class.forName("optifine.OptiFineClassTransformer", false, loader);
            uncertain = true;
        } catch (ClassNotFoundException absent) {
            // No OptiFine classes means ordinary rendering.
        } catch (LinkageError | SecurityException incompatible) {
            uncertain = true;
        }
    }

    public State state() {
        try {
            if (query != null) return (Boolean) query.invoke(null) ? State.ON : State.OFF;
            if (loaded != null) return loaded.getBoolean(null) ? State.ON : State.OFF;
        } catch (ReflectiveOperationException | LinkageError | RuntimeException failed) {
            return State.UNKNOWN;
        }
        return uncertain ? State.UNKNOWN : State.OFF;
    }
}
