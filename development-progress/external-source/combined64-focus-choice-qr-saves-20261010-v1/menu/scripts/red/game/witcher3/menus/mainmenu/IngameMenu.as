package red.game.witcher3.menus.mainmenu
{
   import com.gskinner.motion.GTweener;
   import com.gskinner.motion.easing.Exponential;
   import flash.display.DisplayObject;
   import flash.display.MovieClip;
   import scaleform.clik.managers.InputDelegate;
   import flash.desktop.ClipboardFormats;
   import flash.desktop.Clipboard;
   import flash.events.KeyboardEvent;
   import flash.events.TextEvent;
   import flash.display.Sprite;
   import flash.events.Event;
   import flash.utils.getTimer;
   import flash.events.GestureEvent;
   import flash.events.MouseEvent;
   import flash.events.TimerEvent;
   import flash.text.TextField;
   import flash.text.TextFormat;
   import flash.text.TextFormatAlign;
   import flash.utils.Timer;
   import red.core.CoreComponent;
   import red.core.CoreMenu;
   import red.core.constants.KeyCode;
   import red.core.events.GameEvent;
   import red.core.events.GestureEventEx;
   import red.game.witcher3.constants.AspectRatio;
   import red.game.witcher3.constants.EInputDeviceType;
   import red.game.witcher3.constants.PlatformType;
   import red.game.witcher3.controls.BaseListItem;
   import red.game.witcher3.controls.ConditionalCloseButton;
   import red.game.witcher3.controls.InputFeedbackButton;
   import red.game.witcher3.controls.W3Background;
   import red.game.witcher3.controls.W3TextArea;
   import red.game.witcher3.controls.W3UILoader;
   import red.game.witcher3.managers.InputManager;
   import red.game.witcher3.menus.common_menu.ModuleInputFeedback;
   import red.game.witcher3.menus.modmenu.ModImageLoadHandler;
   import red.game.witcher3.menus.overlay.CheckboxListPopup;
   import red.game.witcher3.menus.overlay.ModVerificationPopup;
   import red.game.witcher3.menus.overlay.W3LicenseAgreementPopup;
   import red.game.witcher3.modules.SimpleListModule;
   import red.game.witcher3.utils.CommonUtils;
   import scaleform.clik.constants.InputValue;
   import scaleform.clik.constants.NavigationCode;
   import scaleform.clik.data.DataProvider;
   import scaleform.clik.events.ButtonEvent;
   import scaleform.clik.events.InputEvent;
   import scaleform.clik.events.ListEvent;
   import scaleform.clik.ui.InputDetails;
   import scaleform.gfx.MouseEventEx;
   
   [SWF(width="1920", height="1080", backgroundColor="#63769c", frameRate="30")]
   public class IngameMenu extends CoreMenu
   {
      
              // Native menu lists supply rendering, mouse, controller and keyboard input.
        // No reserved hotkey or load action is introduced by this section.
        private var mgSerial:int=0;
        private var mgRead:int=0;
        private var mgPending:Object=null;
        private var mgRows:Array=[];
        private var mgEntry:Object=null;
        private var mgActive:Boolean=false;
        private function mgText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_management_"+key);}
        private function mgNode(id:String,label:String,children:Array=null):Object
        {return {id:"traveler.management."+id,label:label,listTitle:label,type:IGMActionType_MenuHolder,tag:0,subElements:children==null?[]:children,travelerManagement:true};}
        private function mgInit():void
        {nsInit();boInit();
            lbInit();
            psInit();
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.management",[mgReceive]));
            addEventListener(Event.ENTER_FRAME,mgFrame,false,0,true);
        }
        private function mgAppend(nativeEntries:Array):Array
        {
            mgCancel();
            if(nativeEntries==null)return nativeEntries;
            var rows:Array=nativeEntries.concat();
            // Reject a duplicate/foreign-owned ID rather than replacing any row.
            for(var i:int=0;i<rows.length;i++)if(rows[i]!=null && rows[i].id=="traveler.management.home")return rows;
            mgEntry=mgNode("home",CommonUtils.getLocalization("the_traveler_planner_planner"));
            rows.push(mgEntry);boQueryWanted=true;return rows;
        }
        private function mgCancel():void
        {nsClose();boCancel();
            lbCancel();
            psCancel();
            var token:int=mgPending!=null?mgPending.token:mgRead;
            mgActive=false;mgPending=null;mgRead=0;mgRows=[];
            if(token>0)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementCancel",[token]));
        }
        private function mgRequest(kind:String,key:String="",value:String=""):void
        {
            if(mgPending!=null || mgSerial==2147483647)return;
            mgSerial++;
            var token:int=mgSerial;var started:int=getTimer();
            if(mgSerial!=token || mgPending!=null || started<0)return;
            mgPending={token:token,kind:kind,key:key,value:value,read:mgRead,view:mgTop(),started:started,sent:false};
        }
        private function mgTop():Object
        {
            if(previousContainers.length==0)return null;
            var top:Object=previousContainers[previousContainers.length-1];
            return top!=null && top.travelerManagement===true?top:null;
        }
        private function mgFrame(event:Event):void
        {
            if(!mgActive)return;
            if(mgTop()==null || !visible){mgCancel();return;}
            var request:Object=mgPending;
            if(request==null)return;
            var now:int=getTimer();
            if(mgPending!==request || !mgActive)return;
            if(request.view!==mgTop() || now<request.started || now-request.started>5000)
            {
                mgPending=null;mgRead=0;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementCancel",[request.token]));
                if(mgPending==null && mgActive && request.view===mgTop())mgShowMessage("unavailable");
                return;
            }
            if(request.sent===true)return;
            request.sent=true;
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementRead",[request.token]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerManagementApply",[request.token,request.read,request.key,request.value]));
        }
        private function mgShowMessage(key:String):void
        {
            var row:Object=mgNode("message",mgText(key));row.unavailable=true;
            var rows:Array=[row];
            if(key=="unavailable" || key=="apply_failed")
            {var retry:Object=mgNode("retry",mgText("retry"));retry.retry=true;rows.push(retry);}
            setListData(new DataProvider(rows));
        }
        private function mgOptions(key:String):Array
        {
            if(key=="route_detail_view")return ["automatic","overview","detailed"];
            if(key=="spoiler_knowledge_basis")return ["checkpoint","checkpoint_and_selected_archives"];
            if(key=="minimap_lookahead_visits")return ["1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"];
            if(["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","spoiler_protection_enabled"].indexOf(key)>=0)return ["false","true"];
            return [];
        }
        private function mgValue(key:String,value:String):String
        {return key=="minimap_lookahead_visits"?value:mgText("value_"+value);}
        private function mgSettings():Array
        {
            var result:Array=[];
            for(var i:int=0;i<mgRows.length;i++)
            {
                var source:Object=mgRows[i];var options:Array=mgOptions(source.key);
                if(options.length==0)continue;
                var choices:Array=[];
                for(var j:int=0;j<options.length;j++)
                {
                    var choice:Object=mgNode("set."+source.key+"."+options[j],(options[j]==source.value?"✓ ":"")+mgValue(source.key,options[j]));
                    choice.key=source.key;choice.value=options[j];choice.apply=true;choices.push(choice);
                }
                result.push(mgNode("field."+source.key,mgText(source.key)+": "+mgValue(source.key,source.value),choices));
            }
            return result;
        }
        private function mgHome():void
        {
            lbEntry=lbNode("home",lbText("library"));
            var unavailable:Object=lbEntry;
            var settings:Object=mgNode("shared",mgText("shared_settings"),mgSettings());
            psEntry=psNode("home",psText("title"));
            mgEntry.subElements=[settings,unavailable,psEntry];
            setListData(new DataProvider(mgEntry.subElements));
        }
        private function mgReceive(data:Object):void
        {
            var request:Object=mgPending;
            if(!mgActive || mgTop()==null || request==null || request.view!==mgTop() || request.sent!==true || data==null)return;
            // Read foreign envelope properties once, then recheck owned state.
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;
            var kind:Object=data.kind;var success:Object=data.success;
            if(schema!==1 || token!==request.token)return;
            if(request.kind=="apply")
            {
                var prior:Object=data.readRequestId;var key:Object=data.key;var durable:Object=data.durabilityVerified;
                if(kind!=="apply_shared_preference" || prior!==request.read || key!==request.key || typeof success!="boolean" || durable!==false)return;
                if(mgPending!==request || !mgActive || request.view!==mgTop())return;
                mgPending=null;mgRead=0;
                if(success!==true){mgShowMessage("apply_failed");return;}
                while(mgTop()!=null && mgTop()!==mgEntry)handleNavigateBack();
                if(!mgActive || mgPending!=null || mgTop()!==mgEntry)return;
                mgRequest("read");mgShowMessage("reading");return;
            }
            var archives:Object=data.archiveAvailable;var supplied:Object=data.rows;
            if(kind!=="shared_preferences" || success!==true || archives!==false || !(supplied is Array) || supplied.length!=11)return;
            var rows:Array=[];var seen:Object={};
            for(var i:int=0;i<11;i++)
            {
                var row:Object=supplied[i];
                if(row==null)return;
                var field:Object=row.key;var value:Object=row.value;var stored:Object=row.stored;
                if(typeof field!="string" || seen[field] || typeof value!="string" || typeof stored!="string" || value.length>128 || stored.length>128)return;
                if(mgOptions(field).indexOf(value)<0 && field!="world_route_mode")return;
                seen[field]=true;rows.push({key:field,value:value,stored:stored});
            }
            if(supplied.length!=11 || mgPending!==request || !mgActive || request.view!==mgTop())return;
            mgRows=rows;mgRead=request.token;mgPending=null;mgHome();
        }
        private function mgSelect(data:Object):Boolean
        {
            if(data==null || data.travelerManagement!==true)return false;
            if(data.unavailable===true || mgPending!=null)return true;
            if(data===mgEntry)
            {
                storeCurrentMenuState(data,false);mgActive=true;mgRequest("read");mgShowMessage("reading");
            }
            else if(data.retry===true)
            {
                while(mgTop()!=null && mgTop()!==mgEntry)handleNavigateBack();
                mgRequest("read");mgShowMessage("reading");
            }
            else if(data.apply===true)
            {
                if(mgRead<=0 || mgOptions(data.key).indexOf(data.value)<0)return true;
                mgRequest("apply",data.key,data.value);mgShowMessage("applying");
            }
            else
            {
                storeCurrentMenuState(data,false);setListData(new DataProvider(data.subElements));
            }
            mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
            mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
            return true;
        }

        // Native list stack and native text input; no custom shortcut bindings.
        private var lbRunFilter:String="";
        private var lbBranchFilter:String="";
        private var lbLoaded:Object=null;
        private var lbPlans:Array=[];
        private var lbPlansAvailable:Boolean=false;
        private var lbPlanHead:String="";
        private var lbScopeLoad:int=0;
        private var lbScopeUser:Boolean=false;
        private var lbSerial:int=0;
        private var rcRead:int=0;
        private var rcSnapshot:Object=null;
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
            if(["rename_group","create_run","create_branch","move_group","all_saves","legacy_group","group_action"].indexOf(key)>=0)return CommonUtils.getLocalization("the_traveler_groups_"+key);
            if(aliases.hasOwnProperty(key))return CommonUtils.getLocalization("the_traveler_planner_"+aliases[key]);
            return CommonUtils.getLocalization("the_traveler_library_"+key);
        }
        private function lbPlain(value:String):String
        {return value.split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;");}
        private function lbDiagnostic(stage:String,token:int,kind:String,count:int):void
        {trace("TRAVELER_LIBRARY_UI|stage="+stage+"|request="+token+"|kind="+kind+"|count="+count+"|durability_verified=false|byte_identity_verified=false");}
        private var lhPanel:Sprite;
        private var lhField:TextField;
        private var lhView:Object=null;
        private var lhBody:String="";
        private function lhText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_library_readability_"+key);}
        private function lhFit(raw:String):String
        {
            if(raw.length>4096)raw=raw.substr(0,4096);
            var text:String=raw.split("\r").join(" ").split("\n").join(" ").split("\t").join(" ");
            var meter:TextField=new TextField();var width:Number=300;
            meter.defaultTextFormat=new TextFormat("$NormalFont",24,0xddd5c1);
            if(menuListModule!=null && menuListModule.mcList!=null)
            {
                var renderers:Array=menuListModule.mcList.getRenderers();
                if(renderers!=null && renderers.length>0 && renderers[0]!=null)
                {
                    var field:TextField=renderers[0].textField as TextField;
                    if(field!=null && isFinite(field.width) && field.width>=120 && field.width<=700)
                    {width=field.width-8;meter.defaultTextFormat=field.defaultTextFormat;meter.embedFonts=field.embedFonts;}
                }
            }
            meter.text=CommonUtils.toUpperCaseSafe(text);
            if(meter.textWidth<=width)return text;
            var low:int=0;var high:int=text.length;
            while(low<high)
            {
                var middle:int=Math.ceil((low+high)/2);
                meter.text=CommonUtils.toUpperCaseSafe(text.substr(0,middle)+"…");
                if(meter.textWidth<=width)low=middle;else high=middle-1;
            }
            if(low>0 && text.charCodeAt(low-1)>=55296 && text.charCodeAt(low-1)<=56319)low--;
            return text.substr(0,low)+"…";
        }
        private function lhHelp(id:String,title:String,body:String):Object
        {
            var read:int=lbRead;var head:String=lbHead;
            var node:Object=mgNode("traveler.library.help."+id,lbPlain(lhFit(title)));
            node.travelerLibrary=true;node.libraryRead=read;node.libraryHead=head;
            node.libraryAction="help";node.libraryFullLabel=body;return node;
        }
        private function lhClose():void
        {
            var panel:Sprite=lhPanel;lhPanel=null;lhField=null;lhView=null;lhBody="";
            if(panel!=null && panel.parent!=null)panel.parent.removeChild(panel);
        }
        private function lhOpen(data:Object):Boolean
        {
            var serial:int=lbSerial;var read:int=lbRead;var head:String=lbHead;var view:Object=lbTop();
            if(data==null || view==null || read<=0 || !lbActive || lbPending!=null || teContext!=null)return false;
            var body:Object=data.libraryFullLabel;var ownRead:Object=data.libraryRead;var ownHead:Object=data.libraryHead;
            var current:Object=lbTop();
            if(typeof body!="string" || body.length==0 || body.length>4096 || ownRead!==read || ownHead!==head || current!==view || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null)return false;
            storeCurrentMenuState(data,false);current=lbTop();
            if(current!==data || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null)return false;
            lhClose();current=lbTop();
            if(current!==data || lhView!=null || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null)return false;
            lhView=data;lhBody=String(body);
            var earlier:Object=lhHelp("up",lhText("scroll_up")," ");earlier.libraryAction="help_scroll";earlier.libraryScroll=-1;earlier.libraryHelpView=data;
            var later:Object=lhHelp("down",lhText("scroll_down")," ");later.libraryAction="help_scroll";later.libraryScroll=1;later.libraryHelpView=data;
            var back:Object=lhHelp("back",lbText("back")," ");back.libraryAction="help_back";back.libraryHelpView=data;
            current=lbTop();
            if(current!==data || lhView!==data || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null)return false;
            setListData(new DataProvider([earlier,later,back]));return true;
        }
        private function lhBack(data:Object):void
        {
            var serial:int=lbSerial;var read:int=lbRead;var head:String=lbHead;var view:Object=lhView;
            var wanted:Object=data.libraryHelpView;var current:Object=lbTop();
            if(view==null || wanted!==view || current!==view || lhView!==view || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null)return;
            lhClose();current=lbTop();
            if(current!==view || lhView!=null || lbSerial!==serial || lbRead!==read || lbHead!==head || !lbActive || lbPending!=null)return;
            handleNavigateBack();
        }
        private function lhScroll(delta:int):void
        {
            var field:TextField=lhField;var view:Object=lhView;
            if(field==null || view==null)return;
            var current:Object=lbTop();
            if(current!==view || lhView!==view || lhField!==field || lbPending!=null || !lbActive)return;
            field.scrollV=Math.max(1,Math.min(field.maxScrollV,field.scrollV+delta*3));
        }
        private function lhWheel(event:MouseEvent):void
        {event.stopImmediatePropagation();lhScroll(event.delta>0?-1:1);}
        private function lhFrame():void
        {
            var view:Object=lhView;var serial:int=lbSerial;
            if(view==null)return;
            var current:Object=lbTop();
            if(current!==view || !lbActive || !visible || lbPending!=null || teContext!=null){lhClose();return;}
            if(lhPanel!=null)return;
            var panel:Sprite=new Sprite();panel.graphics.beginFill(0x080706,0.97);panel.graphics.drawRect(0,0,720,420);panel.graphics.endFill();
            panel.graphics.lineStyle(1,0x9c8457);panel.graphics.drawRect(0,0,720,420);
            var field:TextField=new TextField();field.defaultTextFormat=new TextFormat("$NormalFont",24,0xddd5c1);
            field.multiline=field.wordWrap=true;field.selectable=false;field.type="dynamic";
            field.x=24;field.y=24;field.width=672;field.height=372;field.text=lhBody;
            field.addEventListener(MouseEvent.MOUSE_WHEEL,lhWheel,false,0,true);panel.addChild(field);
            current=lbTop();
            if(current!==view || lhView!==view || lbSerial!==serial || !lbActive || !visible || lbPending!=null || teContext!=null)return;
            lhPanel=panel;lhField=field;panel.x=600;panel.y=230;addChild(panel);
        }

        private function lbNode(id:String,label:String,children:Array=null):Object
        {
            var titles:Object={grouping:"about_groups", "plan.scope":"about_plans", "run_copy.scope":"about_settings", "branch.confirm.help":"about_action", "run_copy.confirm.help":"about_action", "run_copy.capture.help":"about_action", history:"about_groups"};
            var display:String=titles.hasOwnProperty(id)?lhText(titles[id]):label;
            var node:Object=mgNode("library."+id,lbPlain(lhFit(display)),children);node.libraryFullLabel=label;
            if(titles.hasOwnProperty(id))node.libraryAction="help";
            else if(children!=null && (children.length==0 || children[0].libraryAction!=="help") && lhFit(label)!==label)children.unshift(lhHelp(id,lhText("full_text"),label));node.travelerLibrary=true;node.libraryRead=lbRead;node.libraryHead=lbHead;return node;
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
        // Keyboard editing stays inside Scaleform. Virtual keyboard remains a
        // separate controller path. No game key is rebound outside this modal.
        private var teContext:Object=null;
        private var tePanel:Sprite;
        private var teField:TextField;
        private var teStage:Object;
        private var teFocus:Object;
        private var teResult:Object=null;
        private var teHeld:Object={};
        private var teZone:int=0;
        private var teButtons:Array=[];
        private var teSerial:int=0;
        private var teDelegate:Object;
        private var teChar:uint=0;
        private var teRegistered:Boolean=false;
        private function teOpen(title:String,value:String,maximum:int,multiline:Boolean,format:TextFormat,accept:Function,current:Function,applyLabel:String,cancelLabel:String):Boolean
        {
            if(teContext!=null || stage==null || value.length>maximum || maximum<1 || maximum>2048 || !current() || teSerial==2147483647) return false;
            teDelegate=InputDelegate.getInstance();if(teDelegate.modalInputHandler!=null)return false;
            teSerial++;
            teContext={maximum:maximum,multiline:multiline,accept:accept,current:current,token:teSerial,started:getTimer(),sent:false,ready:false,rejected:0,ignoredHold:false};
            teResult=null;teHeld={};teZone=0;teButtons=[];teStage=stage;teFocus=stage.focus;
            tePanel=new Sprite();tePanel.graphics.beginFill(0,0.35);tePanel.graphics.drawRect(-600,-270,1920,1080);tePanel.graphics.endFill();
            tePanel.graphics.beginFill(0x080706,0.98);tePanel.graphics.drawRect(0,0,720,360);tePanel.graphics.endFill();
            tePanel.graphics.lineStyle(1,0x9c8457);tePanel.graphics.drawRect(0,0,720,360);
            addChild(tePanel);tePanel.x=600;tePanel.y=270;
            var heading:TextField=new TextField();heading.defaultTextFormat=format;heading.text=title;heading.x=24;heading.y=20;heading.width=672;heading.height=45;heading.selectable=false;tePanel.addChild(heading);
            teField=new TextField();teField.defaultTextFormat=format;teField.type="input";teField.selectable=true;teField.restrict=null;teField.maxChars=0;
            teField.multiline=multiline;teField.wordWrap=multiline;teField.background=true;teField.backgroundColor=0x171510;teField.border=true;teField.borderColor=0x9c8457;
            teField.x=24;teField.y=80;teField.width=672;teField.height=multiline?200:48;teField.text=value;tePanel.addChild(teField);
            teField.addEventListener(TextEvent.TEXT_INPUT,teText,false,int.MAX_VALUE,true);
            teButton(applyLabel,24,true,format);teButton(cancelLabel,380,false,format);
            teStage.addEventListener(InputEvent.INPUT,teInput,true,int.MAX_VALUE,true);
            teStage.addEventListener(InputEvent.INPUT,teInput,false,int.MAX_VALUE,true);
            teStage.addEventListener(KeyboardEvent.KEY_DOWN,teKeyboard,true,int.MAX_VALUE,true);
            teStage.addEventListener(KeyboardEvent.KEY_UP,teKeyboard,true,int.MAX_VALUE,true);
            teDelegate.modalInputHandler=teInput;
            teDelegate.addEventListener(InputEvent.INPUT,teInput,false,int.MAX_VALUE,true);
            if(!teRegistered){teRegistered=true;dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.text.scope",[teScope]));}
            addEventListener(Event.ENTER_FRAME,teFrame,false,int.MAX_VALUE,true);
            addEventListener(Event.REMOVED_FROM_STAGE,teRemoved,false,int.MAX_VALUE,true);
            teStage.focus=teField;teField.setSelection(value.length,value.length);
            trace("TRAVELER_TEXT_UI|stage=open|maximum="+maximum+"|multiline="+multiline+"|length="+teField.length);
            return true;
        }
        private function teButton(label:String,x:Number,accept:Boolean,format:TextFormat):void
        {
            var button:MovieClip=new MovieClip();button.graphics.beginFill(0x342c1b);button.graphics.drawRect(0,0,316,44);button.graphics.endFill();
            button.x=x;button.y=300;button.buttonMode=true;button.mouseChildren=false;button["teAccept"]=accept;
            var text:TextField=new TextField();text.defaultTextFormat=format;text.text=label;text.width=300;text.height=40;text.x=8;text.selectable=false;button.addChild(text);
            button.addEventListener(MouseEvent.CLICK,teClick,false,0,true);tePanel.addChild(button);teButtons.push(button);
        }
        private function teKeyboard(event:KeyboardEvent):void
        {
            if(teContext==null)return;
            event.preventDefault();
            // InputDelegate recorded the opening Enter before this modal
            // existed. Let releases clear its pressed-key state; its modal
            // handler still owns the resulting InputEvent.
            if(event.type==KeyboardEvent.KEY_UP)return;
            event.stopImmediatePropagation();
            teChar=event.charCode;
            teHandle(new InputEvent(InputEvent.INPUT,new InputDetails("key",event.keyCode,event.type==KeyboardEvent.KEY_DOWN?InputValue.KEY_DOWN:InputValue.KEY_UP,null,0,event.ctrlKey,event.altKey,event.shiftKey)));
            teChar=0;
        }
        private function teScope(data:Object):void
        {
            if(teContext==null || data==null || data.token!==teContext.token || typeof data.active!="boolean")return;
            if(data.active)teContext.ready=true;
            else {teClose();trace("TRAVELER_TEXT_UI|stage=scope_rejected");}
        }
        private function teClick(event:MouseEvent):void
        {event.stopImmediatePropagation();teFinish(event.currentTarget["teAccept"]===true);}
        private function teText(event:TextEvent):void
        {
            if(teContext==null || teField==null) return;
            var length:int=teField.length-(teField.selectionEndIndex-teField.selectionBeginIndex)+event.text.length;
            if(length>teContext.maximum || (!teContext.multiline && (event.text.indexOf("\n")>=0 || event.text.indexOf("\r")>=0)))
            {event.preventDefault();teReject("text_input",event.text.length);}
        }
        private function teInput(event:InputEvent):void
        {teHandle(event);}
        private function teHandle(event:InputEvent):Boolean
        {
            if(teContext==null) return false;
            var code:int=event.details.code;var down:Boolean=event.details.value==InputValue.KEY_DOWN;var up:Boolean=event.details.value==InputValue.KEY_UP;
            var key:String="$"+code;
            var hold:Boolean=event.details.value==InputValue.KEY_HOLD;
            var fresh:Boolean=down && teHeld[key]!==true;
            // The key that opened this field can arrive as HOLD without a
            // DOWN owned by the field. In a note it must not insert newlines.
            // Enter inserts once per new press; owned character keys repeat.
            if(teContext.ready && teZone==0 && (down || (hold && teHeld[key]===true)) && (code!=KeyCode.ENTER || fresh))teEditKey(event.details);
            if(hold && teHeld[key]!==true && !teContext.ignoredHold)
            {teContext.ignoredHold=true;trace("TRAVELER_TEXT_UI|stage=inherited_hold_ignored|code="+code);}
            // Opening Enter may still release here. Only a complete new press
            // can accept/cancel. Note Enter remains a newline in the text field.
            if(down)teHeld[key]=true;
            if(up)
            {
                var pressed:Boolean=teHeld[key]===true;delete teHeld[key];
                if(pressed && code==KeyCode.TAB)
                {
                    teZone=(teZone+1)%3;teStage.focus=teZone==0?teField:null;
                    for(var i:int=0;i<teButtons.length;i++)teButtons[i].alpha=teZone==0 || teZone==i+1?1:0.45;
                }
                else if(pressed && (code==KeyCode.ESCAPE || code==KeyCode.PAD_B_CIRCLE))teFinish(false);
                else if(pressed && teContext.ready && (code==KeyCode.PAD_A_CROSS || (code==KeyCode.ENTER && (!teContext.multiline || teZone>0))))teFinish(teZone!=2);
            }
            event.handled=true;event.stopImmediatePropagation();return true;
        }
        private function teInsert(value:String):void
        {
            if(value==null)return;
            var a:int=teField.selectionBeginIndex;var b:int=teField.selectionEndIndex;
            if(teField.length-(b-a)+value.length>teContext.maximum || (!teContext.multiline && (value.indexOf("\n")>=0 || value.indexOf("\r")>=0)))
            {teReject("insert",value.length);return;}
            teField.replaceText(a,b,value);teField.setSelection(a+value.length,a+value.length);
        }
        private function teReject(source:String,incoming:int):void
        {
            if(teContext.rejected<3)
                trace("TRAVELER_TEXT_UI|stage=length_or_line_rejected|source="+source+"|length="+teField.length+"|string_length="+teField.text.length+"|selection_start="+teField.selectionBeginIndex+"|selection_end="+teField.selectionEndIndex+"|incoming="+incoming+"|maximum="+teContext.maximum+"|multiline="+teContext.multiline);
            teContext.rejected++;
        }
        private function teEditKey(details:InputDetails):void
        {
            var code:int=details.code;var a:int=teField.selectionBeginIndex;var b:int=teField.selectionEndIndex;
            var ctrl:Boolean=details.ctrlKey;var alt:Boolean=details.altKey;var shift:Boolean=details.shiftKey;var value:String="";
            if(ctrl && !alt)
            {
                if(code==65)teField.setSelection(0,teField.length);
                else if(code==86)teInsert(Clipboard.generalClipboard.getData(ClipboardFormats.TEXT_FORMAT) as String);
                return;
            }
            if(code==KeyCode.BACKSPACE || code==KeyCode.DELETE)
            {
                if(a==b){if(code==KeyCode.BACKSPACE && a>0){a--;if(a>0 && teField.text.charCodeAt(a)>=56320 && teField.text.charCodeAt(a)<=57343)a--;}
                    else if(code==KeyCode.DELETE && b<teField.length){b++;if(teField.text.charCodeAt(b-1)>=55296 && teField.text.charCodeAt(b-1)<=56319 && b<teField.length)b++;}}
                teField.replaceText(a,b,"");teField.setSelection(a,a);return;
            }
            if(code==KeyCode.LEFT || code==KeyCode.RIGHT || code==KeyCode.HOME || code==KeyCode.END)
            {
                var pos:int=code==KeyCode.HOME?0:code==KeyCode.END?teField.length:code==KeyCode.LEFT?Math.max(0,a-(a==b?1:0)):Math.min(teField.length,b+(a==b?1:0));
                teField.setSelection(pos,pos);return;
            }
            if(code==KeyCode.ENTER){if(teContext.multiline)teInsert("\n");return;}
            if(teChar>=32 && teChar!=127)value=String.fromCharCode(teChar);
            else if(alt)return;
            else if(code>=65 && code<=90)value=String.fromCharCode(shift?code:code+32);
            else if(code>=48 && code<=57)value=shift?")!@#$%^&*(".charAt(code-48):String.fromCharCode(code);
            else if(code>=96 && code<=105)value=String(code-96);
            else if(code==32)value=" ";
            else
            {
                var plain:Object={186:";",187:"=",188:",",189:"-",190:".",191:"/",192:"`",219:"[",220:"\\",221:"]",222:"'"};
                var shifted:Object={186:":",187:"+",188:"<",189:"_",190:">",191:"?",192:"~",219:"{",220:"|",221:"}",222:"\""};
                if(plain[code]!=undefined)value=shift?shifted[code]:plain[code];
            }
            if(value!="")teInsert(value);
        }
        private function teFinish(accept:Boolean):void
        {
            if(teContext==null || teResult!=null) return;
            if(accept && teField.text.length>teContext.maximum){trace("TRAVELER_TEXT_UI|stage=length_rejected");return;}
            teResult={accept:accept,text:teField.text};
        }
        private function teFrame(event:Event):void
        {
            var context:Object=teContext;if(context==null)return;
            var valid:Boolean=context.current();if(teContext!==context)return;
            if(!valid){teClose();trace("TRAVELER_TEXT_UI|stage=context_changed");return;}
            if(!context.sent){context.sent=true;dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerTextScope",[context.token,true]));return;}
            if(!context.ready && getTimer()-context.started>3000){teClose();trace("TRAVELER_TEXT_UI|stage=scope_timeout");return;}
            if(teResult==null)return;
            var result:Object=teResult;teClose();
            trace("TRAVELER_TEXT_UI|stage="+(result.accept?"accepted":"cancelled"));
            if(result.accept && context.current())context.accept(result.text);
        }
        private function teRemoved(event:Event):void
        {if(event.target===this)teClose();}
        private function teClose():void
        {
            var context:Object=teContext;
            teContext=null;teResult=null;teHeld={};
            if(teDelegate!=null)
            {
                if(teDelegate.modalInputHandler==teInput)teDelegate.modalInputHandler=null;
                teDelegate.removeEventListener(InputEvent.INPUT,teInput,false);teDelegate=null;
            }
            if(teStage!=null)
            {
                teStage.removeEventListener(InputEvent.INPUT,teInput,true);teStage.removeEventListener(InputEvent.INPUT,teInput,false);
                teStage.removeEventListener(KeyboardEvent.KEY_DOWN,teKeyboard,true);
                teStage.removeEventListener(KeyboardEvent.KEY_UP,teKeyboard,true);
                if(teStage.focus===teField || (teZone>0 && teStage.focus==null))teStage.focus=teFocus;
            }
            removeEventListener(Event.ENTER_FRAME,teFrame);removeEventListener(Event.REMOVED_FROM_STAGE,teRemoved);
            if(tePanel!=null && tePanel.parent!=null)tePanel.parent.removeChild(tePanel);
            tePanel=null;teField=null;teStage=null;teFocus=null;teButtons=[];
            if(context!=null && context.sent)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerTextScope",[context.token,false]));
        }

private function lbGroupId(value:Object,prefix:String):Boolean
        {
            if(typeof value!="string" || value.length>64)return false;
            if(value=="")return true;
            if(value.indexOf(prefix)!=0)return false;
            var suffix:String=value.substr(prefix.length);
            return /^[1-9][0-9]{0,9}$/.test(suffix) && Number(suffix)<=2147483647;
        }
private function lbGroupRowsConsistent(rows:Array,revision:int):Boolean
        {
            if(rows.length>576)return false;
            for(var i:int=0;i<rows.length;i++)
            {
                var row:Object=rows[i];if(row.runId=="")continue;
                if(Number(row.runId.substr(12))>revision || Number(row.branchId.substr(15))>revision)return false;
                for(var j:int=0;j<i;j++)
                {
                    if(row.runId===rows[j].runId && row.runName!==rows[j].runName)return false;
                    if(row.branchId===rows[j].branchId && (row.runId!==rows[j].runId || row.branchName!==rows[j].branchName))return false;
                }
            }
            return true;
        }
private function lbFilterExists(runId:String,branchId:String):Boolean
        {
            if(runId=="")return branchId=="";
            for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===runId && (branchId=="" || lbRows[i].branchId===branchId))return true;
            return false;
        }
private function lbGroupTargets():Array
        {
            var targets:Array=[];var seen:Object={};
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];if(row.runId=="" || seen["$"+row.branchId])continue;
                seen["$"+row.branchId]=true;
                var node:Object=lbNode("target."+row.branchId,row.runName+" / "+row.branchName);node.libraryAction="move_group";node.runId=row.runId;node.branchId=row.branchId;node.runName=row.runName;node.branchName=row.branchName;targets.push(node);
            }
            return targets;
        }
private function lbFiltered():void
        {
            var rows:Array=[];var branches:Object={};
            var all:Object=lbNode("filter.all",lbText("all_saves"));all.libraryAction="all_saves";rows.push(all);
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];if(row.runId!==lbRunFilter || (lbBranchFilter!="" && row.branchId!==lbBranchFilter))continue;
                if(lbBranchFilter=="" && !branches["$"+row.branchId])
                {
                    branches["$"+row.branchId]=true;
                    var branch:Object=lbNode("filter."+row.branchId,row.branchName);branch.libraryFilterRun=row.runId;branch.libraryFilterBranch=row.branchId;rows.push(branch);
                }
                var node:Object=lbNode("save."+row.index,row.title!=""?row.title:row.displayName!=""?row.displayName:row.filename);node.libraryRow=row;rows.push(node);
            }
            lbPlanControls(rows);rcControls(rows);setListData(new DataProvider(rows));
        }
