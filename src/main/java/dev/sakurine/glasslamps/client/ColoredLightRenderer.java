package dev.sakurine.glasslamps.client;

import dev.sakurine.glasslamps.GlassLamps;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.OpenGlHelper;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.entity.Entity;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL12;
import org.lwjgl.opengl.GL13;
import org.lwjgl.opengl.GL14;
import org.lwjgl.opengl.GL20;
import org.lwjgl.opengl.GL30;
import org.lwjgl.opengl.GLContext;
import org.lwjgl.util.vector.Matrix4f;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import java.util.List;

/** View-culled, spatially batched color passes with one depth copy per frame. */
final class ColoredLightRenderer {
    private int program, depthTexture;
    private int countUniform, positionsUniform, colorsUniform;
    private int width, height;
    private boolean failed;
    private final Matrix4f projection = new Matrix4f();
    private final Matrix4f inverseProjection = new Matrix4f();
    private final Matrix4f modelView = new Matrix4f();
    private final FloatBuffer matrixBuffer = BufferUtils.createFloatBuffer(16);
    private final FloatBuffer positionsBuffer = BufferUtils.createFloatBuffer(16 * 3);
    private final FloatBuffer colorsBuffer = BufferUtils.createFloatBuffer(16 * 3);
    private final LightBatcher batches = new LightBatcher();
    private final float[] projectionElements = new float[16];
    private final int[] rectangle = new int[4];
    int renderedLights, renderedBatches;

    boolean isAvailable() {
        if (failed) return false;
        try {
            return GLContext.getCapabilities().OpenGL20 && OpenGlHelper.isFramebufferEnabled()
                    && GL11.glGetInteger(GL13.GL_SAMPLES) <= 1;
        } catch (RuntimeException unavailable) {
            return false;
        }
    }

    void reload() {
        if (program != 0) GL20.glDeleteProgram(program);
        if (depthTexture != 0) GL11.glDeleteTextures(depthTexture);
        program = depthTexture = width = height = 0;
        failed = false;
    }

