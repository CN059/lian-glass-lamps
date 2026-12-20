package dev.sakurine.glasslamps.client;

import dev.sakurine.glasslamps.GlassLamps;
import dev.sakurine.glasslamps.ConfigOrder;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiScreen;
import net.minecraft.client.resources.I18n;
import net.minecraftforge.common.config.ConfigElement;
import net.minecraftforge.fml.client.IModGuiFactory;
import net.minecraftforge.fml.client.config.GuiConfig;
import net.minecraftforge.fml.client.config.IConfigElement;

import java.util.Collections;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Forge's native config UI provides validation, save, cancel and reset controls. */
public final class LampGuiFactory implements IModGuiFactory {
    @Override
    public void initialize(Minecraft minecraftInstance) { }

    @Override
    public boolean hasConfigGui() { return true; }

    @Override
    public GuiScreen createConfigGui(GuiScreen parentScreen) {
        List<IConfigElement> entries = new ArrayList<>();
        for (String key : ConfigOrder.clientProperties()) {
            entries.add(new ConfigElement(GlassLamps.config.getCategory("client").get(key)));
        }
        return new GuiConfig(parentScreen, entries, GlassLamps.ID, false, false,
                I18n.format("gui.lianglasslamps.config.title"));
    }

    @Override
    public Set<RuntimeOptionCategoryElement> runtimeGuiCategories() { return Collections.emptySet(); }
}
