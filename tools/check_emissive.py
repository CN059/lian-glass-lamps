#!/usr/bin/env python3
"""Test the actual shared lamp rendering hook and metadata code with API fixtures."""
from pathlib import Path
import subprocess
import tempfile

from check import find_compiler, java_runtime
from check_metadata import FIXTURES as METADATA_FIXTURES

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/main/java/dev/sakurine/glasslamps"
FIXTURES = dict(METADATA_FIXTURES)
del FIXTURES["dev/sakurine/glasslamps/LampBlock.java"]
FIXTURES.update({
    "net/minecraft/block/material/Material.java": "package net.minecraft.block.material; public class Material {public static final Material GLASS=new Material();}",
    "net/minecraft/block/SoundType.java": "package net.minecraft.block; public class SoundType {public static final SoundType GLASS=new SoundType();}",
    "net/minecraft/block/state/BlockFaceShape.java": "package net.minecraft.block.state; public enum BlockFaceShape {SOLID}",
    "net/minecraft/util/BlockRenderLayer.java": "package net.minecraft.util; public enum BlockRenderLayer {SOLID,TRANSLUCENT}",
    "net/minecraft/util/EnumFacing.java": "package net.minecraft.util; public enum EnumFacing {DOWN,UP,NORTH,SOUTH,WEST,EAST}",
    "net/minecraft/util/math/BlockPos.java": "package net.minecraft.util.math;public class BlockPos{public BlockPos offset(net.minecraft.util.EnumFacing side){return this;}}",
    "net/minecraft/util/math/RayTraceResult.java": "package net.minecraft.util.math;public class RayTraceResult{}",
    "net/minecraft/entity/player/EntityPlayer.java": "package net.minecraft.entity.player;public class EntityPlayer{}",
    "net/minecraft/client/util/ITooltipFlag.java": "package net.minecraft.client.util;public interface ITooltipFlag{}",
    "net/minecraft/client/resources/I18n.java": '''package net.minecraft.client.resources;
public class I18n{public static String format(String key,Object...args){return key+java.util.Arrays.toString(args);}}''',
    "net/minecraftforge/fml/relauncher/Side.java": "package net.minecraftforge.fml.relauncher;public enum Side{CLIENT,SERVER}",
    "net/minecraftforge/fml/relauncher/SideOnly.java": '''package net.minecraftforge.fml.relauncher;
public @interface SideOnly{Side value();}''',
    "net/minecraft/world/IBlockAccess.java": '''package net.minecraft.world;
public interface IBlockAccess{net.minecraft.block.state.IBlockState getBlockState(net.minecraft.util.math.BlockPos p);}''',
    "net/minecraft/world/World.java": '''package net.minecraft.world;
import net.minecraft.block.state.IBlockState;import net.minecraft.util.math.BlockPos;
public class World implements IBlockAccess{public boolean powered,isRemote;public IBlockState last;public int changes,lightSamples,environment;
public boolean isBlockPowered(BlockPos p){return powered;}public boolean setBlockState(BlockPos p,IBlockState s,int f){last=s;changes++;return true;}
public IBlockState getBlockState(BlockPos p){return last;}}''',
    "net/minecraft/item/Item.java": '''package net.minecraft.item;
public class Item{public final net.minecraft.block.Block block;public Item(net.minecraft.block.Block b){block=b;}
public static Item getItemFromBlock(net.minecraft.block.Block b){return new Item(b);}}''',
    "net/minecraft/item/ItemStack.java": '''package net.minecraft.item;
public class ItemStack{public final net.minecraft.block.Block block;public final int meta;
public ItemStack(net.minecraft.block.Block b,int count,int m){block=b;meta=m;}public int getMetadata(){return meta;}}''',
    "net/minecraft/block/Block.java": '''package net.minecraft.block;
import net.minecraft.block.state.*;import net.minecraft.block.material.*;import net.minecraft.world.*;
import net.minecraft.util.*;import net.minecraft.util.math.*;import net.minecraft.creativetab.*;
import net.minecraft.item.*;import net.minecraft.entity.player.*;import net.minecraft.client.util.*;
import java.util.*;
public class Block{
protected BlockStateContainer blockState;private IBlockState state;private static int ids;private final int id=ids++;
public Block(Material m){blockState=createBlockState();}protected BlockStateContainer createBlockState(){return new BlockStateContainer(this);}
protected void setDefaultState(IBlockState s){state=s;}public IBlockState getDefaultState(){return state;}
public void setRegistryName(String a,String b){}public void setTranslationKey(String k){}public void setCreativeTab(CreativeTabs t){}
public void setHardness(float v){}public void setResistance(float v){}public void setSoundType(SoundType s){}public void setLightOpacity(int v){}
public IBlockState getStateFromMeta(int m){return state;}public int getMetaFromState(IBlockState s){return 0;}
public int getLightValue(IBlockState s){return 0;}public int getLightValue(IBlockState s,IBlockAccess w,BlockPos p){return 0;}
public int getPackedLightmapCoords(IBlockState s,IBlockAccess w,BlockPos p){World world=(World)w;world.lightSamples++;return world.environment;}
public int quantityDropped(Random r){return 1;}public Item getItemDropped(IBlockState s,Random r,int f){return Item.getItemFromBlock(this);}
public int damageDropped(IBlockState s){return 0;}protected ItemStack getSilkTouchDrop(IBlockState s){return new ItemStack(this,1,0);}
public ItemStack getItem(World w,BlockPos p,IBlockState s){return getSilkTouchDrop(s);}
public ItemStack getPickBlock(IBlockState s,RayTraceResult target,World w,BlockPos p,EntityPlayer player){return getSilkTouchDrop(s);}
public static int getIdFromBlock(Block b){return b.id;}public void addInformation(ItemStack s,World w,List<String> t,ITooltipFlag f){}
public boolean isOpaqueCube(IBlockState s){return false;}public boolean isFullCube(IBlockState s){return false;}
public boolean isNormalCube(IBlockState s){return false;}public boolean isNormalCube(IBlockState s,IBlockAccess w,BlockPos p){return false;}
public boolean isSideSolid(IBlockState s,IBlockAccess w,BlockPos p,EnumFacing side){return false;}
public BlockFaceShape getBlockFaceShape(IBlockAccess w,IBlockState s,BlockPos p,EnumFacing f){return BlockFaceShape.SOLID;}
public BlockRenderLayer getRenderLayer(){return BlockRenderLayer.SOLID;}
public boolean shouldSideBeRendered(IBlockState s,IBlockAccess w,BlockPos p,EnumFacing f){return true;}
public void onBlockAdded(World w,BlockPos p,IBlockState s){}
public void neighborChanged(IBlockState s,World w,BlockPos p,Block b,BlockPos from){}
public void getSubBlocks(CreativeTabs t,NonNullList<ItemStack> items){items.add(new ItemStack(this,1,0));}
}''',
    "dev/sakurine/glasslamps/EmissiveCheck.java": '''package dev.sakurine.glasslamps;
import net.minecraft.block.state.*;import net.minecraft.util.math.*;import net.minecraft.world.*;import net.minecraft.item.*;
import java.util.*;
public class EmissiveCheck{
static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
public static void main(String[]args){
 World world=new World();BlockPos pos=new BlockPos();
 for(int color=0;color<16;color++){
  IBlockState on=GlassLamps.ON.getStateFromMeta(color),off=GlassLamps.OFF.getStateFromMeta(color);
  check(GlassLamps.ON.getPackedLightmapCoords(on,null,pos)==0x00F000F0,"lit rendering must not need world access");
  for(int sky=0;sky<16;sky++)for(int block=0;block<16;block++){
   world.environment=(sky<<20)|(block<<4);int samples=world.lightSamples;
   check(GlassLamps.ON.getPackedLightmapCoords(on,world,pos)==0x00F000F0,"lit model changes with environment");
   check(world.lightSamples==samples,"lit model performed world sampling");
   check(GlassLamps.OFF.getPackedLightmapCoords(off,world,pos)==world.environment,"unlit model must use environment");
   check(world.lightSamples==samples+1,"unlit model bypassed base rendering");
  }
  check(GlassLamps.ON.getLightValue(on,world,pos)==15&&GlassLamps.OFF.getLightValue(off,world,pos)==0,"world light policy changed");
  ItemStack picked=GlassLamps.ON.getPickBlock(on,null,world,pos,null);
  check(picked.block==GlassLamps.OFF&&picked.meta==color,"pick loses indexed color");
  ItemStack silk=GlassLamps.ON.getSilkTouchDrop(on);check(silk.block==GlassLamps.OFF&&silk.meta==color,"silk drop loses color");
  check(GlassLamps.ON.getItemDropped(on,null,0).block==GlassLamps.OFF&&GlassLamps.ON.damageDropped(on)==color,"ordinary drop loses color");
  List<String> tooltip=new ArrayList<>();
  GlassLamps.OFF.addInformation(new ItemStack(GlassLamps.OFF,1,color),world,tooltip,null);
  check(tooltip.size()==1&&tooltip.get(0).startsWith("tooltip.lianglasslamps.block_id"),"item tooltip must show one placement ID");
 }
 System.out.println("PASS: 16 colors x 256 environmental light combinations; lit models stay full-bright without world sampling");
 System.out.println("PASS: unlit environment lighting, world-light policy, indexed pick/drop behavior and placement-ID tooltip");
 MetadataCheck.main(args);
}}
''',
})


def main():
    compiler = find_compiler()
    result = subprocess.run([str(compiler), "-version"], capture_output=True, text=True)
    flags = ["-source", "8", "-target", "8"] if "1.8." in result.stdout + result.stderr else ["--release", "8"]
    with tempfile.TemporaryDirectory(prefix="lmcmod-emissive-") as temporary:
        directory = Path(temporary)
        files = []
        for name, content in FIXTURES.items():
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            files.append(path)
        files += [SOURCE / name for name in ("LampBlock.java", "BlockColorLamp.java", "LampColor.java")]
        subprocess.run([str(compiler), *flags, "-encoding", "UTF-8", "-d", str(directory), *map(str, files)], check=True)
        subprocess.run([str(java_runtime(compiler)), "-cp", str(directory), "dev.sakurine.glasslamps.EmissiveCheck"], check=True)
    print("Fixture tests do not cover real GPU rendering, OptiFine or shaderpack exposure.")


if __name__ == "__main__":
    main()
