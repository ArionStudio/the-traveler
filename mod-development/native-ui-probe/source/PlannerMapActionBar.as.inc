		private function updateQTButtons() : void // shared native action bar
		{
			mcQTButtons.btnChangeObj.updateDataFromStage();
			mcQTButtons.btnChangeQuest.updateDataFromStage();
            var gap:Number = 10;
            var plannerWidth:Number = wpEntry && wpEntry.visible ? wpEntry.getViewWidth()*wpEntry.scaleX : 0;
            var objectiveWidth:Number = mcQTButtons.btnChangeObj.getViewWidth();
            var questWidth:Number = mcQTButtons.btnChangeQuest.getViewWidth();
            var plannerSlot:Number = plannerWidth>0 ? plannerWidth+gap : 0;
            var backgroundWidth:Number = questWidth+gap+objectiveWidth+plannerSlot+40;
            var difference:Number = backgroundWidth-mcQTButtons.mcBackground.width;
            mcQTButtons.mcBackground.x -= difference;
            mcQTButtons.mcBackground.width = backgroundWidth;
            if(wpEntry) wpEntry.x = -plannerWidth;
            mcQTButtons.btnChangeObj.x = -plannerSlot-objectiveWidth;
            mcQTButtons.btnChangeQuest.x = mcQTButtons.btnChangeObj.x-gap-questWidth;
		}
		
