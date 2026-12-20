package dev.sakurine.glasslamps;

import net.minecraft.block.Block;
import net.minecraft.block.SoundType;
import net.minecraft.block.material.Material;
import net.minecraft.block.state.BlockFaceShape;
import net.minecraft.block.state.IBlockState;
import net.minecraft.client.resources.I18n;
import net.minecraft.client.util.ITooltipFlag;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.util.BlockRenderLayer;
import net.minecraft.util.EnumFacing;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.RayTraceResult;
import net.minecraft.world.IBlockAccess;
import net.minecraft.world.World;
import net.minecraftforge.fml.relauncher.Side;
import net.minecraftforge.fml.relauncher.SideOnly;
import java.util.Random;
import java.util.List;

/** Shared geometry, redstone conduction and canonical color-preserving drops. */
public abstract class LampBlock extends Block {
    protected LampBlock() {
        super(Material.GLASS);
        setHardness(0.3F); setResistance(1.5F); setSoundType(SoundType.GLASS); setLightOpacity(0);
    }
    public abstract LampColor lampColor(IBlockState state);
    public abstract boolean lampLit(IBlockState state);
    protected abstract void updatePower(World world, BlockPos pos, IBlockState state);

    @Override public int getLightValue(IBlockState state) { return lampLit(state) ? 15 : 0; }
    @Override public int getLightValue(IBlockState state, IBlockAccess world, BlockPos pos) { return getLightValue(state); }
    @SideOnly(Side.CLIENT)
    @Override public int getPackedLightmapCoords(IBlockState state, IBlockAccess world, BlockPos pos) {
        // Full block light AND sky light for the lit model, independent of the
        // world sample. Lit JSON models already disable AO and directional shade.
        // This is render-only: world light emission is still controlled above.
        if (lampLit(state)) return 0x00F000F0;
        return super.getPackedLightmapCoords(state, world, pos);
    }
    @Override public int quantityDropped(Random random) { return 1; }
    @Override public Item getItemDropped(IBlockState state, Random random, int fortune) { return Item.getItemFromBlock(GlassLamps.OFF); }
    @Override public int damageDropped(IBlockState state) { return lampColor(state).ordinal(); }
    @Override protected ItemStack getSilkTouchDrop(IBlockState state) { return new ItemStack(GlassLamps.OFF, 1, damageDropped(state)); }
    @Override public ItemStack getItem(World world, BlockPos pos, IBlockState state) { return getSilkTouchDrop(state); }
    @Override public ItemStack getPickBlock(IBlockState state, RayTraceResult target, World world, BlockPos pos, EntityPlayer player) { return getSilkTouchDrop(state); }
    @SideOnly(Side.CLIENT)
    @Override public void addInformation(ItemStack stack, World world, List<String> tooltip, ITooltipFlag flag) {
        int color = lampColor(getStateFromMeta(stack.getMetadata())).ordinal();
        tooltip.add(I18n.format("tooltip.lianglasslamps.block_id", Block.getIdFromBlock(GlassLamps.OFF), color));
    }
    @Override public boolean isOpaqueCube(IBlockState state) { return false; }
    @Override public boolean isFullCube(IBlockState state) { return true; }
    @Override public boolean isNormalCube(IBlockState state) { return true; }
    @Override public boolean isNormalCube(IBlockState state, IBlockAccess world, BlockPos pos) { return true; }
    @Override public boolean isSideSolid(IBlockState state, IBlockAccess world, BlockPos pos, EnumFacing side) { return true; }
    @Override public BlockFaceShape getBlockFaceShape(IBlockAccess world, IBlockState state, BlockPos pos, EnumFacing face) { return BlockFaceShape.SOLID; }
    @SideOnly(Side.CLIENT)
    @Override public BlockRenderLayer getRenderLayer() { return BlockRenderLayer.TRANSLUCENT; }
    @SideOnly(Side.CLIENT)
    @Override public boolean shouldSideBeRendered(IBlockState state, IBlockAccess world, BlockPos pos, EnumFacing side) {
        return !world.getBlockState(pos.offset(side)).equals(state) && super.shouldSideBeRendered(state, world, pos, side);
    }
    @Override public void onBlockAdded(World world, BlockPos pos, IBlockState state) { if (!world.isRemote) updatePower(world, pos, state); }
    @Override public void neighborChanged(IBlockState state, World world, BlockPos pos, Block block, BlockPos fromPos) {
        if (!world.isRemote) updatePower(world, pos, state);
    }
}
