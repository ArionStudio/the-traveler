#!/usr/bin/env python3
"""Compile actual owned AS3; mutate private emitted ABC, then run the real gate.
No mirrored adapter logic, Flash execution, Windows or GUI. Optional captured
candidate artifacts are read only.
"""
import argparse,importlib.util,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('owned_bytecode_gate',ROOT/'verify-owned-bytecode.py');GATE=importlib.util.module_from_spec(spec);spec.loader.exec_module(GATE)

DRIVER=r'''
import java.nio.file.*;import java.io.*;import java.util.*;
import com.jpexs.decompiler.flash.SWF;import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.*;import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.avm2.parser.script.*;
public class EmitGateFixtures {
 static byte[] bytes(int... a){byte[] b=new byte[a.length];for(int i=0;i<a.length;i++)b[i]=(byte)a[i];return b;}
 public static void main(String[] args)throws Exception{
  SWF swf=new SWF();DoABC2Tag tag=new DoABC2Tag(swf);swf.addTag(tag);ABC abc=tag.getABC();AbcIndexing index=swf.getAbcIndex();
  ActionScript3Parser.compile(Files.readString(Path.of(args[0])),abc,index,"TravelerJournalBrowser.as",0,0,false,"");index.refreshAbc(abc);
  ActionScript3Parser.compile(Files.readString(Path.of(args[1])),abc,index,"TravelerManualSelection.as",0,0,false,"");
  String mode=args[3];int classIndex=abc.findClassByName("TravelerManualSelection");MethodBody body=null;for(MethodBody b:abc.bodies)if(b.method_info==abc.instance_info.get(classIndex).iinit_index)body=b;
  if(body==null)throw new Exception("Actual owned constructor missing");
  body.exceptions=new ABCException[0];
  if(mode.startsWith("missing_")){
   int removed=body.method_info;
   if(mode.equals("missing_cinit"))removed=abc.class_info.get(classIndex).cinit_index;
   else if(mode.equals("missing_script"))removed=abc.script_info.get(0).init_index;
   else if(mode.equals("missing_method"))for(MethodBody b:abc.bodies)if(b.method_info!=body.method_info && b.method_info!=abc.class_info.get(classIndex).cinit_index && b.method_info!=abc.script_info.get(0).init_index){removed=b.method_info;break;}
   final int id=removed;abc.bodies.removeIf(b->b.method_info==id);
  }else if(mode.equals("underflow"))body.setCodeBytes(bytes(0x29,0x47));
  else if(mode.equals("maxstack"))body.max_stack=0;
  else if(mode.equals("scope_pop"))body.setCodeBytes(bytes(0x1d,0x47));
  else if(mode.equals("scope_max"))body.max_scope_depth=body.init_scope_depth;
  else if(mode.equals("scope_local"))body.setCodeBytes(bytes(0x65,0,0x29,0x47));
  else if(mode.equals("local"))body.setCodeBytes(bytes(0x62,127,0x29,0x47));
  else if(mode.equals("bad_branch"))body.setCodeBytes(bytes(0x10,1,0,0,0x47));
  else if(mode.equals("merge"))body.setCodeBytes(bytes(0x26,0x11,6,0,0,0x24,1,0x10,0,0,0,0x47));
  else if(mode.equals("switch"))body.setCodeBytes(bytes(0x24,0,0x1b,8,0,0,0,8,0,0,0x47));
  else if(mode.equals("loop"))body.setCodeBytes(bytes(0x09,0x10,0xfb,0xff,0xff));
  else if(mode.equals("handler")||mode.equals("bad_handler")||mode.equals("handler_scope")){
   ABCException ex=new ABCException();ex.start=0;ex.end=2;ex.target=2;body.setCodeBytes(bytes(0x20,0x03,0x29,0x47));
   if(mode.equals("bad_handler"))ex.end=99;
   if(mode.equals("handler_scope")){body.setCodeBytes(bytes(0xd0,0x30,0x20,0x03,0x65,0,0x29,0x29,0x47));ex.end=4;ex.target=4;}
   body.exceptions=new ABCException[]{ex};
  }else if(mode.equals("handler_stack")){
   body.setCodeBytes(bytes(0x02,0x47,0x29,0x47));body.max_stack=0;ABCException ex=new ABCException();ex.start=0;ex.end=1;ex.target=2;body.exceptions=new ABCException[]{ex};
  }else if(!mode.equals("valid"))throw new Exception("Unknown fixture mode");
  // setCodeBytes owns the raw replacement. setModified() would discard those
  // bytes before FFDec has decoded them, rather than marking this tag dirty.
  tag.setModified(true);try(OutputStream out=Files.newOutputStream(Path.of(args[2]))){swf.saveTo(out);}
 }
}
'''


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--jar',type=Path,default=GATE.DEFAULT_JAR);p.add_argument('--old-artifact',type=Path);p.add_argument('--repaired-artifact',type=Path);a=p.parse_args()
    cases={'valid':(True,None),'underflow':(False,'operand_stack_underflow'),'maxstack':(False,'operand_stack_exceeds_maxstack'),'scope_pop':(False,'scope_stack_out_of_declared_bounds'),'scope_max':(False,'scope_stack_out_of_declared_bounds'),'scope_local':(False,'scope_object_index_out_of_bounds'),'local':(False,'local_register_out_of_bounds'),'bad_branch':(False,'branch_not_instruction_boundary'),'merge':(False,'incompatible_merge'),'switch':(True,None),'loop':(True,None),'handler':(True,None),'bad_handler':(False,'invalid_exception_table_boundary'),'handler_scope':(False,'scope_object_index_out_of_bounds'),'handler_stack':(False,'handler_exception_operand_exceeds_maxstack'),'missing_iinit':(False,'selected_method_body_missing'),'missing_cinit':(False,'selected_method_body_missing'),'missing_script':(False,'selected_method_body_missing'),'missing_method':(False,'selected_method_body_missing')}
    with tempfile.TemporaryDirectory(prefix='traveler-bytecode-tests-') as d:
        directory=Path(d);GATE.compile_gate(directory,a.jar);(directory/'EmitGateFixtures.java').write_text(DRIVER)
        r=subprocess.run(['javac','-cp',str(a.jar),'-d',d,str(directory/'EmitGateFixtures.java')],capture_output=True,text=True,timeout=30);assert r.returncode==0,r.stderr
        for mode,(valid,reason) in cases.items():
            artifact=directory/(mode+'.swf');r=subprocess.run(['java','-cp',str(a.jar)+':'+d,'EmitGateFixtures',str(ROOT/'source/TravelerJournalBrowser.as'),str(ROOT/'source/TravelerManualSelection.as'),str(artifact),mode],capture_output=True,text=True,timeout=30);assert r.returncode==0,r.stderr
            report=GATE.run_gate(artifact,directory,a.jar);assert report['valid']==valid,(mode,report)
            if reason:assert any(reason in failure['reason'] for failure in report['failures']),(mode,report)
            assert report['methodsChecked']==(56 if mode.startswith('missing_') else 57),(mode,report);print('PASS emitted-bytecode',mode)
        for path,expected in [(a.old_artifact,False),(a.repaired_artifact,True)]:
            if path:
                report=GATE.run_gate(path,directory,a.jar,map_prefixes=('wm','wj','wp','ConfigureTravelerJournalBrowser','RefreshTravelerJournalBrowser'));assert report['valid']==expected,report;print('PASS captured native candidate structural gate',path,report['methodsChecked'])
    print(json.dumps({'emittedBytecodeCasesPassed':len(cases),'capturedArtifactCases':int(a.old_artifact is not None)+int(a.repaired_artifact is not None),'FlashExecuted':False,'nativeRuntimeVerified':False}))

if __name__=='__main__':main()