private function lbShowFilter(runId:String,branchId:String):void
        {
            var serial:int=lbSerial;var read:int=lbRead;var head:String=lbHead;
            if(!lbActive || lbPending!=null || read<=0 || !lbFilterExists(runId,branchId))return;
            lbHomeBoundary();
            var finalTop:Object=lbTop();if(!lbActive || lbPending!=null || lbSerial!=serial || lbRead!=read || lbHead!==head || finalTop!==lbEntry)return;
            lbScopeUser=true;lbRunFilter=runId;lbBranchFilter=branchId;lbHome();
        }
private function lbGroupDraftAction(data:Object):void
        {
            var draft:Object=lbDraft;var serial:int=lbSerial;var read:int=lbRead;var head:String=lbHead;
            if(draft==null || !lbActive || lbPending!=null || read<=0)return;
            var mode:Object=data.groupMode;var action:Object=data.libraryAction;
            var runId:Object=data.runId;var branchId:Object=data.branchId;
            if(action=="group_mode")
            {
                if(["preserve","create_run","create_branch"].indexOf(mode)<0)return;
                if(mode=="create_branch" && draft.originalRunId=="")return;
            }
            else if(action=="move_group")
            {if(!lbGroupId(runId,"planner-run:") || !lbGroupId(branchId,"planner-branch:") || runId=="" || branchId=="")return;}
            else return;
            if(lbDraft!==draft || !lbActive || lbPending!=null || lbSerial!=serial || lbRead!=read || lbHead!==head)return;
            if(action=="group_mode")
            {draft.groupAction=mode;draft.runId=draft.originalRunId;draft.branchId=draft.originalBranchId;}
            else
            {
                var target:Object=null;
                for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===runId && lbRows[i].branchId===branchId)target=lbRows[i];
                if(target==null)return;
                draft.groupAction="move";draft.runId=runId;draft.branchId=branchId;draft.runName=target.runName;draft.branchName=target.branchName;
            }
            lbDetail();
        }
        private function lbPlanText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_branch_plan_"+key);}
private function lbPlanInteger(value:Object,minimum:int=0):Boolean
        {return value is Number && value==Math.floor(value) && value>=minimum && value<=2147483647;}
private function lbPlanMetadata(data:Object,revision:int):Object
        {
            var available:Object=data.loadedGroupAvailable;var plansAvailable:Object=data.planRegistryAvailable;
            var coverage:Object=data.completeGoalPlanCoverage;var planHead:Object=data.planHead;var supplied:Object=data.branchPlans;
            if(typeof available!="boolean" || typeof plansAvailable!="boolean" || coverage!==false || !lbSafeString(planHead,40) || !(supplied is Array) || supplied.length>16)return null;
            var loaded:Object=null;
            if(available===true)
            {
                var load:Object=data.loadedLoadSerial;var checkpoint:Object=data.loadedCheckpointRevision;
                var assigned:Object=data.loadedGroupAssigned;var matched:Object=data.loadedGroupRegistryMatched;
                var run:Object=data.loadedRunId;var branch:Object=data.loadedBranchId;
                if(!lbPlanInteger(load,1) || !lbPlanInteger(checkpoint) || typeof assigned!="boolean" || typeof matched!="boolean" || !lbGroupId(run,"planner-run:") || !lbGroupId(branch,"planner-branch:") || (run!="")!==assigned || (branch!="")!==assigned || (matched===true && assigned!==true))return null;
                loaded={load:load,revision:checkpoint,assigned:assigned,matched:matched,runId:run,branchId:branch};
            }
            if(plansAvailable===true && (!/^1:[01]:(0|[1-9][0-9]*):(0|[1-9][0-9]*)$/.test(planHead) || Number(planHead.split(":")[2])>2147483647 || Number(planHead.split(":")[3])>64))return null;
            if(plansAvailable!==true && supplied.length!=0)return null;
            var rows:Array=[];var seen:Object={};var count:int=supplied.length;
            for(var i:int=0;i<count;i++)
            {
                var row:Object=supplied[i];if(row==null)return null;
                var runId:Object=row.runId;var branchId:Object=row.branchId;var source:Object=row.sourceBranchId;
                var sourceLoad:Object=row.sourceLoadSerial;var sourceRevision:Object=row.sourceCheckpointRevision;
                var stops:Object=row.stopCount;var deferrals:Object=row.deferralCount;var target:Object=row.targetWitnessMatched;
                if(!lbGroupId(runId,"planner-run:") || runId=="" || !lbGroupId(branchId,"planner-branch:") || branchId=="" || !lbGroupId(source,"planner-branch:") || source=="" || source===branchId || Number(runId.substr(12))>revision || Number(branchId.substr(15))>revision || Number(source.substr(15))>revision || !lbPlanInteger(sourceLoad,1) || !lbPlanInteger(sourceRevision,1) || !lbPlanInteger(stops) || stops>64 || !lbPlanInteger(deferrals) || deferrals>64 || typeof target!="boolean" || seen["$"+branchId])return null;
                seen["$"+branchId]=true;rows.push({runId:runId,branchId:branchId,sourceBranchId:source,sourceLoad:sourceLoad,sourceRevision:sourceRevision,stops:stops,deferrals:deferrals,targetMatched:target});
            }
            if(supplied.length!=count)return null;
            return {loaded:loaded,available:plansAvailable,head:planHead,rows:rows};
        }
private function lbPlanName(runId:String,branchId:String):String
        {
            for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===runId && lbRows[i].branchId===branchId)return lbRows[i].runName+" / "+lbRows[i].branchName;
            return lbPlanText("unresolved");
        }
private function lbPlanControls(rows:Array):void
        {
            var loaded:Object=lbLoaded;if(loaded==null)return;
            var notice:Object=lbNode("loaded",lbPlanText("loaded")+": "+(loaded.matched?lbPlanName(loaded.runId,loaded.branchId):lbPlanText("unresolved")));notice.inert=true;rows.push(notice);
            var scope:Object=lbNode("plan.scope",lbPlanText("scope"));scope.inert=true;rows.push(scope);
            var targets:Array=[];var seen:Object={};
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];if(row.runId=="" || seen["$"+row.branchId])continue;seen["$"+row.branchId]=true;
                var attach:Object=lbNode("loaded.attach."+row.branchId,row.runName+" / "+row.branchName);attach.libraryAction="branch_prompt";attach.branchAction="attach_loaded";attach.runId=row.runId;attach.branchId=row.branchId;targets.push(attach);
            }
            if(targets.length>0)rows.push(lbNode("loaded.attach",lbPlanText("attach"),targets));
            if(!loaded.assigned || !loaded.matched || !lbPlansAvailable)return;
            targets=[];seen={};
            for(i=0;i<lbRows.length;i++)
            {
                row=lbRows[i];if(row.runId!==loaded.runId || row.branchId=="" || row.branchId===loaded.branchId || seen["$"+row.branchId])continue;seen["$"+row.branchId]=true;
                var copy:Object=lbNode("plan.copy."+row.branchId,row.branchName);copy.libraryAction="branch_prompt";copy.branchAction="copy_plan";copy.runId=row.runId;copy.branchId=row.branchId;targets.push(copy);
            }
            if(targets.length>0)rows.push(lbNode("plan.copy",lbPlanText("copy"),targets));
            for(i=0;i<lbPlans.length;i++)
            {
                var plan:Object=lbPlans[i];if(plan.runId!==loaded.runId || plan.branchId!==loaded.branchId || !plan.targetMatched)continue;
                var source:Object=lbNode("plan.source",lbPlanText("source")+": "+lbPlanName(plan.runId,plan.sourceBranchId)+" · "+plan.sourceLoad+" / "+plan.sourceRevision);source.inert=true;rows.push(source);
                var apply:Object=lbNode("plan.apply",lbPlanText("apply"));apply.libraryAction="branch_prompt";apply.branchAction="apply_plan";apply.runId=plan.runId;apply.branchId=plan.branchId;rows.push(apply);
            }
        }
private function lbPlanSelect(data:Object):void
        {
            var pending:Object=lbPending;var read:int=lbRead;var head:String=lbHead;var planHead:String=lbPlanHead;var serial:int=lbSerial;var loaded:Object=lbLoaded;var view:Object=lbTop();var finalTop:Object;
            if(!lbActive || pending!=null || loaded==null || read<=0 || view==null)return;
            var action:Object=data.branchAction;var run:Object=data.runId;var branch:Object=data.branchId;var confirm:Object=data.libraryAction;
            if(["attach_loaded","copy_plan","apply_plan"].indexOf(action)<0 || !lbGroupId(run,"planner-run:") || run=="" || !lbGroupId(branch,"planner-branch:") || branch=="")return;
            var exists:Boolean=false;for(var i:int=0;i<lbRows.length;i++)if(lbRows[i].runId===run && lbRows[i].branchId===branch)exists=true;
            if(!exists || (action!="attach_loaded" && (!loaded.assigned || !loaded.matched || !lbPlansAvailable)))return;
            if(action=="copy_plan" && (run!==loaded.runId || branch===loaded.branchId))return;
            if(action=="apply_plan")
            {exists=false;for(i=0;i<lbPlans.length;i++)if(lbPlans[i].runId===run && lbPlans[i].branchId===branch && lbPlans[i].targetMatched)exists=true;if(!exists || run!==loaded.runId || branch!==loaded.branchId)return;}
            finalTop=lbTop();
            if(!lbActive || lbPending!==pending || lbLoaded!==loaded || lbRead!=read || lbHead!==head || lbPlanHead!==planHead || lbSerial!=serial || finalTop!==view)return;
            if(confirm==="branch_prompt")
            {
                var notice:Object=lbNode("branch.confirm.help",lbPlanText(action=="attach_loaded"?"attach_confirm":action=="copy_plan"?"copy_confirm":"apply_confirm"));notice.inert=true;
                var yes:Object=lbNode("branch.confirm",lbPlanText("confirm"));yes.libraryAction="branch_confirm";yes.branchAction=action;yes.runId=run;yes.branchId=branch;
                storeCurrentMenuState(data,false);
                finalTop=lbTop();
                if(!lbActive || lbSerial!=serial || lbPending!=null || lbRead!=read || lbLoaded!==loaded || finalTop!==data)return;
                setListData(new DataProvider([notice,yes]));return;
            }
            if(confirm!=="branch_confirm" || lbSerial==2147483647)return;
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();
            finalTop=lbTop();
            if(!lbActive || lbSerial!=token || lbPending!=null || lbLoaded!==loaded || lbRead!=read || lbHead!==head || lbPlanHead!==planHead || finalTop!==view || started<0)return;
            lbPending={token:token,kind:action,read:read,head:head,view:view,started:started,sent:false,runId:run,branchId:branch,load:loaded.load,revision:loaded.revision,planHead:planHead};
            lbMessage("applying");
        }
        private function rcText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_run_copy_"+key);}
private function rcNode(id:String,label:String,action:String="",source:Object=null):Object
        {var node:Object=lbNode("run_copy."+id,label);node.libraryAction="run_copy";node.rcAction=action;node.rcSource=source;node.rcRead=rcRead;node.rcHead=rcSnapshot==null?"":rcSnapshot.head;return node;}
private function rcControls(rows:Array):void
        {if(lbLoaded!=null && lbLoaded.assigned && lbLoaded.matched && lbRead>0)rows.push(rcNode("open",rcText("title"),"open"));}
private function rcQueue(action:String,source:Object=null):Boolean
        {
            var serial:int=lbSerial;var pending:Object=lbPending;var read:int=lbRead;var head:String=lbHead;var loaded:Object=lbLoaded;var snapshot:Object=rcSnapshot;var ownRead:int=rcRead;var view:Object=lbTop();
            if(!lbActive || pending!=null || serial==2147483647 || view==null || loaded==null || !loaded.assigned || !loaded.matched)return false;
            if(action!="read" && (snapshot==null || ownRead<=0))return false;
            if(action=="apply" && (source==null || snapshot.rows.indexOf(source)<0 || source.runId===loaded.runId || source.matched!==true))return false;
            if(["read","capture","apply"].indexOf(action)<0)return false;
            if(!lbActive || lbSerial!=serial || lbPending!==pending || lbRead!=read || lbHead!==head || lbLoaded!==loaded || rcSnapshot!==snapshot || rcRead!=ownRead)return false;
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();var top:Object=lbTop();
            if(!lbActive || lbSerial!=token || lbPending!==pending || lbRead!=read || lbHead!==head || lbLoaded!==loaded || rcSnapshot!==snapshot || rcRead!=ownRead || top!==view || started<0)return false;
            lbPending={token:token,kind:"run_copy_"+action,read:action=="read"?read:ownRead,head:head,copyHead:snapshot==null?"":snapshot.head,source:source,load:loaded.load,revision:loaded.revision,runId:loaded.runId,view:view,started:started,sent:false};
            lbMessage(action=="read"?"reading":"applying");return true;
        }
private function rcDraw():void
        {
            if(rcSnapshot==null)return;
            var rows:Array=[rcNode("scope",rcText("scope"))];rows[0].inert=true;
            rows.push(rcNode("capture",rcText("capture"),"capture_prompt"));
            var targets:Array=[];
            for(var i:int=0;i<rcSnapshot.rows.length;i++)
            {
                var source:Object=rcSnapshot.rows[i];
                if(source.runId===rcSnapshot.runId)continue;
                var row:Object=rcNode("source."+source.runId,source.name,"preview",source);
                if(!source.matched){row.inert=true;row.label+=" · "+lbPlanText("unresolved");}
                targets.push(row);
            }
            if(targets.length==0){var none:Object=rcNode("none",rcText("empty"));none.inert=true;rows.push(none);}
            else{var parent:Object=rcNode("sources",rcText("copy"));parent.libraryAction="";parent.subElements=targets;rows.push(parent);}
            setListData(new DataProvider(rows));
        }
private function rcSelect(data:Object):void
        {
            var serial:int=lbSerial;var pending:Object=lbPending;var read:int=lbRead;var head:String=lbHead;var loaded:Object=lbLoaded;var snapshot:Object=rcSnapshot;var ownRead:int=rcRead;var view:Object=lbTop();
            if(!lbActive || pending!=null || loaded==null || !loaded.matched || view==null)return;
            var action:Object=data.rcAction;var source:Object=data.rcSource;var renderedRead:Object=data.rcRead;var renderedHead:Object=data.rcHead;
            if(["open","preview","capture_prompt","capture","apply_prompt","apply"].indexOf(action)<0)return;
            if(action!="open" && (snapshot==null || renderedRead!==ownRead || renderedHead!==snapshot.head))return;
            if(["preview","apply_prompt","apply"].indexOf(action)>=0 && (source==null || snapshot.rows.indexOf(source)<0 || source.matched!==true || source.runId===loaded.runId))return;
            var top:Object=lbTop();
            if(!lbActive || lbSerial!=serial || lbPending!==pending || lbLoaded!==loaded || lbRead!=read || lbHead!==head || rcSnapshot!==snapshot || rcRead!=ownRead || top!==view)return;
            if(action=="open")
            {storeCurrentMenuState(data,false);rcSnapshot=null;rcRead=0;rcQueue("read");return;}
            if(action=="capture" || action=="apply"){rcQueue(action,source);return;}
            var rows:Array=[];var notice:Object;var confirm:Object;
            if(action=="preview" || action=="apply_prompt")
            {
                notice=rcNode("provenance",rcText("source")+": "+source.name+" · "+source.load+" / "+source.revision);notice.inert=true;rows.push(notice);
                var preview:Array=psPreview(true,{run:source.preferences});
                for(var i:int=0;i<preview.length;i++){notice=rcNode("value."+i,preview[i].label);notice.inert=true;rows.push(notice);}
                if(action=="preview")confirm=rcNode("apply_prompt",lbText("apply"),"apply_prompt",source);
                else{notice=rcNode("confirm.help",rcText("confirm"));notice.inert=true;rows.push(notice);confirm=rcNode("apply",lbText("apply"),"apply",source);}
            }
            else{notice=rcNode("capture.help",rcText("capture_confirm"));notice.inert=true;rows.push(notice);confirm=rcNode("capture.yes",lbPlanText("confirm"),"capture");}
            rows.push(confirm);storeCurrentMenuState(data,false);top=lbTop();
            if(!lbActive || lbSerial!=serial || lbPending!=null || lbRead!=read || lbHead!==head || lbLoaded!==loaded || rcSnapshot!==snapshot || rcRead!=ownRead || top!==data)return;
            setListData(new DataProvider(rows));
        }
