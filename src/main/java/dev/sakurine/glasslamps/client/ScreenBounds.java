package dev.sakurine.glasslamps.client;

/** Conservative perspective projection of a light's view-space bounding cube. */
final class ScreenBounds {
    static boolean project(float[] matrix, float x, float y, float z, float radius,
                           int width, int height, int[] result) {
        if (z - radius >= 0) return false;
        float minX = Float.POSITIVE_INFINITY, minY = minX;
        float maxX = Float.NEGATIVE_INFINITY, maxY = maxX;
        for (int corner = 0; corner < 8; corner++) {
            float px = x + ((corner & 1) == 0 ? -radius : radius);
            float py = y + ((corner & 2) == 0 ? -radius : radius);
            float pz = z + ((corner & 4) == 0 ? -radius : radius);
            float w = matrix[3] * px + matrix[7] * py + matrix[11] * pz + matrix[15];
            if (w <= 0.0001F) {
                result[0] = result[1] = 0; result[2] = width; result[3] = height;
                return true;
            }
            float sx = (matrix[0] * px + matrix[4] * py + matrix[8] * pz + matrix[12]) / w;
            float sy = (matrix[1] * px + matrix[5] * py + matrix[9] * pz + matrix[13]) / w;
            minX = Math.min(minX, sx); maxX = Math.max(maxX, sx);
            minY = Math.min(minY, sy); maxY = Math.max(maxY, sy);
        }
        if (maxX < -1 || minX > 1 || maxY < -1 || minY > 1) return false;
        result[0] = Math.max(0, (int) Math.floor((minX + 1) * width * 0.5) - 1);
        result[1] = Math.max(0, (int) Math.floor((minY + 1) * height * 0.5) - 1);
        result[2] = Math.min(width, (int) Math.ceil((maxX + 1) * width * 0.5) + 1);
        result[3] = Math.min(height, (int) Math.ceil((maxY + 1) * height * 0.5) + 1);
        return result[2] > result[0] && result[3] > result[1];
    }
}
