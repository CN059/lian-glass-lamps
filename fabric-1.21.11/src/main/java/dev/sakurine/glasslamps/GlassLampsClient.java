package dev.sakurine.glasslamps;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.BlockRenderLayerMap;
import net.minecraft.client.render.BlockRenderLayer;

/** 玻璃外壳与灯芯都需要半透明渲染层。 */
public final class GlassLampsClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        for (LampBlock lamp : GlassLamps.lamps()) {
            BlockRenderLayerMap.putBlock(lamp, BlockRenderLayer.TRANSLUCENT);
        }
    }
}
