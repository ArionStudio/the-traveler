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
