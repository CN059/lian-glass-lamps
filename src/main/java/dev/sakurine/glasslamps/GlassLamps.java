package dev.sakurine.glasslamps;

import net.minecraft.block.Block;
import net.minecraft.item.Item;
import net.minecraftforge.common.config.Configuration;
import net.minecraftforge.event.RegistryEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.SidedProxy;
import net.minecraftforge.fml.common.event.FMLPreInitializationEvent;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import org.apache.logging.log4j.Logger;

@Mod(   modid = GlassLamps.ID, 
        name = "Lian Glass Lamps", 
        version = "1.0.0",

        guiFactory = "dev.sakurine.glasslamps.client.LampGuiFactory",

        dependencies = "required-after:forge@[14.23.5.2864,)",
        acceptedMinecraftVersions = "[1.12.2]")


@Mod.EventBusSubscriber(modid = GlassLamps.ID)
public final class GlassLamps {
    public static final String ID = "lianglasslamps";
    public static final BlockColorLamp OFF = new BlockColorLamp(false);
    public static final BlockColorLamp ON = new BlockColorLamp(true);
    public static Logger log;
    public static Configuration config;
    public static boolean coloredLighting = true;
    public static int maxLights = 12;
    public static int colorDistance = 0;
    public static float lightRadius = 6.0F;
    public static float colorStrength = 0.85F;
    public static float lightBrightness = 1.5F;

    @SidedProxy(clientSide = "dev.sakurine.glasslamps.client.ClientProxy",
            serverSide = "dev.sakurine.glasslamps.CommonProxy")
    public static CommonProxy proxy;

    @Mod.EventHandler
    public void preInit(FMLPreInitializationEvent event) {
        log = event.getModLog();
        config = new Configuration(event.getSuggestedConfigurationFile());
        config.load();
        syncConfig();
        proxy.preInit();
    }

    /** Called after GUI edits too; do not reload the file over unsaved GUI values. */
    public static void syncConfig() {
        coloredLighting = config.getBoolean("coloredLighting", "client", true,
                "Enable colored lighting.");
        maxLights = config.getInt("maxLights", "client", 12, 1, 16, "Lights per rendering batch.");
        colorDistance = config.getInt("colorDistance", "client", 0, 0, 512, "Visibility distance in blocks; zero uses the game render distance.");
        lightRadius = config.getFloat("lightRadius", "client", 6.0F, 2.0F, 10.0F, "Colored light radius in blocks.");
        colorStrength = config.getFloat("colorStrength", "client", 0.85F, 0.0F, 1.0F, "Strength of local color tint.");
        lightBrightness = config.getFloat("lightBrightness", "client", 1.5F, 0.0F, 4.0F,
                "Intensity of colored lighting.");
        config.setCategoryLanguageKey("client", "config.lianglasslamps.client");
        for (String key : new String[] {"coloredLighting", "maxLights", "lightRadius", "lightBrightness",
                "colorStrength", "colorDistance"}) {
            config.getCategory("client").get(key).setLanguageKey("config.lianglasslamps." + key);
        }
        config.setCategoryPropertyOrder("client", ConfigOrder.clientProperties());
        if (config.hasChanged()) config.save();
    }

    @SubscribeEvent
    public static void blocks(RegistryEvent.Register<Block> event) {
        event.getRegistry().registerAll(OFF, ON);
    }

    @SubscribeEvent
    public static void items(RegistryEvent.Register<Item> event) {
        event.getRegistry().register(new ItemColorLamp(OFF).setRegistryName(OFF.getRegistryName()));
    }
}
