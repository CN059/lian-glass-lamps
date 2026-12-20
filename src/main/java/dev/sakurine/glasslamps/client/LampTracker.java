package dev.sakurine.glasslamps.client;

import dev.sakurine.glasslamps.LampBlock;
import dev.sakurine.glasslamps.GlassLamps;
import net.minecraft.block.state.IBlockState;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.WorldClient;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.entity.Entity;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.util.SoundCategory;
import net.minecraft.util.SoundEvent;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.IWorldEventListener;
import net.minecraft.world.World;
import net.minecraft.world.chunk.Chunk;
import net.minecraft.world.chunk.storage.ExtendedBlockStorage;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Event-driven light index. All callbacks and rendering run on the client thread. */
final class LampTracker implements IWorldEventListener {
    private WorldClient world;
    private final Map<Long, Map<BlockPos, LampLight>> chunks = new HashMap<>();
    private final Set<Long> indexed = new HashSet<>();
    private final Set<Long> dirty = new HashSet<>();
    private final List<LampLight> visible = new ArrayList<>();
    private int previousX = Integer.MIN_VALUE, previousZ, previousDistance;

    void attach(WorldClient next) {
        if (world == next) return;
        if (world != null) world.removeEventListener(this);
        world = next;
        chunks.clear(); indexed.clear(); dirty.clear();
        visible.clear();
        previousX = Integer.MIN_VALUE;
        if (world != null) world.addEventListener(this);
    }

    void clear() { attach(null); }
    boolean tracks(World candidate) { return world == candidate; }
    private static long key(int x, int z) { return ((long) x << 32) ^ (z & 0xffffffffL); }

    void unloaded(int x, int z) {
        long key = key(x, z);
        chunks.remove(key); indexed.remove(key); dirty.remove(key);
    }

    private void indexChunk(int x, int z) {
        Chunk chunk = world.getChunkProvider().getLoadedChunk(x, z);
        if (chunk == null) { unloaded(x, z); return; }
        Map<BlockPos, LampLight> lights = new HashMap<>();
        for (ExtendedBlockStorage section : chunk.getBlockStorageArray()) {
            if (section == null || section.isEmpty()) continue;
            for (int y = 0; y < 16; y++) for (int dz = 0; dz < 16; dz++) for (int dx = 0; dx < 16; dx++) {
                IBlockState state = section.get(dx, y, dz);
                if (state.getBlock() instanceof LampBlock && ((LampBlock) state.getBlock()).lampLit(state)) {
                    BlockPos pos = new BlockPos((x << 4) + dx, section.getYLocation() + y, (z << 4) + dz);
                    lights.put(pos, new LampLight(pos, ((LampBlock) state.getBlock()).lampColor(state)));
                }
            }
        }
        long key = key(x, z);
        if (lights.isEmpty()) chunks.remove(key); else chunks.put(key, lights);
        indexed.add(key);
    }

    List<LampLight> lit(Minecraft mc) {
        attach(mc.world);
        List<LampLight> result = visible;
        result.clear();
        Entity camera = mc.getRenderViewEntity();
        if (world == null || camera == null) return result;
        int distance = GlassLamps.colorDistance == 0
                ? (mc.gameSettings.renderDistanceChunks + 1) * 16 : GlassLamps.colorDistance;
        int cx = ((int) Math.floor(camera.posX)) >> 4;
        int cz = ((int) Math.floor(camera.posZ)) >> 4;
        if (cx != previousX || cz != previousZ || distance != previousDistance) {
            int radius = (int) Math.ceil((distance + GlassLamps.lightRadius) / 16.0);
            for (int z = cz - radius; z <= cz + radius; z++) for (int x = cx - radius; x <= cx + radius; x++) {
                if (!indexed.contains(key(x, z)) && world.getChunkProvider().getLoadedChunk(x, z) != null) dirty.add(key(x, z));
            }
            previousX = cx; previousZ = cz; previousDistance = distance;
        }
        // Process after packet data is installed and before this frame's color pass.
        for (long packed : new ArrayList<>(dirty)) indexChunk((int) (packed >> 32), (int) packed);
        dirty.clear();
        double reach = distance + GlassLamps.lightRadius;
        Frustum frustum = new Frustum();
        frustum.setPosition(camera.posX, camera.posY, camera.posZ);
        double margin = GlassLamps.lightRadius + 1.0;
        for (Map.Entry<Long, Map<BlockPos, LampLight>> entry : chunks.entrySet()) {
            int x = (int) (entry.getKey() >> 32), z = (int) (long) entry.getKey();
            if (Math.abs((x << 4) + 8.0 - camera.posX) > reach + 8
                    || Math.abs((z << 4) + 8.0 - camera.posZ) > reach + 8) continue;
            if (!frustum.isBoxInFrustum((x << 4) - margin, -margin, (z << 4) - margin,
                    (x << 4) + 16 + margin, 256 + margin, (z << 4) + 16 + margin)) continue;
            result.addAll(entry.getValue().values());
        }
        return result;
    }

    @Override
    public void notifyBlockUpdate(World source, BlockPos pos, IBlockState oldState, IBlockState state, int flags) {
        if (source != world) return;
        if (!(state.getBlock() instanceof LampBlock) && !(oldState.getBlock() instanceof LampBlock)) return;
        long key = key(pos.getX() >> 4, pos.getZ() >> 4);
        if (state.getBlock() instanceof LampBlock && ((LampBlock) state.getBlock()).lampLit(state)) {
            BlockPos immutable = pos.toImmutable();
            chunks.computeIfAbsent(key, unused -> new HashMap<>()).put(immutable,
                    new LampLight(immutable, ((LampBlock) state.getBlock()).lampColor(state)));
        } else {
            Map<BlockPos, LampLight> lights = chunks.get(key);
            if (lights != null) {
                lights.remove(pos);
                if (lights.isEmpty()) chunks.remove(key);
            }
        }
    }

    @Override
    public void markBlockRangeForRenderUpdate(int x1, int y1, int z1, int x2, int y2, int z2) {
        // Full chunk data packets call this after reading their sections.
        if (world == null || y1 > 0 || y2 < 255) return;
        for (int z = z1 >> 4; z <= (z2 >> 4); z++) for (int x = x1 >> 4; x <= (x2 >> 4); x++) dirty.add(key(x, z));
    }

    @Override public void notifyLightSet(BlockPos pos) { }
    @Override public void playSoundToAllNearExcept(EntityPlayer p, SoundEvent s, SoundCategory c, double x, double y, double z, float v, float pitch) { }
    @Override public void playRecord(SoundEvent sound, BlockPos pos) { }
    @Override public void spawnParticle(int id, boolean ignore, double x, double y, double z, double vx, double vy, double vz, int... args) { }
    @Override public void spawnParticle(int id, boolean ignore, boolean minimum, double x, double y, double z, double vx, double vy, double vz, int... args) { }
    @Override public void onEntityAdded(Entity entity) { }
    @Override public void onEntityRemoved(Entity entity) { }
    @Override public void broadcastSound(int id, BlockPos pos, int data) { }
    @Override public void playEvent(EntityPlayer player, int type, BlockPos pos, int data) { }
    @Override public void sendBlockBreakProgress(int id, BlockPos pos, int progress) { }
}
