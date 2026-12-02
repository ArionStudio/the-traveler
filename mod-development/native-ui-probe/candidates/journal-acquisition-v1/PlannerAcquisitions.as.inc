        private var qaPairs:Array=[];
        private var qaRequest:int=0;
        private var qaContext:String="";
        private var qaButton:MovieClip;
        private var qaGeneration:int=0;
        private function qaClear():void {qaGeneration++;qaPairs=[];qaRequest=0;qaContext="";}
        private function qaAccept(envelope:Object):void
        {
            qaClear();var generation:int=qaGeneration;
            var view:Object=wmAdapter.getView().known;
            var request:int=view.requestId;var context:String=view.context;
            if(envelope==null)return;
            var rows:Object=envelope.acquisitions;
            var load:Object=envelope.acquisitionLoad;var serial:Object=envelope.acquisitionSerial;
            if(envelope.complete!==true || view.fresh!==true || envelope.requestId!==request || envelope.context!==context ||
                envelope.acquisitionReady!==true || !(rows is Array) || rows.length>64 ||
                typeof load!="number" || load<=0 || load!=int(load) ||
                typeof serial!="number" || serial<=0 || serial!=int(serial))return;
            var count:int=rows.length;var pairs:Array=[];var seen:Object={};
            for(var i:int=0;i<count;i++)
            {
                var row:Object=rows[i];if(row==null)return;
                var quest:Object=row.questId;var objective:Object=row.id;
                if(typeof quest!="string" || typeof objective!="string" || quest.length<=6 || quest.length>1030 || objective.length<=8 || objective.length>1032 ||
                    quest.indexOf("quest:")!==0 || objective.indexOf("journal:")!==0)return;
                var key:String=quest.length+":"+quest+objective;
                if(seen[key]===true)return;
                seen[key]=true;pairs.push({questId:quest,id:objective});
            }
            var current:Object=wmAdapter.getView().known;
            if(!wjUsable() || current.fresh!==true || current.requestId!==request || current.context!==context || generation!==qaGeneration)return;
            qaPairs=pairs;qaRequest=request;qaContext=context;
        }
        private function qaIndex():int
        {
            if(!wjUsable() || wmTab!="known" || wpDetails || rsActive || coActive || piPreview!=null || wmQueued!=null || wmPendingCommand!=null || wmMove!=null)return -1;
            var view:Object=wmAdapter.getView().known;
            if(view.fresh!==true || view.requestId!==qaRequest || view.context!==qaContext)return -1;
            for(var i:int=0;i<qaPairs.length;i++)
                for(var j:int=0;j<wpData.length;j++)
                    if(wpData[j].questId===qaPairs[i].questId && wpData[j].id===qaPairs[i].id && wmAdapter.insertionSuggestion(qaPairs[i].questId,qaPairs[i].id)!=null)return j;
            return -1;
        }
        private function qaReview():Boolean
        {
            var index:int=qaIndex();if(index<0)return false;
            wpIndex=index;wmKnownIndex=index;
            wmKnownQuest=wpData[index].questId;wmKnownId=wpData[index].id;
            // Reviewing chooses a candidate. piStart only opens the existing
            // position preview; the player still confirms the actual insertion.
            var opened:Boolean=piStart();wjRenderWanted=true;return opened;
        }
        private function qaDraw():void
        {
            if(qaButton==null){qaButton=ndMakeAction(wmActions,"acquisitionReview");qaButton.addEventListener(MouseEvent.CLICK,qaClick,false,0,true);}
            qaButton.visible=wpOpen && !wpDetails && qaIndex()>=0;
            if(piPreview==null)
            {
                ndLayoutActions([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton,piButton,qaButton],wmActions);
                wmActions.visible=wmActions.visible || qaButton.visible;
            }
        }
        private function qaInfo(info:String):String
        {
            if(qaIndex()<0)return info;
            return wmEscape(wpText("acquisitionNotice"))+"<br><br>"+info;
        }
        private function qaClick(event:Event):void {event.stopImmediatePropagation();qaReview();}
