package dev.sakurine.glasslamps.client;

import java.util.Arrays;

/** Reused primitive storage; screen-neighbor lights share batches without sorting. */
final class LightBatcher {
    static final int TILE_SIZE = 256;
    int[] heads = new int[0], next = new int[0], bounds = new int[0];
    float[] positions = new float[0], colors = new float[0];
    int size, tilesX, tilesY;

    void begin(int width, int height, int capacity) {
        tilesX = (width + TILE_SIZE - 1) / TILE_SIZE;
        tilesY = (height + TILE_SIZE - 1) / TILE_SIZE;
        if (heads.length < tilesX * tilesY) heads = new int[tilesX * tilesY];
        Arrays.fill(heads, 0, tilesX * tilesY, -1);
        if (next.length < capacity) {
            int grown = Math.max(capacity, Math.max(32, next.length * 2));
            next = new int[grown]; bounds = new int[grown * 4];
            positions = new float[grown * 3]; colors = new float[grown * 3];
        }
        size = 0;
    }

    void add(float x, float y, float z, float red, float green, float blue, int[] rectangle) {
        int i = size++, p = i * 3, b = i * 4;
        positions[p] = x; positions[p + 1] = y; positions[p + 2] = z;
        colors[p] = red; colors[p + 1] = green; colors[p + 2] = blue;
        System.arraycopy(rectangle, 0, bounds, b, 4);
        int tileX = Math.min(tilesX - 1, ((rectangle[0] + rectangle[2] - 1) / 2) / TILE_SIZE);
        int tileY = Math.min(tilesY - 1, ((rectangle[1] + rectangle[3] - 1) / 2) / TILE_SIZE);
        int tile = tileY * tilesX + tileX;
        next[i] = heads[tile]; heads[tile] = i;
    }
}