    void render(Minecraft mc, List<LampLight> lights, float partialTicks) {
        renderedLights = renderedBatches = 0;
        if (lights.isEmpty() || mc.world == null || mc.getRenderViewEntity() == null || !isAvailable()) return;
        // Respect other mods' active programs and render targets, including portal passes.
        if (GL11.glGetInteger(GL20.GL_CURRENT_PROGRAM) != 0) return;
        if (GLContext.getCapabilities().OpenGL30
                && GL11.glGetInteger(GL30.GL_FRAMEBUFFER_BINDING) != mc.getFramebuffer().framebufferObject) return;
        if (mc.displayWidth <= 0 || mc.displayHeight <= 0) return;

        int activeTexture = GL11.glGetInteger(GL13.GL_ACTIVE_TEXTURE);
        GL13.glActiveTexture(GL13.GL_TEXTURE0);
        int previousTexture0 = GL11.glGetInteger(GL11.GL_TEXTURE_BINDING_2D);
        GL13.glActiveTexture(GL13.GL_TEXTURE1);
        int previousTexture1 = GL11.glGetInteger(GL11.GL_TEXTURE_BINDING_2D);
        GL13.glActiveTexture(activeTexture);
        GL11.glPushAttrib(GL11.GL_ALL_ATTRIB_BITS);
        try {
            if (program == 0) {
                program = createProgram();
                countUniform = uniform("lightCount");
                positionsUniform = uniform("lightPositions[0]");
                colorsUniform = uniform("lightColors[0]");
            }
            matrixBuffer.clear();
            GL11.glGetFloat(GL11.GL_PROJECTION_MATRIX, matrixBuffer);
            projection.load(matrixBuffer);
            if (Matrix4f.invert(projection, inverseProjection) == null) return;
            matrixBuffer.clear(); projection.store(matrixBuffer); matrixBuffer.flip();
            matrixBuffer.get(projectionElements);
            matrixBuffer.clear();
            GL11.glGetFloat(GL11.GL_MODELVIEW_MATRIX, matrixBuffer);
            modelView.load(matrixBuffer);
            Entity camera = mc.getRenderViewEntity();
            double cameraX = camera.lastTickPosX + (camera.posX - camera.lastTickPosX) * partialTicks;
            double cameraY = camera.lastTickPosY + (camera.posY - camera.lastTickPosY) * partialTicks;
            double cameraZ = camera.lastTickPosZ + (camera.posZ - camera.lastTickPosZ) * partialTicks;
            Frustum frustum = new Frustum();
            frustum.setPosition(cameraX, cameraY, cameraZ);
            batches.begin(mc.displayWidth, mc.displayHeight, lights.size());
            float radius = GlassLamps.lightRadius;
            for (LampLight light : lights) {
                double wx = light.pos.getX() + 0.5, wy = light.pos.getY() + 0.5, wz = light.pos.getZ() + 0.5;
                if (!frustum.isBoxInFrustum(wx - radius, wy - radius, wz - radius,
                        wx + radius, wy + radius, wz + radius)) continue;
                float x = (float) (wx - cameraX), y = (float) (wy - cameraY), z = (float) (wz - cameraZ);
                float vx = modelView.m00 * x + modelView.m10 * y + modelView.m20 * z + modelView.m30;
                float vy = modelView.m01 * x + modelView.m11 * y + modelView.m21 * z + modelView.m31;
                float vz = modelView.m02 * x + modelView.m12 * y + modelView.m22 * z + modelView.m32;
                if (ScreenBounds.project(projectionElements, vx, vy, vz, radius, mc.displayWidth, mc.displayHeight, rectangle)) {
                    batches.add(vx, vy, vz, light.red, light.green, light.blue, rectangle);
                }
            }
            if (batches.size == 0) return;
            capture(mc.displayWidth, mc.displayHeight);
            if (GL11.glGetError() != GL11.GL_NO_ERROR) throw new IllegalStateException("Depth copy failed");
            GL20.glUseProgram(program);
            GL20.glUniform1i(uniform("depthTexture"), 1);
            GL20.glUniform1f(uniform("lightRadius"), GlassLamps.lightRadius);
            GL20.glUniform1f(uniform("colorStrength"), GlassLamps.colorStrength);
            GL20.glUniform1f(uniform("lightBrightness"), GlassLamps.lightBrightness);
            matrixBuffer.clear();
            inverseProjection.store(matrixBuffer);
            matrixBuffer.flip();
            GL20.glUniformMatrix4(uniform("inverseProjection"), false, matrixBuffer);

            // Raw GL calls within push/pop keep Minecraft's cached GL state unchanged.
            GL11.glDisable(GL11.GL_DEPTH_TEST);
            GL11.glDepthMask(false);
            GL11.glDisable(GL11.GL_ALPHA_TEST);
            GL11.glEnable(GL11.GL_BLEND);
            GL20.glBlendEquationSeparate(GL14.GL_FUNC_ADD, GL14.GL_FUNC_ADD);
            GL14.glBlendFuncSeparate(GL11.GL_ONE, GL11.GL_ONE_MINUS_SRC_COLOR, GL11.GL_ZERO, GL11.GL_ONE);
            GL11.glDisable(GL11.GL_CULL_FACE);
            GL11.glDisable(GL11.GL_LIGHTING);
            GL11.glDisable(GL11.GL_FOG);
            GL11.glEnable(GL11.GL_SCISSOR_TEST);
            GL11.glColorMask(true, true, true, true);
            GL11.glPolygonMode(GL11.GL_FRONT_AND_BACK, GL11.GL_FILL);
            GL11.glViewport(0, 0, width, height);
            GL13.glActiveTexture(GL13.GL_TEXTURE0);
            for (int tile = 0; tile < batches.tilesX * batches.tilesY; tile++) {
                int index = batches.heads[tile];
                while (index >= 0) {
                    positionsBuffer.clear(); colorsBuffer.clear();
                    int count = 0, minX = width, minY = height, maxX = 0, maxY = 0;
                    while (index >= 0 && count < GlassLamps.maxLights) {
                        int p = index * 3, b = index * 4;
                        positionsBuffer.put(batches.positions, p, 3);
                        colorsBuffer.put(batches.colors, p, 3);
                        minX = Math.min(minX, batches.bounds[b]); minY = Math.min(minY, batches.bounds[b + 1]);
                        maxX = Math.max(maxX, batches.bounds[b + 2]); maxY = Math.max(maxY, batches.bounds[b + 3]);
                        count++; index = batches.next[index];
                    }
                    positionsBuffer.flip(); colorsBuffer.flip();
                    GL20.glUniform1i(countUniform, count);
                    GL20.glUniform3(positionsUniform, positionsBuffer);
                    GL20.glUniform3(colorsUniform, colorsBuffer);
                    GL11.glScissor(minX, minY, maxX - minX, maxY - minY);
                    GL11.glBegin(GL11.GL_QUADS);
                    GL11.glTexCoord2f(0, 0); GL11.glVertex2f(-1, -1);
                    GL11.glTexCoord2f(1, 0); GL11.glVertex2f(1, -1);
                    GL11.glTexCoord2f(1, 1); GL11.glVertex2f(1, 1);
                    GL11.glTexCoord2f(0, 1); GL11.glVertex2f(-1, 1);
                    GL11.glEnd();
                    renderedLights += count; renderedBatches++;
                }
            }
            if (GL11.glGetError() != GL11.GL_NO_ERROR) throw new IllegalStateException("Color pass failed");
        } catch (IOException | RuntimeException failure) {
            failed = true;
            GlassLamps.log.warn("Colored lighting disabled; ordinary lamps remain available. F3+T retries the renderer.", failure);
        } finally {
            GL20.glUseProgram(0);
            GL11.glPopAttrib();
            GL13.glActiveTexture(GL13.GL_TEXTURE1);
            GL11.glBindTexture(GL11.GL_TEXTURE_2D, previousTexture1);
            GL13.glActiveTexture(GL13.GL_TEXTURE0);
            GL11.glBindTexture(GL11.GL_TEXTURE_2D, previousTexture0);
            GL13.glActiveTexture(activeTexture);
        }
    }

