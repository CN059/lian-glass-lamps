#!/usr/bin/env python3
"""Check configuration ordering and persistence using real cached Forge classes."""
from pathlib import Path
import argparse
import os
import subprocess
import tempfile
from check import find_compiler, java_runtime

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/main/java/dev/sakurine/glasslamps/ConfigOrder.java"
CHECK = r'''
import dev.sakurine.glasslamps.ConfigOrder;
import net.minecraftforge.common.config.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class ConfigCheck {
 static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
 static void initialize(Configuration cfg){
  cfg.getBoolean("coloredLighting","client",true,"");
  cfg.getFloat("lightBrightness","client",1.5f,0,4,"");
  cfg.getFloat("colorStrength","client",0.85f,0,1,"");
  cfg.getFloat("lightRadius","client",6,2,10,"");
  cfg.getInt("maxLights","client",12,1,16,"");
  cfg.getInt("colorDistance","client",0,0,512,"");
 }
 public static void main(String[]args)throws Exception{
  File directory=new File(args[0]);
  java.lang.reflect.Field home=net.minecraftforge.fml.relauncher.FMLInjectionData.class.getDeclaredField("minecraftHome");
  home.setAccessible(true);home.set(null,directory);
  String custom="client {\\n B:coloredLighting=true\\n S:lightBrightness=3\\n S:colorStrength=1\\n S:lightRadius=8.0\\n I:maxLights=12\\n I:extraOption=42\\n}\\n".replace("\\n","\n");
  for(int scenario=0;scenario<3;scenario++){
   Path path=new File(directory,"case"+scenario+".cfg").toPath();
   if(scenario==1)Files.write(path,custom.getBytes(StandardCharsets.UTF_8));
   if(scenario==2)Files.copy(Paths.get(args[1]),path);
   Configuration cfg=new Configuration(path.toFile());cfg.load();initialize(cfg);
   float before=cfg.getFloat("lightBrightness","client",1.5f,0,4,"");
   List<String> order=ConfigOrder.clientProperties();cfg.setCategoryPropertyOrder("client",order);
   if(scenario==1){require(order.contains("extraOption"),"category key not appended");
    require(before==3f,"configured brightness changed");}
   cfg.save();
   Configuration reloaded=new Configuration(path.toFile());reloaded.load();initialize(reloaded);
   require(reloaded.getFloat("lightBrightness","client",1.5f,0,4,"")==before,"saved setting changed");
   reloaded.setCategoryPropertyOrder("client",ConfigOrder.clientProperties());
   reloaded.getCategory("client").get("lightBrightness").set(2.5);
   reloaded.setCategoryPropertyOrder("client",ConfigOrder.clientProperties());reloaded.save();
   Configuration edited=new Configuration(path.toFile());edited.load();initialize(edited);
   require(edited.getFloat("lightBrightness","client",1.5f,0,4,"")==2.5f,"GUI edit failed to persist");
   if(scenario==1)require(edited.getCategory("client").get("extraOption").getInt()==42,"extra key lost");
   System.out.println("PASS: fresh/custom/provided config scenario "+scenario+", reload and setting persistence");
  }
  List<String> isolated=ConfigOrder.clientProperties();isolated.add("extra");
  require(!ConfigOrder.clientProperties().contains("extra"),"shared mutable defaults");
  System.out.println("PASS: property-order lists are independent");
 }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Optional existing configuration; only a temporary copy is tested")
    arguments = parser.parse_args()
    if arguments.config is not None and not arguments.config.is_file():
        parser.error("The supplied configuration file does not exist")
    compiler = find_compiler()
    cache = Path(os.environ.get("GRADLE_USER_HOME", str(ROOT / ".gradle"))).expanduser().resolve()
    forge = next((cache / "caches/forge_gradle/minecraft_user_repo/net/minecraftforge/forge/1.12.2-14.23.5.2864_mapped_stable_39-1.12").glob("*stable_39-1.12.jar"), None)
    if forge is None:
        parser.error("Forge development dependencies are missing. Run the project build script first.")
    jars = list((cache / "caches/modules-2/files-2.1").rglob("*.jar"))
    classpath = os.pathsep.join(map(str, [forge, *jars]))
    version = subprocess.run([str(compiler), "-version"], capture_output=True, text=True)
    flags = ["-source", "8", "-target", "8"] if "1.8." in version.stdout + version.stderr else ["--release", "8"]
    with tempfile.TemporaryDirectory(prefix="lmcmod-config-") as temporary:
        directory = Path(temporary)
        test = directory / "ConfigCheck.java"
        test.write_text(CHECK, encoding="utf-8")
        # Read-only input; only a temporary copy is loaded or saved by the test.
        current = arguments.config.resolve() if arguments.config else None
        if current is None:
            current = directory / "input.cfg"
            current.write_text("client {\n S:lightBrightness=2.75\n I:colorDistance=96\n}\n", encoding="utf-8")
        subprocess.run([str(compiler), *flags, "-proc:none", "-encoding", "UTF-8", "-cp", classpath,
                        "-d", str(directory), str(SOURCE), str(test)], check=True)
        subprocess.run([str(java_runtime(compiler)), "-cp", str(directory) + os.pathsep + classpath,
                        "ConfigCheck", str(directory), str(current)], check=True, cwd=directory)
    print("Real Forge config tests passed; the original game configuration was not modified.")


if __name__ == "__main__":
    main()
