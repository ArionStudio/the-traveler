"""Execute isolated route AS3 methods with an affine display-tree fixture.

Python 3 and Node required. Tests use actual fragment code and independent
coordinate expectations. They do not render Flash, load REDkit, or write game
state. Display-list, graphics and event operations are the native boundaries.
"""
from pathlib import Path
import re
import subprocess
import tempfile

source = (Path(__file__).resolve().parent / "source/PlannerRouteDisplayProbe.as.inc").read_text()
body = re.sub(r"//[^\n]*", "", source)
body = re.sub(r"\b(?:private|public)\s+", "", body)
body = re.sub(r":\s*(?:Sprite|Array|Number|String|int|Boolean|Object|Event|Point|Rectangle|void)(?=[\s,)=;{])", "", body)
body = body.replace("p is Array", "Array.isArray(p)")

preamble = r'''
"use strict";
const assert=require("node:assert/strict");
const int=value=>Number(value)|0;
const LAYER_HUB=1;
let receipts=[];
function trace(value){receipts.push(value);}
const Event={ENTER_FRAME:"frame"};
class Point{constructor(x=0,y=0){this.x=x;this.y=y;}}
class Rectangle{constructor(x,y,width,height){Object.assign(this,{x,y,width,height});}}
function multiply(a,b){return [a[0]*b[0]+a[2]*b[1],a[1]*b[0]+a[3]*b[1],
    a[0]*b[2]+a[2]*b[3],a[1]*b[2]+a[3]*b[3],
    a[0]*b[4]+a[2]*b[5]+a[4],a[1]*b[4]+a[3]*b[5]+a[5]];}
function transform(m,p){return new Point(m[0]*p.x+m[2]*p.y+m[4],m[1]*p.x+m[3]*p.y+m[5]);}
class Graphics{
    constructor(){this.commands=[];this.clears=0;}
    clear(){this.clears++;this.commands=[];}
    beginFill(...args){this.commands.push(["fill",...args]);}
    endFill(){this.commands.push(["end"]);}
    drawRect(...args){this.commands.push(["rect",...args]);}
    drawCircle(...args){this.commands.push(["circle",...args]);}
    lineStyle(...args){this.commands.push(["style",...args]);}
    moveTo(...args){this.commands.push(["move",...args]);}
    lineTo(...args){this.commands.push(["line",...args]);}
}
class Sprite{
    constructor(){this.children=[];this.parent=null;this.matrix=[1,0,0,1,0,0];this.graphics=new Graphics();this.mask=null;this.visible=true;this.alpha=1;}
    addChild(child){return this.addChildAt(child,this.children.length);}
    addChildAt(child,index){if(child.parent)child.parent.removeChild(child);this.children.splice(index,0,child);child.parent=this;return child;}
    removeChild(child){const index=this.getChildIndex(child);this.children.splice(index,1);child.parent=null;return child;}
    getChildIndex(child){const index=this.children.indexOf(child);assert.ok(index>=0);return index;}
    worldMatrix(){return this.parent ? multiply(this.parent.worldMatrix(),this.matrix):this.matrix;}
    localToGlobal(point){return transform(this.worldMatrix(),point);}
    globalToLocal(point){const m=this.worldMatrix(),det=m[0]*m[3]-m[1]*m[2];
        return new Point((m[3]*(point.x-m[4])-m[2]*(point.y-m[5]))/det,
            (-m[1]*(point.x-m[4])+m[0]*(point.y-m[5]))/det);}
    getBounds(target){const b=this.bounds;
        const corners=[[b.x,b.y],[b.x+b.width,b.y],[b.x,b.y+b.height],[b.x+b.width,b.y+b.height]]
            .map(([x,y])=>target.globalToLocal(this.localToGlobal(new Point(x,y))));
        const left=Math.min(...corners.map(p=>p.x)),top=Math.min(...corners.map(p=>p.y));
        return new Rectangle(left,top,Math.max(...corners.map(p=>p.x))-left,Math.max(...corners.map(p=>p.y))-top);
    }
}
let mcHubMap,mcVisibleArea,m_loadingState,hubLayer,listeners,menu,container,stockChildren;
function IsLayer(layer){return hubLayer && layer===LAYER_HUB;}
function addEventListener(type,callback){if(!listeners.has(type))listeners.set(type,new Set());listeners.get(type).add(callback);}
function removeEventListener(type,callback){listeners.get(type)?.delete(callback);}
function nativeFrame(){}
function frame(){for(const callback of [...listeners.get("frame")??[]])callback({});}
function point(x=1,y=2,z=3){return {x,y,z,source:"the-traveler-owned-fixture"};}
function reset(){
    receipts=[];trpDiagnosticToken=trpDiagnosticCount=0;trpDiagnosticStatus="idle";trpReportedRender=false;trpReportedIntersection=-1;
    trpRoot=trpLine=trpMask=trpPoints=null;trpMapSize=trpTextureSize=trpGeneration=0;
    trpArea=trpGeometry="";trpConfigured=false;hubLayer=true;m_loadingState=false;listeners=new Map();
    addEventListener("frame",nativeFrame);menu=new Sprite();mcHubMap=new Sprite();menu.addChild(mcHubMap);
    const mapZoom=new Sprite();container=new Sprite();mapZoom.addChild(container);
    // Actual native HubMap SWF depths: zoom1, pins24, preview26, anchor64, crosshair66.
    const pins=new Sprite(),preview=new Sprite(),anchor=new Sprite(),crosshair=new Sprite();
    mcHubMap.addChild(mapZoom);mcHubMap.addChild(pins);mcHubMap.addChild(preview);mcHubMap.addChild(anchor);mcHubMap.addChild(crosshair);
    mcHubMap.mcHubMapPinContainer=pins;mcHubMap.mcHubMapZoomContainer=mapZoom;mapZoom.mcHubMapContainer=container;
    mcHubMap.mcHubMapPreview=preview;mcHubMap.mcHubMapPreviewAnchor=anchor;mcHubMap.mcHubMapCrosshair=crosshair;
    mcVisibleArea=new Sprite();mcVisibleArea.bounds=new Rectangle(-400,-300,800,600);menu.addChild(mcVisibleArea);
    stockChildren=mcHubMap.children.slice();
}
function setup(mapSize=4096,textureSize=1024,area="novigrad"){trpConfigureMap(mapSize,textureSize,area);return GetTravelerRouteProbeGeneration();}
function show(points=[point(),point(3,4,5)],area="novigrad",generation=GetTravelerRouteProbeGeneration()){
    SetTravelerRouteProbe(points,area,generation);
}
function lineVertices(){return trpLine.graphics.commands.filter(c=>c[0]==="move"||c[0]==="line").map(c=>c.slice(1));}
function gone(){assert.ok(trpRoot===null,"Owned route was not cleared");assert.equal(trpPoints,null);assert.deepEqual(mcHubMap.children,stockChildren);assert.deepEqual([...listeners.get("frame")],[nativeFrame]);}
let passed=0,failed=0;
function test(name,fn){reset();try{fn();passed++;console.log("PASS "+name);}catch(error){failed++;console.error("FAIL "+name+": "+error.stack);}}
'''

