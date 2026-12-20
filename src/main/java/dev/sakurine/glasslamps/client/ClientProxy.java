package dev.sakurine.glasslamps.client;


import dev.sakurine.glasslamps.LampColor;
import dev.sakurine.glasslamps.CommonProxy;
import dev.sakurine.glasslamps.GlassLamps;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.block.model.ModelResourceLocation;
import net.minecraft.client.resources.IReloadableResourceManager;
import net.minecraft.command.CommandBase;
import net.minecraft.command.ICommandSender;
import net.minecraft.item.Item;
import net.minecraft.server.MinecraftServer;
import net.minecraft.util.text.TextComponentString;
import net.minecraft.util.text.TextComponentTranslation;

import net.minecraftforge.client.ClientCommandHandler;
import net.minecraftforge.client.event.ModelRegistryEvent;
import net.minecraftforge.client.event.RenderGameOverlayEvent;
import net.minecraftforge.client.event.RenderWorldLastEvent;
import net.minecraftforge.client.model.ModelLoader;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.world.ChunkEvent;
import net.minecraftforge.event.world.WorldEvent;
import net.minecraft.client.multiplayer.WorldClient;
import net.minecraftforge.fml.client.event.ConfigChangedEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import net.minecraftforge.fml.relauncher.Side;


@Mod.EventBusSubscriber(modid = GlassLamps.ID, value = Side.CLIENT)
public final class ClientProxy extends CommonProxy {
    private final ShaderProbe probe = new ShaderProbe(ClientProxy.class.getClassLoader());
    private final LampTracker tracker = new LampTracker();
    private final ColoredLightRenderer renderer = new ColoredLightRenderer();

    @Override
    public void preInit() {
        MinecraftForge.EVENT_BUS.register(this);
        ((IReloadableResourceManager) Minecraft.getMinecraft().getResourceManager())
                .registerReloadListener(manager -> renderer.reload());
        ClientCommandHandler.instance.registerCommand(new CommandBase() {
            @Override public String getName() { return "glasslamps"; }
            @Override public String getUsage(ICommandSender sender) { return "/glasslamps"; }
            @Override public int getRequiredPermissionLevel() { return 0; }
            @Override public boolean checkPermission(MinecraftServer server, ICommandSender sender) { return true; }
            @Override public void execute(MinecraftServer server, ICommandSender sender, String[] args) {
                sender.sendMessage(new TextComponentString("[Glass Lamps] ")
                        .appendSibling(new TextComponentTranslation(mode().translationKey())));
            }
        });
    }

    @SubscribeEvent
    public static void models(ModelRegistryEvent event) {
        for (int color = 0; color < 16; color++) {
            ModelLoader.setCustomModelResourceLocation(Item.getItemFromBlock(GlassLamps.OFF), color,
                    new ModelResourceLocation(GlassLamps.ID + ":" + LampColor.values()[color].id + "_glass_lamp", "inventory"));
        }
    }

    @SubscribeEvent
    public static void configChanged(ConfigChangedEvent.OnConfigChangedEvent event) {
        if (GlassLamps.ID.equals(event.getModID())) GlassLamps.syncConfig();
    }

    private LightingMode mode() {
        return LightingMode.choose(GlassLamps.coloredLighting, probe.state(), renderer.isAvailable());
    }

    @SubscribeEvent
    public void worldLoaded(WorldEvent.Load event) {
        if (event.getWorld() instanceof WorldClient) tracker.attach((WorldClient) event.getWorld());
    }

    @SubscribeEvent
    public void worldUnloaded(WorldEvent.Unload event) {
        if (tracker.tracks(event.getWorld())) tracker.clear();
    }

    @SubscribeEvent
    public void chunkUnloaded(ChunkEvent.Unload event) {
        if (tracker.tracks(event.getWorld())) tracker.unloaded(event.getChunk().x, event.getChunk().z);
    }

    @SubscribeEvent
    public void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getMinecraft();
        if (mc.world == null) { tracker.clear(); return; }
        tracker.attach(mc.world);
    }

    @SubscribeEvent
    public void render(RenderWorldLastEvent event) {
        // Check each frame too: a shader switch takes effect before the next pass.
        if (mode() == LightingMode.COLORED) {
            Minecraft mc = Minecraft.getMinecraft();
            renderer.render(mc, tracker.lit(mc), event.getPartialTicks());
        }
    }

    @SubscribeEvent
    public void debug(RenderGameOverlayEvent.Text event) {
        if (Minecraft.getMinecraft().gameSettings.showDebugInfo) {
            LightingMode current = mode();
            event.getRight().add("Glass Lamps: " + current.name());
            event.getRight().add("Colored lights: " + (current == LightingMode.COLORED ? renderer.renderedLights : 0)
                    + " / batches: " + (current == LightingMode.COLORED ? renderer.renderedBatches : 0));
        }
    }
}
