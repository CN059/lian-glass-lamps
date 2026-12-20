package dev.sakurine.glasslamps;

import net.minecraft.block.Block;
import net.minecraft.item.ItemBlock;
import net.minecraft.item.ItemStack;

public final class ItemColorLamp extends ItemBlock {
    public ItemColorLamp(Block block) { super(block); setHasSubtypes(true); setMaxDamage(0); }
    @Override public int getMetadata(int damage) { return damage & 15; }
    @Override public String getTranslationKey(ItemStack stack) {
        return "tile." + GlassLamps.ID + "." + LampColor.values()[stack.getMetadata() & 15].id + "_glass_lamp";
    }
}
