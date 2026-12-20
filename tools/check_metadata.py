#!/usr/bin/env python3
"""Exercise actual metadata/state-transition code with small Minecraft API fixtures."""
from pathlib import Path
import subprocess
import tempfile
from check import find_compiler, java_runtime

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/main/java/dev/sakurine/glasslamps"
FIXTURES = {
    "net/minecraft/block/properties/Property.java": "package net.minecraft.block.properties; public class Property<T> {}",
    "net/minecraft/block/properties/PropertyInteger.java": '''package net.minecraft.block.properties;
public class PropertyInteger extends Property<Integer>{public static PropertyInteger create(String n,int a,int b){return new PropertyInteger();}}''',
    "net/minecraft/block/state/IBlockState.java": '''package net.minecraft.block.state;
import java.util.*;import net.minecraft.block.properties.*;
public class IBlockState{public final Object block;private final Map<Object,Object> values;
public IBlockState(Object b){block=b;values=new HashMap<>();}
private IBlockState(Object b,Map<Object,Object> values){block=b;this.values=values;}
public <T>IBlockState withProperty(Property<T> k,T v){Map<Object,Object> copy=new HashMap<>(values);copy.put(k,v);return new IBlockState(block,copy);}
@SuppressWarnings("unchecked")public <T>T getValue(Property<T> k){return (T)values.get(k);}}''',
    "net/minecraft/block/state/BlockStateContainer.java": '''package net.minecraft.block.state;
public class BlockStateContainer{Object block;public BlockStateContainer(Object b,Object...p){block=b;}
public IBlockState getBaseState(){return new IBlockState(block);}}''',
    "net/minecraft/creativetab/CreativeTabs.java": "package net.minecraft.creativetab;public class CreativeTabs{public static final CreativeTabs REDSTONE=new CreativeTabs();}",
    "net/minecraft/item/ItemStack.java": '''package net.minecraft.item;
public class ItemStack{public final int meta;public ItemStack(Object b,int n,int meta){this.meta=meta;}}''',
    "net/minecraft/util/NonNullList.java": "package net.minecraft.util;public class NonNullList<T> extends java.util.ArrayList<T>{}",
    "net/minecraft/util/math/BlockPos.java": "package net.minecraft.util.math;public class BlockPos{}",
    "net/minecraft/world/World.java": '''package net.minecraft.world;
import net.minecraft.block.state.IBlockState;import net.minecraft.util.math.BlockPos;
public class World{public boolean powered;public IBlockState last;public int changes;
public boolean isBlockPowered(BlockPos p){return powered;}public boolean setBlockState(BlockPos p,IBlockState s,int f){last=s;changes++;return true;}}''',
    "dev/sakurine/glasslamps/LampBlock.java": '''package dev.sakurine.glasslamps;
import net.minecraft.block.state.*;import net.minecraft.world.*;import net.minecraft.util.math.*;
import net.minecraft.creativetab.*;import net.minecraft.util.*;import net.minecraft.item.*;
public abstract class LampBlock{protected BlockStateContainer blockState;private IBlockState state;
protected LampBlock(){blockState=createBlockState();}protected abstract BlockStateContainer createBlockState();
protected void setDefaultState(IBlockState s){state=s;}public IBlockState getDefaultState(){return state;}
protected void setRegistryName(String a,String b){}protected void setTranslationKey(String s){}protected void setCreativeTab(CreativeTabs t){}
public abstract IBlockState getStateFromMeta(int m);public abstract int getMetaFromState(IBlockState s);
public abstract LampColor lampColor(IBlockState s);public abstract boolean lampLit(IBlockState s);
protected abstract void updatePower(World w,BlockPos p,IBlockState s);public void getSubBlocks(CreativeTabs t,NonNullList<ItemStack> items){}}''',
    "dev/sakurine/glasslamps/GlassLamps.java": '''package dev.sakurine.glasslamps;
public class GlassLamps{public static final String ID="lianglasslamps";
public static final BlockColorLamp OFF=new BlockColorLamp(false),ON=new BlockColorLamp(true);}''',
    "dev/sakurine/glasslamps/MetadataCheck.java": '''package dev.sakurine.glasslamps;
import net.minecraft.block.state.*;import net.minecraft.world.*;import net.minecraft.util.math.*;
import net.minecraft.util.*;import net.minecraft.item.*;import net.minecraft.creativetab.*;
public class MetadataCheck{
static void check(boolean v,String s){if(!v)throw new AssertionError(s);}
public static void main(String[]args){
 World world=new World();BlockPos pos=new BlockPos();
 for(int i=0;i<16;i++){
  IBlockState off=GlassLamps.OFF.getStateFromMeta(i),on=GlassLamps.ON.getStateFromMeta(i);
  check(GlassLamps.OFF.getMetaFromState(off)==i&&GlassLamps.ON.getMetaFromState(on)==i,"metadata roundtrip");
  check(GlassLamps.OFF.lampColor(off)==LampColor.values()[i]&&GlassLamps.ON.lampColor(on)==LampColor.values()[i],"color order");
  check(!GlassLamps.OFF.lampLit(off)&&GlassLamps.ON.lampLit(on),"separate lit block ID");
  world.powered=true;GlassLamps.OFF.updatePower(world,pos,off);
  check(world.last.block==GlassLamps.ON&&GlassLamps.ON.getMetaFromState(world.last)==i,"on must preserve color");
  world.powered=false;GlassLamps.ON.updatePower(world,pos,on);
  check(world.last.block==GlassLamps.OFF&&GlassLamps.OFF.getMetaFromState(world.last)==i,"off must preserve color");
  int count=world.changes;GlassLamps.OFF.updatePower(world,pos,off);check(world.changes==count,"no redundant update");
 }
 NonNullList<ItemStack> items=new NonNullList<>();GlassLamps.OFF.getSubBlocks(CreativeTabs.REDSTONE,items);
 check(items.size()==16,"creative subtype count");for(int i=0;i<16;i++)check(items.get(i).meta==i,"creative subtype order");
 items.clear();GlassLamps.ON.getSubBlocks(CreativeTabs.REDSTONE,items);check(items.isEmpty(),"lit block is not a second creative item");
 System.out.println("PASS: all 16 metadata values, color-preserving instant transitions, no redundant updates, creative order");
}}''',
}


def main():
    compiler = find_compiler()
    version = subprocess.run([str(compiler), "-version"], capture_output=True, text=True)
    flags = ["-source", "8", "-target", "8"] if "1.8." in version.stdout + version.stderr else ["--release", "8"]
    with tempfile.TemporaryDirectory(prefix="lmcmod-metadata-") as temporary:
        root = Path(temporary)
        files = []
        for name, text in FIXTURES.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            files.append(path)
        files += [SOURCE / name for name in ("LampColor.java", "BlockColorLamp.java")]
        subprocess.run([str(compiler), *flags, "-encoding", "UTF-8", "-d", str(root), *map(str, files)], check=True)
        subprocess.run([str(java_runtime(compiler)), "-cp", str(root), "dev.sakurine.glasslamps.MetadataCheck"], check=True)
    print("Fixture tests passed. Actual Forge gameplay and drops still need game testing.")


if __name__ == "__main__":
    main()