    private int uniform(String name) { return GL20.glGetUniformLocation(program, name); }

    private void capture(int newWidth, int newHeight) {
        if (depthTexture == 0) depthTexture = GL11.glGenTextures();
        GL13.glActiveTexture(GL13.GL_TEXTURE1);
        GL11.glBindTexture(GL11.GL_TEXTURE_2D, depthTexture);
        if (width != newWidth || height != newHeight) {
            textureParameters();
            GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL14.GL_TEXTURE_COMPARE_MODE, GL11.GL_NONE);
            GL11.glTexImage2D(GL11.GL_TEXTURE_2D, 0, GL14.GL_DEPTH_COMPONENT24, newWidth, newHeight, 0,
                    GL11.GL_DEPTH_COMPONENT, GL11.GL_UNSIGNED_INT, (ByteBuffer) null);
        }
        GL11.glCopyTexSubImage2D(GL11.GL_TEXTURE_2D, 0, 0, 0, 0, 0, newWidth, newHeight);
        width = newWidth;
        height = newHeight;
    }

    private static void textureParameters() {
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, GL11.GL_NEAREST);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, GL11.GL_NEAREST);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_S, GL12.GL_CLAMP_TO_EDGE);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_T, GL12.GL_CLAMP_TO_EDGE);
    }

    private static int createProgram() throws IOException {
        int vertex = 0, fragment = 0, result = 0;
        try {
            vertex = compile(GL20.GL_VERTEX_SHADER, "light.vert");
            fragment = compile(GL20.GL_FRAGMENT_SHADER, "light.frag");
            result = GL20.glCreateProgram();
            GL20.glAttachShader(result, vertex);
            GL20.glAttachShader(result, fragment);
            GL20.glLinkProgram(result);
            if (GL20.glGetProgrami(result, GL20.GL_LINK_STATUS) == GL11.GL_FALSE) {
                throw new IOException("Shader link: " + GL20.glGetProgramInfoLog(result, 8192));
            }
            return result;
        } catch (IOException | RuntimeException failure) {
            if (result != 0) GL20.glDeleteProgram(result);
            throw failure;
        } finally {
            if (vertex != 0) GL20.glDeleteShader(vertex);
            if (fragment != 0) GL20.glDeleteShader(fragment);
        }
    }

    private static int compile(int type, String filename) throws IOException {
        String path = "/assets/" + GlassLamps.ID + "/shaders/" + filename;
        InputStream input = ColoredLightRenderer.class.getResourceAsStream(path);
        if (input == null) throw new IOException("Missing resource " + path);
        StringBuilder source = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(input, "UTF-8"))) {
            String line;
            while ((line = reader.readLine()) != null) source.append(line).append('\n');
        }
        int shader = GL20.glCreateShader(type);
        try {
            GL20.glShaderSource(shader, source);
            GL20.glCompileShader(shader);
            if (GL20.glGetShaderi(shader, GL20.GL_COMPILE_STATUS) == GL11.GL_FALSE) {
                throw new IOException(filename + ": " + GL20.glGetShaderInfoLog(shader, 8192));
            }
            return shader;
        } catch (IOException | RuntimeException failure) {
            GL20.glDeleteShader(shader);
            throw failure;
        }
    }
}
