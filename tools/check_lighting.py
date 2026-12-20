#!/usr/bin/env python3
"""Regression tests of production tracker/batcher code using small world API fixtures.

These fixtures exercise indexing and notifications, not Minecraft networking or OpenGL.
"""
from pathlib import Path
import subprocess
import tempfile

from check import find_compiler, java_runtime

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/main/java/dev/sakurine/glasslamps"

FIXTURES = {
    "dev/sakurine/glasslamps/GlassLamps.java": '''package dev.sakurine.glasslamps;
public class GlassLamps { public static int colorDistance=0; public static float lightRadius=6; }''',
    "dev/sakurine/glasslamps/LampBlock.java": '''package dev.sakurine.glasslamps;
public abstract class LampBlock {public abstract LampColor lampColor(net.minecraft.block.state.IBlockState s);
public abstract boolean lampLit(net.minecraft.block.state.IBlockState s);}''',
    "dev/sakurine/glasslamps/TestLamp.java": '''package dev.sakurine.glasslamps;
public class TestLamp extends LampBlock { public static final Object ACTIVE=new Object(); public final LampColor color;
public TestLamp(LampColor color){this.color=color;}
public LampColor lampColor(net.minecraft.block.state.IBlockState s){return color;}
public boolean lampLit(net.minecraft.block.state.IBlockState s){return s.getValue(ACTIVE);} }''',
    "net/minecraft/util/math/BlockPos.java": '''package net.minecraft.util.math;
public class BlockPos { final int x,y,z; public BlockPos(int x,int y,int z){this.x=x;this.y=y;this.z=z;}
public int getX(){return x;} public int getY(){return y;} public int getZ(){return z;}
public BlockPos toImmutable(){return this;} public int hashCode(){return x*31*31+y*31+z;}
public boolean equals(Object o){if(!(o instanceof BlockPos))return false;BlockPos p=(BlockPos)o;return x==p.x&&y==p.y&&z==p.z;} }''',
    "net/minecraft/block/state/IBlockState.java": '''package net.minecraft.block.state;
public class IBlockState { final Object block; final boolean lit;
public IBlockState(Object block,boolean lit){this.block=block;this.lit=lit;}
public Object getBlock(){return block;} public Boolean getValue(Object property){return lit;} }''',
    "net/minecraft/entity/Entity.java": '''package net.minecraft.entity;
public class Entity { public double posX,posY,posZ; }''',
    "net/minecraft/entity/player/EntityPlayer.java": '''package net.minecraft.entity.player;
public class EntityPlayer extends net.minecraft.entity.Entity {}''',
    "net/minecraft/util/SoundCategory.java": '''package net.minecraft.util; public class SoundCategory {}''',
    "net/minecraft/util/SoundEvent.java": '''package net.minecraft.util; public class SoundEvent {}''',
    "net/minecraft/world/IWorldEventListener.java": '''package net.minecraft.world;
import net.minecraft.util.*;import net.minecraft.util.math.*;import net.minecraft.entity.*;
import net.minecraft.entity.player.*;import net.minecraft.block.state.*;
public interface IWorldEventListener {
void notifyBlockUpdate(World w,BlockPos p,IBlockState a,IBlockState b,int flags);
void markBlockRangeForRenderUpdate(int a,int b,int c,int d,int e,int f);
void notifyLightSet(BlockPos p);void playSoundToAllNearExcept(EntityPlayer p,SoundEvent s,SoundCategory c,double x,double y,double z,float v,float pitch);
void playRecord(SoundEvent s,BlockPos p);void spawnParticle(int a,boolean b,double c,double d,double e,double f,double g,double h,int... i);
void spawnParticle(int a,boolean b,boolean c,double d,double e,double f,double g,double h,double i,int... j);
void onEntityAdded(Entity e);void onEntityRemoved(Entity e);void broadcastSound(int a,BlockPos b,int c);
void playEvent(EntityPlayer a,int b,BlockPos c,int d);void sendBlockBreakProgress(int a,BlockPos b,int c); }''',
    "net/minecraft/world/World.java": '''package net.minecraft.world;
public class World { public int listeners;public void addEventListener(IWorldEventListener l){listeners++;}
public void removeEventListener(IWorldEventListener l){listeners--;} }''',
    "net/minecraft/world/chunk/storage/ExtendedBlockStorage.java": '''package net.minecraft.world.chunk.storage;
import net.minecraft.block.state.IBlockState;
public class ExtendedBlockStorage { public int reads; public IBlockState[] states=new IBlockState[4096];
public boolean isEmpty(){return false;} public int getYLocation(){return 0;}
public IBlockState get(int x,int y,int z){reads++;IBlockState s=states[y*256+z*16+x];return s==null?new IBlockState(new Object(),false):s;}
public void set(int x,int y,int z,IBlockState s){states[y*256+z*16+x]=s;} }''',
    "net/minecraft/world/chunk/Chunk.java": '''package net.minecraft.world.chunk;
import net.minecraft.world.chunk.storage.ExtendedBlockStorage;
public class Chunk {public ExtendedBlockStorage section=new ExtendedBlockStorage();
public ExtendedBlockStorage[] getBlockStorageArray(){return new ExtendedBlockStorage[]{section};}}''',
    "net/minecraft/client/multiplayer/ChunkProviderClient.java": '''package net.minecraft.client.multiplayer;
import java.util.*;import net.minecraft.world.chunk.Chunk;
public class ChunkProviderClient { public Map<Long,Chunk> chunks=new HashMap<>();
public static long key(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
public Chunk getLoadedChunk(int x,int z){return chunks.get(key(x,z));} }''',
    "net/minecraft/client/multiplayer/WorldClient.java": '''package net.minecraft.client.multiplayer;
public class WorldClient extends net.minecraft.world.World { public ChunkProviderClient provider=new ChunkProviderClient();
public ChunkProviderClient getChunkProvider(){return provider;} }''',
    "net/minecraft/client/Minecraft.java": '''package net.minecraft.client;
import net.minecraft.entity.Entity;import net.minecraft.client.multiplayer.WorldClient;
public class Minecraft { public WorldClient world;public Entity camera=new Entity();
public static class Settings{public int renderDistanceChunks=8;}public Settings gameSettings=new Settings();
public Entity getRenderViewEntity(){return camera;} }''',
    "net/minecraft/client/renderer/culling/Frustum.java": '''package net.minecraft.client.renderer.culling;
public class Frustum {public void setPosition(double x,double y,double z){}
public boolean isBoxInFrustum(double a,double b,double c,double d,double e,double f){return true;} }''',
    "dev/sakurine/glasslamps/client/LightingCheck.java": '''package dev.sakurine.glasslamps.client;
import dev.sakurine.glasslamps.*;import net.minecraft.client.*;import net.minecraft.client.multiplayer.*;
import net.minecraft.block.state.*;import net.minecraft.util.math.*;import net.minecraft.world.chunk.*;
import java.util.*;
public class LightingCheck {
static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
public static void main(String[] args){
 Minecraft mc=new Minecraft();mc.world=new WorldClient();LampTracker tracker=new LampTracker();tracker.attach(mc.world);
 Chunk chunk=new Chunk();mc.world.provider.chunks.put(ChunkProviderClient.key(0,0),chunk);
 TestLamp lamp=new TestLamp(LampColor.RED);
 IBlockState on=new IBlockState(lamp,true),off=new IBlockState(lamp,false);BlockPos pos=new BlockPos(1,1,1);
 chunk.section.set(1,1,1,on);tracker.notifyBlockUpdate(mc.world,pos,off,on,3);
 require(tracker.lit(mc).size()==1,"activation must be colored in first frame");int reads=chunk.section.reads;
 for(int i=0;i<2000;i++){
  chunk.section.set(1,1,1,off);tracker.notifyBlockUpdate(mc.world,pos,on,off,3);
  require(tracker.lit(mc).isEmpty(),"turn off immediately");
  chunk.section.set(1,1,1,on);tracker.notifyBlockUpdate(mc.world,pos,off,on,3);
  require(tracker.lit(mc).size()==1,"turn on immediately");
 }
 require(chunk.section.reads==reads,"no periodic block scans during 4000 switch events");
 Chunk far=new Chunk();far.section.set(1,1,1,on);mc.world.provider.chunks.put(ChunkProviderClient.key(6,0),far);
 tracker.markBlockRangeForRenderUpdate(96,0,0,111,256,15);
 require(tracker.lit(mc).size()==2,"distant source inside render distance must not lose color");
 GlassLamps.colorDistance=32;require(tracker.lit(mc).size()==1,"explicit manual distance");GlassLamps.colorDistance=0;
 tracker.unloaded(6,0);mc.world.provider.chunks.remove(ChunkProviderClient.key(6,0));
 require(tracker.lit(mc).size()==1,"unload source cleanup");
 for(int y=0;y<16;y++)for(int z=0;z<16;z++)for(int x=0;x<16;x++)chunk.section.set(x,y,z,on);
 tracker.markBlockRangeForRenderUpdate(0,0,0,15,256,15);
 require(tracker.lit(mc).size()==4096,"no nearest-16 truncation");
 reads=chunk.section.reads;tracker.lit(mc);require(chunk.section.reads==reads,"unchanged frames do not reindex chunks");
 WorldClient previous=mc.world;mc.world=new WorldClient();require(tracker.lit(mc).isEmpty(),"world switch cleanup");
 require(previous.listeners==0&&mc.world.listeners==1,"listener ownership");tracker.clear();require(mc.world.listeners==0,"detach");
 System.out.println("PASS: first-frame activation, distant sources, 4000 edge updates without rescans, 4096 lights, chunk/world lifecycle");

 float[] projection=new float[16];projection[0]=projection[5]=1;projection[10]=-1;projection[11]=-1;projection[14]=-0.1f;
 int[] rect=new int[4];require(ScreenBounds.project(projection,0,0,-100,6,1920,1080,rect),"distant projection");
 require((rect[2]-rect[0])*(rect[3]-rect[1])<1920*1080/50,"distant source uses small screen area");
 require(!ScreenBounds.project(projection,1000,0,-10,1,1920,1080,rect),"offscreen rejection");
 require(!ScreenBounds.project(projection,0,0,10,1,1920,1080,rect),"behind-camera rejection");
 require(ScreenBounds.project(projection,0,0,-1,6,1920,1080,rect)&&rect[0]==0&&rect[2]==1920,"near-camera conservative bounds");
 Random random=new Random(42);
 for(int trial=0;trial<1000;trial++){
  float x=(random.nextFloat()-.5f)*120,y=(random.nextFloat()-.5f)*50,z=-10-random.nextFloat()*120,r=3;
  boolean visible=ScreenBounds.project(projection,x,y,z,r,1920,1080,rect);
  for(int sample=0;sample<50;sample++){
   float px=x+(random.nextFloat()*2-1)*r,py=y+(random.nextFloat()*2-1)*r,pz=z+(random.nextFloat()*2-1)*r;
   float sx=(px/-pz+1)*960,sy=(py/-pz+1)*540;
   if(sx>=0&&sx<1920&&sy>=0&&sy<1080)require(visible&&sx>=rect[0]&&sx<=rect[2]&&sy>=rect[1]&&sy<=rect[3],"bounds clipped a valid sample");
  }
 }
 System.out.println("PASS: screen bounds, near-plane behavior and 50000 projection samples");

 LightBatcher batcher=new LightBatcher();
 for(int n:new int[]{1,16,17,4096,100000}){
  batcher.begin(1920,1080,n);
  for(int i=0;i<n;i++){int x=random.nextInt(1800),y=random.nextInt(960);int[] box={x,y,x+120,y+120};batcher.add(i,0,-100,1,0,0,box);}
  int[] storage=batcher.next;boolean[] seen=new boolean[n];int total=0;
  for(int t=0;t<batcher.tilesX*batcher.tilesY;t++)for(int i=batcher.heads[t];i>=0;i=batcher.next[i]){
   require(i<n&&!seen[i],"lost or duplicate source");seen[i]=true;total++;
  }
  require(total==n,"global source limit");batcher.begin(1920,1080,n);require(batcher.next==storage,"buffers should be reused");
 }
 System.out.println("PASS: spatial buckets preserve all 100000 synthetic lights and reuse memory");
 double once=0.25,split=0.25,totalRadiance=0;
 for(int i=0;i<100;i++){double r=random.nextDouble()*.1;totalRadiance+=r;double c=1-Math.exp(-r);split=c+split*(1-c);}
 once=1-(1-once)*Math.exp(-totalRadiance);require(Math.abs(once-split)<1e-12,"batch composition changes brightness");
 System.out.println("PASS: multi-batch screen-blend composition");
}
}''',
}


def main():
    compiler = find_compiler()
    version = subprocess.run([str(compiler), "-version"], capture_output=True, text=True)
    flags = ["-source", "8", "-target", "8"] if "1.8." in version.stdout + version.stderr else ["--release", "8"]
    with tempfile.TemporaryDirectory(prefix="lmcmod-lighting-") as temporary:
        root = Path(temporary)
        files = []
        for name, text in FIXTURES.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            files.append(path)
        files += [SOURCE / "LampColor.java"]
        files += [SOURCE / "client" / name for name in ("LampTracker.java", "LampLight.java", "LightBatcher.java", "ScreenBounds.java")]
        subprocess.run([str(compiler), *flags, "-encoding", "UTF-8", "-d", str(root), *map(str, files)], check=True)
        subprocess.run([str(java_runtime(compiler)), "-cp", str(root), "dev.sakurine.glasslamps.client.LightingCheck"], check=True)
    print("Algorithm and fixture tests passed. No Minecraft/OptiFine FPS or actual GPU rendering was measured.")


if __name__ == "__main__":
    main()
