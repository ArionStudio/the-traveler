        // Accept only metadata accompanying a successfully accepted visible detail.
        // Native claim/knowledge projection must precede this transport boundary.
        private var scSources:Array=[];
        private var scStamp:Object=null;
        private var scView:Object=null;
        private var scSerial:int=0;
        private var scButton:MovieClip;
        private var scHeld:Object={};
        private function scReset():void
        {scSerial++;scSources=[];scStamp=null;scView=null;if(scButton!=null)scButton.visible=false;}
        private function scText(value:Object,limit:int):Boolean
        {return typeof value=="string" && value.length>0 && value.length<=limit && !/[\x00-\x1f\x7f]/.test(String(value));}
        private function scAccept(envelope:Object):void
        {
            scReset();var serial:int=scSerial;var stamp:Object=cfCapture();
            if(stamp==null || !wpDetails || envelope==null || envelope.success!==true || envelope.requestId!==wjDetailRequest || envelope.context!==wjDetailContext || envelope.questId!==stamp.questId || envelope.id!==stamp.id)return;
            var claims:Object=envelope.visibleClaimIds;var rows:Object=envelope.claimSources;
            if(!(claims is Array) || claims.length<1 || claims.length>16 || !(rows is Array) || rows.length<1 || rows.length>4)return;
            var visible:Object={};var copied:Array=[];var seen:Object={};var count:int=rows.length;var claimCount:int=claims.length;
            for(var i:int=0;i<claimCount;i++)
            {var claim:Object=claims[i];if(!scText(claim,96) || visible["$"+claim]===true)return;visible["$"+claim]=true;}
            for(var j:int=0;j<count;j++)
            {
                var row:Object=rows[j];if(row==null || row is Array)return;
                var id:Object=row.claimId;var title:Object=row.title;var url:Object=row.canonicalHttps;
                var kind:Object=row.sourceKind;var verification:Object=row.verificationState;var checked:Object=row.checkedAtUtc;var coverage:Object=row.coverage;
                if(!scText(id,96) || visible["$"+id]!==true || !scText(title,180) || !scText(url,512) || !/^https:\/\/(witcher\.fandom\.com|cdprojektred\.atlassian\.net)\/[A-Za-z0-9_~!$&'()*+,;=:@%\/.?-]+$/.test(String(url)) || /%(?![0-9A-Fa-f]{2})/.test(String(url)))return;
                if(kind!=="community-wiki" && kind!=="official-documentation")return;
                if(kind=="community-wiki" && String(url).indexOf("https://witcher.fandom.com/")!=0 || kind=="official-documentation" && String(url).indexOf("https://cdprojektred.atlassian.net/")!=0)return;
                if(["source-conflict","native-verification-needed","catalogue-conflict","catalogue-aligned-static","coverage-gap"].indexOf(verification)<0 || !scText(checked,40) || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|\+00:00)$/.test(String(checked)) || !scText(coverage,240))return;
                var key:String="$"+id+"|"+url;if(seen[key]===true)return;seen[key]=true;
                copied.push({claimId:id,title:title,canonicalHttps:url,sourceKind:kind,verificationState:verification,checkedAtUtc:checked,coverage:coverage});
            }
            if(rows.length!=count || claims.length!=claimCount || !cfCurrent(stamp) || !wpDetails || scSerial!==serial)return;
            var current:Object=wjBrowser.getView();
            if(current.detailsPhase!=="ready" || current.details==null || current.details.questId!==stamp.questId || current.details.id!==stamp.id || !cfCurrent(stamp) || scSerial!==serial)return;
            scSources=copied;scStamp=stamp;
        }
        private function scAvailable():Boolean
        {var serial:int=scSerial;var stamp:Object=scStamp;var sources:Array=scSources;return wpDetails && sources.length>0 && stamp!=null && !rsActive && !coActive && wmMove==null && wmQueued==null && wmPendingCommand==null && cfCurrent(stamp) && serial===scSerial && stamp===scStamp && sources===scSources;}
        private function scOpen(controller:Boolean=false):Boolean
        {
            if(scView!=null || !scAvailable())return false;
            var stamp:Object=scStamp;var sources:Array=scSources;var serial:int=scSerial;
            var scroll:int=(wpInfo["tfObjective"] as TextField).scrollV;
            if(scSerial!==serial || scStamp!==stamp || scSources!==sources || !scAvailable())return false;
            scView={stamp:stamp,sources:sources,scroll:scroll,controller:controller};
            var opened:Object=scView;cfReset(false);wpDraw();if(scView!==opened || scSerial!==serial || !scAvailable())return false;(wpInfo["tfObjective"] as TextField).scrollV=1;return true;
        }
        private function scBack():Boolean
        {
            var view:Object=scView;var serial:int=scSerial;if(view==null)return false;
            var valid:Boolean=scAvailable() && view.stamp===scStamp && view.sources===scSources;
            if(scView!==view || scSerial!==serial)return true;
            scView=null;
            if(!valid){scReset();wjRenderWanted=true;return true;}
            wpDraw();
            if(!scAvailable() || scStamp!==view.stamp || scView!=null)return true;
            (wpInfo["tfObjective"] as TextField).scrollV=view.scroll;
            if(view.controller){cfZone="actions";cfAction="source";cfStamp=cfCapture();cfDraw();}
            return true;
        }
        private function scInfo(original:String):String
        {
            var view:Object=scView;var serial:int=scSerial;if(view==null)return original;
            var valid:Boolean=scAvailable() && view.stamp===scStamp && view.sources===scSources;
            if(scView!==view || scSerial!==serial)return original;
            if(!valid){scReset();return original;}
            var result:String=wmEscape(wpText("citationTitle"));
            for(var i:int=0;i<view.sources.length;i++)
            {
                var row:Object=view.sources[i];
                result+="<br><br>"+wmEscape(row.title)+"<br>"+wmEscape(row.canonicalHttps)+"<br>"+wmEscape(wpText(row.sourceKind=="community-wiki"?"citationCommunity":"citationOfficial"));
                result+="<br>"+wmEscape(wpText("citationStatus_"+row.verificationState))+"<br>"+wmEscape(wpText("citationChecked"))+" "+wmEscape(row.checkedAtUtc);
                result+="<br>"+wmEscape(row.coverage);
            }
            return result+"<br><br>"+wmEscape(wpText("citationExternalSpoilers"));
        }
        private function scDraw():void
        {
            if(!wpPanel || !wpOpen)return;
            var serial:int=scSerial;var view:Object=scView;var available:Boolean=scAvailable();
            if(serial!==scSerial || view!==scView)return;
            if(scButton==null && available){scButton=ndMakeAction(wmActions,"citationSource");scButton.addEventListener(MouseEvent.CLICK,scClick,false,0,true);}
            if(scButton==null)return;scButton.visible=available;
            if(!available){if(scView!=null)scReset();return;}
            ndSetAction(scButton,scView!=null?"citationBack":"citationSource");
            var buttons:Array=[ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton,rcRefreshButton,rcExpandButton];
            if(scView!=null)for(var i:int=0;i<buttons.length;i++)if(buttons[i]!=null)buttons[i].visible=false;
            buttons.push(scButton);ndLayoutActions(buttons,wmActions);
            wmActions.y=wpFooter.y+wpFooter["mcBackground"].height+6;wmActions.visible=true;
        }
        private function scClick(event:Event):void
        {event.stopImmediatePropagation();if(scView!=null)scBack();else scOpen(false);}
        private function scHandleInput(event:InputEvent):Boolean
        {
            var d:InputDetails=event.details;var key:String="$"+d.code;var up:Boolean=d.value==InputValue.KEY_UP;var down:Boolean=d.value==InputValue.KEY_DOWN;
            if(scHeld[key]===true){if(up)delete scHeld[key];event.handled=true;event.stopImmediatePropagation();return true;}
            if(scView==null)return false;
            var view:Object=scView;var serial:int=scSerial;var available:Boolean=scAvailable();
            if(scView!==view || scSerial!==serial){event.handled=true;event.stopImmediatePropagation();return true;}
            if(!available){scReset();return false;}
            var back:Boolean=d.code==KeyCode.ESCAPE || d.code==KeyCode.PAD_B_CIRCLE;
            var previous:Boolean=d.code==KeyCode.UP || d.code==KeyCode.PAD_DIGIT_UP;
            var next:Boolean=d.code==KeyCode.DOWN || d.code==KeyCode.PAD_DIGIT_DOWN;
            var confirm:Boolean=d.code==KeyCode.ENTER || d.code==KeyCode.PAD_A_CROSS;
            if(!back && !previous && !next && !confirm)return false;
            if(down){scHeld[key]=true;if(back || confirm)scBack();else dsScroll(previous?-1:1);}
            event.handled=true;event.stopImmediatePropagation();return true;
        }
