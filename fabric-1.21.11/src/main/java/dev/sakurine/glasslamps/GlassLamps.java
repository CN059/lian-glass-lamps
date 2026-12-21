package dev.sakurine.glasslamps;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * 模组入口：注册 16 种颜色的灯方块、对应物品与创造模式物品栏。
 *
 * <p>1.12.2 用两个方块 ID + 16 个数据值表达颜色与亮灭；1.13 之后物品不再有数据值，
 * 因此颜色改为独立方块，亮灭继续由 {@link LampBlock#LIT} 状态表达。</p>
 */
public final class GlassLamps implements ModInitializer {
    public static final String ID = "lianglasslamps";
    public static final Logger LOG = LoggerFactory.getLogger("LianGlassLamps");

    private static final List<LampBlock> LAMPS = new ArrayList<>();
    private static final Map<LampColor, LampBlock> BY_COLOR = new EnumMap<>(LampColor.class);

    public static ItemGroup itemGroup;

    @Override
    public void onInitialize() {
        for (LampColor color : LampColor.values()) {
            Identifier id = Identifier.of(ID, color.blockId());
            RegistryKey<Block> blockKey = RegistryKey.of(RegistryKeys.BLOCK, id);
            RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, id);

            LampBlock block = new LampBlock(color, AbstractBlock.Settings.create()
                    .registryKey(blockKey)
                    .strength(0.3F, 1.5F)
                    .sounds(BlockSoundGroup.GLASS)
                    .luminance(state -> state.get(LampBlock.LIT) ? 15 : 0)
                    .emissiveLighting((state, world, pos) -> state.get(LampBlock.LIT))
                    .nonOpaque());
            Registry.register(Registries.BLOCK, blockKey, block);
            Registry.register(Registries.ITEM, itemKey,
                    new BlockItem(block, new Item.Settings().registryKey(itemKey).useBlockPrefixedTranslationKey()));

            LAMPS.add(block);
            BY_COLOR.put(color, block);
        }

        itemGroup = FabricItemGroup.builder()
                .icon(() -> new ItemStack(BY_COLOR.get(LampColor.RED)))
                .displayName(Text.translatable("itemGroup." + ID))
                .entries((context, entries) -> LAMPS.forEach(entries::add))
                .build();
        Registry.register(Registries.ITEM_GROUP, Identifier.of(ID, "glass_lamps"), itemGroup);

        LOG.info("Registered {} glass lamp blocks", LAMPS.size());
    }

    public static List<LampBlock> lamps() {
        return Collections.unmodifiableList(LAMPS);
    }

    public static LampBlock lamp(LampColor color) {
        return BY_COLOR.get(color);
    }
}