private function rcReceive(data:Object):void
        {
            var request:Object=lbPending;if(request==null || request.kind.indexOf("run_copy_")!=0 || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;var reason:Object=data.reason;
            var durability:Object=data.durabilityVerified;var extraction:Object=data.saveExtractionVerified;
            if(schema!==1 || token!==request.token || kind!==request.kind.substr(9) || typeof success!="boolean" || typeof applied!="boolean" || !lbSafeString(reason,64) || durability!==false || extraction!==false)return;
            var top:Object=lbTop();if(lbPending!==request || !lbActive || top!==request.view)return;
            if(!success || reason!="")
            {lbPending=null;lbRead=0;lbHead="";rcRead=0;rcSnapshot=null;lbMessage("apply_failed");return;}
            var libraryHead:Object=data.libraryHead;var archiveHead:Object=data.head;var load:Object=data.loadSerial;var revision:Object=data.checkpointRevision;var run:Object=data.loadedRunId;var supplied:Object=data.rows;
            if(libraryHead!==request.head || !lbSafeString(archiveHead,40) || !/^1:[01]:(0|[1-9][0-9]*):(0|[1-9][0-9]*)$/.test(archiveHead) || Number(archiveHead.split(":")[2])>2147483647 || Number(archiveHead.split(":")[3])>32 || load!==request.load || revision!==request.revision+(kind=="apply"?1:0) || run!==request.runId || applied!==(kind!="read") || !(supplied is Array) || supplied.length>32 || Number(archiveHead.split(":")[3])!=supplied.length)return;
            var rows:Array=[];var seen:Object={};var count:int=supplied.length;
            for(var i:int=0;i<count;i++)
            {
                var row:Object=supplied[i];if(row==null)return;
                var id:Object=row.runId;var branch:Object=row.branchId;var name:Object=row.runName;var preferences:Object=row.preferences;var sourceLoad:Object=row.sourceLoad;var sourceRevision:Object=row.sourceRevision;var matched:Object=row.sourceMatched;
                if(!lbGroupId(id,"planner-run:") || id=="" || !lbGroupId(branch,"planner-branch:") || branch=="" || !lbSafeString(name,96) || name=="" || !lbSafeString(preferences,96) || psRun(preferences)==null || !lbPlanInteger(sourceLoad,1) || !lbPlanInteger(sourceRevision,1) || typeof matched!="boolean" || seen["$"+id])return;
                seen["$"+id]=true;rows.push({runId:id,branchId:branch,name:name,preferences:preferences,load:sourceLoad,revision:sourceRevision,matched:matched});
            }
            top=lbTop();
            if(supplied.length!=count || lbPending!==request || !lbActive || lbSerial!=request.token || top!==request.view)return;
            lbPending=null;rcRead=0;rcSnapshot=null;
            if(kind=="read")
            {rcRead=request.token;rcSnapshot={head:archiveHead,runId:run,rows:rows};rcDraw();}
            else{lbRead=0;lbHead="";lbRender={kind:"reread",serial:lbSerial,view:request.view};}
        }
private function rcPresetOpen(data:Object):void
        {
            var serial:int=psSerial;var read:int=psRead;var head:String=psHead;var entry:Object=lbEntry;var pending:Object=psPending;var view:Object=psTop();
            if(!psActive || pending!=null || read<=0 || entry==null || lbPending!=null || view==null)return;
            var suppliedRead:Object=data.read;var suppliedHead:Object=data.head;var top:Object=psTop();
            if(!psActive || psSerial!=serial || psRead!=read || psHead!==head || psPending!==pending || lbEntry!==entry || lbPending!=null || suppliedRead!==read || suppliedHead!==head || top!==view)return;
            psCancel();top=psTop();
            if(psActive || psSerial!=serial || psPending!=null || lbPending!=null || lbEntry!==entry || top!==view)return;
            lbSelect(entry);
        }
        private function lbInit():void
        {
            dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.run.copy",[rcReceive]));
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
            lhClose();teClose();
            var token:int=lbPending!=null?lbPending.token:lbRead;
            rcRead=0;rcSnapshot=null;lbLoaded=null;lbPlans=[];lbPlansAvailable=false;lbPlanHead="";lbScopeLoad=0;lbScopeUser=false;lbRunFilter="";lbBranchFilter="";lbActive=false;lbPending=null;lbRead=0;lbHead="";lbRows=[];lbDetached=[];lbDraft=null;lbDetailView=null;lbRender=null;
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
        private function lbFrame(event:Event):void
        {
            lhFrame();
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
            if(request.kind.indexOf("run_copy_")==0)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRunCopy",[request.token,request.read,request.head,request.load,request.revision,request.kind.substr(9),request.source==null?"":request.source.runId,request.copyHead,request.kind!="run_copy_read"]));
            else if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryRead",[request.token]));
            else if(request.kind=="text")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryEdit",[request.token,request.read,request.head,request.field,request.draft[request.field]]));
            else if(request.kind=="forget")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryForget",[request.token,request.read,request.head,request.filename,true]));
            else if(request.kind=="attach_loaded")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerAttachLoadedBranch",[request.token,request.read,request.head,request.load,request.revision,request.runId,request.branchId,true]));
            else if(request.kind=="copy_plan" || request.kind=="apply_plan")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBranchPlan",[request.token,request.read,request.head,request.planHead,request.load,request.revision,request.runId,request.branchId,request.kind,true]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryApplyIdentity",[request.token,request.read,request.head,request.draft.index,lbPack(request.draft),request.draft.unassignConfirmed,request.draft.replaceConfirmed,request.draft.groupAction]));
        }
        private function lbMessage(key:String):void
        {
            var notice:Object=lbNode("notice",lbText(key));notice.inert=true;
            var retry:Object=lbNode("retry",lbText("retry"));retry.libraryAction="read";
            setListData(new DataProvider([notice,retry]));
        }
        private function lbCopy(row:Object):Object
        {
            return {index:row.index,filename:row.filename,saveType:row.saveType,slot:row.slot,displayName:row.displayName,associationAssigned:row.associationAssigned,metadataMismatch:row.metadataMismatch,runName:row.runName,branchName:row.branchName,title:row.title,note:row.note,runId:row.runId,branchId:row.branchId,groupIdentityAssigned:row.groupIdentityAssigned,groupAction:row.groupAction==null?"preserve":row.groupAction,originalRunId:row.originalRunId==null?row.runId:row.originalRunId,originalBranchId:row.originalBranchId==null?row.branchId:row.originalBranchId,unassignConfirmed:row.unassignConfirmed===true,replaceConfirmed:row.replaceConfirmed===true};
        }
        private function lbPack(row:Object):String
        {
            var fields:Array=[row.filename,row.saveType,String(row.slot),row.displayName,row.runName,row.branchName,row.title,row.note,row.runName==""?"":row.runId,row.runName==""?"":row.branchId];var result:String="";
            for(var i:int=0;i<fields.length;i++)result+=String(fields[i].length)+":"+fields[i];return result;
        }
        private function lbSafeString(value:Object,maximum:int):Boolean
        {return typeof value=="string" && value.length<=maximum;}
        private function lbValidateRow(source:Object,index:int,detached:Boolean):Object
        {
            if(source==null)return null;
            var runId:Object=source.runId;var branchId:Object=source.branchId;
            if(!lbGroupId(runId,"planner-run:") || !lbGroupId(branchId,"planner-branch:") || (runId=="")!=(branchId==""))return null;
            var filename:Object=source.filename;var run:Object=source.runName;var branch:Object=source.branchName;var title:Object=source.title;var note:Object=source.note;
            if(!lbSafeString(filename,512) || filename.length==0 || !lbSafeString(run,96) || !lbSafeString(branch,96) || (run=="")!=(branch=="") || !lbSafeString(title,160) || !lbSafeString(note,2048))return null;
            if(runId!="" && run=="")return null;
            if(detached)return {filename:filename,runName:run,branchName:branch,title:title,note:note,runId:runId,branchId:branchId};
            var identityAssigned:Object=source.groupIdentityAssigned;if(typeof identityAssigned!="boolean" || identityAssigned!==(runId!=""))return null;
            var ordinal:Object=source.index;var type:Object=source.saveType;var slot:Object=source.slot;var display:Object=source.displayName;var assigned:Object=source.associationAssigned;var mismatch:Object=source.metadataMismatch;
            if(ordinal!==index || !lbSafeString(type,32) || type.length==0 || !(slot is Number) || slot!=Math.floor(slot) || slot<-2147483648 || slot>2147483647 || !lbSafeString(display,512) || typeof assigned!="boolean" || typeof mismatch!="boolean" || assigned!==(run!="") || (mismatch===true && (run!="" || title!="" || note!="")))return null;
            return {index:index,filename:filename,saveType:type,slot:slot,displayName:display,associationAssigned:assigned,metadataMismatch:mismatch,runName:run,branchName:branch,title:title,note:note,runId:runId,branchId:branchId,groupIdentityAssigned:identityAssigned,unassignConfirmed:false,replaceConfirmed:false};
        }
        private function lbReceive(data:Object):void
        {nsReceive(data);
            var request:Object=lbPending;var finalTop:Object;
            if(!lbActive || request==null || request.sent!==true || request.view!==lbTop() || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;
            var durable:Object=data.durabilityVerified;var bytes:Object=data.byteIdentityVerified;var history:Object=data.historyAvailable;var reason:Object=data.reason;
            if(schema!==3 || data.ancestryVerified!==false || token!==request.token || kind!==request.kind || typeof success!="boolean" || typeof applied!="boolean" || durable!==false || bytes!==false || history!==false || !lbSafeString(reason,128))return;
            if(request.kind!="read")
            {
                var prior:Object=data.readRequestId;if(prior!==request.read)return;
            }
            if(request.kind=="text")
            {
                var textHead:Object=data.head;var field:Object=data.field;var text:Object=data.text;var maximum:int=field=="note"?2048:field=="title"?160:96;
                if(textHead!==request.head || field!==request.field || !lbSafeString(text,maximum) || applied!==false)return;
                finalTop=lbTop();if(lbPending!==request || !lbActive || request.view!==finalTop)return;
                lbPending=null;
                if(success===true && lbDraft!=null)lbDraft[field]=text;
                else if(reason!="input_cancelled"){lbRead=0;lbHead="";lbDraft=null;lbMessage("unavailable");return;}
                lbDiagnostic(success===true?"accepted":"rejected",request.token,"text",lbRows.length);lbRender={kind:"detail",serial:lbSerial,view:request.view};return;
            }
            if(request.kind!="read")
            {
                finalTop=lbTop();if(lbPending!==request || !lbActive || request.view!==finalTop)return;
                lbPending=null;lbRead=0;lbHead="";lbDraft=null;
                // A failed/uncertain mutation needs an explicit fresh read. It
                // never replays the write or restores an old draft silently.
                if(success!==true || applied!==true){lbDiagnostic("uncertain",request.token,request.kind,0);lbMessage("apply_failed");return;}
                if(request.kind=="attach_loaded")lbScopeUser=false;
                lbDiagnostic("accepted",request.token,request.kind,0);
                lbRender={kind:"reread",serial:lbSerial,view:request.view};return;
            }
            if(applied!==false)return;
            if(success!==true)
            {
                finalTop=lbTop();if(lbPending!==request || !lbActive || request.view!==finalTop)return;
                lbPending=null;lbRead=0;lbHead="";lbDiagnostic("rejected",request.token,"read",0);lbMessage("unavailable");return;
            }
            var head:Object=data.head;var revision:Object=data.revision;var supplied:Object=data.rows;var detached:Object=data.detached;
            if(!lbSafeString(head,40) || !/^1:[01]:(0|[1-9][0-9]*):(0|[1-9][0-9]*)$/.test(head) || !(revision is Number) || revision!=Math.floor(revision) || revision<0 || revision>2147483647 || String(head.split(":")[2])!==String(revision) || Number(head.split(":")[3])>64 || !(supplied is Array) || supplied.length>512 || !(detached is Array) || detached.length>64)return;
            var metadata:Object=lbPlanMetadata(data,revision);if(metadata==null)return;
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
            finalTop=lbTop();
            if(!lbGroupRowsConsistent(rows.concat(lost),revision) || supplied.length!=length || detached.length!=lostLength || lbPending!==request || !lbActive || request.view!==finalTop)return;
            lbRows=rows;lbDetached=lost;lbLoaded=metadata.loaded;lbPlans=metadata.rows;lbPlansAvailable=metadata.available;lbPlanHead=metadata.head;
            if(lbLoaded!=null){if(lbScopeLoad!=lbLoaded.load){lbScopeLoad=lbLoaded.load;lbScopeUser=false;}if(!lbScopeUser){lbRunFilter=lbLoaded.matched?lbLoaded.runId:"";lbBranchFilter=lbLoaded.matched?lbLoaded.branchId:"";}}
            if(!lbFilterExists(lbRunFilter,lbBranchFilter)){lbRunFilter="";lbBranchFilter="";}lbRead=request.token;lbHead=head;lbPending=null;lbDiagnostic("accepted",request.token,"read",rows.length);lbHome();
        }
        private function lbHomeBoundary():void
        {var serial:int=lbSerial;for(var depth:int=0;depth<16 && lbTop()!=null && lbTop()!==lbEntry;depth++){handleNavigateBack();if(!lbActive || lbSerial!=serial || lbPending!=null)return;}}
        private function lbHome():void
        {
            if(lbRunFilter!=""){lbFiltered();return;}
            var result:Array=[];var groups:Array=[];var unassigned:Array=[];
            for(var i:int=0;i<lbRows.length;i++)
            {
                var row:Object=lbRows[i];var node:Object=lbNode("save."+i,row.title!=""?row.title:row.displayName!=""?row.displayName:row.filename);node.libraryRow=row;
                if(!row.associationAssigned){unassigned.push(node);continue;}
                var run:Object=null;
                for(var j:int=0;j<groups.length;j++)if((row.runId!="" && groups[j].runId===row.runId) || (row.runId=="" && groups[j].runId=="" && groups[j].runName===row.runName))run=groups[j];
                if(run==null){run=lbNode("run."+groups.length,row.runName,[]);run.runName=row.runName;run.runId=row.runId;run.libraryFilterRun=row.runId;groups.push(run);}
                var branch:Object=null;
                for(j=0;j<run.subElements.length;j++)if((row.branchId!="" && run.subElements[j].branchId===row.branchId) || (row.branchId=="" && run.subElements[j].branchId=="" && run.subElements[j].branchName===row.branchName))branch=run.subElements[j];
                if(branch==null){branch=lbNode("branch."+run.subElements.length,row.branchName,[]);branch.branchName=row.branchName;branch.branchId=row.branchId;branch.libraryFilterRun=row.runId;branch.libraryFilterBranch=row.branchId;run.subElements.push(branch);}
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
            lbPlanControls(result);rcControls(result);setListData(new DataProvider(result));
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
            var result:Array=[lhHelp("save_details",lhText("save_details"),lbDraft.title+"\n"+lbDraft.displayName)];var fields:Array=["runName","branchName","title","note"];
            for(var i:int=0;i<fields.length;i++)
            {
                var field:String=fields[i];var value:String=lbDraft[field];var children:Array=[];
                if(field=="note")for(var j:int=0;j<value.length;j+=120){var part:Object=lbNode("note."+j,value.substr(j,120));part.inert=true;children.push(part);}
                var edit:Object=lbNode("edit."+field,lbText("edit"));edit.libraryAction="text";edit.libraryField=field;children.push(edit);
                var clear:Object=lbNode("clear."+field,lbText("clear"));clear.libraryAction="clear";clear.libraryField=field;children.push(clear);
                children.unshift(lhHelp("field."+field,lhText("full_text"),lbText(field)+": "+value));
                result.push(lbNode("field."+field,lbText(field)+": "+(value.length>80?value.substr(0,80)+"…":value),children));
            }
            var action:Object=lbNode("group.mode",lbText("group_action")+": "+lbText(lbDraft.groupAction=="preserve"?"rename_group":lbDraft.groupAction=="move"?"move_group":lbDraft.groupAction));action.inert=true;result.push(action);
            var rename:Object=lbNode("group.rename",lbText("rename_group"));rename.libraryAction="group_mode";rename.groupMode="preserve";result.push(rename);
            var create:Object=lbNode("group.create",lbText("create_run"));create.libraryAction="group_mode";create.groupMode="create_run";result.push(create);
            if(lbDraft.originalRunId!=""){var alternate:Object=lbNode("group.branch",lbText("create_branch"));alternate.libraryAction="group_mode";alternate.groupMode="create_branch";result.push(alternate);}
            var move:Object=lbNode("group.move",lbText("move_group"),lbGroupTargets());result.push(move);
            var apply:Object=lbNode("apply",lbText("apply"));apply.libraryAction="apply";result.push(apply);
            if(lbDraft.metadataMismatch && !lbDraft.replaceConfirmed){var replace:Object=lbNode("replace",lbText("confirm_replace"));replace.libraryAction="confirm_replace";result.push(replace);}
            var forget:Object=lbNode("forget",lbText("forget"));var confirm:Object=lbNode("confirm_forget",lbText("confirm_forget"));confirm.libraryAction="forget";confirm.libraryFilename=lbDraft.filename;forget.subElements=[confirm];result.push(forget);
            var message:Object=lbNode("history",lbText("history_unavailable"));message.inert=true;result.push(message);
            setListData(new DataProvider(result));
        }
        private function lbSelect(data:Object):Boolean
        {
            if(data==null || data.travelerLibrary!==true)return false;
            if((data.inert===true && data.libraryAction!=="help") || lbPending!=null)return true;
            if(data!==lbEntry && data.libraryAction!=="read" && (data.libraryRead!==lbRead || data.libraryHead!==lbHead))return true;
            if(data.libraryAction=="help"){lhOpen(data);return true;}
            if(data.libraryAction=="help_scroll"){if(data.libraryRead===lbRead && data.libraryHead===lbHead && data.libraryHelpView===lhView)lhScroll(int(data.libraryScroll));return true;}
            if(data.libraryAction=="help_back"){lhBack(data);return true;}
            if(data===lbEntry)
            {storeCurrentMenuState(data,false);lbActive=true;lbRequest("read");lbMessage("reading");}
            else if(data.libraryAction=="run_copy"){rcSelect(data);}
            else if(data.libraryAction=="branch_prompt" || data.libraryAction=="branch_confirm")
            {lbPlanSelect(data);}
            else if(data.libraryAction=="group_mode")
            {lbGroupDraftAction(data);}
            else if(data.libraryAction=="move_group")
            {lbGroupDraftAction(data);}
            else if(data.libraryAction=="all_saves")
            {lbShowFilter("","");}
            else if(data.libraryFilterRun!=null && data.libraryFilterRun!="")
            {var filterRun:Object=data.libraryFilterRun;var filterBranch:Object=data.libraryFilterBranch;if(filterBranch==null)filterBranch="";if(lbGroupId(filterRun,"planner-run:") && lbGroupId(filterBranch,"planner-branch:"))lbShowFilter(filterRun,filterBranch);}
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

        // Native menu navigation owns all keys. Presets copy preferences only.
        private var psSerial:int=0;
        private var psRead:int=0;
        private var psHead:String="";
        private var psActive:Boolean=false;
        private var psPending:Object=null;
        private var psEntry:Object=null;
        private var psRows:Array=[];
        private var psCurrent:Object=null;
        private var psDraft:Object=null;
        private var psCancels:Array=[];
        private var psRender:Object=null;
        private function psText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_presets_"+key);}
        private function psNode(id:String,label:String,action:String=""):Object
        {
            var row:Object=mgNode("presets."+id,lbPlain(label));row.travelerPreset=true;row.action=action;row.read=psRead;row.head=psHead;return row;
        }
        private function psInit():void
        {dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.presets",[psReceive]));addEventListener(Event.ENTER_FRAME,psFrame,false,0,true);}
        private function psTop():Object
        {
            if(previousContainers.length==0)return null;
            var top:Object=previousContainers[previousContainers.length-1];return top!=null && top.travelerPreset===true?top:null;
        }
        private function psCancel():void
        {
            if(psActive)teClose();
            var token:int=psPending!=null?psPending.token:psSerial;
            if(psActive && token>0 && psCancels.length<8)psCancels.push(token);
            psActive=false;psRead=0;psHead="";psRows=[];psCurrent=null;psDraft=null;psPending=null;psRender=null;
        }
        private function psRequest(kind:String):Boolean
        {
            if(!psActive || psPending!=null || psTop()==null || psSerial==2147483647)return false;
            if(kind!="read" && (psRead<=0 || psHead=="" || psDraft==null))return false;
            var view:Object=psTop();var started:int=getTimer();if(started<0)return false;
            psSerial++;
            psPending={token:psSerial,kind:kind,read:psRead,head:psHead,view:view,started:started,sent:false,id:psDraft==null?"":psDraft.id,label:psDraft==null?"":psDraft.label};
            return true;
        }
        private function psMessage(label:String,retry:Boolean=false):void
        {
            var rows:Array=[psNode("message",label)];
            if(retry)rows.push(psNode("retry",mgText("retry"),"retry"));
            setListData(new DataProvider(rows));
        }
        private function psFrame(event:Event):void
        {
            var cancels:Array=psCancels;psCancels=[];
            for(var i:int=0;i<cancels.length;i++)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetCancel",[cancels[i]]));
            if(!psActive)return;
            if(!visible || psTop()==null){psCancel();return;}
            var render:Object=psRender;
            if(render!=null)
            {
                psRender=null;
                if(render.serial!=psSerial || render.view!==psTop())return;
                if(render.kind=="detail")psDetail();
                else
                {
                    while(psTop()!=null && psTop()!==psEntry)handleNavigateBack();
                    if(psActive && psTop()===psEntry && psPending==null){psRequest("read");psMessage(mgText("reading"));}
                }
                return;
            }
            var request:Object=psPending;if(request==null)return;
            var now:int=getTimer();if(psPending!==request || !psActive)return;
            if(request.view!==psTop() || now<request.started || now-request.started>30000)
            {
                psPending=null;psRead=0;psHead="";psDraft=null;
                if(psCancels.length<8)psCancels.push(request.token);
                if(request.view===psTop())psMessage(mgText("unavailable"),true);return;
            }
            if(request.sent===true)return;request.sent=true;
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetRead",[request.token]));
            else if(request.kind=="text")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetEdit",[request.token,request.read,request.head,request.label]));
            else dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerPresetCommit",[request.token,request.read,request.head,request.kind,request.id,request.label,true]));
        }
        private function psShared(payload:String):Array
        {
            if(payload.length>1024)return null;
            var values:Array=[];
            for(var i:int=0;i<12;i++)
            {
                var colon:int=payload.indexOf(":");if(colon<1 || colon>3)return null;
                var field:String=payload.substr(0,colon);var length:int=int(field);
                if(String(length)!=field || length<1 || length>128 || payload.length<colon+1+length)return null;
                values.push(payload.substr(colon+1,length));payload=payload.substr(colon+1+length);
            }
            return payload==""?values:null;
        }
        private function psRun(payload:String):Array
        {
            if(payload.length>96)return null;var values:Array=payload.split("|");if(values.length==11)values.push("0");if(values.length!=12)return null;
            var limits:Array=[1,100,2,1000000,3,1,1,1,1,1,1,1];
            for(var i:int=0;i<12;i++)if(String(int(values[i]))!=values[i] || int(values[i])<0 || int(values[i])>limits[i])return null;
            if(values[2]=="1" && values[3]=="0")return null;return values;
        }
        private function psHome():void
        {
            var rows:Array=[psNode("scope",psText("scope")),psNode("save",psText("save_current"),"new"),psNode("copy_runs",rcText("title"),"copy_runs")];
            for(var i:int=0;i<psRows.length;i++){var row:Object=psNode(psRows[i].id,psRows[i].label,"open");row.presetId=psRows[i].id;rows.push(row);}
            setListData(new DataProvider(rows));
        }
        private function psPreview(run:Boolean,source:Object):Array
        {
            var rows:Array=[];var values:Array=run?psRun(source.run):psShared(source.shared);if(values==null)return rows;
            var keys:Array=run?["respectLevels","levelMargin","fastTravelMode","fastTravelThresholdMetres","ordinaryTravelMode","allowBoatShortcuts","preserveDestination","allowMeditation","includeRevealedLocations","informationScope","manualOrdering","questFocusMode"]:["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","route_detail_view","world_route_mode","world_route_remembered_mode","spoiler_protection_enabled","spoiler_knowledge_basis","minimap_lookahead_visits"];
            for(var i:int=0;i<keys.length;i++)
            {
                var label:String=run?CommonUtils.getLocalization("the_traveler_planner_runSetting"+keys[i]):i==7||i==8?psText(keys[i]):mgText(keys[i]);
                var value:String=String(values[i]);
                if(run)
                {
                    if([0,5,6,7,8,10].indexOf(i)>=0)value=CommonUtils.getLocalization("the_traveler_planner_"+(value=="1"?"runSettingsOn":"runSettingsOff"));
                    else if(i==2)value=CommonUtils.getLocalization("the_traveler_planner_"+["runSettingsEnabled","runSettingsThresholdMode","runSettingsDisabled"][int(value)]);
                    else if(i==4)value=CommonUtils.getLocalization("the_traveler_planner_"+["runSettingsFastest","runSettingsCurrent","runSettingsHorse","runSettingsFoot"][int(value)]);
                    else if(i==11)value=CommonUtils.getLocalization("the_traveler_planner_"+["questFocusNearby","questFocusTogether"][int(value)]);
                    else if(i==9)value=CommonUtils.getLocalization("the_traveler_planner_"+["runSettingsNatural","runSettingsFull"][int(value)]);
                }
                else value=i==7||i==8?psText("value_"+value):mgValue(keys[i],value);
                rows.push(psNode("preview."+keys[i],label+": "+value));
            }
            return rows;
        }
        private function psDetail():void
        {
            if(psDraft==null)return;
            var rows:Array=[psNode("scope",psText("scope")),psNode("name",psText("name")+": "+psDraft.label,"name")];
            var shared:Object=psNode("shared_preview",psText("shared_scope"),"preview_shared");rows.push(shared);
            if(psDraft.run!="")rows.push(psNode("run_preview",psText("run_scope"),"preview_run"));
            if(psDraft.id=="")rows.push(psNode("save",psText("save"),"save_confirm"));
            else
            {
                if(psCurrent!=null && psCurrent.run!="" && psDraft.run!="")rows.push(psNode("apply_run",psText("apply_run"),"apply_run_confirm"));
                rows.push(psNode("apply_shared",psText("apply_shared"),"apply_shared_confirm"));
                if(psDraft.label!=psDraft.originalLabel)rows.push(psNode("rename",psText("rename"),"rename_confirm"));
                rows.push(psNode("delete",psText("delete"),"delete_confirm"));
            }
            setListData(new DataProvider(rows));
        }
        private function psKeyboard():Boolean
        {
            if(psDraft==null || teContext!=null)return false;
            if(InputManager.getInstance().isGamepad())return psRequest("text");
            var draft:Object=psDraft;var view:Object=psTop();var read:int=psRead;var serial:int=psSerial;
            var current:Function=function():Boolean{return psActive && visible && psDraft===draft && psTop()===view && psRead==read && psSerial==serial && psPending==null;};
            var accept:Function=function(text:String):void{if(current()){draft.label=text;psRender={serial:serial,view:view,kind:"detail"};}};
            return teOpen(psText("name"),draft.label,96,false,new TextFormat("$NormalFont",24,0xddd5c1),accept,current,lbText("apply"),lbText("back"));
        }
        private function psReceive(data:Object):void
        {
            var request:Object=psPending;
            if(!psActive || request==null || request.sent!==true || request.view!==psTop() || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;var applied:Object=data.applied;var reason:Object=data.reason;var durable:Object=data.durabilityVerified;
            if(schema!==1 || token!==request.token || kind!==request.kind || typeof success!="boolean" || typeof applied!="boolean" || typeof reason!="string" || reason.length>96 || durable!==false)return;
            if(kind=="text")
            {
                var text:Object=data.text;if(typeof text!="string" || text.length>96 || text.indexOf("\n")>=0 || text.indexOf("\r")>=0)return;
                if(psPending!==request || !psActive || request.view!==psTop())return;
                psPending=null;if(success && text!="" && psDraft!=null)psDraft.label=text;
                psRender={serial:psSerial,view:request.view,kind:"detail"};return;
            }
            if(kind!="read")
            {
                if(psPending!==request || !psActive || request.view!==psTop())return;
                psPending=null;psRead=0;psHead="";psDraft=null;
                if(!success || !applied){psMessage(reason=="duplicate_name"?psText("duplicate_name"):psText("failed"),true);return;}
                psMessage(psText("saved"));psRender={serial:psSerial,view:request.view,kind:"refresh"};return;
            }
            var head:Object=data.head;var run:Object=data.currentRun;var shared:Object=data.currentShared;var supplied:Object=data.rows;var sources:Object=data.runSourcesAvailable;
            if(!success)
            {
                if(psPending!==request || !psActive || request.view!==psTop())return;
                psPending=null;psRead=0;psMessage(mgText("unavailable"),true);return;
            }
            if(applied || reason!="" || sources!==false || typeof head!="string" || head.length>40 || typeof run!="string" || (run!="" && psRun(run)==null) || typeof shared!="string" || psShared(shared)==null || !(supplied is Array) || supplied.length>32)return;
            var rows:Array=[];var seen:Object={};
            for(var i:int=0;i<supplied.length;i++)
            {
                var source:Object=supplied[i];if(source==null)return;
                var id:Object=source.id;var label:Object=source.label;var ownRun:Object=source.run;var ownShared:Object=source.shared;
                if(typeof id!="string" || !/^preset:[1-9][0-9]{0,9}$/.test(id) || seen[id] || typeof label!="string" || label.length==0 || label.length>96 || typeof ownRun!="string" || (ownRun!="" && psRun(ownRun)==null) || typeof ownShared!="string" || psShared(ownShared)==null)return;
                seen[id]=true;rows.push({id:id,label:label,run:ownRun,shared:ownShared});
            }
            if(psPending!==request || !psActive || request.view!==psTop())return;
            psPending=null;psRead=request.token;psHead=head;psRows=rows;psCurrent={run:run,shared:shared};psDraft=null;psHome();
        }
        private function psSelect(data:Object):Boolean
        {
            if(data==null || data.travelerPreset!==true)return false;
            if(psPending!=null || teContext!=null)return true;
            if(data===psEntry)
            {storeCurrentMenuState(data,false);psActive=true;psRequest("read");psMessage(mgText("reading"));return true;}
            if(!psActive || psTop()==null)return true;
            if(data.action=="retry"){psRender={serial:psSerial,view:psTop(),kind:"refresh"};return true;}
            if(data.read!=psRead || data.head!=psHead || psRead<=0)return true;
            if(data.action=="copy_runs"){rcPresetOpen(data);return true;}
            if(data.action=="new" || data.action=="open")
            {
                var source:Object=psCurrent;
                if(data.action=="open")
                {source=null;for(var i:int=0;i<psRows.length;i++)if(psRows[i].id==data.presetId)source=psRows[i];}
                if(source==null)return true;
                psDraft={id:data.action=="new"?"":source.id,label:data.action=="new"?"":source.label,originalLabel:data.action=="new"?"":source.label,run:source.run,shared:source.shared};
                storeCurrentMenuState(data,false);psDetail();return true;
            }
            if(psDraft==null)return true;
            var action:String=data.action;
            if(action=="name"){psKeyboard();return true;}
            if(action=="preview_run" || action=="preview_shared")
            {storeCurrentMenuState(data,false);setListData(new DataProvider(psPreview(action=="preview_run",psDraft)));return true;}
            if(action.indexOf("_confirm")>0)
            {
                var operation:String=action.substr(0,action.length-8);
                if(["save","rename"].indexOf(operation)>=0 && (psDraft.label.length==0 || psDraft.label.length>96))return true;
                var rows:Array=[psNode("confirm_info",psText(operation+"_confirm"))];
                if(operation=="apply_run" || operation=="apply_shared")rows=rows.concat(psPreview(operation=="apply_run",psDraft));
                rows.push(psNode("confirm",operation=="delete"?psText("delete"):lbText("apply"),operation));
                storeCurrentMenuState(data,false);setListData(new DataProvider(rows));return true;
            }
            if(["save","rename","delete","apply_run","apply_shared"].indexOf(action)>=0)
            {if(psRequest(action))psMessage(mgText("applying"));return true;}
            return true;
        }

public static const IGMActionType_CommonMenu:uint = 0;
      
      public static const IGMActionType_Close:uint = 1;
      
      public static const IGMActionType_MenuHolder:uint = 2;
      
      public static const IGMActionType_MenuLastHolder:uint = 3;
      
      public static const IGMActionType_Load:uint = 4;
      
      public static const IGMActionType_Save:uint = 5;
      
      public static const IGMActionType_Quit:uint = 6;
      
      public static const IGMActionType_Preset:uint = 7;
      
      public static const IGMActionType_Toggle:uint = 8;
      
      public static const IGMActionType_List:uint = 9;
      
      public static const IGMActionType_Slider:uint = 10;
      
      public static const IGMActionType_LoadLastSave:uint = 11;
      
      public static const IGMActionType_Tutorials:uint = 12;
      
      public static const IGMActionType_Credits:uint = 13;
      
      public static const IGMActionType_Help:uint = 14;
      
      public static const IGMActionType_Controls:uint = 15;
      
      public static const IGMActionType_ControllerHelp:uint = 16;
      
      public static const IGMActionType_NewGame:uint = 17;
      
      public static const IGMActionType_CloseGame:uint = 18;
      
      public static const IGMActionType_UIRescale:uint = 19;
      
      public static const IGMActionType_Gamma:uint = 20;
      
      public static const IGMActionType_DbgStartQuest:uint = 21;
      
      public static const IGMActionType_Gwint:uint = 22;
      
      public static const IGMActionType_ImportSave:uint = 23;
      
      public static const IGMActionType_KeyBinds:uint = 24;
      
      public static const IGMActionType_Back:uint = 25;
      
      public static const IGMActionType_NewGamePlus:uint = 26;
      
      public static const IGMActionType_InstalledDLC:uint = 27;
      
      public static const IGMActionType_Button:uint = 28;
      
      public static const IGMActionType_ToggleRender:uint = 29;
      
      public static const IGMActionType_ListWithCondition:uint = 32;
      
      public static const IGMActionType_Stepper:uint = 33;
      
      public static const IGMActionType_ToggleStepper:uint = 34;
      
      public static const IGMActionType_Separator:uint = 35;
      
      public static const IGMActionType_SubtleSeparator:uint = 36;
      
      public static const IGMActionType_PurchaseEP3:uint = 43;
      
      public static const IGMActionType_NewGameLY:uint = 50;
      
      public static const IGMActionType_Options:uint = 100;
      
      private static const ACTION_CLOSE:uint = 0;
      
      private static const ACTION_SCROLL:uint = 1;
      
      private static const ACTION_USE:uint = 2;
      
      private static const ACTION_Y:uint = 3;
      
      private static const ACTION_X:uint = 4;
      
      private static const ACTION_APPLY_PRESET:uint = 5;
      
      private static const ACTION_DOWNLOAD:uint = 66;
      
      public static const CST_CLOUD:* = 30;
      
      public static const OnOptionPanelClosed:String = "OnOptionPanelClosed";
      
      public static var _DLSSIsSupported:Boolean = true;
      
      public static var _RTEnabled:Boolean = true;
      
      public static var AAModeIntTag:uint = 0;
      
      public static var Virtual_SSAOSolutionIntTag:uint = 0;
      
      internal static const BALLAD_TOOLTIP_TEXT_MARGIN:Number = 12;
      
      internal static const BALLAD_TOOLTIP_FRAME_EXTRA:Number = 6;
      
      private var importME:IngameMenuEntry;
      
      public var mcInputFeedbackModule:ModuleInputFeedback;
      
      public var mcCloseBtn:ConditionalCloseButton;
      
      public var menuListModule:SimpleListModule;
      
      public var mcCustomDialogEp1:MovieClip;
      
      public var mcCustomDialogEp2:MovieClip;
      
      public var mcCustomDialogGOTY:MovieClip;
      
      public var mcCustomDialogGOTY_NGE:MovieClip;
      
      public var mcCustomDialogGalaxySignIn:MovieClip;
      
      public var mcCustomDialogMod:MovieClip;
      
      public var mcCustomDialogMarketing:CheckboxListPopup;
      
      public var mcCustomDialogLicenseAgreement:W3LicenseAgreementPopup;
      
      public var mcCustomDialogReminder:MovieClip;
      
      public var mcTermsOfUseDialog:MovieClip;
      
      public var mcErrorDialog:MovieClip;
      
      public var mcCloudSavesModalDialog:MovieClip;
      
      public var mcGammaModule:GammaSettingModule;
      
      public var mcHelpModule:StaticOptionModule;
      
      public var mcUIRescaleModule:UIRescaleModule;
      
      public var mcGameMappingModule:GamepadMappingModule;
      
      public var mcOptionListModule:OptionListModule;
      
      public var mcSaveSlotListModule:SaveSlotListModule;
      
      public var mcKeyBindModule:KeyBindsOptionModule;
      
      public var mcInstalledDLCModule:InstalledDLCModule;
      
      public var mcLoadIndicator:MovieClip;
      
      public var mcModdedTooltip:TooltipModded;
      
      public var _lastRequestedUrl:String;
      
      public var mcBlackBackground:W3Background;
      
      public var mcInputBackground:MovieClip;
      
      public var txtUserName:TextField;
      
      public var txtVersion:TextField;
      
      public var txtFrameRateMode:TextField;
      
      public var mcCloudSaveButton:InputFeedbackButton;
      
      public var brCloudSaveBorder:DisplayObject;
      
      public var isCloudUserSignedIn:Boolean = false;
      
      public var mcAnchor_MODULE_Tooltip:MovieClip;
      
      public var previousEntries:Vector.<DataProvider>;
      
      public var previousContainers:Vector.<Object>;
      
      public var previousSelections:Vector.<int>;
      
      public var rootData:Array;
      
      private var _isMainMenu:Boolean = false;
      
      private var _ignoreInput:Boolean = false;
      
      public var _hardwareCursorOn:Boolean = false;
      
      public var _telemetryConsent:Boolean = false;
      
      public var _consentPopupWasShown:Boolean = false;
      
      public var _waitingQRCodePicture:Boolean = false;
      
      public var _hidNavButtUse:Boolean = false;
      
      public var _hidNavButtStick:Boolean = false;
      
      public var _hidNavButtProfile:Boolean = false;
      
      private var _hideAnimationPlaying:Boolean = false;
      
      private var _platform:int = 0;
      
      private var _isPlatformXBox:Boolean = false;
      
      private var _isPlatformPlayStation:Boolean = false;
      
      private var _panelMode:Boolean = false;
      
      private var _inPanel:Boolean = false;
      
      private var popupQueue:Array = [];
      
      private var _reminderIsPlatformPC:Boolean;
      
      public var switchFeaturesPopUp:SwitchFeaturesPopUp;
      
      public var mcSwitchHoldMode:W3TextArea;
      
      public var mcMyRewardsPanel:MyRewardsPanel;
      
      public var mcAccountButtonPanel:AccountButtonPanel;
      
      public var mcUserNamePanel:MainMenuUserNamePanel;
      
      internal var cachedBalladTooltipVis:Boolean = false;
      
      internal var cachedBalladTooltipText:String = "";
      
      private var _currentDialogIndex:int = -1;
      
      private var _queuedDialogIndices:Vector.<int> = new Vector.<int>();
      
      private var _currentDialogTimer:Timer;
      
      private var _fontLoadTimer:Timer;
      
      private var _fontLoadDelay:Number = 1000;
      
      protected var _lastSetShowPresetInputFeedback:Boolean = false;
      
      private var logoLoadHandler:ModImageLoadHandler;
      
      public function IngameMenu()
      {
         addFrameScript(0,this.frame1);
         super();
         this.previousEntries = new Vector.<DataProvider>();
         this.previousContainers = new Vector.<Object>();
         this.previousSelections = new Vector.<int>();
         upToCloseEnabled = false;
         this.mcInputFeedbackModule.clickable = false;
         this.mcInputFeedbackModule.showBackground = true;
         this.mcInputBackground = this.mcInputFeedbackModule["mcInputBackground"] as MovieClip;
         stage.addEventListener(MouseEvent.CLICK,this.onStageClicked,false,1,true);
         stage.addEventListener(GestureEvent.GESTURE_TWO_FINGER_TAP,this.handleGestureTwoFingerTap,false,0,true);
         this.mcBlackBackground.visibilityChangeCallback = this.onBackgroundVisibilityChanged;
         this.__setProp_mcCloudSaveButton_Scene1_mcCloudSaveButton_0();
         this.__setProp_mcCloseBtn_Scene1_mcCloseBtn_0();
      }
      
      public function set inPanel(param1:Boolean) : void
      {
         this._inPanel = param1;
         if(this.mcAccountButtonPanel)
         {
            this.mcAccountButtonPanel.visible = this._isMainMenu && !this._inPanel;
         }
         if(this.mcUserNamePanel)
         {
            this.mcUserNamePanel.setIsInPanel(this._inPanel);
         }
         if(this.menuListModule)
         {
            this.menuListModule.lockSelection = this._inPanel;
         }
         if(this.mcCloseBtn)
         {
            this.mcCloseBtn.visible = this._inPanel;
         }
      }
      
      public function get inPanel() : Boolean
      {
         return this._inPanel;
      }
      
      public function handleGestureTwoFingerTap(param1:GestureEvent) : void
      {
         if(!this.handleNavigateBack())
         {
            if(!this._isMainMenu)
            {
               this.hideAnimation();
            }
         }
      }
      
      public function onBackgroundVisibilityChanged(param1:Boolean) : void
      {
         this.mcInputFeedbackModule.showBackground = !param1;
      }
      
      public function setGogCloudState(param1:Object) : *
      {
         this.isCloudUserSignedIn = param1.isUserSignedIn;
      }
      
      public function SetCloudSaveVisibility(param1:Boolean) : void
      {
         if(this.brCloudSaveBorder)
         {
            this.brCloudSaveBorder.visible = false;
         }
         if(this.mcCloudSaveButton)
         {
            this.mcCloudSaveButton.visible = false;
            this.mcCloudSaveButton.clickable = false;
            this.mcCloudSaveButton.label = "[[ui_gog_cloud_saves_sign_in]]";
            this.mcCloudSaveButton.setDataFromStage(NavigationCode.GAMEPAD_L2,KeyCode.NUMBER_1);
            this.mcCloudSaveButton.validateNow();
         }
         if(param1)
         {
            this.mcInputFeedbackModule.appendButton(ACTION_APPLY_PRESET,NavigationCode.GAMEPAD_L2,KeyCode.C,"[[ui_gog_cloud_saves_title]]",true);
         }
         else
         {
            this.mcInputFeedbackModule.removeButton(ACTION_APPLY_PRESET,true);
         }
      }
      
      override protected function configUI() : void
      {
         var _loc1_:MovieClip = null;
         super.configUI();
            mgInit();
         this.inPanel = false;
         _contextMgr.defaultAnchor = this.mcAnchor_MODULE_Tooltip;
         _contextMgr.addGridEventsTooltipHolder(stage);
         if(this.txtUserName)
         {
            this.txtUserName.text = "";
         }
         if(this.txtVersion)
         {
            this.txtVersion.text = "";
         }
         this.SetCloudSaveVisibility(false);
         if(this.mcCustomDialogEp1)
         {
            this.closeCustomDialog(1,false);
         }
         if(this.mcCustomDialogEp2)
         {
            this.closeCustomDialog(2,false);
         }
         if(this.mcCustomDialogGOTY)
         {
            this.closeCustomDialog(3,false);
         }
         if(this.mcCustomDialogMod)
         {
            this.mcCustomDialogMod.visible = false;
         }
         if(this.mcCustomDialogMarketing)
         {
            this.mcCustomDialogMarketing.visible = false;
         }
         if(this.mcCustomDialogLicenseAgreement)
         {
            this.mcCustomDialogLicenseAgreement.visible = false;
         }
         if(this.mcCustomDialogReminder)
         {
            this.mcCustomDialogReminder.visible = false;
         }
         if(this.mcCustomDialogGOTY)
         {
            this.mcCustomDialogGOTY.visible = false;
         }
         if(this.mcCustomDialogGOTY_NGE)
         {
            this.mcCustomDialogGOTY_NGE.visible = false;
         }
         this.closeGalaxySignInDialog();
         if(this.mcErrorDialog)
         {
            this.mcErrorDialog.visible = false;
         }
         if(this.mcCloudSavesModalDialog)
         {
            this.mcCloudSavesModalDialog.visible = false;
         }
         if(this.mcTermsOfUseDialog)
         {
            this.mcTermsOfUseDialog.visible = false;
         }
         if(this.mcMyRewardsPanel)
         {
            this.mcMyRewardsPanel.visible = false;
         }
         this._lastRequestedUrl = "Requested. Please wait";
         focused = 1;
         if(this.mcBlackBackground)
         {
            this.mcBlackBackground.forceHide();
         }
         if(this.menuListModule)
         {
            this.menuListModule.focusable = false;
            this.menuListModule.titleText = "";
            _loc1_ = this.menuListModule.getChildByName("MenuContinue") as MovieClip;
            if(_loc1_)
            {
               _loc1_.visible = false;
            }
         }
         if(this.txtFrameRateMode)
         {
            this.txtFrameRateMode.visible = false;
         }
         if(this.mcCloseBtn)
         {
            this.mcCloseBtn.addEventListener(ButtonEvent.PRESS,this.handleClosePressed,false,0,true);
            this.mcCloseBtn.showOnSwitch2Mouser = true;
         }
         if(this.mcGammaModule)
         {
            this.mcGammaModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcKeyBindModule)
         {
            this.mcKeyBindModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcInstalledDLCModule)
         {
            this.mcInstalledDLCModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcHelpModule)
         {
            this.mcHelpModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcUIRescaleModule)
         {
            this.mcUIRescaleModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcGameMappingModule)
         {
            this.mcGameMappingModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcOptionListModule)
         {
            this.mcOptionListModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
         }
         if(this.mcSaveSlotListModule)
         {
            this.mcSaveSlotListModule.addEventListener(OnOptionPanelClosed,this.handlePanelClosed,false,0,true);
            this.mcSaveSlotListModule.mcScrollingList.addEventListener(ListEvent.INDEX_CHANGE,this.onSaveSlotSelected,false,0,true);
         }
         if(this.mcLoadIndicator)
         {
            this.mcLoadIndicator.visible = false;
         }
         if(this.mcSwitchHoldMode)
         {
            this.mcSwitchHoldMode.visible = false;
         }
         if(this.mcAccountButtonPanel)
         {
            this.mcAccountButtonPanel.addEventListener(MouseEvent.CLICK,this.handleAccountButtonClickOrTap,false,0,true);
            this.mcAccountButtonPanel.addEventListener(GestureEventEx.GESTURE_TAP,this.handleAccountButtonClickOrTap,false,0,true);
         }
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.entries",[this.handleEntriesSet]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.addloading",[this.handleAddLoadingOption]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.gamepad.mappings",[this.handleGamepadInfoRecieved]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.loadSlots",[this.handleRecievedLoadSlots]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.saveSlots",[this.handleRecievedSaveSlots]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.importSlots",[this.handleReceivedImportSlots]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.newGamePlusSlots",[this.handleReceivedNewGamePlusSlots]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.uirescale",[this.handleSetUIRescale]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.options.entries",[this.handleOptionsSet]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.optionPresetChange",[this.handleOptionPresetChanged]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.keybindValues",[this.handleKeybindValuesSet]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.installedDLCs",[this.handleInstalledDLCsSet]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.bigMessage1",[this.prepareBigMessageEp1]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.bigMessage2",[this.prepareBigMessageEp2]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.bigMessage3",[this.prepareBigMessageGOTY]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.bigMessage4",[this.prepareBigMessageGalaxySignIn]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.bigMessageMod",[this.prepareBigMessageMod]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.MarketingWindow",[this.setMarketingWindow]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.LicenseAgreementWindow",[this.setLicenseAgreementWindow]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.ReminderWindow",[this.setRedReminderWindow]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.framerateModeTooltip",[this.handleSetFramrateModeTooltip]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.ErrorHandleWindow",[this.setErrorHandlingWindow]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.AccountsTermsOfUseWindow",[this.setTermsOfUseWindow]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.gogCloudState",[this.setGogCloudState]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.myrewardspanel",[this.showMyRewardsPanel]));
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnConfigUI"));
         this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",false);
         this.mcInputFeedbackModule.appendButton(ACTION_SCROLL,NavigationCode.GAMEPAD_L3,-1,"[[panel_button_common_navigation]]",true);
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"ingamemenu.switchPopUp",[this.prepareSwtichPopUp]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"panel.switch.setup",[this.callSwitchFeatureFillData]));
      }
      
      public function callSwitchFeatureFillData(param1:Array) : void
      {
         this.switchFeaturesPopUp.fillDataSwitchFeatureTabs(param1);
      }
      
      override public function setPlatform(param1:uint) : void
      {
         var _loc2_:PatchNotesPopup = null;
         super.setPlatform(param1);
         this._platform = param1;
         this._isPlatformXBox = _inputMgr.isXboxPlatform();
         this._isPlatformPlayStation = _inputMgr.isPsPlatform();
         if(this._isMainMenu && this._platform == PlatformType.PLATFORM_XBOX1)
         {
            this.mcInputFeedbackModule.appendButton(ACTION_Y,NavigationCode.GAMEPAD_Y,-1,"[[panel_button_common_choose_profile]]",true);
         }
         _loc2_ = this.mcCustomDialogGOTY_NGE.getChildByName("content") as PatchNotesPopup;
         _loc2_.SetupData_41();
      }
      
      public function setIgnoreInput(param1:Boolean) : void
      {
         this._ignoreInput = param1;
      }
      
      public function setHardwareCursorOn(param1:Boolean) : void
      {
         this._hardwareCursorOn = param1;
      }
      
      private function addToPopupQueue(param1:MovieClip) : void
      {
         if(this.popupQueue.length == 0)
         {
            this.popupQueue.push(param1);
            param1.visible = true;
         }
         else
         {
            this.popupQueue.push(param1);
            param1.visible = false;
         }
      }
      
      private function showNextPopup() : void
      {
         if(this.popupQueue.length > 0)
         {
            this.popupQueue.splice(0,1);
            if(this.popupQueue.length > 0)
            {
               this.popupQueue[0].visible = true;
            }
         }
      }
      
      private function getCustomDialogByIndex(param1:int) : MovieClip
      {
         switch(param1)
         {
            case 1:
            case 2:
               return getChildByName("mcCustomDialogEp" + param1) as MovieClip;
            case 3:
               if(this._platform == PlatformType.PLATFORM_PC || this._platform == PlatformType.PLATFORM_PC_GDK || this._platform == PlatformType.PLATFORM_PS5 || this._platform == PlatformType.PLATFORM_XB_SCARLETT_LOCKHART || this._platform == PlatformType.PLATFORM_XB_SCARLETT_ANACONDA || this._platform == PlatformType.PLATFORM_SWITCH2)
               {
                  return getChildByName("mcCustomDialogGOTY_NGE") as MovieClip;
               }
               return getChildByName("mcCustomDialogGOTY") as MovieClip;
               break;
            case 4:
               return getChildByName("mcCustomDialogGalaxySignIn") as MovieClip;
            case 5:
               return getChildByName("mcCustomDialogMod") as MovieClip;
            case 6:
               return getChildByName("mcCustomDialogMarketing") as MovieClip;
            case 7:
               return getChildByName("mcCustomDialogLicenseAgreement") as MovieClip;
            case 8:
               return getChildByName("mcCustomDialogReminder") as MovieClip;
            default:
               return null;
         }
      }
      
      public function handleSetFramrateModeTooltip(param1:Object) : *
      {
         this.txtFrameRateMode.visible = param1.isVisible;
         if(param1.text)
         {
            this.txtFrameRateMode.text = param1.text;
         }
      }
      
      public function prepareSwtichPopUp(param1:Object) : *
      {
         this.switchFeaturesPopUp.openSwitchFeaturePopUpMenu();
      }
      
      public function prepareBigMessageEp1(param1:Object) : *
      {
         this.prepareBigMessage(param1);
      }
      
      public function prepareBigMessageEp2(param1:Object) : void
      {
         this.prepareBigMessage(param1);
      }
      
      public function prepareBigMessage(param1:Object) : Boolean
      {
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(param1.index);
         if(!_loc2_)
         {
            return false;
         }
         this.addToPopupQueue(_loc2_);
         this.setMessageTextValue(_loc2_,"tfTitle1",param1.tfTitle1,true);
         this.setMessageTextValue(_loc2_,"tfTitle2",param1.tfTitle2,true);
         this.setMessageTextValue(_loc2_,"tfTitlePath1",param1.tfTitlePath1,true,"mcPathTitle");
         this.setMessageTextValue(_loc2_,"tfTitlePath2",param1.tfTitlePath2,true,"mcPathTitle");
         this.setMessageTextValue(_loc2_,"tfTitlePath3",param1.tfTitlePath3,true,"mcPathTitle");
         this.setMessageTextValue(_loc2_,"tfDescPath1",param1.tfDescPath1,false,"mcPathDescription");
         this.setMessageTextValue(_loc2_,"tfDescPath2",param1.tfDescPath2,false,"mcPathDescription");
         this.setMessageTextValue(_loc2_,"tfDescPath3",param1.tfDescPath3,false,"mcPathDescription");
         this.setMessageTextValue(_loc2_,"tfWarning1",param1.tfWarning,false,"mcPathWarning");
         this.setMessageTextValue(_loc2_,"tfWarning2",param1.tfWarning,false,"mcPathWarning");
         this.setMessageTextValue(_loc2_,"tfGoodLuck",param1.tfGoodLuck,true);
         if(this._queuedDialogIndices)
         {
            this._queuedDialogIndices[this._queuedDialogIndices.length] = param1.index;
         }
         this.showNextCustomDialog();
         return true;
      }
      
      public function prepareBigMessageGOTY(param1:Object) : Boolean
      {
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(param1.index);
         if(!_loc2_)
         {
            return false;
         }
         this.setMessageTextValue(_loc2_,"tfTitle1",param1.tfTitle1,true);
         this.setMessageTextValue(_loc2_,"tfContent",param1.tfContent,false);
         this.setMessageTextValue(_loc2_,"tfTitleEnd",param1.tfTitleEnd,true);
         this.addToPopupQueue(_loc2_);
         if(this._queuedDialogIndices)
         {
            this._queuedDialogIndices[this._queuedDialogIndices.length] = param1.index;
         }
         this.showNextCustomDialog();
         return true;
      }
      
      public function prepareBigMessageMod(param1:Object) : Boolean
      {
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(5);
         if(!_loc2_)
         {
            return false;
         }
         var _loc3_:ModVerificationPopup = _loc2_ as ModVerificationPopup;
         if(_loc3_)
         {
            _loc3_.data = param1;
         }
         this.addToPopupQueue(_loc2_);
         return true;
      }
      
      public function prepareBigMessageGalaxySignIn(param1:Object) : Boolean
      {
         var _loc5_:MovieClip = null;
         var _loc6_:int = 0;
         var _loc7_:DisplayObject = null;
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(param1.index);
         if(!_loc2_)
         {
            return false;
         }
         _loc2_.visible = true;
         this.setMessageTextValue(_loc2_,"tfTitleSignIn",param1.tfTitleSignIn,false);
         this.setMessageTextValue(_loc2_,"tfContentSignInTopA",param1.tfContentSignInTopA,false);
         this.setMessageTextValue(_loc2_,"tfContentSignInTopB",param1.tfContentSignInTopB,false);
         this.setMessageTextValue(_loc2_,"tfContentSignInTopC",param1.tfContentSignInTopC,false);
         this.setMessageTextValue(_loc2_,"tfContentSignIn2",param1.tfContentSignIn2,false);
         this.setMessageTextValue(_loc2_,"tfContentSignIn3",param1.tfContentSignIn3,false);
         this.setMessageTextValue(_loc2_,"tfLink1",param1.tfLink1,false);
         var _loc3_:W3UILoader = this.mcCustomDialogGalaxySignIn.getChildByName("mcQrCodeLoader") as W3UILoader;
         if(_loc3_)
         {
            _loc3_.visible = false;
            _loc3_.source = "";
         }
         if(param1.isPlatformPC)
         {
            _loc5_ = _loc2_.getChildByName("textFieldBackground") as MovieClip;
            _loc5_.visible = false;
         }
         if(this._queuedDialogIndices)
         {
            this._queuedDialogIndices[this._queuedDialogIndices.length] = param1.index;
         }
         var _loc4_:InputFeedbackButton = _loc2_.getChildByName("mcCancelButton") as InputFeedbackButton;
         if(_loc4_)
         {
            _loc6_ = 227;
            _loc4_.x = 513 + _loc6_;
            _loc7_ = _loc2_.getChildByName("brEscBorder") as DisplayObject;
            if(_loc7_)
            {
               _loc7_.x = 468 + _loc6_;
               _loc7_.visible = false;
            }
            _loc4_.visible = true;
            _loc4_.clickable = true;
            _loc4_.label = "[[panel_common_cancel]]";
            _loc4_.setShiftForGamepad(26,0);
            _loc4_.setDataFromStage(NavigationCode.GAMEPAD_B,KeyCode.ESCAPE);
            _loc4_.addEventListener(ButtonEvent.PRESS,this.showBigMessageFinished4,false,0,true);
            _loc4_.validateNow();
         }
         this.setupTermsButton(_loc2_);
         this.hideNavButtonsMainMenu();
         return true;
      }
      
      public function closeGalaxySignInDialog() : *
      {
         if(this.mcCustomDialogGalaxySignIn)
         {
            if(this.mcCustomDialogGalaxySignIn.visible)
            {
               this.showNavButtonsMainMenu();
            }
            this.mcCustomDialogGalaxySignIn.visible = false;
         }
         if(this.mcCustomDialogReminder)
         {
            if(this.mcCustomDialogReminder.visible)
            {
               this.showNextPopup();
               this.mcCustomDialogReminder.visible = false;
            }
         }
      }
      
      public function ShowCloudModal(param1:String) : *
      {
         var _loc2_:TextField = null;
         var _loc3_:TextField = null;
         if(!this.mcCloudSavesModalDialog)
         {
            return;
         }
         var _loc4_:TextField = this.mcCloudSavesModalDialog.getChildByName("tfPersonaName") as TextField;
         if(_loc4_ != null)
         {
            _loc4_.htmlText = param1;
         }
         _loc2_ = _loc4_;
         _loc4_ = this.mcCloudSavesModalDialog.getChildByName("tfTitle") as TextField;
         if(_loc4_ != null)
         {
            _loc4_.htmlText = "[[ui_gog_cloud_saves_title]]";
         }
         _loc4_ = this.mcCloudSavesModalDialog.getChildByName("tfExplain") as TextField;
         if(_loc4_ != null)
         {
            _loc4_.htmlText = "[[ui_gog_cloud_saves_explained]]";
         }
         _loc4_ = this.mcCloudSavesModalDialog.getChildByName("tfLoggedIn") as TextField;
         if(_loc4_ != null)
         {
            _loc4_.htmlText = "[[ui_gog_cloud_logged_in]]";
         }
         _loc3_ = _loc4_;
         var _loc5_:TextFormat = new TextFormat();
         if(CoreComponent.isArabicAligmentMode)
         {
            _loc2_.x = -146.05;
            _loc3_.x = 220.05;
            _loc5_.align = "right";
            _loc2_.setTextFormat(_loc5_);
            _loc5_.align = "left";
            _loc3_.setTextFormat(_loc5_);
         }
         else
         {
            _loc2_.x = 220.05;
            _loc3_.x = -146.05;
            _loc5_.align = "left";
            _loc2_.setTextFormat(_loc5_);
            _loc5_.align = "right";
            _loc3_.setTextFormat(_loc5_);
         }
         var _loc6_:InputFeedbackButton = this.mcCloudSavesModalDialog.getChildByName("mcSignOutButton") as InputFeedbackButton;
         if(!_loc6_)
         {
            return;
         }
         var _loc7_:Boolean = InputManager.getInstance().isSwitchPlatform();
         _loc6_.visible = true;
         _loc6_.clickable = true;
         _loc6_.label = "[[ui_gog_button_signout]]";
         _loc6_.setDataFromStage(_loc7_ ? NavigationCode.GAMEPAD_Y : NavigationCode.GAMEPAD_X,KeyCode.Q);
         _loc6_.addEventListener(ButtonEvent.PRESS,this.handleMyRewardsSignOut,false,0,false);
         _loc6_.validateNow();
         var _loc8_:InputFeedbackButton = this.mcCloudSavesModalDialog.getChildByName("mcAcceptButton") as InputFeedbackButton;
         if(!_loc8_)
         {
            return;
         }
         _loc8_.visible = true;
         _loc8_.clickable = true;
         _loc8_.label = "[[panel_common_accept]]";
         _loc8_.setDataFromStage(NavigationCode.GAMEPAD_A,KeyCode.ENTER);
         _loc8_.addEventListener(ButtonEvent.PRESS,this.handleMyRewardsAccept,false,0,false);
         _loc8_.validateNow();
         if(this._platform == PlatformType.PLATFORM_PC)
         {
            _loc8_.x = 146.6;
            _loc8_.setShiftForGamepad(10,0);
         }
         else
         {
            _loc8_.x = 317.65;
            _loc8_.setShiftForGamepad(20,0);
         }
         if(this.mcInputFeedbackModule)
         {
            this.mcInputFeedbackModule.setVisibility(false);
         }
         this.addToPopupQueue(this.mcCloudSavesModalDialog);
      }
      
      public function GalaxyQRSignInCancel() : *
      {
         this.closeGalaxySignInDialog();
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnGalaxyQRSignInCancel"));
      }
      
      private function LoadQR(param1:MovieClip) : *
      {
         var _loc3_:TextField = null;
         var _loc2_:W3UILoader = param1.getChildByName("mcQrCodeLoader") as W3UILoader;
         if(_loc2_)
         {
            _loc2_.source = "qrcode.qrcode";
            _loc2_.visible = true;
            _loc2_.validateNow();
         }
         if(param1.getChildByName("tfLink1"))
         {
            _loc3_ = param1.getChildByName("tfLink1") as TextField;
            _loc3_.addEventListener(MouseEvent.CLICK,this.handleTfUrl,false,0,true);
            if(_loc3_.htmlText != this._lastRequestedUrl)
            {
               _loc3_.htmlText = this._lastRequestedUrl;
            }
         }
      }
      
      public function QRCodeReadyToLoad(param1:String) : *
      {
         if(this._lastRequestedUrl != param1)
         {
            this._lastRequestedUrl = param1;
         }
         if(this.mcCustomDialogGalaxySignIn)
         {
            this.LoadQR(this.mcCustomDialogGalaxySignIn);
         }
         if(this.mcCustomDialogReminder)
         {
            this.LoadQR(this.mcCustomDialogReminder.mcQRPanel);
         }
      }
      
      protected function handleTfUrl() : *
      {
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnVisitSignInPage"));
      }
      
      public function setMarketingWindow(param1:Object) : Boolean
      {
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(6);
         if(!_loc2_)
         {
            return false;
         }
         var _loc3_:CheckboxListPopup = _loc2_ as CheckboxListPopup;
         if(_loc3_)
         {
            _loc3_.data = param1;
         }
         this.addToPopupQueue(_loc2_);
         return true;
      }
      
      public function setLicenseAgreementWindow(param1:Object) : Boolean
      {
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(7);
         if(!_loc2_)
         {
            return false;
         }
         var _loc3_:W3LicenseAgreementPopup = _loc2_ as W3LicenseAgreementPopup;
         if(_loc3_)
         {
            _loc3_.data = param1;
            _loc3_.btnAccept.addEventListener(ButtonEvent.PRESS,this.onLAButtonAcceptClicked,false,0,true);
            _loc3_.btnDecline.addEventListener(ButtonEvent.PRESS,this.onLAButtonDeclineClicked,false,0,true);
         }
         this.addToPopupQueue(_loc2_);
         return true;
      }
      
      public function setRedReminderWindow(param1:Object) : Boolean
      {
         var _loc3_:String = null;
         var _loc4_:* = undefined;
         var _loc5_:W3UILoader = null;
         if(!param1)
         {
            return false;
         }
         var _loc2_:MovieClip = this.getCustomDialogByIndex(8);
         if(!_loc2_)
         {
            return false;
         }
         if(_loc2_)
         {
            _loc3_ = CommonUtils.toUpperCaseSafe(param1.TextTitle);
            this.setMessageTextValue(_loc2_,"txtTitle",_loc3_,false,"",true);
            this.setMessageTextValue(_loc2_,"txtMessage",param1.TextContent,false,"",true);
            this.setMessageTextValue(_loc2_,"txtPcLoginInfo",param1.TextLoginInfo,false,"",true);
            this.setMessageTextValue(_loc2_.mcQRPanel,"txtSignin",param1.TextSignIn,false,"",true);
            this._reminderIsPlatformPC = param1.isPlatformPC;
            _loc2_.mcQRPanel.visible = !param1.isPlatformPC;
            _loc2_.txtPcLoginInfo.visible = param1.isPlatformPC;
            _loc2_.x = (1920 - _loc2_.mcBackground.width) / 2;
            _loc2_.y = (1080 - _loc2_.mcBackground.height) / 2;
            _loc4_ = _loc2_.getChildByName("btnOkay");
            _loc4_.visible = true;
            _loc4_.clickable = true;
            _loc4_.label = "[[panel_common_cancel]]";
            _loc4_.setDataFromStage(NavigationCode.GAMEPAD_B,KeyCode.ESCAPE);
            _loc4_.addEventListener(ButtonEvent.PRESS,this.onReminderOkClicked,false,0,false);
            _loc4_.validateNow();
            _loc5_ = _loc2_.mcQRPanel.getChildByName("mcQrCodeLoader") as W3UILoader;
            if(_loc5_)
            {
               _loc5_.visible = false;
               _loc5_.source = "";
            }
         }
         this.addToPopupQueue(_loc2_);
         return true;
      }
      
      private function feedbackViewTerms(param1:ButtonEvent) : void
      {
         this.setTermsOfUseWindow(null);
      }
      
      private function setupTermsButton(param1:MovieClip) : void
      {
         var _loc2_:InputFeedbackButton = param1.getChildByName("mcTermsButton") as InputFeedbackButton;
         if(!_loc2_)
         {
            return;
         }
         var _loc3_:DisplayObject = param1.getChildByName("brTermsBorder") as DisplayObject;
         if(_loc3_)
         {
            _loc3_.visible = false;
         }
         _loc2_.visible = false;
      }
      
      private function onLAButtonAcceptClicked(param1:ButtonEvent) : void
      {
         if(this.mcCustomDialogLicenseAgreement.hasScrolledDownFully())
         {
            this.mcCustomDialogLicenseAgreement.visible = false;
            this.mcCustomDialogLicenseAgreement.tryAcceptFromOutside();
            this.showNextPopup();
         }
      }
      
      private function onLAButtonDeclineClicked(param1:ButtonEvent) : void
      {
         if(this.mcCustomDialogLicenseAgreement.hasScrolledDownFully())
         {
         }
      }
      
      private function onReminderOkClicked(param1:ButtonEvent) : void
      {
         if(this.mcCustomDialogReminder.visible)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnGalaxyQRSignInCancel"));
            this.showNextPopup();
            this.mcCustomDialogReminder.visible = false;
         }
      }
      
      public function setErrorHandlingWindow(param1:Object) : *
      {
         if(!param1 || !this.mcErrorDialog)
         {
            return false;
         }
         this.closeGalaxySignInDialog();
         this.addToPopupQueue(this.mcErrorDialog);
         this.setMessageTextValue(this.mcErrorDialog,"tfTitleError",param1.tfTitleError,false);
         this.setMessageTextValue(this.mcErrorDialog,"tfDescription",param1.tfDescription,false);
         var _loc2_:InputFeedbackButton = this.mcErrorDialog.getChildByName("mcTryButton") as InputFeedbackButton;
         if(_loc2_ == null)
         {
            return false;
         }
         var _loc3_:Boolean = InputManager.getInstance().isSwitchPlatform();
         _loc2_.visible = true;
         _loc2_.clickable = true;
         _loc2_.label = "[[ui_gog_error_close_button]]";
         _loc2_.setDataFromStage(_loc3_ ? NavigationCode.GAMEPAD_Y : NavigationCode.GAMEPAD_X,KeyCode.ENTER);
         _loc2_.addEventListener(ButtonEvent.PRESS,this.feedbackErrorHandling,false,0,false);
         _loc2_.validateNow();
      }
      
      public function hideErrorHandlingWindow() : void
      {
         if(this.mcErrorDialog)
         {
            this.mcErrorDialog.visible = false;
         }
      }
      
      private function handleMyRewardsAccept(param1:ButtonEvent) : void
      {
         if(this.mcCloudSavesModalDialog)
         {
            this.mcCloudSavesModalDialog.visible = false;
         }
         if(this.mcInputFeedbackModule)
         {
            this.mcInputFeedbackModule.setVisibility(true);
         }
         this.showNextPopup();
      }
      
      private function handleMyRewardsSignOut(param1:ButtonEvent) : void
      {
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnGalaxyUnlinkAccounts"));
         this.handleMyRewardsAccept(null);
      }
      
      private function hideNavButtonsMainMenu() : void
      {
         if(this.mcInputFeedbackModule)
         {
            this._hidNavButtUse = this.mcInputFeedbackModule.removeButton(ACTION_USE,true);
            this._hidNavButtStick = this.mcInputFeedbackModule.removeButton(ACTION_SCROLL,true);
            this._hidNavButtProfile = this.mcInputFeedbackModule.removeButton(ACTION_Y,true);
            this.mcInputFeedbackModule.removeButton(ACTION_X,true);
            this.mcInputFeedbackModule.removeButton(ACTION_CLOSE,true);
         }
      }
      
      private function showNavButtonsMainMenu() : void
      {
         var _loc1_:Boolean = false;
         if(this._hidNavButtUse)
         {
            this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
         }
         if(this._hidNavButtStick)
         {
            this.mcInputFeedbackModule.appendButton(ACTION_SCROLL,NavigationCode.GAMEPAD_L3,-1,"[[panel_button_common_navigation]]",true);
         }
         if(this._hidNavButtProfile)
         {
            _loc1_ = InputManager.getInstance().isSwitchPlatform();
            this.mcInputFeedbackModule.appendButton(ACTION_Y,_loc1_ ? NavigationCode.GAMEPAD_X : NavigationCode.GAMEPAD_Y,-1,"[[panel_button_common_choose_profile]]",true);
         }
      }
      
      public function showMainMenuButtonPanel(param1:Boolean) : void
      {
         this.mcInputFeedbackModule.visible = param1;
      }
      
      private function feedbackTermsOfUse(param1:ButtonEvent) : void
      {
         if(this.mcTermsOfUseDialog)
         {
            this.mcTermsOfUseDialog.visible = false;
            this.showNextPopup();
         }
      }
      
      private function chooseTermsOfUseText() : String
      {
         return "[[ui_gog_terms_big_text_xb1]]";
      }
      
      public function setTermsOfUseWindow(param1:Object) : *
      {
         return false;
      }
      
      public function DLSSIsSupported(param1:Boolean, param2:uint) : *
      {
         _DLSSIsSupported = param1;
         if(AAModeIntTag == 0)
         {
            AAModeIntTag = param2;
         }
      }
      
      public function RTEnabled(param1:Boolean, param2:uint) : *
      {
         _RTEnabled = param1;
         if(Virtual_SSAOSolutionIntTag == 0)
         {
            Virtual_SSAOSolutionIntTag = param2;
         }
      }
      
      private function feedbackErrorHandling(param1:ButtonEvent) : void
      {
         if(this.mcErrorDialog)
         {
            this.mcErrorDialog.visible = false;
            this.showNextPopup();
         }
      }
      
      private function showNextCustomDialog() : *
      {
         if(this._currentDialogIndex == -1)
         {
            if(this._queuedDialogIndices.length > 0)
            {
               this._currentDialogIndex = this._queuedDialogIndices[0];
               this.showBigMessageByIndex(this._currentDialogIndex);
            }
         }
      }
      
      public function showBigMessageByIndex(param1:int) : void
      {
         var _loc2_:MovieClip = this.getCustomDialogByIndex(param1);
         if(_loc2_)
         {
            this.showBigMessage(_loc2_);
         }
      }
      
      public function setOunceGamepadType(param1:int) : void
      {
         this.updateSwitchHoldMode(param1);
      }
      
      private function showBigMessage(param1:MovieClip) : *
      {
         param1.gotoAndPlay(2);
         var _loc2_:MovieClip = param1.getChildByName("animTitleGlow1") as MovieClip;
         var _loc3_:MovieClip = param1.getChildByName("animTitleGlow2") as MovieClip;
         var _loc4_:MovieClip = param1.getChildByName("animTitleGlow3") as MovieClip;
         if(_loc2_)
         {
            _loc2_.gotoAndPlay(2);
         }
         if(_loc3_)
         {
            _loc3_.gotoAndPlay(2);
         }
         if(_loc4_)
         {
            _loc4_.gotoAndPlay(2);
         }
         this.createDialogTimer();
         var _loc5_:InputFeedbackButton = param1.getChildByName("mcOkButton") as InputFeedbackButton;
         if(_loc5_ != null)
         {
            _loc5_.visible = false;
         }
      }
      
      private function createDialogTimer() : *
      {
         this.removeDialogTimer();
         this._currentDialogTimer = new Timer(10);
         this._currentDialogTimer.addEventListener(TimerEvent.TIMER,this.handleCurrentDialogTimer,false,0,true);
         this._currentDialogTimer.start();
      }
      
      private function removeDialogTimer() : *
      {
         if(this._currentDialogTimer)
         {
            this._currentDialogTimer.stop();
            this._currentDialogTimer.removeEventListener(TimerEvent.TIMER,this.handleCurrentDialogTimer);
            this._currentDialogTimer = null;
         }
      }
      
      private function handleCurrentDialogTimer(param1:TimerEvent) : *
      {
         var _loc3_:InputFeedbackButton = null;
         var _loc2_:MovieClip = this.getCustomDialogByIndex(this._currentDialogIndex);
         if(_loc2_)
         {
            _loc3_ = _loc2_.getChildByName("mcOkButton") as InputFeedbackButton;
            if(_loc3_ != null)
            {
               _loc3_.visible = true;
               _loc3_.clickable = true;
               _loc3_.label = "[[panel_common_ok]]";
               _loc3_.setDataFromStage(NavigationCode.GAMEPAD_A,KeyCode.E);
               if(_loc2_ == this.mcCustomDialogEp1)
               {
                  _loc3_.addEventListener(ButtonEvent.PRESS,this.showBigMessageFinished1,false,0,true);
               }
               else if(_loc2_ == this.mcCustomDialogEp2)
               {
                  _loc3_.addEventListener(ButtonEvent.PRESS,this.showBigMessageFinished2,false,0,true);
               }
               else if(_loc2_ == this.mcCustomDialogGOTY || _loc2_ == this.mcCustomDialogGOTY_NGE)
               {
                  _loc3_.addEventListener(ButtonEvent.PRESS,this.showBigMessageFinished3,false,0,true);
               }
               _loc3_.validateNow();
            }
         }
         this.removeDialogTimer();
      }
      
      private function closeCustomDialog(param1:int, param2:Boolean = true) : *
      {
         if(this._currentDialogTimer)
         {
            return;
         }
         var _loc3_:MovieClip = this.getCustomDialogByIndex(param1);
         if(_loc3_)
         {
            _loc3_.visible = false;
            if(param2)
            {
               this._currentDialogIndex = -1;
               if(this._queuedDialogIndices.length > 0)
               {
                  this._queuedDialogIndices.splice(0,1);
               }
               this.showNextCustomDialog();
            }
         }
      }
      
      private function setMessageTextValue(param1:MovieClip, param2:String, param3:String, param4:Boolean = false, param5:String = "", param6:Boolean = false) : void
      {
         var _loc7_:TextField = null;
         var _loc8_:MovieClip = null;
         var _loc9_:TextFormat = null;
         if(param5 == "")
         {
            _loc7_ = param1.getChildByName(param2) as TextField;
         }
         else
         {
            _loc8_ = param1.getChildByName(param5) as MovieClip;
            _loc7_ = _loc8_.getChildByName(param2) as TextField;
         }
         if(_loc7_ != null)
         {
            if(param3)
            {
               if(param4)
               {
                  _loc7_.htmlText = CommonUtils.toUpperCaseSafe(param3);
               }
               else
               {
                  _loc7_.htmlText = param3;
               }
               _loc7_.visible = true;
            }
            else
            {
               _loc7_.visible = false;
            }
            if(param6)
            {
               _loc9_ = _loc7_.getTextFormat();
               if(CoreComponent.isArabicAligmentMode && _loc9_.align == TextFormatAlign.LEFT)
               {
                  _loc9_.align = TextFormatAlign.RIGHT;
               }
               _loc7_.setTextFormat(_loc9_);
            }
         }
      }
      
      protected function showBigMessageFinished1(param1:ButtonEvent) : void
      {
         this.closeCustomDialog(1);
         this.showNextPopup();
      }
      
      protected function showBigMessageFinished2(param1:ButtonEvent) : void
      {
         this.closeCustomDialog(2);
         this.showNextPopup();
      }
      
      protected function showBigMessageFinished3(param1:ButtonEvent) : void
      {
         this.closeCustomDialog(3);
         this.showNextPopup();
      }
      
      protected function showBigMessageFinished4(param1:ButtonEvent) : void
      {
         this.GalaxyQRSignInCancel();
      }
      
      public function updateInputFeedback() : void
      {
         if(this.mcInputFeedbackModule)
         {
            this.mcInputFeedbackModule.buttonsContainer.visible = false;
         }
         if(this.mcUserNamePanel)
         {
            this.mcUserNamePanel.HACK_languageUpdateStart();
         }
         if(!this._fontLoadTimer)
         {
            this._fontLoadTimer = new Timer(this._fontLoadDelay);
            this._fontLoadTimer.addEventListener(TimerEvent.TIMER,this.delayedUpdateInputFeedback,false,0,true);
         }
         this._fontLoadTimer.reset();
         this._fontLoadTimer.start();
      }
      
      public function delayedUpdateInputFeedback(param1:Event = null) : void
      {
         if(this._fontLoadTimer)
         {
            this._fontLoadTimer.stop();
            this._fontLoadTimer.removeEventListener(TimerEvent.TIMER,this.delayedUpdateInputFeedback,false);
            this._fontLoadTimer = null;
         }
         if(this.mcInputFeedbackModule)
         {
            this.mcInputFeedbackModule.refreshButtonList();
            this.mcInputFeedbackModule.buttonsContainer.visible = true;
         }
         if(this.mcUserNamePanel)
         {
            this.mcUserNamePanel.HACK_languageUpdateEnd();
         }
         if(this.mcMyRewardsPanel)
         {
            this.mcMyRewardsPanel.HACK_languageUpdateEnd();
         }
      }
      
      public function setVisible(param1:Boolean) : void
      {
         visible = param1;
      }
      
      public function setPanelMode(param1:Boolean) : void
      {
         this._panelMode = param1;
         this.inPanel = param1;
         this.menuListModule.visible = !param1;
      }
      
      override protected function get menuName() : String
      {
         return "IngameMenu";
      }
      
      override protected function closeMenu() : void
      {
         var _loc1_:InputManager = null;
         _loc1_ = InputManager.getInstance();
         _loc1_.reset();
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnBack"));
      }
      
      override protected function showAnimation() : void
      {
         visible = true;
         alpha = 0;
         GTweener.to(this,SHOW_ANIM_DURATION,{"alpha":1},{
            "ease":Exponential.easeOut,
            "onComplete":handleShowAnimComplete
         });
      }
      
      override public function hideAnimation() : void
      {
         if(!this._hideAnimationPlaying)
         {
            this._hideAnimationPlaying = true;
            GTweener.removeTweens(this);
            GTweener.to(this,0.3,{"alpha":0},{
               "ease":Exponential.easeOut,
               "onComplete":handleHideAnimComplete
            });
         }
      }
      
      public function setForceBackgroundVisible(param1:Boolean) : void
      {
         if(this.mcBlackBackground)
         {
            this.mcBlackBackground.backgroundForceVisible = param1;
         }
      }
      
      public function setCurrentUsername(param1:String) : void
      {
         if(this.txtUserName)
         {
            this.txtUserName.text = param1;
         }
      }
      
      public function setVersion(param1:String) : void
      {
         if(this.txtVersion)
         {
            this.txtVersion.text = param1;
         }
      }
      
      public function removeOption(param1:int) : void
      {
         var _loc2_:int = 0;
         var _loc3_:Object = null;
         var _loc4_:Boolean = false;
         if(this.rootData != null)
         {
            _loc2_ = 0;
            while(_loc2_ < this.rootData.length)
            {
               _loc3_ = this.rootData[_loc2_];
               if(_loc3_.tag == param1)
               {
                  this.rootData.splice(_loc2_,1);
                  _loc4_ = true;
                  break;
               }
               _loc2_++;
            }
         }
         if(_loc4_)
         {
            this.refreshRootData();
         }
      }
      
      protected function handleEntriesSet(param1:Array) : void
      {
         this.rootData = mgAppend(param1);
         while(this.previousContainers.length > 0)
         {
            this.handleNavigateBack();
         }
         this.setListData(new DataProvider(this.rootData));
      }
      
      protected function refreshRootData() : void
      {
         if(this.previousContainers.length == 0)
         {
            this.setListData(new DataProvider(this.rootData),this.menuListModule.mcList.selectedIndex);
         }
         else
         {
            if(this.previousContainers.length == 1 && this.inPanel == true)
            {
               this.setListData(new DataProvider(this.rootData),this.menuListModule.mcList.selectedIndex);
            }
            this.previousEntries[0] = new DataProvider(this.rootData);
         }
      }
      
      protected function handleAddLoadingOption(param1:Object) : void
      {
         var _loc2_:int = 0;
         var _loc3_:int = -1;
         _loc2_ = 0;
         while(_loc2_ < this.rootData.length)
         {
            if(this.rootData[_loc2_].type == IGMActionType_Load)
            {
               return;
            }
            if(this.rootData[_loc2_].type == IGMActionType_Save)
            {
               _loc3_ = _loc2_;
            }
            _loc2_++;
         }
         if(_loc3_ != -1)
         {
            this.rootData.splice(_loc3_ + 1,0,param1);
         }
         this.refreshRootData();
      }
      
      protected function setListData(param1:DataProvider, param2:int = 0) : void
      {
         this.menuListModule.setListData(param1,param2);
      }
      
      public function activateMenuListItem(param1:int = -1) : void
      {
         if(param1 == -1)
         {
            param1 = this.menuListModule.mcList.selectedIndex;
         }
         var _loc2_:int = 0;
         if(Boolean(this.menuListModule.mcList.getRenderers()) && this.menuListModule.mcList.getRenderers().length > 0)
         {
            _loc2_ = int(this.menuListModule.mcList.getRenderers()[0].index);
         }
         var _loc3_:BaseListItem = this.menuListModule.mcList.getRendererAt(param1 - _loc2_) as BaseListItem;
         if(!_loc3_ || !_loc3_.data)
         {
            return;
         }
         if(this.mcCustomDialogEp1 != null && this.mcCustomDialogEp1.visible || this.mcCustomDialogEp2 != null && this.mcCustomDialogEp2.visible || this.mcCustomDialogGOTY != null && this.mcCustomDialogGOTY.visible || this.mcCustomDialogGalaxySignIn != null && this.mcCustomDialogGalaxySignIn.visible || this.mcCustomDialogMod != null && this.mcCustomDialogMod.visible || this.mcCustomDialogMarketing != null && this.mcCustomDialogMarketing.visible || this.mcCustomDialogLicenseAgreement != null && this.mcCustomDialogLicenseAgreement.visible || this.mcCustomDialogReminder != null && this.mcCustomDialogReminder.visible)
         {
            return;
         }
         var _loc4_:Object = _loc3_.data;
         var _loc5_:int = int(_loc4_.tag);
         var _loc6_:int = int(_loc4_.type);
         if(_loc4_.unavailable)
         {
            return;
         }
         if(this.inPanel)
         {
            if(this.previousContainers.length > 0 && this.previousContainers[this.previousContainers.length - 1] == _loc4_)
            {
               return;
            }
            this.handleNavigateBack();
            if(_loc6_ == IGMActionType_Back)
            {
               this.showBardsBalladTooltip(false);
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnItemActivated",[_loc6_,_loc5_]));
               return;
            }
         }
         if(!this.handleEntrySelected(_loc4_))
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnItemActivated",[_loc6_,_loc5_]));
         }
      }
      
      override protected function handleInputNavigate(param1:InputEvent) : void
      {
            if(teHandle(param1))return;
         if(!visible || this._ignoreInput)
         {
            param1.handled = true;
            return;
         }
         var _loc2_:InputDetails = param1.details;
         var _loc3_:Boolean = _loc2_.value == InputValue.KEY_UP;
         var _loc4_:Boolean = _loc2_.value == InputValue.KEY_DOWN;
         var _loc5_:Boolean = InputManager.getInstance().isSwitchPlatform();
         var _loc6_:Boolean = InputManager.getInstance().gamepadType == EInputDeviceType.IDT_Switch2_Mouser;
         if(this.switchFeaturesPopUp != null && this.switchFeaturesPopUp.isSwitchFeaturesPopUpOpen)
         {
            if(_loc3_ && (_loc2_.code == KeyCode.RIGHT || !_loc6_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_R1))
            {
               this.switchFeaturesPopUp.openNextSwitchFeatureTab();
               param1.handled = true;
               return;
            }
            if(_loc3_ && (_loc2_.code == KeyCode.LEFT || !_loc6_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_L1))
            {
               this.switchFeaturesPopUp.openPreviousSwitchFeatureTab();
               param1.handled = true;
               return;
            }
            if(_loc3_ && (_loc2_.code == KeyCode.ESCAPE || _loc2_.navEquivalent == NavigationCode.GAMEPAD_B))
            {
               this.switchFeaturesPopUp.closeSwitchFeaturePopUpMenu();
               param1.handled = true;
               return;
            }
            return;
         }
         if(this.mcCustomDialogEp1 != null && this.mcCustomDialogEp1.visible)
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_A || _loc2_.code == KeyCode.SPACE || _loc2_.code == KeyCode.E))
            {
               this.closeCustomDialog(1);
               this.showNextPopup();
            }
            param1.handled = true;
            return;
         }
         if(this.mcCustomDialogEp2 != null && this.mcCustomDialogEp2.visible)
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_A || _loc2_.code == KeyCode.SPACE || _loc2_.code == KeyCode.E))
            {
               this.closeCustomDialog(2);
               this.showNextPopup();
            }
            param1.handled = true;
            return;
         }
         var _loc7_:* = this.getCustomDialogByIndex(3);
         if(_loc7_ != null && Boolean(_loc7_.visible))
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_A || _loc2_.code == KeyCode.SPACE || _loc2_.code == KeyCode.E || _loc2_.code == KeyCode.ESCAPE))
            {
               this.closeCustomDialog(3);
               this.showNextPopup();
            }
            param1.handled = true;
            return;
         }
         if(this.mcErrorDialog != null && this.mcErrorDialog.visible)
         {
            if(_loc3_ && (_loc2_.code == KeyCode.ENTER || _loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_Y || !_loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_X))
            {
               this.mcErrorDialog.visible = false;
               this.showNextPopup();
            }
            param1.handled = true;
            return;
         }
         if(this.mcTermsOfUseDialog != null && this.mcTermsOfUseDialog.visible)
         {
            if(_loc3_ && (_loc2_.code == KeyCode.ENTER || _loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_Y || !_loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_X))
            {
               this.mcTermsOfUseDialog.visible = false;
               this.showNextPopup();
            }
            param1.handled = true;
            return;
         }
         if(this.mcCustomDialogGalaxySignIn != null && this.mcCustomDialogGalaxySignIn.visible)
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_B || _loc2_.code == KeyCode.SPACE || _loc2_.code == KeyCode.ESCAPE))
            {
               this.GalaxyQRSignInCancel();
            }
            if(_loc3_ && (_loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_X || !_loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_Y || _loc2_.code == KeyCode.T))
            {
               this.setTermsOfUseWindow(null);
            }
            param1.handled = true;
            return;
         }
         if(this.mcCustomDialogMarketing != null && this.mcCustomDialogMarketing.visible)
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_B || _loc2_.code == KeyCode.ENTER || _loc2_.code == KeyCode.ESCAPE || _loc2_.navEquivalent == NavigationCode.GAMEPAD_A || _loc2_.code == KeyCode.F || _loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_X || !_loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_Y))
            {
               if(_loc2_.code != KeyCode.SPACE || _loc2_.navEquivalent != NavigationCode.GAMEPAD_A)
               {
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnInputHandled",[_loc2_.navEquivalent,uint(_loc2_.code),0]));
                  this.mcCustomDialogMarketing.visible = false;
                  this.showNextPopup();
               }
            }
            param1.handled = true;
            return;
         }
         if(this.mcCustomDialogLicenseAgreement != null && this.mcCustomDialogLicenseAgreement.visible)
         {
            if(_loc3_ && this.mcCustomDialogLicenseAgreement.hasScrolledDownFully() && (_loc2_.code == KeyCode.ENTER || _loc2_.navEquivalent == NavigationCode.GAMEPAD_A))
            {
               this.mcCustomDialogLicenseAgreement.visible = false;
               this.mcCustomDialogLicenseAgreement.tryAcceptFromOutside();
               this.showNextPopup();
            }
            else if(_loc3_ && this.mcCustomDialogLicenseAgreement.hasScrolledDownFully() && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_B || _loc2_.code == KeyCode.ESCAPE))
            {
            }
            param1.handled = true;
            return;
         }
         if(this.mcCustomDialogReminder != null && this.mcCustomDialogReminder.visible)
         {
            if(_loc3_ && (_loc2_.code == KeyCode.ESCAPE || _loc2_.navEquivalent == NavigationCode.GAMEPAD_B))
            {
               this.GalaxyQRSignInCancel();
               this.showNextPopup();
            }
            param1.handled = true;
            return;
         }
         if(this.mcCustomDialogMod != null && this.mcCustomDialogMod.visible)
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_B || _loc2_.code == KeyCode.SPACE || _loc2_.code == KeyCode.ESCAPE || _loc2_.navEquivalent == NavigationCode.GAMEPAD_A || _loc2_.code == KeyCode.E))
            {
               if(_loc2_.code != KeyCode.SPACE || _loc2_.navEquivalent != NavigationCode.GAMEPAD_A && _loc2_.navEquivalent != NavigationCode.GAMEPAD_X)
               {
                  this.mcCustomDialogMod.visible = false;
                  this.showNextPopup();
               }
            }
            param1.handled = true;
            return;
         }
         if(this.mcMyRewardsPanel != null && this.mcMyRewardsPanel.visible)
         {
            this.mcMyRewardsPanel.handleInputNavigate(param1);
            param1.handled = true;
            return;
         }
         if(this.mcCloudSavesModalDialog != null && this.mcCloudSavesModalDialog.visible)
         {
            if(_loc3_ && (_loc2_.navEquivalent == NavigationCode.GAMEPAD_A || _loc2_.code == KeyCode.ENTER))
            {
               this.mcCloudSavesModalDialog.visible = false;
               this.mcInputFeedbackModule.setVisibility(true);
               this.showNextPopup();
            }
            if(_loc3_ && (_loc2_.code == KeyCode.Q || _loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_Y || !_loc5_ && _loc2_.navEquivalent == NavigationCode.GAMEPAD_X))
            {
               this.mcCloudSavesModalDialog.visible = false;
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnGalaxyUnlinkAccounts"));
               this.handleNavigateBack();
               this.mcInputFeedbackModule.setVisibility(true);
            }
            param1.handled = true;
            return;
         }
         if(_loc2_.navEquivalent == NavigationCode.GAMEPAD_A && _loc2_.code == KeyCode.SPACE)
         {
            _loc2_.navEquivalent = "";
         }
         if(_loc3_ && !param1.handled)
         {
            if(_loc2_.code == KeyCode.E)
            {
               if(!this.inPanel)
               {
                  param1.handled = true;
                  this.activateMenuListItem();
               }
            }
            else
            {
               switch(_loc2_.navEquivalent)
               {
                  case NavigationCode.GAMEPAD_A:
                     if(!this.inPanel)
                     {
                        param1.handled = true;
                        this.activateMenuListItem();
                     }
                     break;
                  case NavigationCode.GAMEPAD_B:
                     if(!this.inPanel && Boolean(_loc2_.code))
                     {
                        if(this.handleNavigateBack())
                        {
                           param1.handled = true;
                        }
                        else if(!this._isMainMenu)
                        {
                           this.hideAnimation();
                           param1.handled = true;
                           param1.stopImmediatePropagation();
                        }
                     }
                     break;
                  case NavigationCode.GAMEPAD_Y:
                     if(this._platform == PlatformType.PLATFORM_XBOX1 && this._isMainMenu)
                     {
                        dispatchEvent(new GameEvent(GameEvent.CALL,"OnProfileChange",[]));
                     }
               }
            }
         }
         if(!this.inPanel)
         {
            if(Boolean(this.mcAccountButtonPanel) && Boolean(this.mcAccountButtonPanel.visible) && this.mcAccountButtonPanel.handleInputNavigate(param1))
            {
               this.handleAccountButtonClickOrTap();
            }
            this.menuListModule.mcList.handleInput(param1);
         }
         else
         {
            this.mcKeyBindModule.handleInputNavigate(param1);
            this.mcOptionListModule.handleInputNavigate(param1);
            if(nsInput(param1))return;this.mcSaveSlotListModule.handleInputNavigate(param1);
            this.mcGameMappingModule.handleInputNavigate(param1);
            this.mcGammaModule.handleInputNavigate(param1);
            this.mcHelpModule.handleInputNavigate(param1);
            this.mcUIRescaleModule.handleInputNavigate(param1);
            this.mcInstalledDLCModule.handleInputNavigate(param1);
         }
      }
      
      public function updateSwitchHoldMode(param1:int) : *
      {
         if(this.mcSwitchHoldMode)
         {
            switch(param1)
            {
               case 1:
                  this.mcSwitchHoldMode.htmlText = "[[menu_panel_console_playstyle_procontroller]]";
                  this.mcSwitchHoldMode.gotoAndStop(10);
                  break;
               case 2:
                  this.mcSwitchHoldMode.htmlText = "[[menu_panel_console_playstyle_handheld]]";
                  this.mcSwitchHoldMode.gotoAndStop(1);
                  break;
               case 3:
                  this.mcSwitchHoldMode.htmlText = "[[menu_panel_console_playstyle_dualgrip]]";
                  this.mcSwitchHoldMode.gotoAndStop(5);
                  break;
               case 4:
                  this.mcSwitchHoldMode.htmlText = "[[menu_panel_console_playstyle_mousesensor]]";
                  this.mcSwitchHoldMode.gotoAndStop(15);
            }
         }
      }
      
      protected function handleOptionsSet(param1:Array) : void
      {
         var _loc2_:int = 0;
         var _loc3_:Object = null;
         _loc2_ = 0;
         while(_loc2_ < this.rootData.length)
         {
            _loc3_ = this.rootData[_loc2_];
            if(_loc3_.type == IGMActionType_Options)
            {
               _loc3_.subElements = param1;
               break;
            }
            _loc2_++;
         }
         this.refreshRootData();
         this.inPanel = false;
         this.previousEntries.push(this.menuListModule.mcList.dataProvider);
         this.previousContainers.push(_loc3_);
         this.previousSelections.push(this.menuListModule.mcList.selectedIndex);
         if(!this.inPanel)
         {
            this.menuListModule.titleText = _loc3_.listTitle;
         }
         this.setListData(new DataProvider(_loc3_.subElements));
         this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
         this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
         if(this.mcBlackBackground)
         {
            this.mcBlackBackground.backgroundVisible = false;
         }
      }
      
      public function forceEnterCurrentEntry() : void
      {
         var _loc1_:BaseListItem = this.menuListModule.mcList.getRendererAt(this.menuListModule.mcList.selectedIndex) as BaseListItem;
         if(_loc1_)
         {
            if(this.inPanel)
            {
               this.handleNavigateBack();
            }
            this.storeCurrentMenuState(_loc1_.data,false);
            if(Boolean(_loc1_.data.subElements) && Boolean(_loc1_.data.subElements.length > 0) && _loc1_.data.subElements[0].id == "mainmenu_BardsBallad")
            {
               this.setListData(new DataProvider(_loc1_.data.subElements),1);
            }
            else
            {
               this.setListData(new DataProvider(_loc1_.data.subElements),_loc1_.data.id == "NewGame" ? 1 : 0);
            }
            this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = false;
            }
         }
      }
      
      protected function handleEntrySelected(param1:Object) : Boolean
      {
            if(psSelect(param1))return true;
         if(lbSelect(param1))return true;
         if(boSelect(param1))return true;if(mgSelect(param1))return true;
         if(param1.type == IGMActionType_Save)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnShowSaveGameMenu"));
         }
         else if(param1.type == IGMActionType_Load)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnShowLoadGameMenu"));
         }
         switch(param1.type)
         {
            case IGMActionType_Back:
               this.handleNavigateBack();
               return true;
            case IGMActionType_Options:
               if(this._platform == PlatformType.PLATFORM_SWITCH2)
               {
                  if(this.mcSwitchHoldMode)
                  {
                     this.mcSwitchHoldMode.visible = true;
                  }
               }
               if(!param1.subElements || param1.subElements.length == 0)
               {
                  return false;
               }
               break;
            case IGMActionType_MenuHolder:
               this.storeCurrentMenuState(param1,false);
               if(Boolean(param1.subElements) && Boolean(param1.subElements.length > 0) && param1.subElements[0].id == "mainmenu_BardsBallad")
               {
                  this.setListData(new DataProvider(param1.subElements),1);
               }
               else
               {
                  this.setListData(new DataProvider(param1.subElements),param1.id == "NewGame" ? 1 : 0);
               }
               this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
               this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
               if(this.mcBlackBackground)
               {
                  this.mcBlackBackground.backgroundVisible = false;
               }
               return false;
            case IGMActionType_MenuLastHolder:
               if(param1.subElements[0].type == IGMActionType_Gamma)
               {
                  this.storeCurrentMenuState(param1,true);
                  if(this.mcInputBackground)
                  {
                     this.mcInputBackground.visible = false;
                  }
                  if(this.menuListModule)
                  {
                     this.menuListModule.visible = false;
                  }
                  if(this.mcBlackBackground)
                  {
                     this.mcBlackBackground.backgroundVisible = true;
                  }
                  this.mcInputFeedbackModule.removeButton(ACTION_USE);
                  this.mcInputFeedbackModule.appendButton(ACTION_SCROLL,NavigationCode.GAMEPAD_L3,-1,"[[panel_button_common_navigation]]",true);
                  this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
                  this.mcGammaModule.showWithData(param1.subElements[0]);
                  return false;
               }
               this.storeCurrentMenuState(param1,true);
               this.showBardsBalladTooltip(param1.id == "option_accessibility");
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnItemActivated",[param1.type,param1.tag]));
               this.mcOptionListModule.showWithData(param1.subElements);
               this.mcInputFeedbackModule.removeButton(ACTION_USE);
               this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
               if(this.mcBlackBackground)
               {
                  this.mcBlackBackground.backgroundVisible = true;
               }
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnShowOptionSubmenu",[param1.type,param1.tag,param1.id]));
               return true;
               break;
            case IGMActionType_Close:
               this.hideAnimation();
               return false;
            case IGMActionType_KeyBinds:
               this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
               this.storeCurrentMenuState(param1,true);
               if(this.mcBlackBackground)
               {
                  this.mcBlackBackground.backgroundVisible = true;
               }
               return false;
            case IGMActionType_ControllerHelp:
               this.mcInputFeedbackModule.removeButton(ACTION_USE,true);
               this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
               this.storeCurrentMenuState(param1,true);
               if(this.mcBlackBackground)
               {
                  this.mcBlackBackground.backgroundVisible = true;
               }
               return false;
            case IGMActionType_Save:
            case IGMActionType_Load:
            case IGMActionType_Help:
            case IGMActionType_ImportSave:
            case IGMActionType_UIRescale:
            case IGMActionType_NewGamePlus:
            case IGMActionType_InstalledDLC:
               this.storeCurrentMenuState(param1,true);
               if(this.mcBlackBackground)
               {
                  this.mcBlackBackground.backgroundVisible = param1.type != IGMActionType_UIRescale;
               }
               return false;
            case IGMActionType_ToggleRender:
               return false;
            case IGMActionType_NewGameLY:
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnNewGameLY"));
               return false;
         }
         return false;
      }
      
      protected function storeCurrentMenuState(param1:Object, param2:Boolean) : void
      {
         this.inPanel = param2;
         this.previousEntries.push(this.menuListModule.mcList.dataProvider);
         this.previousContainers.push(param1);
         this.previousSelections.push(this.menuListModule.mcList.selectedIndex);
         if(!this.inPanel)
         {
            this.menuListModule.titleText = param1.listTitle;
         }
      }
      
      protected function onStageClicked(param1:MouseEvent) : void
      {
         var _loc2_:MouseEventEx = param1 as MouseEventEx;
         if(_loc2_.buttonIdx == MouseEventEx.RIGHT_BUTTON)
         {
            if(!this._isMainMenu && (this.previousContainers.length == 0 || this._panelMode))
            {
               this.closeMenu();
            }
            else if(!this.inPanel)
            {
               this.handleNavigateBack();
            }
            else
            {
               if(this.mcOptionListModule)
               {
                  this.mcOptionListModule.onRightClick(param1);
               }
               if(this.mcSaveSlotListModule)
               {
                  this.mcSaveSlotListModule.onRightClick(param1);
               }
               if(this.mcGameMappingModule)
               {
                  this.mcGameMappingModule.onRightClick(param1);
               }
               if(this.mcGammaModule)
               {
                  this.mcGammaModule.onRightClick(param1);
               }
               if(this.mcKeyBindModule)
               {
                  this.mcKeyBindModule.onRightClick(param1);
               }
               if(this.mcInstalledDLCModule)
               {
                  this.mcInstalledDLCModule.onRightClick(param1);
               }
               if(this.mcHelpModule)
               {
                  this.mcHelpModule.onRightClick(param1);
               }
               if(this.mcUIRescaleModule)
               {
                  this.mcUIRescaleModule.onRightClick(param1);
               }
            }
         }
         if(this.mcKeyBindModule)
         {
            this.mcKeyBindModule.onMouseClick(param1);
         }
      }
      
      protected function handleClosePressed(param1:ButtonEvent) : void
      {
         if(this.inPanel)
         {
            if(this.mcOptionListModule.visible)
            {
               this.mcOptionListModule.handleNavigateBack();
            }
            else
            {
               this.handleNavigateBack();
            }
         }
      }
      
      public function handleNavigateBack() : Boolean
      {if(nsBack())return true;nsClose();
         var _loc1_:DataProvider = null;
         var _loc2_:int = 0;
         if(Boolean(this.mcOptionListModule) && this.mcOptionListModule.visible)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnOptionPanelNavigateBack"));
         }
         if(this.menuListModule)
         {
            this.menuListModule.visible = true;
         }
         if(this.mcInputBackground)
         {
            this.mcInputBackground.visible = true;
         }
         if(this.mcOptionListModule)
         {
            this.mcOptionListModule.hide();
         }
         if(this.mcSaveSlotListModule)
         {
            this.mcSaveSlotListModule.hide();
         }
         if(this.mcGameMappingModule)
         {
            this.mcGameMappingModule.hide();
         }
         if(this.mcGammaModule)
         {
            this.mcGammaModule.hide();
         }
         if(this.mcKeyBindModule)
         {
            this.mcKeyBindModule.hide();
         }
         if(this.mcInstalledDLCModule)
         {
            this.mcInstalledDLCModule.hide();
         }
         if(this.mcHelpModule)
         {
            this.mcHelpModule.hide();
         }
         if(this.mcUIRescaleModule)
         {
            this.mcUIRescaleModule.hide();
         }
         this.SetCloudSaveVisibility(false);
         if(this._panelMode)
         {
            stage.visible = false;
            this.closeMenu();
            return true;
         }
         if(this.previousContainers.length > 0)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnNavigatedBack"));
            _loc1_ = this.previousEntries[this.previousEntries.length - 1];
            _loc2_ = this.previousSelections[this.previousSelections.length - 1];
            this.previousEntries.pop();
            this.previousSelections.pop();
            this.setListData(_loc1_,_loc2_);
            this.mcInputFeedbackModule.removeButton(ACTION_DOWNLOAD,false);
            this.mcInputFeedbackModule.removeButton(ACTION_X,true);
            this.previousContainers.pop();
            if(this.previousContainers.length > 0)
            {
               this.menuListModule.titleText = this.previousContainers[this.previousContainers.length - 1].listTitle;
               this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",false);
               this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
            }
            else
            {
               if(this._platform == PlatformType.PLATFORM_SWITCH2 && Boolean(this.mcSwitchHoldMode))
               {
                  this.mcSwitchHoldMode.visible = false;
               }
               this.menuListModule.titleText = "";
               if(this.mcBlackBackground)
               {
                  this.mcBlackBackground.backgroundVisible = false;
               }
               if(!this._isMainMenu)
               {
                  this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_button_common_exit]]",false);
               }
               else
               {
                  this.mcInputFeedbackModule.removeButton(ACTION_CLOSE);
               }
               this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
            }
            this.mcInputFeedbackModule.appendButton(ACTION_SCROLL,NavigationCode.GAMEPAD_L3,-1,"[[panel_button_common_navigation]]",false);
            this.mcInputFeedbackModule.removeButton(ACTION_X,true);
            this.inPanel = false;
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = false;
            }
            return true;
         }
         return false;
      }
      
      public function updateOptionValue(param1:uint, param2:String) : void
      {
         var _loc4_:int = 0;
         var _loc5_:Object = null;
         var _loc3_:Object = null;
         _loc5_ = this.findOptionDataRecursive(param1,this.rootData);
         if(_loc5_ != null)
         {
            _loc5_.current = param2;
            _loc5_.startingValue = param2;
         }
      }
      
      public function updateOptionLabel(param1:uint, param2:String) : void
      {
         var _loc4_:int = 0;
         var _loc5_:Object = null;
         var _loc3_:Object = null;
         _loc5_ = this.findOptionDataRecursive(param1,this.rootData);
         if(_loc5_ != null)
         {
            _loc5_.label = param2;
            this.menuListModule.updateSelectedItemText(param2);
         }
      }
      
      private function findOptionDataRecursive(param1:uint, param2:Object) : Object
      {
         var _loc3_:int = 0;
         var _loc4_:Object = null;
         var _loc5_:Object = null;
         var _loc6_:Array = null;
         if(param2 is Array)
         {
            _loc6_ = param2 as Array;
         }
         else
         {
            if(!(param2 != null && param2.hasOwnProperty("tag")))
            {
               return null;
            }
            if(param2.tag == param1)
            {
               return param2;
            }
            _loc6_ = param2.subElements as Array;
         }
         if(_loc6_ != null)
         {
            _loc3_ = 0;
            while(_loc3_ < _loc6_.length)
            {
               _loc5_ = this.findOptionDataRecursive(param1,_loc6_[_loc3_]);
               if(_loc5_ != null)
               {
                  return _loc5_;
               }
               _loc3_++;
            }
         }
         return null;
      }
      
      public function setIsMainMenu(param1:Boolean) : void
      {
         if(this.mcAccountButtonPanel)
         {
            this.mcAccountButtonPanel.visible = param1;
         }
         if(this.mcUserNamePanel)
         {
            this.mcUserNamePanel.setIsMainMenu(param1);
         }
         this._isMainMenu = param1;
         if(!this._isMainMenu)
         {
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_button_common_exit]]",true);
         }
         else
         {
            if(this._platform == PlatformType.PLATFORM_XBOX1)
            {
               this.mcInputFeedbackModule.appendButton(ACTION_Y,NavigationCode.GAMEPAD_Y,-1,"[[panel_button_common_choose_profile]]",true);
            }
            this.mcInputFeedbackModule.removeButton(ACTION_CLOSE);
         }
      }
      
      protected function handlePanelClosed(param1:Event) : void
      {
         this.handleNavigateBack();
      }
      
      protected function handleGamepadInfoRecieved(param1:Array) : void
      {
         if(this.mcGameMappingModule)
         {
            this.mcGameMappingModule.showWithData(param1,this._platform);
         }
         else
         {
            this.handleNavigateBack();
         }
      }
      
      public function getDeleteSaveString() : String
      {
         if(this._isPlatformPlayStation)
         {
            return "[[panel_mainmenu_deletesave_ps4]]";
         }
         if(this._isPlatformXBox)
         {
            return "[[panel_mainmenu_deletesave_x1]]";
         }
         return "[[panel_mainmenu_deletesave]]";
      }
      
      protected function handleRecievedLoadSlots(param1:Array) : void
      {
         var _loc2_:Boolean = false;
         if(Boolean(this.mcSaveSlotListModule) && param1.length > 0)
         {
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = true;
            }
            this.mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_LOAD);nsBegin(param1);
            this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_mainmenu_loadgame]]",false);
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
            if(param1[0].id != "EMPTY" && param1[0].cloudStatus != CST_CLOUD)
            {
               _loc2_ = InputManager.getInstance().isSwitchPlatform();
               this.mcInputFeedbackModule.appendButton(ACTION_X,_loc2_ ? NavigationCode.GAMEPAD_Y : NavigationCode.GAMEPAD_X,KeyCode.DELETE,this.getDeleteSaveString(),true);
            }
            this.SetCloudSaveVisibility(true);
         }
         else
         {
            this.handleNavigateBack();
         }
      }
      
      protected function handleRecievedSaveSlots(param1:Array) : void
      {
         var _loc2_:Boolean = false;
         if(Boolean(this.mcSaveSlotListModule) && param1.length > 0)
         {
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = true;
            }
            this.mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_SAVES);
            if(this._isPlatformXBox)
            {
               this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_mainmenu_savegame_x1]]",false);
            }
            else if(this._isPlatformPlayStation)
            {
               this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_mainmenu_savegame_ps4]]",false);
            }
            else
            {
               this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_mainmenu_savegame]]",false);
            }
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
            if(param1.length > 1 && param1[0].id != "EMPTY" && param1[0].cloudStatus != CST_CLOUD)
            {
               _loc2_ = InputManager.getInstance().isSwitchPlatform();
               this.mcInputFeedbackModule.appendButton(ACTION_X,_loc2_ ? NavigationCode.GAMEPAD_Y : NavigationCode.GAMEPAD_X,KeyCode.DELETE,this.getDeleteSaveString(),true);
            }
            else
            {
               this.mcInputFeedbackModule.removeButton(ACTION_X,true);
            }
            this.SetCloudSaveVisibility(true);
         }
         else
         {
            this.handleNavigateBack();
         }
      }
      
      protected function handleReceivedImportSlots(param1:Array) : void
      {
         if(Boolean(this.mcSaveSlotListModule) && param1.length > 0)
         {
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = true;
            }
            this.mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_IMPORT);
            this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",false);
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
         }
         else
         {
            this.handleNavigateBack();
         }
      }
      
      protected function handleReceivedNewGamePlusSlots(param1:Array) : void
      {
         if(Boolean(this.mcSaveSlotListModule) && param1.length > 0)
         {
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = true;
            }
            this.mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_NEWGAME_PLUS);
            this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",false);
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
         }
         else
         {
            this.handleNavigateBack();
         }
      }
      
      protected function handleSetUIRescale(param1:Object) : void
      {
         if(this.mcUIRescaleModule)
         {
            if(this.mcBlackBackground)
            {
               this.mcBlackBackground.backgroundVisible = false;
            }
            this.mcUIRescaleModule.show(param1);
            this.mcInputFeedbackModule.removeButton(ACTION_USE,true);
            this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
         }
         else
         {
            this.handleNavigateBack();
         }
      }
      
      protected function handleKeybindValuesSet(param1:Array) : void
      {
         this.mcKeyBindModule.showWithData(param1);
      }
      
      protected function handleInstalledDLCsSet(param1:Array) : void
      {
         this.mcInstalledDLCModule.showWithData(param1);
         this.mcInputFeedbackModule.removeButton(ACTION_USE,true);
         if(param1.length < 2)
         {
            this.mcInputFeedbackModule.removeButton(ACTION_SCROLL,true);
         }
      }
      
      public function showHelpPanel() : void
      {
         if(this.mcBlackBackground)
         {
            this.mcBlackBackground.backgroundVisible = true;
         }
         this.mcHelpModule.show();
         this.mcInputFeedbackModule.removeButton(ACTION_USE,true);
         this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
      }
      
      protected function onSaveSlotSelected(param1:ListEvent) : void
      {nsPreview();
         var _loc2_:SaveSlotItemRenderer = null;
         var _loc3_:Boolean = false;
         if(this.mcSaveSlotListModule.slotMode != SaveSlotListModule.SLOT_MODE_IMPORT)
         {
            _loc2_ = this.mcSaveSlotListModule.mcScrollingList.getSelectedRenderer() as SaveSlotItemRenderer;
            if(Boolean(_loc2_) && Boolean(_loc2_.data))
            {
               if(_loc2_.data.tag == -1)
               {
                  this.mcInputFeedbackModule.removeButton(ACTION_X,true);
               }
               else if(_loc2_.data.cloudStatus == CST_CLOUD)
               {
                  this.mcInputFeedbackModule.removeButton(ACTION_X,true);
               }
               else if(this.mcSaveSlotListModule.slotMode != SaveSlotListModule.SLOT_MODE_NEWGAME_PLUS)
               {
                  _loc3_ = InputManager.getInstance().isSwitchPlatform();
                  this.mcInputFeedbackModule.appendButton(ACTION_X,_loc3_ ? NavigationCode.GAMEPAD_Y : NavigationCode.GAMEPAD_X,KeyCode.DELETE,this.getDeleteSaveString(),true);
               }
            }
         }
      }
      
      public function updateSaveSlot() : void
      {
         var timer:Timer = new Timer(200,1);
         timer.addEventListener(TimerEvent.TIMER,function(param1:TimerEvent):void
         {
            if(mcSaveSlotListModule.enabled)
            {
               onSaveSlotSelected(null);
            }
         });
         timer.start();
      }
      
      public function onSaveScreenshotLoaded() : void
      {
         this.mcSaveSlotListModule.onLoadingScreenshotComplete();nsMaskPreview();
      }
      
      public function onSetModioBorderVisibility(param1:Boolean) : void
      {
         this.mcSaveSlotListModule.onSetModioBorderVisibility(param1);nsMaskPreview();
      }
      
      public function setGameLogoLanguage(param1:String) : void
      {
         var _loc2_:MovieClip = null;
         var _loc3_:MovieClip = null;
         if(this.menuListModule)
         {
            this.menuListModule.setGameLogoLanguage(param1);
         }
         if(this.mcCustomDialogEp1)
         {
            _loc2_ = this.mcCustomDialogEp1.getChildByName("HeartsOfStoneImg") as MovieClip;
            if(_loc2_)
            {
               _loc2_.gotoAndStop(param1);
            }
         }
         if(this.mcCustomDialogEp2)
         {
            _loc3_ = this.mcCustomDialogEp2.getChildByName("BloodAndWineImg") as MovieClip;
            if(_loc3_)
            {
               _loc3_.gotoAndStop(param1);
            }
         }
      }
      
      public function showApplyPresetInputFeedback(param1:Boolean) : void
      {
         if(this._lastSetShowPresetInputFeedback == param1)
         {
            return;
         }
         this._lastSetShowPresetInputFeedback = param1;
         if(param1)
         {
            this.mcInputFeedbackModule.appendButton(ACTION_APPLY_PRESET,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_common_apply]]",true);
         }
         else
         {
            this.mcInputFeedbackModule.removeButton(ACTION_APPLY_PRESET,true);
         }
      }
      
      protected function handleOptionPresetChanged(param1:Object) : void
      {
         var _loc2_:Object = null;
         var _loc3_:Object = null;
         var _loc4_:Object = null;
         var _loc7_:Object = null;
         var _loc8_:int = 0;
         var _loc9_:int = 0;
         var _loc11_:Object = null;
         var _loc12_:Boolean = false;
         var _loc5_:uint = uint(param1.presetGroupID);
         var _loc6_:Array = param1.optionList as Array;
         var _loc10_:int = 0;
         while(_loc10_ < this.rootData.length)
         {
            _loc4_ = this.rootData[_loc10_];
            if(_loc4_.type == IGMActionType_Options)
            {
               _loc2_ = _loc4_;
               break;
            }
            _loc10_++;
         }
         if(_loc2_)
         {
            _loc3_ = this.searchForPresetRecursive(_loc2_,_loc5_);
         }
         if(_loc3_)
         {
            _loc8_ = 0;
            while(_loc8_ < _loc6_.length)
            {
               _loc7_ = _loc6_[_loc8_];
               _loc9_ = 0;
               while(_loc9_ < _loc3_.subElements.length)
               {
                  _loc4_ = _loc3_.subElements[_loc9_];
                  if(_loc4_.tag == _loc7_.optionName)
                  {
                     _loc4_.current = _loc7_.optionValue;
                     _loc4_.startingValue = _loc7_.optionValue;
                     _loc4_.skip = _loc7_.skip;
                     _loc4_.lock = _loc7_.lock;
                     _loc4_.disabled = _loc7_.disabled;
                     break;
                  }
                  _loc9_++;
               }
               _loc8_++;
            }
            if(this.previousContainers.length > 0 && this.mcOptionListModule.visible)
            {
               _loc11_ = this.previousContainers[this.previousContainers.length - 1];
               _loc12_ = false;
               if(_loc11_)
               {
                  _loc9_ = 0;
                  while(_loc9_ < _loc11_.subElements.length)
                  {
                     _loc4_ = _loc11_.subElements[_loc9_];
                     if(_loc4_.id == "Presets" && _loc4_.GroupName == _loc5_)
                     {
                        _loc12_ = true;
                        break;
                     }
                     _loc9_++;
                  }
                  if(_loc12_)
                  {
                     this.mcOptionListModule.updateData(_loc3_.subElements as Array);
                  }
               }
            }
            return;
         }
      }
      
      protected function searchForPresetRecursive(param1:Object, param2:uint) : Object
      {
         var _loc3_:Object = null;
         var _loc4_:Object = null;
         var _loc5_:int = 0;
         if(Boolean(param1) && Boolean(param1.subElements))
         {
            _loc5_ = 0;
            while(_loc5_ < param1.subElements.length)
            {
               _loc4_ = param1.subElements[_loc5_];
               if((Boolean(_loc4_)) && Boolean(_loc4_.id == "Presets") && _loc4_.GroupName == param2)
               {
                  _loc3_ = param1;
                  break;
               }
               if(_loc4_.id != "Presets" && !_loc4_.hasOwnProperty("startingValue") && _loc4_.hasOwnProperty("type") && (_loc4_.type == IGMActionType_MenuHolder || _loc4_.type == IGMActionType_MenuLastHolder))
               {
                  _loc3_ = this.searchForPresetRecursive(_loc4_,param2);
               }
               if(_loc3_ != null)
               {
                  break;
               }
               _loc5_++;
            }
         }
         return _loc3_;
      }
      
      override protected function onLastMoveStatusChanged() : *
      {
         if(this.menuListModule)
         {
            this.menuListModule.onLastMoveStatusChanged(_lastMoveWasMouse);
         }
         if(this.mcOptionListModule)
         {
            this.mcOptionListModule.lastMoveWasMouse = _lastMoveWasMouse;
         }
         if(this.mcKeyBindModule)
         {
            this.mcKeyBindModule.lastMoveWasMouse = _lastMoveWasMouse;
         }
         if(this.mcSaveSlotListModule)
         {
            this.mcSaveSlotListModule.lastMoveWasMouse = _lastMoveWasMouse;
         }
         if(this.mcInstalledDLCModule)
         {
            this.mcInstalledDLCModule.lastMoveWasMouse = _lastMoveWasMouse;
         }
      }
      
      public function NewGameLYGoodToGo() : void
      {
         var _loc1_:BaseListItem = this.menuListModule.mcList.getRendererAt(this.menuListModule.mcList.selectedIndex) as BaseListItem;
         if(!_loc1_ || !_loc1_.data)
         {
            return;
         }
         var _loc2_:Object = _loc1_.data;
         var _loc3_:int = int(_loc2_.tag);
         var _loc4_:int = int(_loc2_.type);
         this.storeCurrentMenuState(_loc2_,false);
         if(Boolean(_loc2_.subElements) && Boolean(_loc2_.subElements.length > 0) && _loc2_.subElements[0].id == "mainmenu_BardsBallad")
         {
            this.setListData(new DataProvider(_loc2_.subElements),1);
         }
         else
         {
            this.setListData(new DataProvider(_loc2_.subElements),_loc2_.id == "NewGame" ? 1 : 0);
         }
         this.mcInputFeedbackModule.appendButton(ACTION_USE,NavigationCode.GAMEPAD_A,KeyCode.E,"[[panel_button_common_select]]",true);
         this.mcInputFeedbackModule.appendButton(ACTION_CLOSE,NavigationCode.GAMEPAD_B,-1,"[[panel_mainmenu_back]]",true);
         if(this.mcBlackBackground)
         {
            this.mcBlackBackground.backgroundVisible = false;
         }
      }
      
      public function UpdateAnchorsAspectRatio(param1:int, param2:int) : void
      {
         if(!this.mcUIRescaleModule)
         {
            return;
         }
         var _loc3_:int = AspectRatio.getCurrentAspectRatio(param1,param2);
         switch(_loc3_)
         {
            case AspectRatio.ASPECT_RATIO_DEFAULT:
            case AspectRatio.ASPECT_RATIO_21_9:
               this.mcUIRescaleModule.mcScaleFrame.gotoAndStop(_loc3_);
               break;
            case AspectRatio.ASPECT_RATIO_UNDEFINED:
         }
      }
      
      public function showModdedTooltip(param1:W3MenuListItemRenderer, param2:Boolean) : *
      {
         if(param2)
         {
            this.mcModdedTooltip.visible = true;
            this.mcModdedTooltip.x = this.menuListModule.x + param1.x + param1.width - 109;
            this.mcModdedTooltip.y = this.menuListModule.y + param1.y + (param1.height - this.mcModdedTooltip.height) / 2 - 4;
         }
         else
         {
            this.mcModdedTooltip.visible = false;
         }
      }
      
      public function showModioLoadIndicator(param1:Boolean) : *
      {
         this.mcLoadIndicator.visible = param1;
      }
      
      public function callLogoLoad(param1:W3UILoader, param2:String, param3:String = "original") : *
      {
         if(!this.logoLoadHandler)
         {
            this.logoLoadHandler = new ModImageLoadHandler();
            addChild(this.logoLoadHandler);
         }
         this.logoLoadHandler.addLoader(param1,param2,-1,param3);
      }
      
      public function handleImageLoaded(param1:String, param2:String, param3:String, param4:String, param5:int = -1) : *
      {
         param4 = "img://" + param4 + ".modimg";
         if(param3 == "logo")
         {
            this.logoLoadHandler.onImageLoaded(param1,param2,param4);
         }
      }
      
      public function showBardsBalladTooltip(param1:Boolean) : void
      {
         this.cachedBalladTooltipVis = param1;
         if(this.cachedBalladTooltipText.length == 0)
         {
            param1 = false;
         }
         this.mcOptionListModule.tooltip.visible = param1;
      }
      
      public function updateBardsBalladText(param1:String) : void
      {
         this.cachedBalladTooltipText = param1;
         if(CoreComponent.isArabicAligmentMode)
         {
            this.mcOptionListModule.tooltip.textField.htmlText = "<p align=\"right\">" + param1 + "</p>";
         }
         else
         {
            this.mcOptionListModule.tooltip.textField.htmlText = param1;
         }
         this.mcOptionListModule.tooltip.mcFrame.height = this.mcOptionListModule.tooltip.textField.textHeight + BALLAD_TOOLTIP_TEXT_MARGIN * 2 + BALLAD_TOOLTIP_FRAME_EXTRA;
         this.mcOptionListModule.tooltip.textField.y = BALLAD_TOOLTIP_TEXT_MARGIN - 10;
         this.showBardsBalladTooltip(this.cachedBalladTooltipVis);
      }
      
      public function showMyRewardsPanel(param1:Array) : void
      {
         this.showMainMenuButtonPanel(false);
         this.mcMyRewardsPanel.visible = true;
         this.mcMyRewardsPanel.setData(param1);
         this.mcMyRewardsPanel.addEventListener(MyRewardsPanel.EVENT_RESULT_CLOSE,this.handleMyRewardsResultAccept,false,0,true);
         this.mcMyRewardsPanel.addEventListener(MyRewardsPanel.EVENT_RESULT_LOGOUT,this.handleMyRewardsResultLogOut,false,0,true);
      }
      
      public function closeMyRewardsPanel() : void
      {
         this.mcMyRewardsPanel.removeEventListener(MyRewardsPanel.EVENT_RESULT_CLOSE,this.handleMyRewardsResultAccept,false);
         this.mcMyRewardsPanel.removeEventListener(MyRewardsPanel.EVENT_RESULT_LOGOUT,this.handleMyRewardsResultLogOut,false);
         this.mcMyRewardsPanel.visible = false;
         this.showMainMenuButtonPanel(true);
      }
      
      private function handleMyRewardsResultLogOut() : void
      {
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnGalaxyUnlinkAccounts"));
         this.closeMyRewardsPanel();
      }
      
      private function handleMyRewardsResultAccept() : void
      {
         this.closeMyRewardsPanel();
      }
      
      private function handleAccountButtonClickOrTap(param1:Event = null) : void
      {
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnRedAccountButtonActivated"));
      }
      
      public function showTelemetryDataRequestPopup(param1:String, param2:String, param3:String) : void
      {
         this.mcOptionListModule.showTelemetryDataRequestPopup(param1,param2,param3);
      }
      
      internal function __setProp_mcCloudSaveButton_Scene1_mcCloudSaveButton_0() : *
      {
         try
         {
            this.mcCloudSaveButton["componentInspectorSetting"] = true;
         }
         catch(e:Error)
         {
         }
         this.mcCloudSaveButton.autoRepeat = false;
         this.mcCloudSaveButton.autoSize = "none";
         this.mcCloudSaveButton.data = "";
         this.mcCloudSaveButton.enabled = true;
         this.mcCloudSaveButton.enableInitCallback = false;
         this.mcCloudSaveButton.focusable = true;
         this.mcCloudSaveButton.label = "Placeholder";
         this.mcCloudSaveButton.selected = false;
         this.mcCloudSaveButton.toggle = false;
         this.mcCloudSaveButton.visible = true;
         try
         {
            this.mcCloudSaveButton["componentInspectorSetting"] = false;
         }
         catch(e:Error)
         {
         }
      }
      
      internal function __setProp_mcCloseBtn_Scene1_mcCloseBtn_0() : *
      {
         try
         {
            this.mcCloseBtn["componentInspectorSetting"] = true;
         }
         catch(e:Error)
         {
         }
         this.mcCloseBtn.autoRepeat = false;
         this.mcCloseBtn.autoSize = "none";
         this.mcCloseBtn.data = "";
         this.mcCloseBtn.enabled = true;
         this.mcCloseBtn.enableInitCallback = false;
         this.mcCloseBtn.focusable = false;
         this.mcCloseBtn.label = "";
         this.mcCloseBtn.selected = false;
         this.mcCloseBtn.showOnGamepad = false;
         this.mcCloseBtn.showOnMouseKeyboard = true;
         this.mcCloseBtn.toggle = false;
         this.mcCloseBtn.visible = true;
         try
         {
            this.mcCloseBtn["componentInspectorSetting"] = false;
         }
         catch(e:Error)
         {
         }
      }
      
      internal function frame1() : *
      {
         stop();
      }
        // Native menu list/stack supplies controller, keyboard and pointer focus.
        private var boSerial:int=0;
        private var boPending:Object=null;
        private var boDraft:Object=null;
        private var boEntry:Object=null;
        private var boQueryWanted:Boolean=false;
        private var boRender:String="";
        private var boCancels:Array=[];
        private var boHelpView:Object=null;
        private var boHelpPanel:Sprite;
        private var boHelpField:TextField;
        private function boText(key:String):String {return CommonUtils.getLocalization("the_traveler_setup_"+key);}
        private function boNode(id:String,label:String,action:String=""):Object
        {var row:Object=mgNode("setup."+id,lbPlain(label));row.travelerSetup=true;row.setupDraft=boDraft;row.action=action;return row;}
        private function boTop():Object
        {if(previousContainers.length==0)return null;var row:Object=previousContainers[previousContainers.length-1];return row!=null && row.travelerSetup===true?row:null;}
        private function boInit():void
        {dispatchEvent(new GameEvent(GameEvent.REGISTER,"planner.setup",[boReceive]));addEventListener(Event.ENTER_FRAME,boFrame,false,0,true);}
        private function boCancel():void
        {
            var token:int=boPending!=null?boPending.token:boDraft!=null?boDraft.read:0;
            boSerial++;boPending=null;boDraft=null;boEntry=null;boRender="";boQueryWanted=false;
            if(token>0 && boCancels.length<8)boCancels.push(token);
            boHelpClose();
        }
        private function boRequest(kind:String):Boolean
        {
            if(boPending!=null)return false;
            var draft:Object=boDraft;var view:Object=boTop();var serial:int=boSerial;
            if(kind=="start" && (draft==null || view==null || psRun(draft.run.join("|"))==null || psShared(boPackShared(draft.shared))==null))return false;
            var started:int=getTimer();var current:Object=boTop();
            if(boSerial!==serial || boPending!=null || boDraft!==draft || view!==current || started<0)return false;
            var token:int=Math.max(boSerial,psSerial)+1;if(token<=0 || token>=2147483647)return false;
            boSerial=token;psSerial=token;
            boPending={token:token,kind:kind,view:view,started:started,sent:false,draft:draft};return true;
        }
        private function boFrame(event:Event):void
        {
            var cancels:Array=boCancels;boCancels=[];
            for(var i:int=0;i<cancels.length;i++)dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerSetupCancel",[cancels[i]]));
            boHelpDraw();
            if(!visible)return;
            if(boDraft!=null && boTop()==null && boRender!="open"){boCancel();return;}
            if(boRender!="")
            {
                var render:String=boRender;boRender="";
                if(render=="open" && boDraft!=null && boEntry!=null && boTop()==null){storeCurrentMenuState(boEntry,false);boHome();}
                else if(render=="home" || render=="done" || render=="retry"){if(boUnwind(render!="home") && render=="retry")boQueryWanted=true;}
                return;
            }
            if(boQueryWanted && boPending==null && boDraft==null && previousContainers.length==0)
            {boQueryWanted=false;boRequest("read");}
            var request:Object=boPending;if(request==null)return;
            var now:int=getTimer();var current:Object=boTop();
            if(boPending!==request)return;
            if(request.view!==current || now<request.started || now-request.started>5000){boCancel();return;}
            if(request.sent===true)return;request.sent=true;
            if(request.kind=="read")dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerSetupRead",[request.token]));
            else
            {
                var draft:Object=request.draft;
                if(boDraft!==draft)return;
                dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerSetupStart",[request.token,draft.read,draft.load,draft.revision,draft.run.join("|"),boPackShared(draft.shared)]));
            }
        }
        private function boUnwind(done:Boolean):Boolean
        {
            var draft:Object=boDraft;var serial:int=boSerial;var entry:Object=boEntry;
            for(var i:int=0;i<8;i++)
            {
                var view:Object=boTop();
                if(boSerial!==serial || boDraft!==draft || boEntry!==entry)return false;
                if(view==null){if(done)boCancel();return done;}
                if(!done && view===entry){boHome();return true;}
                handleNavigateBack();
                var next:Object=boTop();
                if(boSerial!==serial || boDraft!==draft || boEntry!==entry || next===view)return false;
            }
            return false;
        }
        private function boPackShared(values:Array):String
        {var text:String="";for(var i:int=0;i<12;i++)text+=String(values[i].length)+":"+values[i];return text;}
        private function boReceive(data:Object):void
        {
            var request:Object=boPending;if(request==null || request.sent!==true || request.view!==boTop() || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;
            if(schema!==1 || token!==request.token || success!==true && success!==false)return;
            if(request.kind=="start")
            {
                var read:Object=data.readRequestId;var durability:Object=data.diskDurabilityVerified;
                if(kind!=="setup_start" || read!==request.draft.read || durability!==false)return;
                var current:Object=boTop();
                if(boPending!==request || boDraft!==request.draft || request.view!==current)return;
                boPending=null;
                if(success===true){boRender="done";return;}
                // Consumed Start may have partially written. Retain the visible
                // draft, but it has no write authority until a fresh Read.
                boDraft.read=0;setListData(new DataProvider([boNode("failed",boText("apply_failed")),boNode("retry",boText("retry"),"retry")]));return;
            }
            var mode:Object=data.mode;
            if(kind!=="setup_read" || success!==true || mode!=="" && mode!=="first" && mode!=="new_run")return;
            if(mode==""){if(boPending===request){boPending=null;boCancels.push(request.token);}return;}
            var sharedPayload:Object=data.shared;var runPayload:Object=data.run;var load:Object=data.loadSerial;var revision:Object=data.checkpointRevision;
            var assigned:Object=data.associationAssigned;var supplied:Object=data.presets;var copies:Object=data.copies;
            if(typeof sharedPayload!="string" || typeof runPayload!="string" || typeof load!="number" || int(load)!==load || load<=0 || typeof revision!="number" || int(revision)!==revision || revision<0 || typeof assigned!="boolean" || !(supplied is Array) || supplied.length>32 || !(copies is Array) || copies.length>32)return;
            var shared:Array=psShared(sharedPayload);var run:Array=psRun(runPayload);
            if(shared==null || run==null)return;
            var choices:Array=[];var sourceRows:Array=[];var count:int=supplied.length;var copyCount:int=copies.length;
            for(var i:int=0;i<count+copyCount;i++)
            {
                var source:Object=i<count?supplied[i]:copies[i-count];if(source==null)return;
                var id:Object=source.id;var label:Object=source.label;var rp:Object=source.run;var sp:Object=i<count?source.shared:sharedPayload;
                if(typeof id!="string" || id.length<1 || id.length>64 || typeof label!="string" || label.length<1 || label.length>96 || typeof rp!="string" || typeof sp!="string")return;
                var r:Array=psRun(rp);var s:Array=psShared(sp);if(r==null || s==null)return;
                var copied:Object={id:id,label:label,run:r,shared:s};if(i<count)choices.push(copied);else sourceRows.push(copied);
            }
            var currentRead:Object=boTop();
            if(supplied.length!=count || copies.length!=copyCount || boPending!==request || request.view!==currentRead)return;
            boDraft={read:request.token,mode:mode,load:load,revision:revision,assigned:assigned,shared:shared,run:run,presets:choices,copies:sourceRows,custom:false};
            boPending=null;boEntry=boNode("home",boText(mode=="first"?"title_first":"title_run"));boRender="open";
        }
        private function boHome():void
        {
            if(boDraft==null)return;
            var rows:Array=[boHelpNode("intro",boText(boDraft.mode=="first"?"intro_first":"intro_run"),boText("intro_help")),boNode("recommend",boText("recommended"),"recommend"),boNode("freely",boText("preset_freely"),"freely"),boNode("more",boText("preset_more"),"more"),boNode("presets",boText("presets"),"presets"),boNode("copy",boText("copy"),"copy")];
            for(var i:int=0;i<3;i++){var module:Object=boNode("module."+i,boText(["goals","travel","display"][i]),"module");module.module=i;if(i<2 || boDraft.mode=="first")rows.push(module);}
            if(boDraft.custom)rows.push(boNode("custom",boText("custom")));
            rows.push(boHelpNode("later",boText("later"),boText("later_help")),boNode("start",boText("start"),"start"));setListData(new DataProvider(rows));
        }
        private function boSelect(data:Object):Boolean
        {
            if(data==null || data.travelerSetup!==true)return false;
            if(boDraft==null || boPending!=null || data.setupDraft!==boDraft)return true;
            if(data.action=="help"){boHelpOpen(data);return true;}
            if(data.action=="help_back"){boHelpBack(data);return true;}
            if(data.action=="help_scroll"){if(boHelpField!=null && data.helpView===boHelpView && boTop()===boHelpView)boHelpField.scrollV=Math.max(1,Math.min(boHelpField.maxScrollV,boHelpField.scrollV+int(data.delta)*3));return true;}
            if(data.action=="start"){if(boDraft.read>0)boRequest("start");return true;}
            if(data.action=="retry"){boRender="retry";return true;}
            if(data.action=="recommend" || data.action=="freely" || data.action=="more")
            {
                boDraft.run=["1","5","0","0","0","1","1","1","0","0","0","0"];
                if(data.action=="freely"){boDraft.run[0]="0";boDraft.run[10]="1";}
                if(data.action=="more"){boDraft.run[8]="1";boDraft.run[9]="1";}
                if(boDraft.mode=="first")boDraft.shared=["true","true","true","true","true","false","automatic","witcher_senses","witcher_senses","true","checkpoint","5"];
                boDraft.custom=false;boHome();return true;
            }
            if(data.action=="use")
            {boDraft.run=data.source.run.concat();if(boDraft.mode=="first" && data.copy!==true)boDraft.shared=data.source.shared.concat();boDraft.custom=false;boRender="home";return true;}
            var rows:Array=[];
            if(data.action=="presets" || data.action=="copy")
            {var sources:Array=data.action=="copy"?boDraft.copies:boDraft.presets;for(var i:int=0;i<sources.length;i++){var item:Object=boNode("source."+i,sources[i].label,"use");item.source=sources[i];item.copy=data.action=="copy";rows.push(item);}if(rows.length==0)rows.push(boNode("empty",boText("no_sources")));}
            else if(data.action=="module")rows=boModule(int(data.module));
            else if(data.action=="change")
            {if(data.scope=="shared" && boDraft.mode!="first")return true;var values:Array=data.scope=="run"?boDraft.run:boDraft.shared;values[data.index]=data.value;if(data.scope=="shared" && data.index==7 && data.value!="none")values[8]=data.value;boDraft.custom=true;var changedDraft:Object=boDraft;var changedSerial:int=boSerial;handleNavigateBack();
                if(boDraft!==changedDraft || boSerial!==changedSerial || boPending!=null)return true;
                setListData(new DataProvider(boModule(data.module)));return true;}
            else if(data.action=="field")rows=data.subElements;
            else return true;
            storeCurrentMenuState(data,false);setListData(new DataProvider(rows));return true;
        }
        private function boValue(scope:String,index:int,value:String):String
        {
            if(scope=="shared")return index==7?psText("value_"+value):mgValue(["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","route_detail_view","world_route_mode","world_route_remembered_mode","spoiler_protection_enabled","spoiler_knowledge_basis","minimap_lookahead_visits"][index],value);
            if(index==1 || index==3)return value;
            if(index==11)return CommonUtils.getLocalization("the_traveler_planner_"+["questFocusNearby","questFocusTogether"][int(value)]);
            var key:String=[0,5,6,7,8,10].indexOf(index)>=0?(value=="1"?"runSettingsOn":"runSettingsOff"):index==2?["runSettingsEnabled","runSettingsThresholdMode","runSettingsDisabled"][int(value)]:index==4?["runSettingsFastest","runSettingsCurrent","runSettingsHorse","runSettingsFoot"][int(value)]:["runSettingsNatural","runSettingsFull"][int(value)];
            return CommonUtils.getLocalization("the_traveler_planner_"+key);
        }
        private function boModule(module:int):Array
        {
            var rows:Array=[boHelpNode("module_help",boText("about_module"),boText(["help_goals","help_travel","help_display"][module]))];var keys:Array=["respectLevels","levelMargin","fastTravelMode","fastTravelThresholdMetres","ordinaryTravelMode","allowBoatShortcuts","preserveDestination","allowMeditation","includeRevealedLocations","informationScope","manualOrdering","questFocusMode"];
            var groups:Array=[[0,1,8,9,10,11],[2,3,4,5,6,7]];
            var indexes:Array=module<2?groups[module]:[0,1,2,3,4,5,6,7,9,10,11];
            var scope:String=module<2?"run":"shared";var values:Array=scope=="run"?boDraft.run:boDraft.shared;
            var sharedKeys:Array=["map_planner_enabled","minimap_guidance_enabled","cutoff_alerts_enabled","history_tools_enabled","goal_tools_enabled","show_native_quest_direction","route_detail_view","world_route_mode","world_route_remembered_mode","spoiler_protection_enabled","spoiler_knowledge_basis","minimap_lookahead_visits"];
            for(var i:int=0;i<indexes.length;i++)
            {
                var index:int=indexes[i];var key:String=scope=="run"?keys[index]:sharedKeys[index];var options:Array;
                if(scope=="shared")options=index==7?["none","witcher_senses","always"]:mgOptions(key);
                else if(index==1)options=["0","5","10","20","50","100"];
                else if(index==3)options=["0","100","500","1000","5000","10000","1000000"];
                else options=index==2?["0","1","2"]:index==4?["0","1","2","3"]:["0","1"];
                var label:String=scope=="run"?CommonUtils.getLocalization("the_traveler_planner_runSetting"+key):index==7?psText(key):mgText(key);
                var field:Object=boNode("field."+scope+index,label+": "+boValue(scope,index,values[index]),"field");var choices:Array=[];
                for(var j:int=0;j<options.length;j++){var choice:Object=boNode("change."+scope+index+"."+j,boValue(scope,index,options[j]),"change");choice.scope=scope;choice.index=index;choice.value=options[j];choice.module=module;choices.push(choice);}field.subElements=choices;rows.push(field);
            }
            return rows;
        }

        private function boHelpNode(id:String,label:String,body:String):Object
        {var row:Object=boNode(id,label,"help");row.body=body;return row;}
        private function boHelpClose():void
        {var panel:Sprite=boHelpPanel;boHelpPanel=null;boHelpField=null;boHelpView=null;if(panel!=null && panel.parent!=null)panel.parent.removeChild(panel);}
        private function boHelpOpen(data:Object):void
        {
            var draft:Object=boDraft;var serial:int=boSerial;var view:Object=boTop();var body:Object=data.body;
            if(draft==null || view==null || typeof body!="string" || body.length>4096 || boPending!=null)return;
            storeCurrentMenuState(data,false);boHelpClose();var current:Object=boTop();
            if(current!==data || boDraft!==draft || boSerial!==serial || boHelpView!=null || boPending!=null)return;
            boHelpView=data;
            var up:Object=boNode("scroll_up",boText("scroll_up"),"help_scroll");up.delta=-1;up.helpView=data;
            var down:Object=boNode("scroll_down",boText("scroll_down"),"help_scroll");down.delta=1;down.helpView=data;
            var back:Object=boNode("help_back",boText("back"),"help_back");back.helpView=data;
            current=boTop();if(current!==data || boHelpView!==data || boDraft!==draft || boSerial!==serial || boPending!=null)return;
            setListData(new DataProvider([up,down,back]));
        }
        private function boHelpDraw():void
        {
            var view:Object=boHelpView;var serial:int=boSerial;var draft:Object=boDraft;var current:Object=boTop();
            if(view==null)return;
            if(current!==view || !visible || draft==null || boPending!=null){boHelpClose();return;}
            if(boHelpPanel!=null)return;
            var panel:Sprite=new Sprite();panel.graphics.beginFill(0x080706,0.97);panel.graphics.drawRect(0,0,720,420);panel.graphics.endFill();
            var field:TextField=new TextField();field.defaultTextFormat=new TextFormat("$NormalFont",24,0xddd5c1);field.multiline=field.wordWrap=true;field.selectable=false;
            field.x=24;field.y=24;field.width=672;field.height=372;field.text=view.body;panel.addChild(field);
            current=boTop();if(current!==view || boHelpView!==view || boSerial!==serial || boDraft!==draft || boPending!=null || !visible)return;
            boHelpPanel=panel;boHelpField=field;panel.x=600;panel.y=230;addChild(panel);
        }

        private function boHelpBack(data:Object):void
        {
            var draft:Object=boDraft;var serial:int=boSerial;var view:Object=boHelpView;var current:Object=boTop();
            if(view==null || data.helpView!==view || current!==view || boHelpView!==view || boDraft!==draft || boPending!=null)return;
            boHelpClose();current=boTop();
            if(current!==view || boHelpView!=null || boDraft!==draft || boSerial!==serial || boPending!=null)return;
            handleNavigateBack();
        }

        // The original save objects and tags remain the native load authority.
        // Observed metadata is not an immutable save-file identifier.
        private var nsGeneration:int=0;
        private var nsActive:Boolean=false;
        private var nsPending:Object=null;
        private var nsNative:Array=[];
        private var nsWitness:Array=[];
        private var nsRows:Array=[];
        private var nsDetached:Array=[];
        private var nsGroups:Array=[];
        private var nsScope:int=0;
        private var nsType:int=0;
        private var nsNote:int=0;
        private var nsHistory:int=-1;
        private var nsFocus:int=-1;
        private var nsReady:Boolean=false;
        private var nsStatus:String="reading";
        private var nsPanel:Sprite;
        private var nsBody:TextField;
        private var nsButtons:Array=[];
        private var nsRead:int=0;
        private var nsDirty:Boolean=false;
        private var nsMouse:Boolean=true;
        private var nsChildren:Boolean=true;
        private function nsText(key:String):String
        {return CommonUtils.getLocalization("the_traveler_native_saves_"+key);}
        private function nsInit():void
        {addEventListener(Event.ENTER_FRAME,nsFrame,false,0,true);}
        private function nsCurrent():Boolean
        {return nsActive && visible && inPanel && mcSaveSlotListModule!=null && mcSaveSlotListModule.visible && mcSaveSlotListModule.slotMode==SaveSlotListModule.SLOT_MODE_LOAD;}
        private function nsBlocked():Boolean
        {
            if(_ignoreInput || (switchFeaturesPopUp!=null && switchFeaturesPopUp.isSwitchFeaturesPopUpOpen))return true;
            var popups:Array=[mcCustomDialogEp1,mcCustomDialogEp2,getCustomDialogByIndex(3),mcErrorDialog,mcTermsOfUseDialog,mcCustomDialogGalaxySignIn,mcCustomDialogMarketing,mcCustomDialogLicenseAgreement,mcCustomDialogReminder,mcCustomDialogMod,mcMyRewardsPanel,mcCloudSavesModalDialog];
            for(var i:int=0;i<popups.length;i++)if(popups[i]!=null && popups[i].visible)return true;
            return false;
        }
        private function nsClose():void
        {
            var token:int=nsPending==null?nsRead:nsPending.token;var panel:Sprite=nsPanel;
            if(nsFocus>=0 && mcSaveSlotListModule!=null){mcSaveSlotListModule.mouseEnabled=nsMouse;mcSaveSlotListModule.mouseChildren=nsChildren;}
            nsGeneration++;nsActive=false;nsPending=null;nsRead=0;nsPanel=null;nsBody=null;nsButtons=[];
            nsNative=[];nsWitness=[];nsRows=[];nsDetached=[];nsGroups=[];nsReady=false;nsDirty=false;nsFocus=-1;nsHistory=-1;
            if(token>0 && lbCancels.length<8)lbCancels.push(token);
            if(panel!=null && panel.parent!=null)panel.parent.removeChild(panel);
        }
        private function nsBegin(supplied:Array):void
        {
            var generation:int=nsGeneration+1;nsClose();if(nsGeneration!=generation)return;
            if(supplied==null || supplied.length>512 || supplied.length==0 || lbSerial==2147483647)return;
            var count:int=supplied.length;var rows:Array=[];var witness:Array=[];
            for(var i:int=0;i<count;i++)
            {
                var row:Object=supplied[i];if(row==null)return;
                var filename:Object=row.filename;var tag:Object=row.tag;var type:Object=row.saveType;var label:Object=row.label;
                if(!lbSafeString(filename,512) || filename=="" || tag!==i || !lbSafeString(label,512) || !(type is Number) || type!=Math.floor(type))return;
                rows.push(row);witness.push({filename:filename,tag:tag,type:type,label:label});
            }
            if(nsGeneration!=generation || supplied.length!=count)return;
            nsNative=rows;nsWitness=witness;nsActive=true;nsType=0;nsNote=0;nsScope=0;nsStatus="reading";
            lbSerial++;var token:int=lbSerial;var started:int=getTimer();
            if(nsGeneration!=generation || !nsActive || nsPending!=null || lbSerial!=token)return;
            nsPending={token:token,generation:generation,sent:false,started:started};
        }
        private function nsBack():Boolean
        {if(nsCurrent() && !nsBlocked() && nsFocus>=0){nsFocusSet(-1);return true;}return false;}
        private function nsTypeName(type:int):String
        {return type==1?"auto":type==2?"quick":type==3?"manual":type==4?"checkpoint":type==5?"forced_checkpoint":"native_unknown";}
        private function nsReceive(data:Object):void
        {
            var request:Object=nsPending;var generation:int=nsGeneration;var witness:Array=nsWitness;
            if(request==null || !nsCurrent() || request.sent!==true || data==null)return;
            var schema:Object=data.schemaVersion;var token:Object=data.requestId;var kind:Object=data.kind;var success:Object=data.success;
            var bytes:Object=data.byteIdentityVerified;var history:Object=data.historyAvailable;var ancestry:Object=data.ancestryVerified;var revision:Object=data.revision;
            if(schema!==3 || token!==request.token || kind!=="read" || typeof success!="boolean" || bytes!==false || history!==false || ancestry!==false || !(revision is Number) || revision!=Math.floor(revision) || revision<0 || revision>2147483647)return;
            if(success!==true)
            {var failedCurrent:Boolean=nsCurrent();if(failedCurrent && nsGeneration==generation && nsPending===request){nsPending=null;nsStatus="unavailable";nsDirty=true;}return;}
            var supplied:Object=data.rows;var detached:Object=data.detached;
            var loaded:Object=data.loadedGroupAvailable;var assigned:Object=data.loadedGroupAssigned;var loadedRun:Object=data.loadedRunId;var loadedBranch:Object=data.loadedBranchId;
            if(!(supplied is Array) || !(detached is Array) || supplied.length!=witness.length || detached.length>64)return;
            var count:int=supplied.length;var lostCount:int=detached.length;var rows:Array=[];var lost:Array=[];var groups:Array=[{run:"*",branch:"*",label:lbText("all_saves")},{run:"",branch:"",label:lbText("unassigned")}];var seen:Object={};var scope:int=0;
            for(var i:int=0;i<count;i++)
            {
                var row:Object=lbValidateRow(supplied[i],i,false);var native:Object=witness[i];
                if(row==null || row.filename!==native.filename || row.displayName!==native.label || row.saveType!==nsTypeName(native.type))return;
                rows.push(row);
                if(row.runId!="")
                {
                    if(!seen["r"+row.runId]){seen["r"+row.runId]=true;groups.push({run:row.runId,branch:"*",label:row.runName});}
                    if(!seen["b"+row.branchId]){seen["b"+row.branchId]=true;groups.push({run:row.runId,branch:row.branchId,label:row.runName+" / "+row.branchName});}
                }
            }
            for(i=0;i<lostCount;i++){row=lbValidateRow(detached[i],i,true);if(row==null)return;lost.push(row);}
            if(!lbGroupRowsConsistent(rows.concat(lost),revision))return;
            if(loaded===true && assigned===true && lbGroupId(loadedRun,"planner-run:") && lbGroupId(loadedBranch,"planner-branch:"))
                for(i=2;i<groups.length;i++)if(groups[i].run===loadedRun && groups[i].branch===loadedBranch)scope=i;
            var current:Boolean=nsCurrent();
            if(!current || supplied.length!=count || detached.length!=lostCount || nsGeneration!=generation || nsPending!==request || nsWitness!==witness)return;
            nsPending=null;nsRead=request.token;nsRows=rows;nsDetached=lost;nsGroups=groups;nsScope=scope;nsReady=true;nsStatus="";nsDirty=true;
        }
        private function nsFiltered():Array
        {
            var result:Array=[];if(!nsReady)return nsNative.concat();
            var scope:Object=nsGroups[nsScope];
            for(var i:int=0;i<nsRows.length;i++)
            {
                var row:Object=nsRows[i];
                if(scope.run!="*" && row.runId!==scope.run)continue;
                if(scope.branch!="*" && row.branchId!==scope.branch)continue;
                if(nsType!=0 && nsWitness[i].type!=nsType)continue;
                if(nsNote==1 && row.note=="" || nsNote==2 && row.note!="")continue;
                result.push(nsNative[i]);
            }
            return result;
        }
        private function nsApply():void
        {
            if(!nsCurrent() || !nsReady)return;
            var generation:int=nsGeneration;var rows:Array=nsFiltered();
            mcSaveSlotListModule.mcScrollingList.selectedIndex=-1;
            if(nsGeneration!=generation || !nsCurrent())return;
            mcSaveSlotListModule.mcScrollingList.dataProvider=new DataProvider(rows);
            mcSaveSlotListModule.mcScrollingList.validateNow();
            if(nsGeneration!=generation || !nsCurrent())return;
            // A changed filter never silently carries an old highlighted row.
            mcSaveSlotListModule.mcScrollingList.selectedIndex=-1;nsMaskPreview();nsPreview();
        }
        private function nsMaskPreview():void
        {
            if(nsCurrent() && mcSaveSlotListModule.mcScrollingList.selectedIndex<0)
            {mcSaveSlotListModule.mcSlotPreview.visible=false;mcSaveSlotListModule.mcModioBorder.visible=false;}
        }
        private function nsFocusSet(value:int):void
        {
            if(!nsCurrent())return;
            if(value>=0 && nsFocus<0){nsMouse=mcSaveSlotListModule.mouseEnabled;nsChildren=mcSaveSlotListModule.mouseChildren;mcSaveSlotListModule.mouseEnabled=false;mcSaveSlotListModule.mouseChildren=false;}
            else if(value<0 && nsFocus>=0){mcSaveSlotListModule.mouseEnabled=nsMouse;mcSaveSlotListModule.mouseChildren=nsChildren;}
            nsFocus=value;if(value<0)nsHistory=-1;nsPreview();
        }
        private function nsAction(index:int,delta:int=1):void
        {
            if(!nsCurrent() || !nsReady)return;
            if(index==0)nsScope=(nsScope+delta+nsGroups.length)%nsGroups.length;
            if(index==1)nsType=(nsType+delta+6)%6;
            if(index==2)nsNote=(nsNote+delta+3)%3;
            if(index==3){if(nsDetached.length>0)nsHistory=(nsHistory+delta+nsDetached.length)%nsDetached.length;nsFocusSet(3);return;}
            nsHistory=-1;nsApply();
        }
        private function nsClick(event:MouseEvent):void
        {
            var field:TextField=event.currentTarget as TextField;var index:int=nsButtons.indexOf(field);
            if(index<0 || !nsCurrent() || nsBlocked())return;
            event.stopImmediatePropagation();nsFocusSet(index);nsAction(index);
        }
        private function nsInput(event:InputEvent):Boolean
        {
            if(!nsCurrent() || nsBlocked() || event.handled)return false;
            var details:InputDetails=event.details;var up:Boolean=details.value==InputValue.KEY_UP;
            if(details.code==KeyCode.C || details.navEquivalent==NavigationCode.GAMEPAD_L2){if(nsFocus>=0)nsFocusSet(-1);return false;}
            if(nsFocus<0)
            {
                if(up && (details.code==KeyCode.F || details.navEquivalent==NavigationCode.GAMEPAD_L1)){nsFocusSet(0);event.handled=true;return true;}
                if(mcSaveSlotListModule.mcScrollingList.selectedIndex<0 && (details.code==KeyCode.DELETE || details.code==KeyCode.E || details.navEquivalent==NavigationCode.GAMEPAD_A || details.navEquivalent==NavigationCode.GAMEPAD_X || details.navEquivalent==NavigationCode.GAMEPAD_Y)){event.handled=true;return true;}
                return false;
            }
            event.handled=true;
            if(!up)return true;
            if(details.code==KeyCode.ESCAPE || details.navEquivalent==NavigationCode.GAMEPAD_B || details.code==KeyCode.F || details.navEquivalent==NavigationCode.GAMEPAD_L1){nsFocusSet(-1);return true;}
            if(details.code==KeyCode.UP || details.navEquivalent==NavigationCode.UP)nsFocusSet((nsFocus+3)%4);
            else if(details.code==KeyCode.DOWN || details.navEquivalent==NavigationCode.DOWN)nsFocusSet((nsFocus+1)%4);
            else if(details.code==KeyCode.LEFT || details.navEquivalent==NavigationCode.LEFT)nsAction(nsFocus,-1);
            else if(details.code==KeyCode.RIGHT || details.navEquivalent==NavigationCode.RIGHT || details.code==KeyCode.E || details.navEquivalent==NavigationCode.GAMEPAD_A)nsAction(nsFocus,1);
            else if(nsBody!=null && (details.code==KeyCode.PAGE_UP || details.code==KeyCode.PAGE_DOWN || details.navEquivalent==NavigationCode.GAMEPAD_R1 || details.navEquivalent==NavigationCode.GAMEPAD_R2))nsBody.scrollV+=(details.code==KeyCode.PAGE_UP || details.navEquivalent==NavigationCode.GAMEPAD_R1)?-5:5;
            return true;
        }
        private function nsWheel(event:MouseEvent):void
        {if(nsCurrent() && !nsBlocked() && nsBody!=null){event.stopImmediatePropagation();nsBody.scrollV+=event.delta>0?-3:3;}}
        private function nsPreview():void
        {
            if(!nsCurrent() || nsBody==null)return;
            var row:Object=null;var title:String="";
            if(nsHistory>=0 && nsHistory<nsDetached.length){row=nsDetached[nsHistory];title=nsText("unavailable_record")+" "+(nsHistory+1)+" / "+nsDetached.length+"\n";}
            else
            {
                var selected:Object=mcSaveSlotListModule.mcScrollingList.getSelectedRenderer();
                if(selected!=null && selected.data!=null)
                {var index:int=nsNative.indexOf(selected.data);if(index>=0 && index<nsRows.length)row=nsRows[index];}
            }
            var body:String=nsStatus!=""?lbText(nsStatus):nsReady?nsGroups[nsScope].label:"";
            if(row!=null)body=title+(row.title!=""?row.title+"\n":"")+(row.runName!=""?row.runName+"\n"+row.branchName:lbText("unassigned"))+"\n\n"+lbText("note")+"\n"+(row.note!=""?row.note:"—")+"\n\n"+lbText("history_unavailable");
            nsBody.text=body;
            for(var i:int=0;i<nsButtons.length;i++)
            {
                var label:String=i==0?(nsReady?nsGroups[nsScope].label:lbText("all_saves")):i==1?nsTypeLabel():i==2?nsText(nsNote==0?"any_note":nsNote==1?"has_note":"no_note"):lbText("detached")+" ("+nsDetached.length+")";
                nsButtons[i].text=(nsFocus==i?"› ":"")+nsFit(label);nsButtons[i].textColor=nsFocus==i?0xffffff:0xddd5c1;
            }
        }
        private function nsFit(label:String):String
        {
            var meter:TextField=new TextField();meter.defaultTextFormat=new TextFormat("$NormalFont",22,0xddd5c1);meter.text=label;
            if(meter.textWidth<=374)return label;
            var low:int=0;var high:int=label.length;
            while(low<high){var middle:int=Math.ceil((low+high)/2);meter.text=label.substr(0,middle)+"…";if(meter.textWidth<=374)low=middle;else high=middle-1;}
            if(low>0 && label.charCodeAt(low-1)>=55296 && label.charCodeAt(low-1)<=56319)low--;
            return label.substr(0,low)+"…";
        }
        private function nsTypeLabel():String
        {
            if(nsType==0)return nsText("all_types");
            if(nsType==5)return nsText("forced_checkpoint");
            var key:String=nsType==1?"auto":nsType==2?"quick":nsType==3?"manual":"checkpoint";
            return CommonUtils.getLocalization("save_slot_type_"+key);
        }
        private function nsFrame(event:Event):void
        {
            if(!nsActive)return;
            if(!nsCurrent()){nsClose();return;}
            var request:Object=nsPending;
            if(request!=null)
            {
                var generationBeforeClock:int=nsGeneration;var now:int=getTimer();
                if(nsGeneration!=generationBeforeClock || nsPending!==request || !nsActive)return;
                if(now<request.started || now-request.started>30000){nsPending=null;nsStatus="unavailable";nsPreview();if(lbCancels.length<8)lbCancels.push(request.token);}
                else if(request.sent!==true){request.sent=true;dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerLibraryRead",[request.token]));}
            }
            if(nsPanel!=null)nsPanel.visible=!nsBlocked();
            if(nsDirty && nsCurrent()){nsDirty=false;if(nsReady)nsApply();else nsPreview();}
            if(!nsCurrent() || nsPanel!=null)return;
            var generation:int=nsGeneration;var panel:Sprite=new Sprite();
            panel.graphics.beginFill(0x080706,0.94);panel.graphics.drawRect(0,0,440,680);panel.graphics.endFill();
            var buttons:Array=[];
            for(var i:int=0;i<4;i++)
            {
                var field:TextField=new TextField();field.defaultTextFormat=new TextFormat("$NormalFont",22,0xddd5c1);field.x=18;field.y=18+i*58;field.width=404;field.height=54;field.multiline=field.wordWrap=true;field.selectable=false;field.addEventListener(MouseEvent.CLICK,nsClick,false,0,true);panel.addChild(field);buttons.push(field);
            }
            var hint:TextField=new TextField();hint.defaultTextFormat=new TextFormat("$NormalFont",18,0xaaa18e);hint.x=18;hint.y=252;hint.width=404;hint.height=74;hint.multiline=hint.wordWrap=true;hint.selectable=false;hint.text=nsText("controls");panel.addChild(hint);
            var body:TextField=new TextField();body.defaultTextFormat=new TextFormat("$NormalFont",22,0xddd5c1);body.x=18;body.y=336;body.width=404;body.height=326;body.multiline=body.wordWrap=true;body.selectable=false;body.addEventListener(MouseEvent.MOUSE_WHEEL,nsWheel,false,0,true);panel.addChild(body);
            if(nsGeneration!=generation || !nsCurrent() || nsPanel!=null)return;
            nsPanel=panel;nsBody=body;nsButtons=buttons;panel.x=64;panel.y=170;addChild(panel);panel.visible=!nsBlocked();nsPreview();
        }

   }
}

