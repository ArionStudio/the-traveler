package
{
    // Geometry/window model only. No navigation, tracking or native marker writes.
    public class TravelerMinimapRoute
    {
        private var generation:int = 0;
        private var worldName:String = "";
        private var token:int = 0;
        private var serial:int = 0;
        private var legs:Array = null;
        private var limit:int = 5;
        private var scope:String = "";

        public function TravelerMinimapRoute() { super(); }

        private function integer(v:Object, lo:Number, hi:Number):Boolean
        { return typeof v == "number" && isFinite(v) && Math.floor(v) == v && v >= lo && v <= hi; }

        public function configure(g:int, world:String):void
        {
            serial++;legs=null;token=0;scope="";
            generation=g;worldName=world;
        }

        public function clear():void { serial++;legs=null;scope=""; }

        public function accept(data:Object):Boolean
        {
            var epoch:int=serial;
            if(!data || data is Array || typeof data!="object") return false;
            var incoming:Object=data.token;
            var gen:Object=data.generation;
            var world:Object=data.worldName;
            if(!integer(incoming,1,2147483647) || !integer(gen,1,2147483647) || typeof world!="string" || gen!=generation || world!=worldName || incoming<=token) return false;
            var version:Object=data.schemaVersion;
            var complete:Object=data.complete;
            var kind:Object=data.scope;
            var count:Object=data.lookahead;
            var rows:Object=data.legs;
            var copied:Array=[];
            var rowCount:int=rows is Array?rows.length:0;
            var sourcePoints:Array=[];var pointCounts:Array=[];
            var total:int=0;
            var valid:Boolean=version===1 && complete===true && (kind==="verified_local_corridor" || kind==="verified_itinerary_geometry") && integer(count,1,64) && rows is Array && rowCount>0 && rowCount<=64;
            if(valid) for(var i:int=0;i<rowCount;i++)
            {
                var row:Object=rows[i];
                if(!row || row is Array || typeof row!="object") {valid=false;break;}
                var id:Object=row.visitId;
                var content:Object=row.content;
                var done:Object=row.completed;
                var points:Object=row.points;
                var pointCount:int=points is Array?points.length:0;
                if(typeof id!="string" || id.length<1 || id.length>128 || typeof content!="boolean" || typeof done!="boolean" || !(points is Array) || pointCount<2 || pointCount>64) {valid=false;break;}
                var out:Array=[];
                total+=pointCount;
                if(total>256) {valid=false;break;}
                for(var j:int=0;j<pointCount;j++)
                {
                    var p:Object=points[j];
                    if(!p || p is Array || typeof p!="object") {valid=false;break;}
                    var x:Object=p.x;var y:Object=p.y;var z:Object=p.z;
                    if(typeof x!="number" || typeof y!="number" || typeof z!="number" || !isFinite(x) || !isFinite(y) || !isFinite(z) || Math.abs(x)>1000000 || Math.abs(y)>1000000 || Math.abs(z)>1000000) {valid=false;break;}
                    out.push({x:x,y:y,z:z});
                }
                if(!valid) break;
                sourcePoints.push(points);pointCounts.push(pointCount);
                copied.push({visitId:id,content:content,completed:done,points:out});
            }
            // Supplied point getters may mutate this or an earlier input array.
            // Iterate only captured bounds and validate every size after all reads.
            if(valid && rows.length!=rowCount) valid=false;
            if(valid) for(var k:int=0;k<sourcePoints.length;k++) if(sourcePoints[k].length!=pointCounts[k]) {valid=false;break;}
            // Native corridor diagnostics have no verified content-visit identity.
            if(valid && kind==="verified_local_corridor" && (copied.length!=1 || copied[0].content || copied[0].completed)) valid=false;
            if(serial!=epoch || generation!=gen || worldName!=world || token>=incoming) return false;
            serial++;token=int(incoming);legs=valid?copied:null;scope=valid?String(kind):"";
            if(valid) limit=int(count);
            return valid;
        }

        public function window(countOverride:int=0):Array
        {
            var result:Array=[];
            if(legs==null) return result;
            if(scope==="verified_local_corridor") return copyLegs(legs);
            var visits:Array=[];
            var waiting:Array=[];
            for(var i:int=0;i<legs.length;i++)
            {
                var row:Object=legs[i];
                if(row.completed) continue;
                if(!row.content) {waiting.push(row);continue;}
                var known:Boolean=visits.indexOf(row.visitId)>=0;
                var effective:int=countOverride>=1 && countOverride<=64?countOverride:limit;
                if(!known && visits.length>=effective) break;
                if(!known) visits.push(row.visitId);
                for(var j:int=0;j<waiting.length;j++) if(waiting[j].visitId==row.visitId) result.push(waiting[j]);
                waiting=[];result.push(row);
            }
            // Unmatched transport toward a visit outside the window is excluded.
            return copyLegs(result);
        }

        private function copyLegs(rows:Array):Array
        {
            var result:Array=[];
            for(var i:int=0;i<rows.length;i++)
            {
                var row:Object=rows[i];var points:Array=[];
                for(var j:int=0;j<row.points.length;j++) {var p:Object=row.points[j];points.push({x:p.x,y:p.y,z:p.z});}
                result.push({visitId:row.visitId,content:row.content,completed:row.completed,points:points});
            }
            return result;
        }

        // Exact line/circle clipping in final viewport coordinates. The native
        // artwork mask is applied as well; no offscreen direction marker is added.
        public function clip(ax:Number,ay:Number,bx:Number,by:Number,cx:Number,cy:Number,r:Number):Array
        {
            if(!isFinite(ax)||!isFinite(ay)||!isFinite(bx)||!isFinite(by)||!isFinite(cx)||!isFinite(cy)||!isFinite(r)||r<=0) return [];
            var dx:Number=bx-ax;var dy:Number=by-ay;
            var ox:Number=ax-cx;var oy:Number=ay-cy;
            var a:Number=dx*dx+dy*dy;var c:Number=ox*ox+oy*oy-r*r;
            if(a==0) return [];
            var b:Number=2*(ox*dx+oy*dy);var disc:Number=b*b-4*a*c;
            if(disc<0) return [];
            var lo:Number=Math.max(0,(-b-Math.sqrt(disc))/(2*a));
            var hi:Number=Math.min(1,(-b+Math.sqrt(disc))/(2*a));
            if(hi<=lo) return [];
            return [{x:ax+lo*dx,y:ay+lo*dy},{x:ax+hi*dx,y:ay+hi*dy}];
        }
    }
}
