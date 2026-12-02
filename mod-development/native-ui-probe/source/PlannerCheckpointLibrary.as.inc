        // Native list stack and native text input; no custom shortcut bindings.
        private var lbSerial:int=0;
        private var lbPending:Object=null;
        private var lbRead:int=0;
        private var lbHead:String="";
        private var lbRows:Array=[];
        private var lbDetached:Array=[];
        private var lbActive:Boolean=false;
        private var lbEntry:Object=null;
        private var lbDraft:Object=null;
        private var lbDetailView:Object=null;
        private var lbCancels:Array=[];
        private var lbRender:Object=null;
        private function lbText(key:String):String
        {
            var aliases:Object={runName:"plannerRunName",branchName:"plannerBranchName",title:"plannerCheckpointTitle",note:"plannerCheckpointNote",edit:"plannerMetadataEdit",clear:"plannerMetadataClear",apply:"runSettingsApply",back:"runSettingsCancel"};
            if(["reading","applying","unavailable","apply_failed","retry"].indexOf(key)>=0)return mgText(key);
            if(aliases.hasOwnProperty(key))return CommonUtils.getLocalization("the_traveler_planner_"+aliases[key]);
            return CommonUtils.getLocalization("the_traveler_library_"+key);
        }
        private function lbPlain(value:String):String
        {return value.split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;");}
        private function lbDiagnostic(stage:String,token:int,kind:String,count:int):void
        {trace("TRAVELER_LIBRARY_UI|stage="+stage+"|request="+token+"|kind="+kind+"|count="+count+"|durability_verified=false|byte_identity_verified=false");}
        private function lbNode(id:String,label:String,children:Array=null):Object
        {
            var node:Object=mgNode("library."+id,lbPlain(label),children);node.travelerLibrary=true;node.libraryRead=lbRead;node.libraryHead=lbHead;return node;
        }
        private function lbInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.library",[lbReceive]));
            addEventListener(Event.ENTER_FRAME,lbFrame,false,0,true);
        }
        private function lbTop():Object
        {
            if(previousContainers.length==0)return null;
            var top:Object=previousContainers[previousContainers.length-1];
            return top!=null && top.travelerLibrary===true?top:null;
        }
        private function lbCancel():void
        {
            teClose();
            var token:int=lbPending!=null?lbPending.token:lbRead;
            lbActive=false;lbPending=null;lbRead=0;lbHead="";lbRows=[];lbDetached=[];lbDraft=null;lbDetailView=null;lbRender=null;
            if(token>0 && lbCancels.length<8)lbCancels.push(token);
        }
        private function lbRequest(kind:String,field:String="",filename:String=""):Boolean
        {
            if(!lbActive || lbPending!=null || lbSerial==2147483647 || lbTop()==null)return false;
            if(kind!="read" && (lbRead<=0 || lbHead==""))return false;
            if((kind=="text" || kind=="apply") && lbDraft==null)return false;
            if(kind=="text" && !InputManager.getInstance().isGamepad())return lbKeyboard(field);
            var view:Object=lbTop();var read:int=lbRead;var head:String=lbHead;
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();
            if(lbSerial!=token || lbPending!=null || !lbActive || view!==lbTop() || started<0)return false;
            var draft:Object=lbDraft==null?null:lbCopy(lbDraft);
            lbPending={token:token,kind:kind,field:field,filename:filename,read:read,head:head,view:view,started:started,sent:false,draft:draft};
            if(kind=="read"){lbRead=0;lbHead="";lbRows=[];lbDetached=[];lbDraft=null;lbDetailView=null;}
            return true;
        }
        private function lbKeyboard(field:String):Boolean
        {
            if(teContext!=null || ["runName","branchName","title","note"].indexOf(field)<0)return false;
            var serial:int=lbSerial;var draft:Object=lbDraft;var view:Object=lbTop();var read:int=lbRead;var head:String=lbHead;
            var current:Function=function():Boolean {return lbActive && visible && lbSerial==serial && lbDraft===draft && lbTop()===view && lbRead==read && lbHead==head && lbPending==null;};
            var accept:Function=function(text:String):void {if(!current())return;draft[field]=text;lbRender={serial:serial,view:view,kind:"detail"};};
            var format:TextFormat=new TextFormat("$NormalFont",24,0xddd5c1);
            return teOpen(lbText(field),draft[field],field=="note"?2048:field=="title"?160:96,field=="note",format,accept,current,lbText("apply"),lbText("back"));
        }
        private function lbFrame(event:Event):void
        {
            var cancels:Array=lbCancels;lbCancels=[];
            for(var i:int=0;i<cancels.length;i++)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryCancel",[cancels[i]]));
            if(!lbActive)return;
            if(lbTop()==null || !visible){lbCancel();return;}
            var rendering:Object=lbRender;
            if(rendering!=null)
            {
                lbRender=null;
                if(rendering.serial!=lbSerial || rendering.view!==lbTop())return;
                if(rendering.kind=="detail")lbDetail();
                else
                {
                    lbHomeBoundary();
                    if(lbActive && lbSerial==rendering.serial && lbPending==null && lbTop()===lbEntry){lbRequest("read");lbMessage("reading");}
                }
                return;
            }
            var request:Object=lbPending;if(request==null)return;
            var now:int=getTimer();var top:Object=lbTop();
            if(lbPending!==request || !lbActive)return;
            if(top!==request.view || now<request.started || now-request.started>30000)
            {
                lbPending=null;lbRead=0;lbHead="";lbDraft=null;
                if(lbCancels.length<8)lbCancels.push(request.token);
                if(top===request.view)lbMessage("unavailable");return;
            }
            if(request.sent===true)return;
            request.sent=true;
            lbDiagnostic("dispatch",request.token,request.kind,lbRows.length);
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryRead",[request.token]));
            else if(request.kind=="text")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryEdit",[request.token,request.read,request.head,request.field,request.draft[request.field]]));
            else if(request.kind=="forget")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryForget",[request.token,request.read,request.head,request.filename,true]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryApply",[request.token,request.read,request.head,request.draft.index,lbPack(request.draft),request.draft.unassignConfirmed,request.draft.replaceConfirmed]));
        }
        private function lbMessage(key:String):void
        {
            var notice:Object=lbNode("notice",lbText(key));notice.inert=true;
            var retry:Object=lbNode("retry",lbText("retry"));retry.libraryAction="read";
            setListData(new DataProvider([notice,retry]));
        }
        private function lbCopy(row:Object):Object
        {
            return {index:row.index,filename:row.filename,saveType:row.saveType,slot:row.slot,displayName:row.displayName,associationAssigned:row.associationAssigned,metadataMismatch:row.metadataMismatch,runName:row.runName,branchName:row.branchName,title:row.title,note:row.note,unassignConfirmed:row.unassignConfirmed===true,replaceConfirmed:row.replaceConfirmed===true};
        }
        private function lbPack(row:Object):String
        {
            var fields:Array=[row.filename,row.saveType,String(row.slot),row.displayName,row.runName,row.branchName,row.title,row.note];var result:String="";
            for(var i:int=0;i<fields.length;i++)result+=String(fields[i].length)+":"+fields[i];return result;
        }
        private function lbSafeString(value:Object,maximum:int):Boolean
        {return typeof value=="string" && value.length<=maximum;}
        private function lbValidateRow(source:Object,index:int,detached:Boolean):Object
        {
            if(source==null)return null;
            var filename:Object=source.filename;var run:Object=source.runName;var branch:Object=source.branchName;var title:Object=source.title;var note:Object=source.note;
            if(!lbSafeString(filename,512) || filename.length==0 || !lbSafeString(run,96) || !lbSafeString(branch,96) || (run=="")!=(branch=="") || !lbSafeString(title,160) || !lbSafeString(note,2048))return null;
            if(detached)return {filename:filename,runName:run,branchName:branch,title:title,note:note};
            var ordinal:Object=source.index;var type:Object=source.saveType;var slot:Object=source.slot;var display:Object=source.displayName;var assigned:Object=source.associationAssigned;var mismatch:Object=source.metadataMismatch;
            if(ordinal!==index || !lbSafeString(type,32) || type.length==0 || !(slot is Number) || slot!=Math.floor(slot) || slot<-2147483648 || slot>2147483647 || !lbSafeString(display,512) || typeof assigned!="boolean" || typeof mismatch!="boolean" || assigned!==(run!="") || (mismatch===true && (run!="" || title!="" || note!="")))return null;
            return {index:index,filename:filename,saveType:type,slot:slot,displayName:display,associationAssigned:assigned,metadataMismatch:mismatch,runName:run,branchName:branch,title:title,note:note,unassignConfirmed:false,replaceConfirmed:false};
        }
        private function lbReceive(data:Object):void
        {
            var request:Object=lbPending;
            if(!lbActive || request==null || request.sent!==true || request.view!==lbTop() || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;
            var durable:Object=data.durabilityVerified;var bytes:Object=data.byteIdentityVerified;var history:Object=data.historyAvailable;var reason:Object=data.reason;
            if(schema!==1 || token!==request.token || kind!==request.kind || typeof success!="boolean" || typeof applied!="boolean" || durable!==false || bytes!==false || history!==false || !lbSafeString(reason,128))return;
            if(request.kind!="read")
            {
                var prior:Object=data.readRequestId;if(prior!==request.read)return;
            }
            if(request.kind=="text")
            {
                var textHead:Object=data.head;var field:Object=data.field;var text:Object=data.text;var maximum:int=field=="note"?2048:field=="title"?160:96;
                if(textHead!==request.head || field!==request.field || !lbSafeString(text,maximum) || applied!==false)return;
                if(lbPending!==request || !lbActive || request.view!==lbTop())return;
                lbPending=null;
                if(success===true && lbDraft!=null)lbDraft[field]=text;
                else if(reason!="input_cancelled"){lbRead=0;lbHead="";lbDraft=null;lbMessage("unavailable");return;}
                lbDiagnostic(success===true?"accepted":"rejected",request.token,"text",lbRows.length);lbRender={kind:"detail",serial:lbSerial,view:request.view};return;
            }
            if(request.kind!="read")
            {
                if(lbPending!==request || !lbActive || request.view!==lbTop())return;
                lbPending=null;lbRead=0;lbHead="";lbDraft=null;
                // A failed/uncertain mutation needs an explicit fresh read. It
                // never replays the write or restores an old draft silently.
                if(success!==true || applied!==true){lbDiagnostic("uncertain",request.token,request.kind,0);lbMessage("apply_failed");return;}
                lbDiagnostic("accepted",request.token,request.kind,0);
                lbRender={kind:"reread",serial:lbSerial,view:request.view};return;
            }
            if(applied!==false)return;
            if(success!==true)
            {
                if(lbPending!==request || !lbActive || request.view!==lbTop())return;
                lbPending=null;lbRead=0;lbHead="";lbDiagnostic("rejected",request.token,"read",0);lbMessage("unavailable");return;
            }
            var head:Object=data.head;var revision:Object=data.revision;var supplied:Object=data.rows;var detached:Object=data.detached;
            if(!lbSafeString(head,40) || !/^1:[01]:(0|[1-9][0-9]*):(0|[1-9][0-9]*)$/.test(head) || !(revision is Number) || revision!=Math.floor(revision) || revision<0 || revision>2147483647 || String(head.split(":")[2])!==String(revision) || Number(head.split(":")[3])>64 || !(supplied is Array) || supplied.length>512 || !(detached is Array) || detached.length>64)return;
            var rows:Array=[];var lost:Array=[];var seen:Object={};var length:int=supplied.length;var lostLength:int=detached.length;var total:int=0;
            for(var i:int=0;i<length;i++)
            {
                var row:Object=lbValidateRow(supplied[i],i,false);if(row==null || seen["$"+row.filename])return;
                seen["$"+row.filename]=true;total+=row.filename.length+row.displayName.length+row.runName.length+row.branchName.length+row.title.length+row.note.length;if(total>262144)return;rows.push(row);
            }
            seen={};
            for(i=0;i<lostLength;i++)
            {
                row=lbValidateRow(detached[i],i,true);if(row==null || seen["$"+row.filename])return;seen["$"+row.filename]=true;
                total+=row.filename.length+row.runName.length+row.branchName.length+row.title.length+row.note.length;if(total>262144)return;lost.push(row);
            }
            if(supplied.length!=length || detached.length!=lostLength || lbPending!==request || !lbActive || request.view!==lbTop())return;
            lbRows=rows;lbDetached=lost;lbRead=request.token;lbHead=head;lbPending=null;lbDiagnostic("accepted",request.token,"read",rows.length);lbHome();
        }
        private function lbHomeBoundary():void
        {var serial:int=lbSerial;for(var depth:int=0;depth<16 && lbTop()!=null && lbTop()!==lbEntry;depth++){handleNavigateBack();if(!lbActive || lbSerial!=serial || lbPending!=null)return;}}
        private function lbHome():void
        {
            var result:Array=[];var groups:Array=[];var unassigned:Array=[];
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];var node:Object=lbNode("save."+i,row.title!=""?row.title:row.displayName!=""?row.displayName:row.filename);node.libraryRow=row;
                if(!row.associationAssigned){unassigned.push(node);continue;}
                var run:Object=null;
                for(var j:int=0;j<groups.length;j++)if(groups[j].runName===row.runName)run=groups[j];
                if(run==null){run=lbNode("run."+groups.length,row.runName,[]);run.runName=row.runName;groups.push(run);}
                var branch:Object=null;
                for(j=0;j<run.subElements.length;j++)if(run.subElements[j].branchName===row.branchName)branch=run.subElements[j];
                if(branch==null){branch=lbNode("branch."+run.subElements.length,row.branchName,[]);branch.branchName=row.branchName;run.subElements.push(branch);}
                branch.subElements.push(node);
            }
            result=groups.concat();result.push(lbNode("unassigned",lbText("unassigned"),unassigned));
            if(lbDetached.length>0)
            {
                var lost:Array=[];
                for(i=0;i<lbDetached.length;i++){var old:Object=lbDetached[i];node=lbNode("detached."+i,old.title!=""?old.title:old.filename);node.libraryDetached=old;lost.push(node);}
                result.push(lbNode("detached",lbText("detached"),lost));
            }
            if(lbRows.length==0){node=lbNode("empty",lbText("empty"));node.inert=true;result.push(node);}
            node=lbNode("grouping",lbText("explicit_grouping"));node.inert=true;result.push(node);
            var load:Object=lbNativeLoadEntry();if(load!=null){node=lbNode("load",lbText("open_load"));node.libraryLoad=load;result.push(node);}
            setListData(new DataProvider(result));
        }
        private function lbNativeLoadEntry():Object
        {
            if(rootData==null)return null;
            var count:int=rootData.length;if(count>512)return null;
            for(var i:int=0;i<count;i++)if(rootData[i]!=null && rootData[i].type==IGMActionType_Load)return rootData[i];return null;
        }
        private function lbDetail():void
        {
            if(lbDraft==null || lbDetailView==null)return;
            var serial:int=lbSerial;var draft:Object=lbDraft;
            for(var depth:int=0;depth<16 && lbTop()!=null && lbTop()!==lbDetailView;depth++){handleNavigateBack();if(!lbActive || lbSerial!=serial || lbDraft!==draft || lbPending!=null)return;}
            if(lbTop()!==lbDetailView)return;
            var result:Array=[];var fields:Array=["runName","branchName","title","note"];
            for(var i:int=0;i<fields.length;i++)
            {
                var field:String=fields[i];var value:String=lbDraft[field];var children:Array=[];
                if(field=="note")for(var j:int=0;j<value.length;j+=120){var part:Object=lbNode("note."+j,value.substr(j,120));part.inert=true;children.push(part);}
                var edit:Object=lbNode("edit."+field,lbText("edit"));edit.libraryAction="text";edit.libraryField=field;children.push(edit);
                var clear:Object=lbNode("clear."+field,lbText("clear"));clear.libraryAction="clear";clear.libraryField=field;children.push(clear);
                result.push(lbNode("field."+field,lbText(field)+": "+(value.length>80?value.substr(0,80)+"…":value),children));
            }
            var apply:Object=lbNode("apply",lbText("apply"));apply.libraryAction="apply";result.push(apply);
            if(lbDraft.metadataMismatch && !lbDraft.replaceConfirmed){var replace:Object=lbNode("replace",lbText("confirm_replace"));replace.libraryAction="confirm_replace";result.push(replace);}
            var forget:Object=lbNode("forget",lbText("forget"));var confirm:Object=lbNode("confirm_forget",lbText("confirm_forget"));confirm.libraryAction="forget";confirm.libraryFilename=lbDraft.filename;forget.subElements=[confirm];result.push(forget);
            var message:Object=lbNode("history",lbText("history_unavailable"));message.inert=true;result.push(message);
            setListData(new DataProvider(result));
        }
        private function lbSelect(data:Object):Boolean
        {
            if(data==null || data.travelerLibrary!==true)return false;
            if(data.inert===true || lbPending!=null)return true;
            if(data!==lbEntry && data.libraryAction!=="read" && (data.libraryRead!==lbRead || data.libraryHead!==lbHead))return true;
            if(data===lbEntry)
            {storeCurrentMenuState(data,false);lbActive=true;lbRequest("read");lbMessage("reading");}
            else if(data.libraryRow!=null)
            {if(lbRead<=0 || lbRows[data.libraryRow.index]!==data.libraryRow)return true;lbDraft=lbCopy(data.libraryRow);storeCurrentMenuState(data,false);lbDetailView=data;lbDetail();}
            else if(data.libraryDetached!=null)
            {
                var old:Object=data.libraryDetached;if(lbDetached.indexOf(old)<0 || lbRead<=0)return true;var rows:Array=[];
                var note:Object=lbNode("lost.note",old.note);note.inert=true;rows.push(note);
                var confirm:Object=lbNode("lost.forget",lbText("confirm_forget"));confirm.libraryAction="forget";confirm.libraryFilename=old.filename;rows.push(confirm);
                storeCurrentMenuState(data,false);setListData(new DataProvider(rows));
            }
            else if(data.libraryLoad!=null)
            {var load:Object=data.libraryLoad;lbCancel();mgCancel();handleEntrySelected(load);}
            else if(data.libraryAction=="read")
            {lbHomeBoundary();lbRequest("read");lbMessage("reading");}
            else if(data.libraryAction=="text")
            {if(lbRequest("text",data.libraryField) && lbPending!=null)lbMessage("editing");}
            else if(data.libraryAction=="clear")
            {if(lbRead>0 && lbDraft!=null && ["runName","branchName","title","note"].indexOf(data.libraryField)>=0){lbDraft[data.libraryField]="";lbDetail();}}
            else if(data.libraryAction=="confirm_replace")
            {if(lbDraft!=null && lbRead>0){lbDraft.replaceConfirmed=true;lbDetail();}}
            else if(data.libraryAction=="confirm_unassign")
            {if(lbDraft!=null && lbRead>0){lbDraft.unassignConfirmed=true;if(lbRequest("apply"))lbMessage("applying");}}
            else if(data.libraryAction=="apply")
            {
                if(lbDraft==null || lbRead<=0 || lbDraft.saveType=="native_unknown" || (lbDraft.runName=="")!=(lbDraft.branchName==""))return true;
                if(lbDraft.metadataMismatch && !lbDraft.replaceConfirmed)return true;
                if(lbDraft.associationAssigned && lbDraft.runName=="" && !lbDraft.unassignConfirmed)
                {var accept:Object=lbNode("confirm_unassign",lbText("confirm_unassign"));accept.libraryAction="confirm_unassign";setListData(new DataProvider([accept]));}
                else if(lbRequest("apply"))lbMessage("applying");
            }
            else if(data.libraryAction=="forget")
            {if(lbRequest("forget","",data.libraryFilename))lbMessage("applying");}
            else {storeCurrentMenuState(data,false);setListData(new DataProvider(data.subElements));}
            return true;
        }
