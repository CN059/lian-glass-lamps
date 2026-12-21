package dev.sakurine.glasslamps;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.BooleanProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.world.World;
import net.minecraft.world.block.WireOrientation;

/**
 * 16 colors are separate blocks, so the lit flag is the only block state.
 *
 * <p>亮灭只通过方块状态切换，不安排延时刻；玻璃外壳让断电状态可透视观察线路。</p>
 */
public final class LampBlock extends Block {
    public static final BooleanProperty LIT = Properties.LIT;

    private final LampColor lampColor;

    public LampBlock(LampColor lampColor, AbstractBlock.Settings settings) {
        super(settings);
        this.lampColor = lampColor;
        setDefaultState(getDefaultState().with(LIT, false));
    }

    public LampColor lampColor() {
        return lampColor;
    }

    public static boolean isLit(BlockState state) {
        return state.get(LIT);
    }

    @Override
    protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
        builder.add(LIT);
    }

    /** 放置时总是未通电；通电状态由邻居通知切换。 */
    @Override
    public BlockState getPlacementState(ItemPlacementContext context) {
        return getDefaultState();
    }

    @Override
    protected void onBlockAdded(BlockState state, World world, BlockPos pos, BlockState oldState, boolean notify) {
        if (!world.isClient()) {
            updatePower(world, pos, state);
        }
    }

    @Override
    protected void neighborUpdate(BlockState state, World world, BlockPos pos, Block sourceBlock,
            WireOrientation orientation, boolean notify) {
        if (!world.isClient()) {
            updatePower(world, pos, state);
        }
    }

    /** 断电立即熄灭，不引入额外延迟。 */
    private void updatePower(World world, BlockPos pos, BlockState state) {
        boolean powered = world.isReceivingRedstonePower(pos);
        if (powered != state.get(LIT)) {
            world.setBlockState(pos, state.with(LIT, powered), Block.NOTIFY_ALL);
        }
    }

    /** 同色相邻的灯之间不绘制内部面，避免玻璃层叠。 */
    @Override
    protected boolean isSideInvisible(BlockState state, BlockState stateFrom, Direction direction) {
        return stateFrom.getBlock() == this || super.isSideInvisible(state, stateFrom, direction);
    }
}
