package dev.sakurine.glasslamps;

import net.minecraft.block.properties.PropertyInteger;
import net.minecraft.block.state.BlockStateContainer;
import net.minecraft.block.state.IBlockState;
import net.minecraft.creativetab.CreativeTabs;
import net.minecraft.item.ItemStack;
import net.minecraft.util.NonNullList;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

/** All sixteen metadata values are colors; lit/unlit use separate block IDs. */
public final class BlockColorLamp extends LampBlock {
    public static final PropertyInteger COLOR = PropertyInteger.create("color", 0, 15);
    public final boolean lit;

    public BlockColorLamp(boolean lit) {
        this.lit = lit;
        String name = lit ? "lit_glass_lamp" : "glass_lamp";
        setRegistryName(GlassLamps.ID, name);
        setTranslationKey(GlassLamps.ID + "." + name);
        if (!lit) setCreativeTab(CreativeTabs.REDSTONE);
        setDefaultState(blockState.getBaseState().withProperty(COLOR, 0));
    }
    @Override protected BlockStateContainer createBlockState() { return new BlockStateContainer(this, COLOR); }
    @Override public IBlockState getStateFromMeta(int meta) { return getDefaultState().withProperty(COLOR, meta & 15); }
    @Override public int getMetaFromState(IBlockState state) { return state.getValue(COLOR); }
    @Override public LampColor lampColor(IBlockState state) { return LampColor.values()[state.getValue(COLOR)]; }
    @Override public boolean lampLit(IBlockState state) { return lit; }
    @Override public void getSubBlocks(CreativeTabs tab, NonNullList<ItemStack> items) {
        if (!lit) for (int color = 0; color < 16; color++) items.add(new ItemStack(this, 1, color));
    }
    @Override protected void updatePower(World world, BlockPos pos, IBlockState state) {
        boolean powered = world.isBlockPowered(pos);
        if (powered != lit) world.setBlockState(pos,
                (powered ? GlassLamps.ON : GlassLamps.OFF).getStateFromMeta(state.getValue(COLOR)), 3);
    }
}
