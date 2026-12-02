const assert=require('node:assert/strict');class TopBarNewGlossary{};const parentHandleInput=()=>{};const InputValue={KEY_UP:'up',KEY_DOWN:'down',KEY_HOLD:'hold'};const NavigationCode={UP:'up',DOWN:'down',LEFT:'left',RIGHT:'right',GAMEPAD_L1:'L1',GAMEPAD_R1:'R1'};const EInputDeviceType={IDT_Switch2_Mouser:8};const InputManager={getInstance:()=>({gamepadType:3})};const CommonUtils={convertWASDCodeToNavEquivalent:()=>{}};const KeyCode={NUMBER_1:49,NUMPAD_1:97,PAGE_DOWN:34,NUMBER_3:51,NUMPAD_3:99,PAGE_UP:33};const handler=function(event){with(this){
			parentHandleInput(event);

			if(this instanceof TopBarNewGlossary) //Hack so this is skipped but core behaviour is kept
				return;

			//trace("GFX <MenuHub> handleInput ", event.handled, event.details.navEquivalent, navigationEnabled);

			if (event.handled || !navigationEnabled)
			{
				return;
			}
			
			var inputDetails = event.details;
			CommonUtils.convertWASDCodeToNavEquivalent(inputDetails);
			
			if (inputDetails.navEquivalent == NavigationCode.UP || inputDetails.navEquivalent == NavigationCode.DOWN || inputDetails.navEquivalent == NavigationCode.LEFT || inputDetails.navEquivalent == NavigationCode.RIGHT)
			{
				_lastMoveWasMouse = false;
			}

			if (!event.handled)
			{
				var isKeyUp = inputDetails.value == InputValue.KEY_UP;
				var isKeyDown = inputDetails.value == InputValue.KEY_DOWN;
				var isKeyHold = inputDetails.value == InputValue.KEY_HOLD;
				
				var allowInput = true;
				var parentMenu = this.parent && this.parent.parent? this.parent.parent:null;
				if (parentMenu)
				{
					allowInput = isKeyDown || !parentMenu.isInputValidationEnabled() || ( parentMenu.isNavEquivalentValid(inputDetails.navEquivalent) || parentMenu.isKeyCodeValid(inputDetails.code) ) ;
				}
				
				// WASD support

				var isSwitch2Mouser = InputManager.getInstance().gamepadType == EInputDeviceType.IDT_Switch2_Mouser;

				switch (inputDetails.navEquivalent)
				{
					case NavigationCode.GAMEPAD_L1:
						if (allowInput && isKeyUp && !isSwitch2Mouser)
						{
							selectPrevTabItem();
						}
					break;
					case NavigationCode.GAMEPAD_R1:
						if (allowInput && isKeyUp && !isSwitch2Mouser)
						{
							selectNextTabItem();
						}
					break;
					default:
						if (allowInput && isKeyUp && rblbenabled)
						{
							if (inputDetails.code == KeyCode.NUMBER_1 || inputDetails.code == KeyCode.NUMPAD_1 || inputDetails.code == KeyCode.PAGE_DOWN)
							{
								selectPrevTabItem();
							}
							else if (inputDetails.code == KeyCode.NUMBER_3 || inputDetails.code == KeyCode.NUMPAD_3 || inputDetails.code == KeyCode.PAGE_UP)
							{
								selectNextTabItem();
							}
						}
					break;
				}
			}
		}};let tests=0;function run(code,nav,value,wanted,options={}){const calls=[];const c={navigationEnabled:true,rblbenabled:true,parent:null,selectNextTabItem(){calls.push('next')},selectPrevTabItem(){calls.push('previous')},...options};handler.call(c,{handled:false,details:{code,navEquivalent:nav,value}});assert.deepEqual(calls,wanted);tests++;}
run(33,'none','up',['next']);run(34,'none','up',['previous']);run(49,'none','up',['previous']);run(51,'none','up',['next']);run(0,'L1','up',['previous']);run(0,'R1','up',['next']);run(33,'none','down',[]);run(33,'none','hold',[]);run(33,'none','up',[],{navigationEnabled:false});run(33,'none','up',[],{rblbenabled:false});console.log(JSON.stringify({actualStockHandlerCases:tests,passed:true,nativeExecution:false}));