tests = r'''
test("no implicit route or listener after map configuration",()=>{setup();gone();});
test("only owned numeric finite 2..64 XYZ records are accepted",()=>{
    const invalid=[null,[],[point()],Array.from({length:65},()=>point()),
        [point(),null],[point(),{x:1,y:2,z:3}],[point(),{...point(),source:"native-journal"}],
        [point(),{...point(),x:"3"}],[point(),{...point(),y:null}],
        [point(),{...point(),z:undefined}],[point(),{...point(),x:NaN}],
        [point(),{...point(),y:Infinity}],[point(),{...point(),z:-Infinity}],
        [point(),point(1000001,0,0)],[point(),point(0,-1000001,0)],[point(),point(0,0,1000001)],
        [point(),Object.assign([],{x:1,y:2,z:3,source:"the-traveler-owned-fixture"})]];
    setup();for(const data of invalid){show();assert.ok(trpRoot);show(data);gone();}
    show(Array.from({length:64},(_,i)=>point(i,-i,i)));assert.equal(trpPoints.length,64);assert.equal(lineVertices().length,64);
    show([point(1000000,-1000000,1000000),point(-1000000,1000000,-1000000)]);assert.ok(trpRoot);
});
test("map image key and generation reject foreign or stale data",()=>{
    const old=setup();show();show([point(),point(2)],"novigrad-world.w2w",old);gone();
    show();show([point(),point(2)],"novigrad",0);gone();
    const next=setup(4096,1024,"skellige");assert.ok(next>old);
    show([point(),point(2)],"skellige",old);gone();show([point(),point(2)],"skellige",next);assert.ok(trpRoot);
});
test("fixture records are copied with original XYZ and input is unchanged",()=>{
    setup();const first=Object.freeze(point(8,-9,10)),second=Object.freeze(point(-1,2,-3));
    const data=Object.freeze([first,second]);show(data);assert.deepEqual(trpPoints,data);assert.notEqual(trpPoints[0],first);
    const mutable=[point(),point(7,8,9)];show(mutable);mutable[0].x=99;assert.equal(trpPoints[0].x,1);
});
test("stock conversion uses supplied dimensions and inverted world Y",()=>{
    setup(4000,2000);show([point(10,20,70),point(-30,-40,-80)]);
    assert.deepEqual(lineVertices(),[[10,-20],[-30,40]]);
    setup(4096.75,1024);show([point(10,20),point(30,40)]);
    assert.deepEqual(lineVertices(),[[5,-10],[15,-20]]); // Native mapSize:int conversion.
});
test("pan/zoom and nested transforms use the actual map container",()=>{
    setup();menu.matrix=[2,0,0,3,100,200];mcHubMap.matrix=[1,0,0,1,30,40];
    mcHubMap.mcHubMapZoomContainer.matrix=[2,0,0,4,5,6];container.matrix=[1,0,0,1,7,8];
    show([point(10,20),point(-10,-20)]);
    assert.deepEqual(lineVertices(),[[29,-2],[9,78]]);
    container.matrix[4]=17;frame();assert.deepEqual(lineVertices(),[[49,-2],[29,78]]);
    mcHubMap.mcHubMapZoomContainer.matrix=[0,2,-4,0,5,6];frame();
    assert.deepEqual(lineVertices(),[[13,50],[-67,30]]);
});
test("diagnostic owned layer is above native markers with native sibling order unchanged",()=>{
    setup();show();const root=trpRoot;
    assert.equal(mcHubMap.children.indexOf(root),stockChildren.length);
    assert.ok(mcHubMap.getChildIndex(root)>mcHubMap.getChildIndex(mcHubMap.mcHubMapPinContainer));
    assert.ok(mcHubMap.getChildIndex(root)>mcHubMap.getChildIndex(mcHubMap.mcHubMapCrosshair));
    assert.equal(root.mouseEnabled,false);assert.equal(root.mouseChildren,false);
    assert.equal(trpLine.mouseEnabled,false);assert.equal(trpMask.mouseEnabled,false);
    assert.deepEqual(mcHubMap.children.filter(child=>child!==root),stockChildren);
    ClearTravelerRouteProbe();gone();
});
test("prior below-pin placement fails the diagnostic above-native-markers requirement",()=>{
    setup();show();const root=trpRoot;
    function diagnosticLayer(){assert.ok(mcHubMap.getChildIndex(root)>mcHubMap.getChildIndex(mcHubMap.mcHubMapCrosshair));}
    diagnosticLayer();
    mcHubMap.addChildAt(root,mcHubMap.getChildIndex(mcHubMap.mcHubMapPinContainer));
    assert.throws(diagnosticLayer,assert.AssertionError);
    assert.deepEqual(mcHubMap.children.filter(child=>child!==root),stockChildren);
    ClearTravelerRouteProbe();gone();
});
test("bounded attachment receipt identifies the actual diagnostic marker indices",()=>{
    setup();trpBeginDiagnostics(1);show();
    const receipt=receipts.find(s=>s.includes("stage=display_attached"));
    assert.ok(receipt.includes("root_index=5|pin_index=1|crosshair_index=4|placement=above-native-markers"));
    assert.ok(receipts.length<=16);
});
test("owned viewport mask does not replace stock mask or native graphics",()=>{
    setup();const stockMask=new Sprite();mcVisibleArea.mask=stockMask;
    show([point(-10000,-10000),point(10000,10000)]);
    assert.equal(trpLine.mask,trpMask);assert.equal(trpMask.parent,trpRoot);assert.equal(mcVisibleArea.mask,stockMask);
    assert.deepEqual(trpMask.graphics.commands.find(c=>c[0]==="rect"),["rect",-400,-300,800,600]);
    assert.equal(mcHubMap.mcHubMapPinContainer.graphics.clears,0);
    mcVisibleArea.bounds=new Rectangle(-100,-80,200,160);frame();
    assert.deepEqual(trpMask.graphics.commands.find(c=>c[0]==="rect"),["rect",-100,-80,200,160]);
});
test("unchanged frames skip graphics redraw; changed pan redraws once",()=>{
    setup();show();const oldLine=trpLine,oldMask=trpMask;
    for(let i=0;i<100;i++)frame();assert.equal(oldLine.graphics.clears,1);assert.equal(oldMask.graphics.clears,1);
    container.matrix[4]=1;frame();assert.equal(oldLine.graphics.clears,2);frame();assert.equal(oldLine.graphics.clears,2);
    assert.equal(listeners.get("frame").size,2);
});
test("area invalidation and close clear own data without removing native listeners",()=>{
    setup();show();trpInvalidateMap();gone();assert.equal(GetTravelerRouteProbeGeneration(),0);show();gone();
    setup();show();trpClose();gone();assert.equal(GetTravelerRouteProbeGeneration(),0);
});
test("leaving hub layer or entering native loading state clears route",()=>{
    setup();show();hubLayer=false;frame();gone();hubLayer=true;show();assert.ok(trpRoot);
    m_loadingState=true;frame();gone();show();gone();
});
test("invalid map dimensions and exhausted generation fail closed",()=>{
    for(const size of [0,-1,NaN,Infinity,2147483648]){setup(size);show();gone();assert.equal(GetTravelerRouteProbeGeneration(),0);}
    setup(4096,0);show();gone();setup(4096,1024,"");show();gone();
    trpGeneration=2147483647;setup();assert.equal(GetTravelerRouteProbeGeneration(),0);show();gone();
});
test("missing stock insertion seam or viewport fails without touching native children",()=>{
    setup();mcHubMap.mcHubMapPinContainer.parent=null;show();gone();
    mcHubMap.mcHubMapPinContainer.parent=mcHubMap;mcVisibleArea.bounds.width=0;show();gone();
});
test("nonfinite projected coordinates clear route before graphics publication",()=>{
    setup(1,2147483647);container.matrix=[1e308,0,0,1e308,0,0];
    show([point(1000000,1,0),point(2,3,0)]);gone();
});
test("nonfinite or empty viewport clears only the owned mask and layer",()=>{
    for(const invalid of [new Rectangle(NaN,0,100,100),new Rectangle(0,Infinity,100,100),
        new Rectangle(0,0,Infinity,100),new Rectangle(0,0,100,NaN),new Rectangle(0,0,0,100)]){
        setup();show();mcVisibleArea.bounds=invalid;frame();gone();
        mcVisibleArea.bounds=new Rectangle(-400,-300,800,600);
    }
});
test("removed map coordinate container clears owned overlay on next frame",()=>{
    setup();show();mcHubMap.mcHubMapZoomContainer.mcHubMapContainer=null;frame();gone();
});
console.log(`${passed} route display checks passed; ${failed} failed. Native rendering not tested.`);
if(failed)process.exitCode=1;
'''

with tempfile.TemporaryDirectory(prefix="traveler-route-display-") as directory:
    path = Path(directory) / "route-display.cjs"
    path.write_text(preamble + "\n" + body + "\n" + tests)
    result = subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=30)
    print(result.stdout, end="")
    print(result.stderr, end="")
    raise SystemExit(result.returncode)
