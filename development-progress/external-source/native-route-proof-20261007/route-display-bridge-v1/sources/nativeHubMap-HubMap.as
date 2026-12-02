package red.game.witcher3.menus.worldmap
{
   import com.gskinner.motion.GTween;
   import com.gskinner.motion.GTweener;
   import com.gskinner.motion.easing.Sine;
   import flash.display.MovieClip;
   import flash.display.Sprite;
   import flash.events.Event;
   import flash.events.GestureEvent;
   import flash.events.TimerEvent;
   import flash.events.TransformGestureEvent;
   import flash.filters.BitmapFilterQuality;
   import flash.filters.GlowFilter;
   import flash.geom.Point;
   import flash.utils.Dictionary;
   import flash.utils.Timer;
   import flash.utils.getDefinitionByName;
   import flash.utils.getTimer;
   import red.core.constants.KeyCode;
   import red.core.data.InputAxisData;
   import red.core.events.GameEvent;
   import red.core.utils.InputUtils;
   import red.game.witcher3.constants.EInputDeviceType;
   import red.game.witcher3.data.StaticMapPinData;
   import red.game.witcher3.events.MapContextEvent;
   import red.game.witcher3.managers.InputFeedbackManager;
   import red.game.witcher3.managers.InputManager;
   import red.game.witcher3.menus.worldmap.data.CategoryPinData;
   import red.game.witcher3.utils.CommonUtils;
   import red.game.witcher3.utils.Math2;
   import scaleform.clik.constants.InputValue;
   import scaleform.clik.core.UIComponent;
   import scaleform.clik.events.InputEvent;
   import scaleform.clik.interfaces.IListItemRenderer;
   import scaleform.clik.ui.InputDetails;
   import scaleform.gfx.MouseEventEx;
   
   public class HubMap extends BaseMap
   {
      
      private static const FORSAGE_FACTOR:Number = 1;
      
      private static const FORSAGE_TRIGGERING_LIMIT:Number = 0.9;
      
      private static const SCROLL_SNAP_SPEED:* = 26;
      
      private static const SCROLL_COEF_MAX:* = 20;
      
      private static const SCROLL_COEF_MIN:* = 15;
      
      private static const SCROLL_COEF_ACCELERATION:Number = 1;
      
      private static const ACCELERATION_INTERVAL:Number = 150;
      
      private static const SNAP_DISTANCE:Number = 15;
      
      private static const SNAP_DISTANCE_SQUARED:Number = SNAP_DISTANCE * SNAP_DISTANCE;
      
      private static const SNAP_FREE_LIMIT:Number = 16;
      
      private static const INITIAL_INTERVAL:* = 20;
      
      private static const SHOW_INTERVAL:* = 200;
      
      private static const UPDATE_HUB_TEXTURES_INTERVAL:* = 1000;
      
      private static const FADING_GRADIENT_DURATION:* = 0.33;
      
      private static const FADING_TEXTURES_DURATION:* = 0.66;
      
      private static const MAX_PROCESSED_PIN_COUNT:* = 30;
      
      private static const POINT_0_0:Point = new Point(0,0);
      
      private static const KEYBOARD_SCROLL_SPEED:int = 15;
      
      protected static const HOLD_TIME:Number = 0.5;
      
      protected static const HOLD_MOVE_MAX_DIST:Number = 15;
      
      protected static const HOLD_ANIM_STEPS_COUNT:Number = 60;
      
      private static const DOUBLE_TAP_WAIT_TIME_MS:Number = 250;
      
      private const USER_MAP_PIN_PANEL_DELAY:int = 300;
      
      public var mcHubMapCrosshair:MapCrosshair;
      
      public var mcHubMapPinContainer:HubMapPinContainer;
      
      public var mcHubMapZoomContainer:HubMapZoomContainer;
      
      public var mcHubMapPreview:HubMapPreview;
      
      public var mcHubMapPreviewAnchor:MovieClip;
      
      public var m_playerWorldPosX:Number = -1;
      
      public var m_playerWorldPosY:Number = -1;
      
      public var m_questTrackerInNormalState:Boolean = true;
      
      internal var _prevTimeOfPressedX:int = 0;
      
      private var _stagePositionForUserPin:Point;
      
      private var _userPinTimer:Timer;
      
      private var _accelerationTimer:Timer;
      
      private var filterEndTimer:Timer;
      
      private var _bufPosX:Number = 0;
      
      private var _bufPosY:Number = 0;
      
      private var _snapTween1:GTween;
      
      private var _snapTween2:GTween;
      
      public var showGotoWorldHint:Function;
      
      public var showGotoPlayerPin:Function;
      
      public var showGotoQuestPin:Function;
      
      public var enableUserPinPanel:Function;
      
      public var funcClearCategoryPanel:Function;
      
      public var funcInitializeCategoryPanel:Function;
      
      public var funcUpdateCategoryPanel:Function;
      
      public var funcEnableCategoryPanel:Function;
      
      public var funcAddPinToCategoryPanel:Function;
      
      public var funcEnableQuestTracker:Function;
      
      private var _mapPinClass:Class = getDefinitionByName("StaticMapPinBase") as Class;
      
      private var _staticMapPins:Vector.<StaticMapPinDescribed> = new Vector.<StaticMapPinDescribed>();
      
      private var _selectedMapPinIndex:int = -1;
      
      private var _playerPinIdx:int = -1;
      
      private var _questMapPinIndices:Vector.<int> = new Vector.<int>();
      
      private var _lonelyFastTravelPinIdx:int = -1;
      
      private var _fastTravelPinExist:Boolean = false;
      
      private var _initialPlayerPinIdx:int = -1;
      
      private var _initialLonelyFastTravelPinIdx:int = -1;
      
      private var _initialFastTravelPinExist:Boolean = false;
      
      private var _mapPinDataArray:Array;
      
      private var _mapPinDataIndex:int;
      
      private var _closestPinIndex:int = -1;
      
      private var _scrollCoef:Number = 0;
      
      private var _textureSize:int = 0;
      
      private var _mapSize:int = 0;
      
      private var _tileCount:int = 0;
      
      private var _speedTimer:Timer;
      
      private var _inScroll:Boolean;
      
      private var _applyAcceleration:Boolean;
      
      private var _ignoreSnapping:Boolean = false;
      
      private var _selectedPinAvatar:StaticMapPinDescribed = null;
      
      private var _initialTimer:Timer;
      
      private var _showMapTimer:Timer;
      
      private var _updateTexturesTimer:Timer;
      
      private var _scrollAndZoomTimer:Timer;
      
      private var _fastTravelMode:Boolean;
      
      private var _minZoom:Number;
      
      private var _maxZoom:Number;
      
      private var _zoomBoundaries:Vector.<ZoomBoundary>;
      
      private var _unlimitedZoom:Boolean = false;
      
      private var _manualLod:Boolean = false;
      
      private var _defaultX:Number = -1;
      
      private var _defaultY:Number = -1;
      
      private var _menuAnimCompleted:Boolean = false;
      
      private var _fadingInCompleted:Boolean = false;
      
      private var _worldLeftBottom:Point = new Point();
      
      private var _worldRightTop:Point = new Point();
      
      private var _currentAreaId:int = -1;
      
      private var _userPinTouchPoint:Point = null;
      
      protected var holdingMouseOnPin:Boolean;
      
      protected var holdMousePos:Point;
      
      protected var holdProgress:Number = 0;
      
      protected var holdAnimation:Sprite;
      
      protected var holdAnimationMask:Sprite;
      
      private var _tapOrDoubleTapTimer:Timer = null;
      
      private var _lastPanTs:int = -1;
      
      internal var _mapVisMinX:int;
      
      internal var _mapVisMaxX:int;
      
      internal var _mapVisMinY:int;
      
      internal var _mapVisMaxY:int;
      
      private var _gamepadZoomValue:Number = 0;
      
      private var _gamepadScrollX:Number = 0;
      
      private var _gamepadScrollY:Number = 0;
      
      private var _keyboardZoomIn:Boolean = false;
      
      private var _keyboardZoomOut:Boolean = false;
      
      private var _keyboardScrollLeft:Boolean = false;
      
      private var _keyboardScrollRight:Boolean = false;
      
      private var _keyboardScrollUp:Boolean = false;
      
      private var _keyboardScrollDown:Boolean = false;
      
      private var _isZooming:Boolean = false;
      
      private var _isScrolling:Boolean = false;
      
      private var _animationTween:GTween;
      
      public function HubMap()
      {
         super();
         _defaultScale = 1;
         this._speedTimer = new Timer(ACCELERATION_INTERVAL,0);
         this._speedTimer.addEventListener(TimerEvent.TIMER,this.handleSpeedTimer,false,0,true);
         this._speedTimer.start();
         this._scrollAndZoomTimer = new Timer(17);
         this._scrollAndZoomTimer.addEventListener(TimerEvent.TIMER,this.handleScrollAndZoomTimer,false,0,true);
         this._scrollAndZoomTimer.start();
      }
      
      override protected function showMap(animTween:Boolean = true) : void
      {
         super.showMap(animTween);
         this.mcHubMapCrosshair.hideLabel(true);
      }
      
      override protected function hideMap(animTween:Boolean = true) : void
      {
         super.hideMap(animTween);
         this.mcHubMapCrosshair.hideLabel(true);
      }
      
      override protected function handleShowAnim(curTween:GTween = null) : void
      {
         super.handleShowAnim(curTween);
         setActualScale(1,1);
         this.mcHubMapZoomContainer.setActualScale(this._maxZoom,this._maxZoom);
      }
      
      override public function Enable(value:Boolean, force:Boolean = false) : *
      {
         this.cleanup(value);
         if(_enabled == value)
         {
            if(!force)
            {
               return;
            }
         }
         _enabled = value;
         if(_enabled)
         {
            this.showMap(false);
            this.updateMapSwitchHint();
            this.ResetKeyboardInput();
            this.StartInitialTimer();
         }
         else
         {
            this.StopUpdateTexturesTimer();
            this.StopInitialTimer();
            this.StopShowTimer();
            this.hideMap(false);
            this.mcHubMapCrosshair.hideLabel(true);
            this.mcHubMapCrosshair.capturedState = false;
            this.ClearPins();
            this.mcHubMapZoomContainer.mcHubMapContainer.mcLodContainer.alpha = 0;
            this.mcHubMapZoomContainer.mcHubMapContainer.mcGradientContainer.alpha = 0;
            this.mcHubMapPinContainer.alpha = 0;
            if(this.funcEnableCategoryPanel != null)
            {
               this.funcEnableCategoryPanel(false);
            }
            if(this.funcEnableQuestTracker != null)
            {
               this.funcEnableQuestTracker(false);
            }
         }
      }
      
      override public function handleInput(event:InputEvent) : void
      {
         var axisData:InputAxisData = null;
         var magnitude:Number = NaN;
         var magnitudeSquared:Number = NaN;
         var scrollValue:Number = NaN;
         var IGNORE_SNAPPING_DELAY:* = new Namespace("");
         if(event.handled || !IsEnabled())
         {
            return;
         }
         if(!this.CanProcessInput())
         {
            return;
         }
         var details:InputDetails = event.details;
         var keyDown:Boolean = details.value == InputValue.KEY_DOWN;
         var keyUp:Boolean = details.value == InputValue.KEY_UP;
         var keyPress:Boolean = details.value == InputValue.KEY_DOWN || details.value == InputValue.KEY_HOLD;
         var isSwitchPlatform:Boolean = InputManager.getInstance().isSwitchPlatform();
         var isSwitch2Mouser:Boolean = InputManager.getInstance().gamepadType == EInputDeviceType.IDT_Switch2_Mouser;
         switch(details.code)
         {
            case KeyCode.Z:
               if(keyDown)
               {
                  if(this.mcHubMapPreview.CanBeToggled())
                  {
                     this.mcHubMapPreview.Toggle();
                  }
               }
               break;
            case KeyCode.Z:
            case KeyCode.EQUAL:
            case KeyCode.NUMPAD_ADD:
               if(!this.isAnimationRunning())
               {
                  if(keyPress)
                  {
                     this._keyboardZoomIn = true;
                  }
                  else if(keyUp)
                  {
                     this._keyboardZoomIn = false;
                  }
               }
               break;
            case KeyCode.C:
            case KeyCode.MINUS:
            case KeyCode.NUMPAD_SUBTRACT:
               if(!this.isAnimationRunning())
               {
                  if(keyPress)
                  {
                     this._keyboardZoomOut = true;
                  }
                  else if(keyUp)
                  {
                     this._keyboardZoomOut = false;
                  }
               }
               break;
            case KeyCode.W:
               if(!this.isAnimationRunning())
               {
                  if(keyPress)
                  {
                     this._keyboardScrollUp = true;
                  }
                  else if(keyUp)
                  {
                     this._keyboardScrollUp = false;
                  }
                  event.handled = true;
               }
               break;
            case KeyCode.S:
               if(!this.isAnimationRunning())
               {
                  if(keyPress)
                  {
                     this._keyboardScrollDown = true;
                  }
                  else if(keyUp)
                  {
                     this._keyboardScrollDown = false;
                  }
                  event.handled = true;
               }
               break;
            case KeyCode.A:
               if(!this.isAnimationRunning())
               {
                  if(keyPress)
                  {
                     this._keyboardScrollLeft = true;
                  }
                  else if(keyUp)
                  {
                     this._keyboardScrollLeft = false;
                  }
                  event.handled = true;
               }
               break;
            case KeyCode.D:
               if(!this.isAnimationRunning())
               {
                  if(keyPress)
                  {
                     this._keyboardScrollRight = true;
                  }
                  else if(keyUp)
                  {
                     this._keyboardScrollRight = false;
                  }
                  event.handled = true;
               }
               break;
            case KeyCode.E:
            case KeyCode.ENTER:
            case KeyCode.PAD_A_CROSS:
               if(keyUp && this.m_questTrackerInNormalState)
               {
                  this.UseSelectedPin();
                  event.handled = true;
               }
               break;
            case KeyCode.Q:
            case KeyCode.PAD_X_SQUARE:
            case KeyCode.PAD_Y_TRIANGLE:
               if((details.code == KeyCode.Q || isSwitchPlatform && !isSwitch2Mouser && details.code == KeyCode.PAD_Y_TRIANGLE || !isSwitchPlatform && details.code == KeyCode.PAD_X_SQUARE) && this.m_questTrackerInNormalState)
               {
                  if(keyDown)
                  {
                     this.startSettingUserPin(localToGlobal(new Point(this.mcHubMapCrosshair.x,this.mcHubMapCrosshair.y)));
                     event.handled = true;
                  }
                  else if(keyUp)
                  {
                     this.finishSettingUserPin();
                     event.handled = true;
                  }
               }
               break;
            case KeyCode.PAD_LEFT_TRIGGER:
            case KeyCode.PAD_RIGHT_TRIGGER:
               if(this._manualLod)
               {
                  if(keyDown)
                  {
                     if(details.code == KeyCode.PAD_RIGHT_TRIGGER)
                     {
                        this.mcHubMapZoomContainer.mcHubMapContainer.IncreaseLod();
                     }
                     else if(details.code == KeyCode.PAD_LEFT_TRIGGER)
                     {
                        this.mcHubMapZoomContainer.mcHubMapContainer.DecreaseLod();
                     }
                  }
                  event.handled = true;
               }
               break;
            case KeyCode.PAD_LEFT_THUMB:
            case KeyCode.TAB:
               if(keyUp && !this.isAnimationRunning() && this.m_questTrackerInNormalState)
               {
                  this.CenterBetweenQuestAndPlayer();
                  event.handled = true;
               }
               break;
            case KeyCode.PAD_LEFT_STICK_AXIS:
               if(!this.isAnimationRunning())
               {
                  axisData = InputAxisData(details.value);
                  magnitude = InputUtils.getMagnitude(axisData.xvalue,axisData.yvalue);
                  magnitudeSquared = magnitude * magnitude;
                  if(magnitude > FORSAGE_TRIGGERING_LIMIT)
                  {
                     scrollValue = this._scrollCoef * magnitudeSquared * FORSAGE_FACTOR;
                     this._applyAcceleration = true;
                     IGNORE_SNAPPING_DELAY = 150;
                     if(!this._accelerationTimer && !this._ignoreSnapping)
                     {
                        this._accelerationTimer = new Timer(IGNORE_SNAPPING_DELAY);
                        this._accelerationTimer.addEventListener(TimerEvent.TIMER,this.handleAccelerationTimer,false,0,true);
                        this._accelerationTimer.start();
                     }
                  }
                  else
                  {
                     scrollValue = this._scrollCoef * magnitudeSquared;
                     this._applyAcceleration = false;
                     this._ignoreSnapping = false;
                     if(this._accelerationTimer)
                     {
                        this._accelerationTimer.stop();
                        this._accelerationTimer.removeEventListener(TimerEvent.TIMER,this.handleAccelerationTimer);
                        this._accelerationTimer = null;
                     }
                  }
                  this._gamepadScrollX = -scrollValue * axisData.xvalue;
                  this._gamepadScrollY = scrollValue * axisData.yvalue;
                  event.handled = true;
               }
               break;
            case KeyCode.PAD_RIGHT_STICK_AXIS:
               if(!this.isAnimationRunning())
               {
                  axisData = details.value as InputAxisData;
                  if(axisData)
                  {
                     if(Math.abs(axisData.yvalue) > 0.8)
                     {
                        this._gamepadZoomValue = axisData.yvalue;
                     }
                  }
               }
               break;
            default:
               return;
         }
      }
      
      private function startSettingUserPin(globalPos:Point) : *
      {
         this._stagePositionForUserPin = globalPos;
         if(!this._snapTween1)
         {
            this._prevTimeOfPressedX = getTimer();
            this.startUserPinTimer();
         }
      }
      
      private function continueSettingUserPin() : Boolean
      {
         var currTimeOfPressedX:int = 0;
         var deltaT:int = 0;
         if(this._prevTimeOfPressedX > 0)
         {
            currTimeOfPressedX = getTimer();
            deltaT = currTimeOfPressedX - this._prevTimeOfPressedX;
            if(deltaT > this.USER_MAP_PIN_PANEL_DELAY)
            {
               this.enableUserPinPanel(true,this._stagePositionForUserPin);
               this._prevTimeOfPressedX = 0;
               return true;
            }
         }
         return false;
      }
      
      private function finishSettingUserPin(forceUserPinPanel:Boolean = false) : *
      {
         var currTimeOfPressedX:int = 0;
         var deltaT:int = 0;
         if(this._prevTimeOfPressedX > 0)
         {
            currTimeOfPressedX = getTimer();
            deltaT = currTimeOfPressedX - this._prevTimeOfPressedX;
            if(deltaT > this.USER_MAP_PIN_PANEL_DELAY || forceUserPinPanel)
            {
               this.enableUserPinPanel(true,this._stagePositionForUserPin);
            }
            else
            {
               this.setUserMapPin(0,false);
            }
            this._prevTimeOfPressedX = 0;
            this.stopUserPinTimer();
         }
      }
      
      private function startUserPinTimer() : *
      {
         this.stopUserPinTimer();
         this._userPinTimer = new Timer(101);
         this._userPinTimer.addEventListener(TimerEvent.TIMER,this.handleUserPinTimer,false,0,true);
         this._userPinTimer.start();
      }
      
      private function stopUserPinTimer() : *
      {
         if(this._userPinTimer)
         {
            this._userPinTimer.stop();
            this._userPinTimer.removeEventListener(TimerEvent.TIMER,this.handleUserPinTimer);
            this._userPinTimer = null;
         }
      }
      
      private function handleUserPinTimer(e:TimerEvent) : void
      {
         if(this.continueSettingUserPin())
         {
            this.stopUserPinTimer();
         }
      }
      
      private function handleAccelerationTimer(e:TimerEvent) : void
      {
         this._ignoreSnapping = true;
         this._accelerationTimer.stop();
         this._accelerationTimer.removeEventListener(TimerEvent.TIMER,this.handleAccelerationTimer);
         this._accelerationTimer = null;
      }
      
      private function handleFilterEndTimer(e:TimerEvent) : void
      {
         this._ignoreSnapping = false;
         this.filterEndTimer.stop();
         this.filterEndTimer = null;
      }
      
      override protected function configUI() : void
      {
         super.configUI();
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"worldmap.global.pins.static",[this.setPins]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"worldmap.global.pins.static.update",[this.updatePins]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"worldmap.global.pins.dynamic",[this.setDynamicPins]));
         this._scrollCoef = SCROLL_COEF_MIN;
         this.mcHubMapZoomContainer.mcHubMapContainer.mcLodContainer.alpha = 0;
         this.mcHubMapZoomContainer.mcHubMapContainer.mcGradientContainer.alpha = 0;
         this.mcHubMapPinContainer.alpha = 0;
      }
      
      public function setCurrentAreaId(areaId:int) : *
      {
         this._currentAreaId = areaId;
      }
      
      private function ResetKeyboardInput() : *
      {
         this._keyboardZoomIn = this._keyboardZoomOut = false;
         this._keyboardScrollUp = this._keyboardScrollDown = this._keyboardScrollLeft = this._keyboardScrollRight = false;
         this._gamepadZoomValue = 0;
         this._gamepadScrollX = this._gamepadScrollY = 0;
      }
      
      override public function CanProcessInput() : Boolean
      {
         if(Boolean(this._initialTimer) || Boolean(this._showMapTimer) || !this._fadingInCompleted)
         {
            return false;
         }
         return true;
      }
      
      override public function OnControllerChanged(isGamepad:Boolean, isMouse:Boolean) : *
      {
         super.OnControllerChanged(isGamepad,isMouse);
         this.mcHubMapCrosshair.visible = !isMouse;
         if(!isMouse)
         {
            this.mcHubMapCrosshair.x = 0;
            this.mcHubMapCrosshair.y = 0;
         }
         this.updateMapSwitchHint();
      }
      
      private function StartAnimOnSelectedPin(globalMousePos:Point) : void
      {
         var pin:StaticMapPinDescribed = null;
         var indicatorClass:Class = null;
         this.holdingMouseOnPin = true;
         this.holdMousePos = new Point(globalMousePos.x,globalMousePos.y);
         GTweener.removeTweens(this);
         this.holdProgress = 0;
         if(this._selectedMapPinIndex > -1 && this.m_questTrackerInNormalState)
         {
            pin = this._staticMapPins[this._selectedMapPinIndex];
            if(pin)
            {
               indicatorClass = getDefinitionByName("MapPin_HoldIndicator") as Class;
               this.holdAnimation = new indicatorClass() as Sprite;
               this.holdAnimation.visible = false;
               pin.addChild(this.holdAnimation);
               this.SpawnHoldAnimationMask();
               this.UpdateHoldAnimation();
            }
         }
         GTweener.to(this,HOLD_TIME,{"holdProgress":1},{
            "onChange":this.OnHoldAnimUpdate,
            "onComplete":this.OnHoldAnimEnded
         });
         this.holdAnimation.visible = true;
      }
      
      private function StopAnimOnSelectedPin() : void
      {
         this.holdingMouseOnPin = false;
         if(this.holdAnimation)
         {
            this.holdAnimation.visible = false;
            GTweener.removeTweens(this);
            this.holdAnimation.parent.removeChild(this.holdAnimation);
            this.holdAnimationMask.parent.removeChild(this.holdAnimation);
            this.holdAnimation = null;
            this.holdAnimationMask = null;
         }
      }
      
      private function SpawnHoldAnimationMask() : void
      {
         if(this.holdAnimationMask == null)
         {
            this.holdAnimationMask = new Sprite();
            this.holdAnimationMask.x = this.holdAnimation.x + this.holdAnimation.width / 2;
            this.holdAnimationMask.y = this.holdAnimation.y;
            this.holdAnimation.parent.addChild(this.holdAnimationMask);
            this.holdAnimation.mask = this.holdAnimationMask;
         }
      }
      
      protected function UpdateHoldAnimation() : *
      {
         var delta:Number = NaN;
         var percentage:Number = NaN;
         var maxValue:Number = 360;
         var modifiedStretchedProgress:* = this.holdProgress;
         percentage = Math.min(maxValue,modifiedStretchedProgress * maxValue);
         if(percentage >= 0)
         {
            this.holdAnimation.visible = true;
            this.holdAnimationMask.visible = true;
            this.holdAnimationMask.graphics.clear();
            CommonUtils.drawPie(this.holdAnimationMask.graphics,this.holdAnimation.width,HOLD_ANIM_STEPS_COUNT,0,percentage);
         }
         else
         {
            this.holdAnimation.visible = false;
            this.holdAnimationMask.visible = false;
         }
      }
      
      public function OnHoldAnimUpdate(instTween:GTween) : *
      {
         this.UpdateHoldAnimation();
      }
      
      public function OnHoldAnimEnded(instTween:GTween) : *
      {
         this.StopAnimOnSelectedPin();
         this.UseSelectedPin();
      }
      
      public function OnMouseDoubleDown(buttonIdx:uint, globalMousePos:Point) : *
      {
         if(!this.CanProcessInput())
         {
            return;
         }
         this.UseSelectedPin();
      }
      
      public function OnMouseDown(buttonIdx:uint, globalMousePos:Point) : *
      {
         this.updateCursorPosition(globalMousePos);
         if(this.mcHubMapPreview.hitTestPoint(globalMousePos.x,globalMousePos.y))
         {
            if(buttonIdx == MouseEventEx.LEFT_BUTTON)
            {
               this.mcHubMapPreview.mouseDragInProgress = true;
               this.centerOnPreviewPosition(globalMousePos);
            }
         }
         else if(buttonIdx == MouseEventEx.RIGHT_BUTTON)
         {
            this.startSettingUserPin(globalMousePos);
         }
         else if(buttonIdx == MouseEventEx.LEFT_BUTTON)
         {
            if(!this.CanProcessInput())
            {
               return;
            }
            if(this.CanSelectedPinBeUsed())
            {
               this.StartAnimOnSelectedPin(globalMousePos);
            }
         }
      }
      
      public function OnMouseUp(buttonIdx:uint, globalMousePos:Point) : *
      {
         if(buttonIdx == MouseEventEx.LEFT_BUTTON)
         {
            this.mcHubMapPreview.mouseDragInProgress = false;
            if(!this.CanProcessInput())
            {
               return;
            }
            if(this.holdingMouseOnPin)
            {
               this.StopAnimOnSelectedPin();
            }
         }
         else if(buttonIdx == MouseEventEx.RIGHT_BUTTON)
         {
            this.finishSettingUserPin();
         }
      }
      
      public function OnMouseMove(globalMousePos:Point) : *
      {
         var deltaX:Number = NaN;
         var deltaY:Number = NaN;
         var distanceSqrd:Number = NaN;
         if(this.mcHubMapPreview.mouseDragInProgress)
         {
            this.centerOnPreviewPosition(globalMousePos);
         }
         else
         {
            this.updateCursorPosition(globalMousePos);
            this.UpdateVisibilityAndPinPositions(false);
            this.UpdateSelectedMapPin(false);
         }
         if(this.holdingMouseOnPin)
         {
            deltaX = globalMousePos.x - this.holdMousePos.x;
            deltaY = globalMousePos.y - this.holdMousePos.y;
            distanceSqrd = deltaX * deltaX + deltaY * deltaY;
            if(distanceSqrd > HOLD_MOVE_MAX_DIST * HOLD_MOVE_MAX_DIST)
            {
               this.StopAnimOnSelectedPin();
            }
         }
      }
      
      private function handleTapOrDoubleTapTimer(event:TimerEvent) : void
      {
         var pinPosInWorld:Point = null;
         var distSq:Number = NaN;
         var pinData:StaticMapPinData = null;
         if(this._tapOrDoubleTapTimer)
         {
            this._tapOrDoubleTapTimer.stop();
            this._tapOrDoubleTapTimer = null;
         }
         if(this.mcHubMapPreview.hitTestPoint(this._userPinTouchPoint.x,this._userPinTouchPoint.y))
         {
            return;
         }
         var touchPointInWorld:Point = this.screenPointToWorldPoint(this._userPinTouchPoint);
         var prevPinIndex:int = this._closestPinIndex;
         var pin:StaticMapPinDescribed = null;
         this._closestPinIndex = -1;
         for(var i:* = int(this._staticMapPins.length - 1); i >= 0; i--)
         {
            pin = this._staticMapPins[i] as StaticMapPinDescribed;
            if(!(!pin || pin.isHidden()))
            {
               pinPosInWorld = pin.GetWorldPosition();
               distSq = Math2.getSquaredSegmentLength(touchPointInWorld,pinPosInWorld);
               if(distSq < SNAP_DISTANCE_SQUARED && !this._ignoreSnapping)
               {
                  this._closestPinIndex = i;
                  this.SelectPin(this._closestPinIndex);
                  break;
               }
            }
         }
         if(this._closestPinIndex == -1)
         {
            this.setUserMapPin(0,false);
         }
         else
         {
            pin = this._staticMapPins[this._closestPinIndex] as StaticMapPinDescribed;
            pinData = pin.data as StaticMapPinData;
            if(prevPinIndex == this._closestPinIndex)
            {
               if(pinData.isUserPin)
               {
                  this.setUserMapPin(0,false);
               }
               else
               {
                  this.UseSelectedPin();
               }
            }
            else
            {
               this.CenterOnPin(this._closestPinIndex,NaN,NaN,false,false);
            }
         }
      }
      
      public function onDoubleTapGesture(event:GestureEvent) : void
      {
         if(this._tapOrDoubleTapTimer)
         {
            this._tapOrDoubleTapTimer.stop();
            this._tapOrDoubleTapTimer = null;
         }
         if(!this.isAnimationRunning())
         {
            this.CenterOnPlayer();
         }
      }
      
      public function onGestureTap(event:GestureEvent) : void
      {
         this._userPinTouchPoint = new Point(event.stageX,event.stageY);
         this._tapOrDoubleTapTimer = new Timer(DOUBLE_TAP_WAIT_TIME_MS,1);
         this._tapOrDoubleTapTimer.addEventListener(TimerEvent.TIMER,this.handleTapOrDoubleTapTimer,false,0,true);
         this._tapOrDoubleTapTimer.start();
      }
      
      public function onGesturePress(event:GestureEvent) : void
      {
         if(this.CanProcessInput() && event.phase == "begin" && !this.mcHubMapPreview.hitTestPoint(event.stageX,event.stageY))
         {
            this._userPinTouchPoint = new Point(event.stageX,event.stageY);
            this.startSettingUserPin(this._userPinTouchPoint);
            this.finishSettingUserPin(true);
         }
      }
      
      public function onGesturePan(event:TransformGestureEvent) : Boolean
      {
         var deltaT:int = 0;
         var magnitude:Number = NaN;
         var speed:Number = NaN;
         var ts:int = getTimer();
         var handled:Boolean = false;
         var touchPointStage:Point = new Point(event.stageX,event.stageY);
         switch(event.phase)
         {
            case "begin":
               if(this.mcHubMapPreview.hitTestPoint(event.stageX,event.stageY))
               {
                  this.mcHubMapPreview.touchDragInProgress = true;
                  this.centerOnPreviewPosition(touchPointStage);
                  handled = true;
               }
               break;
            case "update":
               if(this.mcHubMapPreview.touchDragInProgress)
               {
                  this.centerOnPreviewPosition(touchPointStage);
                  handled = true;
               }
               break;
            case "end":
               if(this.mcHubMapPreview.touchDragInProgress)
               {
                  this.mcHubMapPreview.touchDragInProgress = false;
                  handled = true;
               }
         }
         if(event.phase == "end")
         {
            this._ignoreSnapping = false;
         }
         if(!handled && this._lastPanTs != -1)
         {
            deltaT = ts - this._lastPanTs;
            if(deltaT > 0)
            {
               magnitude = InputUtils.getMagnitude(event.offsetX,event.offsetY);
               speed = magnitude / deltaT;
               if(speed > 0.3)
               {
                  this._ignoreSnapping = true;
                  if(!this.filterEndTimer)
                  {
                     this.filterEndTimer = new Timer(100,1);
                     this.filterEndTimer.addEventListener(TimerEvent.TIMER,this.handleFilterEndTimer,false,0,true);
                  }
                  this.filterEndTimer.reset();
                  this.filterEndTimer.start();
               }
               if(this.CanProcessInput())
               {
                  this.scrollMap(event.offsetX,event.offsetY);
               }
            }
            handled = true;
         }
         this._lastPanTs = ts;
         return handled;
      }
      
      private function centerOnPreviewPosition(globalMousePos:Point) : *
      {
         var worldPos:Point = this.mcHubMapPreview.GetWorldMapHitPoint(globalMousePos);
         var targetX:Number = -this.WorldXToMapX(worldPos.x);
         var targetY:Number = -this.WorldYToMapY(worldPos.y);
         this.CenterOnPosition(targetX,targetY);
      }
      
      public function centerOnWorldPosition(worldPos:Point, animate:Boolean) : *
      {
         var targetX:Number = -this.WorldXToMapX(worldPos.x);
         var targetY:Number = -this.WorldYToMapY(worldPos.y);
         this.CenterOnPosition(targetX,targetY,animate);
         this.UpdateSelectedMapPin(false);
      }
      
      public function showPinsFromCategory(pins:Array, showUserPins:Boolean, showFastTravelPins:Boolean, showQuestPins:Boolean, disabledPins:Dictionary, onStart:Boolean) : *
      {
         var i:int = 0;
         var categoryPinData:CategoryPinData = null;
         var pin:StaticMapPinDescribed = null;
         var pinData:StaticMapPinData = null;
         var hidden:Boolean = false;
         var dictionary:Dictionary = null;
         if(pins == null)
         {
            for(i = 0; i < this._staticMapPins.length; i++)
            {
               pin = this._staticMapPins[i];
               pinData = pin.data as StaticMapPinData;
               hidden = true;
               if(pinData.isUserPin)
               {
                  if(!disabledPins.hasOwnProperty(HubMapPinPanel.USER_PIN_TYPE))
                  {
                     hidden = false;
                  }
               }
               else if(pinData.isQuest)
               {
                  if(!disabledPins.hasOwnProperty(HubMapPinPanel.QUEST_PIN_TYPE))
                  {
                     hidden = false;
                  }
               }
               else if(!disabledPins.hasOwnProperty(pin.data.type))
               {
                  hidden = false;
               }
               else
               {
                  hidden = true;
               }
               pin.setHidden(hidden);
            }
         }
         else
         {
            dictionary = new Dictionary();
            if(pins)
            {
               for(i = 0; i < pins.length; i++)
               {
                  categoryPinData = pins[i] as CategoryPinData;
                  dictionary[categoryPinData._name] = 1;
               }
            }
            for(i = 0; i < this._staticMapPins.length; i++)
            {
               pin = this._staticMapPins[i];
               pinData = pin.data as StaticMapPinData;
               if(pinData.isPlayer || pinData.isUserPin && showUserPins && !disabledPins.hasOwnProperty(HubMapPinPanel.USER_PIN_TYPE) || pinData.isFastTravel && showFastTravelPins || pinData.isQuest && showQuestPins && !disabledPins.hasOwnProperty(HubMapPinPanel.QUEST_PIN_TYPE) || dictionary.hasOwnProperty(pinData.filteredType) && !disabledPins.hasOwnProperty(pinData.filteredType))
               {
                  pin.setHidden(false);
               }
               else
               {
                  pin.setHidden(true);
               }
            }
         }
         if(!onStart)
         {
            this.UpdateVisibilityAndPinPositions(false);
            PinPointersManager.getInstance().updatePointersPosition();
            this.UpdateSelectedMapPin(false);
         }
      }
      
      public function setHighlightedMapPin(tag:uint) : *
      {
         var i:int = 0;
         var pinData:StaticMapPinData = null;
         for(i = 0; i < this._staticMapPins.length; i++)
         {
            pinData = this._staticMapPins[i].data as StaticMapPinData;
            if(pinData.isQuest)
            {
               if(pinData.id == tag)
               {
                  if(!pinData.highlighted)
                  {
                     pinData.highlighted = true;
                     this._staticMapPins[i].UpdateHighlighting();
                  }
               }
               else if(pinData.highlighted)
               {
                  pinData.highlighted = false;
                  this._staticMapPins[i].UpdateHighlighting();
               }
            }
         }
         this.mcHubMapPreview.updateMapPinHighlighting();
      }
      
      public function updateCursorPosition(mousePos:Point) : *
      {
         var localMousePos:Point = globalToLocal(mousePos);
         this.mcHubMapCrosshair.x = localMousePos.x;
         this.mcHubMapCrosshair.y = localMousePos.y;
      }
      
      public function SetMenuAnimCompleted() : *
      {
         this._menuAnimCompleted = true;
         this.updatePreviewAnchorPosition();
      }
      
      public function setDefaultPosition(defX:Number, defY:Number) : void
      {
         this._defaultX = defX;
         this._defaultY = defY;
      }
      
      public function cleanup(entering:Boolean) : void
      {
         if(!entering)
         {
            this.UnselectPin();
            this.mcHubMapZoomContainer.mcHubMapContainer.HideAllTiles();
         }
         setActualScale(1,1);
         this.mcHubMapZoomContainer.setActualScale(this._maxZoom,this._maxZoom);
         this._scrollCoef = SCROLL_COEF_MIN;
         this.showMapSwitchHint(false);
      }
      
      public function GetZoomBoundaries() : Vector.<ZoomBoundary>
      {
         return this._zoomBoundaries;
      }
      
      public function SetMapZooms(minZoom:Number, maxZoom:Number, zoom12:Number, zoom23:Number, zoom34:Number) : *
      {
         var i:* = 0;
         this._minZoom = minZoom;
         this._maxZoom = maxZoom;
         this._zoomBoundaries = new Vector.<ZoomBoundary>();
         this._zoomBoundaries[0] = new ZoomBoundary(-1,zoom12);
         this._zoomBoundaries[1] = new ZoomBoundary(zoom12,zoom23);
         this._zoomBoundaries[2] = new ZoomBoundary(zoom23,zoom34);
         this._zoomBoundaries[3] = new ZoomBoundary(zoom34,-1);
         for(i = 0; i < this._zoomBoundaries.length; i++)
         {
            if(this._zoomBoundaries[i]._min < 0 && this._zoomBoundaries[i]._max > 0)
            {
               this._zoomBoundaries[i]._min = minZoom;
               break;
            }
         }
         for(i = int(this._zoomBoundaries.length - 1); i >= 0; i--)
         {
            if(this._zoomBoundaries[i]._max < 0 && this._zoomBoundaries[i]._min > 0)
            {
               this._zoomBoundaries[i]._max = maxZoom;
               break;
            }
         }
      }
      
      public function SetMapVisibilityBoundaries(minX:int, maxX:int, minY:int, maxY:int, gradientScale:Number) : *
      {
         this._mapVisMinX = minX;
         this._mapVisMaxX = maxX;
         this._mapVisMinY = minY;
         this._mapVisMaxY = maxY;
         this.mcHubMapZoomContainer.mcHubMapContainer.SetMapVisibilityBoundaries(minX,maxX,minY,maxY,gradientScale);
      }
      
      public function SetMapScrollingBoundaries(minX:int, maxX:int, minY:int, maxY:int) : *
      {
         this.mcHubMapZoomContainer.mcHubMapContainer.SetMapScrollingBoundaries(minX,maxX,minY,maxY);
      }
      
      public function SetMapSettings(mapSize:Number, tileCount:int, textureSize:int, minLod:int, maxLod:int, imagePath:String, visibleArea:MovieClip, previewAvailable:Boolean, previewMode:int) : *
      {
         this._textureSize = textureSize;
         this._mapSize = mapSize;
         this._tileCount = tileCount;
         this.UnselectPin();
         this.ClearPins();
         this.mcHubMapZoomContainer.mcHubMapContainer.SetMapSettings(textureSize,minLod,maxLod,imagePath,visibleArea);
         this.mcHubMapPreview.setMapSettings(mapSize,textureSize,imagePath,this.MapXToWorldX(this._mapVisMinX),this.MapXToWorldX(this._mapVisMaxX),this.MapYToWorldY(this._mapVisMinY),this.MapYToWorldY(this._mapVisMaxY),previewAvailable,previewMode);
         this.updatePreviewAnchorPosition();
      }
      
      private function updatePreviewAnchorPosition() : *
      {
         this.mcHubMapPreview.updateAnchorPosition(localToGlobal(new Point(this.mcHubMapPreviewAnchor.x,this.mcHubMapPreviewAnchor.y)));
      }
      
      public function ReinitializeMap() : *
      {
         setActualScale(1,1);
         this.mcHubMapZoomContainer.setActualScale(this._maxZoom,this._maxZoom);
         this.UpdateLod(false);
         this.setInitMapPosition();
      }
      
      public function EnableUnlimitedZoom(enable:Boolean) : *
      {
         this._unlimitedZoom = enable;
      }
      
      public function EnableManualLod(enable:Boolean) : *
      {
         this._manualLod = enable;
      }
      
      public function UpdateDebugBorders() : *
      {
         this.mcHubMapZoomContainer.mcHubMapContainer.UpdateDebugBorders();
      }
      
      private function setPins(gameData:Object, index:int) : *
      {
         if(index > -1)
         {
            return;
         }
         this._mapPinDataArray = gameData as Array;
         this._mapPinDataIndex = -1;
      }
      
      private function updatePins(gameData:Object, index:int) : *
      {
         if(index > -1)
         {
            return;
         }
         this._mapPinDataArray = gameData as Array;
         this._mapPinDataIndex = -1;
         this.initializeMapPinsProcessing();
         this.processMapPins(true);
         this.finalizeMapPinsProcessing(true);
      }
      
      private function setDynamicPins(gameData:Object, index:int) : *
      {
         var pinDataArray:Array = null;
         var pinData:StaticMapPinData = null;
         var i:* = undefined;
         var pinCount:int = 0;
         var pinScale:Number = this.GetScale();
         if(index > -1)
         {
            return;
         }
         pinDataArray = gameData as Array;
         if(!pinDataArray)
         {
            return;
         }
         pinCount = int(pinDataArray.length);
         for(i = 0; i < pinCount; i++)
         {
            pinData = pinDataArray[i] as StaticMapPinData;
            this.CreatePin(pinData,this._staticMapPins.length,pinScale);
            if(pinData.isQuest && pinData.type != "QuestObjectiveOther")
            {
               this.mcHubMapPreview.addPin(pinData);
            }
            else if(pinData.isPlayer)
            {
               this.m_playerWorldPosX = pinData.posX;
               this.m_playerWorldPosY = pinData.posY;
               this.mcHubMapPreview.addPin(pinData);
            }
            else if(pinData.isUserPin)
            {
               this.mcHubMapPreview.addPin(pinData);
            }
            if(this.funcAddPinToCategoryPanel != null)
            {
               this.funcAddPinToCategoryPanel(pinData);
            }
         }
         if(this.funcUpdateCategoryPanel != null)
         {
            this.funcUpdateCategoryPanel();
         }
         var prevIgnoreSnapping:Boolean = this._ignoreSnapping;
         this._ignoreSnapping = false;
         this.UpdateVisibilityAndPinPositions();
         this._ignoreSnapping = prevIgnoreSnapping;
         PinPointersManager.getInstance().updatePointersPosition();
         this.UpdateSelectedMapPin(false);
      }
      
      private function initializeMapPinsProcessing() : *
      {
         this.UnselectPin();
         this._fastTravelPinExist = false;
         this._lonelyFastTravelPinIdx = -1;
         this._questMapPinIndices.length = 0;
         this._playerPinIdx = -1;
         this._initialFastTravelPinExist = false;
         this._initialLonelyFastTravelPinIdx = -1;
         this._initialPlayerPinIdx = -1;
         this._selectedMapPinIndex = -1;
         this._mapPinDataIndex = 0;
         PinPointersManager.getInstance().cleanup();
         this.ClearPins();
      }
      
      private function processMapPins(immediately:Boolean = false) : Boolean
      {
         var pin:StaticMapPinDescribed = null;
         var pinData:StaticMapPinData = null;
         var pinCount:* = undefined;
         if(!this._mapPinDataArray)
         {
            return true;
         }
         var currPinIndex:int = this._mapPinDataIndex;
         if(immediately)
         {
            pinCount = this._mapPinDataArray.length;
         }
         else
         {
            pinCount = Math.min(this._mapPinDataIndex + MAX_PROCESSED_PIN_COUNT,this._mapPinDataArray.length);
         }
         for(var pinScale:Number = this.GetScale(); currPinIndex < pinCount; )
         {
            pinData = this._mapPinDataArray[currPinIndex] as StaticMapPinData;
            pin = this.CreatePin(pinData,currPinIndex,pinScale);
            if(pin)
            {
               if(pinData.isFastTravel)
               {
                  if(pinData.journalAreaId == this._currentAreaId)
                  {
                     if(!this._initialFastTravelPinExist)
                     {
                        this._initialLonelyFastTravelPinIdx = currPinIndex;
                        this._initialFastTravelPinExist = true;
                     }
                     else
                     {
                        this._initialLonelyFastTravelPinIdx = -1;
                     }
                  }
                  if(!this._fastTravelPinExist)
                  {
                     this._lonelyFastTravelPinIdx = currPinIndex;
                     this._fastTravelPinExist = true;
                  }
                  else
                  {
                     this._lonelyFastTravelPinIdx = -1;
                  }
               }
               else if(pinData.isQuest && pinData.type != "QuestObjectiveOther")
               {
                  if(pinData.highlighted)
                  {
                     this._questMapPinIndices.unshift(currPinIndex);
                  }
                  else
                  {
                     this._questMapPinIndices.push(currPinIndex);
                  }
                  this.mcHubMapPreview.addPin(pinData);
               }
               else if(pinData.isPlayer)
               {
                  this.m_playerWorldPosX = pinData.posX;
                  this.m_playerWorldPosY = pinData.posY;
                  if(pinData.journalAreaId == this._currentAreaId)
                  {
                     this._initialPlayerPinIdx = currPinIndex;
                  }
                  this._playerPinIdx = currPinIndex;
                  this.mcHubMapPreview.addPin(pinData);
               }
               else if(pinData.isUserPin)
               {
                  this.mcHubMapPreview.addPin(pinData);
               }
               if(this.funcAddPinToCategoryPanel != null)
               {
                  this.funcAddPinToCategoryPanel(pinData);
               }
            }
            currPinIndex++;
            ++this._mapPinDataIndex;
         }
         return this._mapPinDataIndex >= this._mapPinDataArray.length;
      }
      
      private function finalizeMapPinsProcessing(immediately:Boolean = false) : *
      {
         if(this.funcInitializeCategoryPanel != null)
         {
            this.funcInitializeCategoryPanel();
         }
         if(!immediately)
         {
            this.setInitMapPosition();
         }
         this.UpdateVisibilityAndPinPositions();
         this.UpdateSizeForAreaMapPins(this.GetComponentScale());
         dispatchEvent(new Event(Event.CHANGE));
      }
      
      private function setInitMapPosition() : *
      {
         if(this._initialLonelyFastTravelPinIdx > -1)
         {
            this.CenterOnPin(this._initialLonelyFastTravelPinIdx,NaN,NaN,false);
         }
         else if(this._initialPlayerPinIdx > -1)
         {
            this.CenterOnPlayer();
         }
         else if(this._defaultX != -1 && this._defaultY != -1)
         {
            this.CenterOnPosition(this._defaultX,this._defaultY);
         }
         else
         {
            this.CenterOnTheMiddleOfTheMap();
         }
      }
      
      protected function ClearPins() : void
      {
         var curPin:StaticMapPinDescribed = null;
         this._questMapPinIndices.length = 0;
         this._playerPinIdx = -1;
         for(var i:int = 0; i < this._staticMapPins.length; i++)
         {
            curPin = this._staticMapPins[i];
            this.removePinChild(curPin);
         }
         this._staticMapPins.length = 0;
         this.mcHubMapPreview.clearPins();
         if(this.funcClearCategoryPanel != null)
         {
            this.funcClearCategoryPanel();
         }
      }
      
      private function GetScale() : Number
      {
         return this.mcHubMapZoomContainer.actualScaleX;
      }
      
      private function GetComponentScale() : Number
      {
         return 1 / this.mcHubMapZoomContainer.actualScaleX;
      }
      
      protected function handleSpeedTimer(event:TimerEvent) : void
      {
         if(this._inScroll && this._applyAcceleration)
         {
            this._inScroll = false;
            if(this._scrollCoef < SCROLL_COEF_MAX)
            {
               this._scrollCoef += SCROLL_COEF_ACCELERATION;
            }
         }
         else
         {
            this._scrollCoef = SCROLL_COEF_MIN;
         }
      }
      
      private function handleScrollAndZoomTimer(event:TimerEvent) : void
      {
         var upDownScroll:Number = NaN;
         var leftRightScroll:Number = NaN;
         if(!IsEnabled())
         {
            return;
         }
         if(this._gamepadZoomValue != 0)
         {
            this._isZooming = this.Zoom(this._gamepadZoomValue > 0);
            this._gamepadZoomValue = 0;
         }
         else
         {
            this._isZooming = false;
         }
         if(this._isZooming)
         {
         }
         if(Math.abs(this._gamepadScrollX) > 0 || Math.abs(this._gamepadScrollY) > 0)
         {
            this._isScrolling = this.scrollMap(this._gamepadScrollX * 0.5,this._gamepadScrollY * 0.5);
            this._gamepadScrollX = 0;
            this._gamepadScrollY = 0;
         }
         else
         {
            this._isScrolling = false;
         }
         if(this._keyboardZoomIn)
         {
            this._isZooming = this.Zoom(true);
         }
         else if(this._keyboardZoomOut)
         {
            this._isZooming = this.Zoom(false);
         }
         else
         {
            this._isZooming = false;
         }
         if(this._isZooming)
         {
         }
         if(this._keyboardScrollUp || this._keyboardScrollDown || this._keyboardScrollLeft || this._keyboardScrollRight)
         {
            upDownScroll = 0;
            leftRightScroll = 0;
            if(this._keyboardScrollUp)
            {
               upDownScroll = KEYBOARD_SCROLL_SPEED;
            }
            else if(this._keyboardScrollDown)
            {
               upDownScroll = -KEYBOARD_SCROLL_SPEED;
            }
            if(this._keyboardScrollLeft)
            {
               leftRightScroll = KEYBOARD_SCROLL_SPEED;
            }
            else if(this._keyboardScrollRight)
            {
               leftRightScroll = -KEYBOARD_SCROLL_SPEED;
            }
            this._isScrolling = this.scrollMap(leftRightScroll,upDownScroll);
         }
         else
         {
            this._isScrolling = false;
         }
         PinPointersManager.getInstance().updatePointersPosition();
      }
      
      override public function Zoom(zoomIn:Boolean) : Boolean
      {
         var ZOOM_SPEED:Number = InputManager.getInstance().isMouse() ? 1.1 : 1.03;
         var zoomFactor:Number = zoomIn ? ZOOM_SPEED : 1 / ZOOM_SPEED;
         return this.ZoomByFactor(zoomFactor);
      }
      
      override public function ZoomByFactor(zoomFactor:Number) : Boolean
      {
         PinPointersManager.getInstance().updatePointersPosition();
         if(_transitionTween)
         {
            return false;
         }
         if(this._snapTween2)
         {
            return false;
         }
         var newScaleX:Number = this.mcHubMapZoomContainer.actualScaleX * zoomFactor;
         var newScaleY:Number = this.mcHubMapZoomContainer.actualScaleY * zoomFactor;
         if(!this._unlimitedZoom)
         {
            newScaleX = Math2.clamp(newScaleX,this._minZoom,this._maxZoom);
            newScaleY = Math2.clamp(newScaleY,this._minZoom,this._maxZoom);
         }
         if(Math.abs(this.mcHubMapZoomContainer.scaleX - newScaleX) < 0.001 && Math.abs(this.mcHubMapZoomContainer.scaleY - newScaleY) < 0.001)
         {
            return false;
         }
         this.mcHubMapZoomContainer.scaleX = newScaleX;
         this.mcHubMapZoomContainer.scaleY = newScaleY;
         this.mcHubMapPinContainer.x = this.mcHubMapZoomContainer.mcHubMapContainer.x * this.GetScale();
         this.mcHubMapPinContainer.y = this.mcHubMapZoomContainer.mcHubMapContainer.y * this.GetScale();
         this.UpdateVisibilityAndPinPositions();
         this.UpdateSizeForAreaMapPins(this.GetComponentScale());
         this.UpdateSelectedMapPin(false);
         this.updateMapSwitchHint(false);
         this.UpdateLod();
         PinPointersManager.getInstance().updatePointersPosition();
         return true;
      }
      
      public function scrollMap(dx:Number, dy:Number) : Boolean
      {
         if(this._snapTween1)
         {
            return false;
         }
         if(this.mcHubMapPreview.mouseDragInProgress || this.mcHubMapPreview.touchDragInProgress)
         {
            return false;
         }
         var scale:Number = this.GetScale();
         var pX:Number = dx / scale;
         var pY:Number = dy / scale;
         this._bufPosX += pX;
         this._bufPosY += pY;
         var addDist:Number = Math.sqrt(this._bufPosX * this._bufPosX + this._bufPosY * this._bufPosY);
         var unSnap:Boolean = addDist > SNAP_FREE_LIMIT / scale;
         if(unSnap || this._selectedMapPinIndex == -1 || this._ignoreSnapping)
         {
            this.mcHubMapZoomContainer.mcHubMapContainer.scrollMap(this._bufPosX,this._bufPosY,this._selectedMapPinIndex != -1);
            this.OnPositionChanged();
            this.UpdateSelectedMapPin(true);
            this._bufPosX = 0;
            this._bufPosY = 0;
         }
         this._inScroll = true;
         PinPointersManager.getInstance().updatePointersPosition();
         return true;
      }
      
      protected function UpdateLod(updateTextures:Boolean = true) : *
      {
         var requiredLod:int = 0;
         if(!this._manualLod)
         {
            requiredLod = this.GetRequiredLod(this.mcHubMapZoomContainer.actualScaleX);
            if(requiredLod > 0)
            {
               this.mcHubMapZoomContainer.mcHubMapContainer.SwitchToLod(requiredLod,updateTextures);
            }
            else if(updateTextures)
            {
               this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
            }
         }
         else
         {
            this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
         }
      }
      
      protected function GetRequiredLod(zoom:Number) : int
      {
         var requiredLod:int = -1;
         var currentLod:int = this.mcHubMapZoomContainer.mcHubMapContainer.GetCurrentLod();
         for(var i:int = 0; i < this._zoomBoundaries.length; i++)
         {
            if(this._zoomBoundaries[i].IsValid() && this._zoomBoundaries[i].IsInside(zoom))
            {
               requiredLod = i + 1;
               break;
            }
         }
         if(requiredLod == -1)
         {
            return -1;
         }
         if(requiredLod == currentLod)
         {
            return -1;
         }
         return requiredLod;
      }
      
      protected function updateMapSwitchHint(immediately:Boolean = false) : *
      {
      }
      
      protected function showMapSwitchHint(value:Boolean) : void
      {
         if(this.showGotoWorldHint != null)
         {
            this.showGotoWorldHint(value);
         }
      }
      
      public function IsMinZoom() : Boolean
      {
         return Math.abs(this.mcHubMapZoomContainer.scaleX - this._minZoom) < 0.001 && Math.abs(this.mcHubMapZoomContainer.scaleY - this._minZoom) < 0.001;
      }
      
      private function UpdateSizeForAreaMapPins(scale:Number) : *
      {
         var pin:StaticMapPinDescribed = null;
         var radiusScale:Number = NaN;
         var stdTextureSize:Number = 1024;
         for(var i:uint = 0; i < this.mcHubMapPinContainer._areaCanvas.numChildren; i++)
         {
            pin = this.mcHubMapPinContainer._areaCanvas.getChildAt(i) as StaticMapPinDescribed;
            if(Boolean(pin) && Boolean(pin.data) && pin.data.radius > 0)
            {
               radiusScale = pin.data.radius / scale * (270 / this._mapSize * (this._textureSize / stdTextureSize));
               pin.mcIcon.mcPinRadius.scaleX = radiusScale;
               pin.mcIcon.mcPinRadius.scaleY = radiusScale;
            }
         }
      }
      
      private function UpdateSizeOfPinAvatar(scale:Number) : *
      {
         var selectedPinData:StaticMapPinData = null;
         var radiusScale:Number = NaN;
         var avatarScale:Number = 1.4;
         var stdTextureSize:Number = 1024;
         if(this._selectedPinAvatar)
         {
            selectedPinData = this._selectedPinAvatar.data as StaticMapPinData;
            if(!selectedPinData.isPlayer)
            {
               this._selectedPinAvatar.scaleX = avatarScale;
               this._selectedPinAvatar.scaleY = avatarScale;
               if(selectedPinData.radius > 0)
               {
                  radiusScale = selectedPinData.radius / scale * (270 / this._mapSize * (this._textureSize / stdTextureSize)) / avatarScale;
                  this._selectedPinAvatar.mcIcon.mcPinRadius.scaleX = radiusScale;
                  this._selectedPinAvatar.mcIcon.mcPinRadius.scaleY = radiusScale;
               }
            }
            this._selectedPinAvatar.addChild(this._selectedPinAvatar.mcDescription);
         }
      }
      
      private function UpdateSelectedMapPin(softTransition:Boolean = true, allowCenteringOnPin:Boolean = true) : *
      {
         var pin:StaticMapPinDescribed = null;
         var prevX:Number = NaN;
         var prevY:Number = NaN;
         var prevWorldPos:Point = null;
         if(this.isAnimationRunning())
         {
            return;
         }
         if(this._closestPinIndex > -1)
         {
            if(this._selectedMapPinIndex != this._closestPinIndex)
            {
               if(this._selectedMapPinIndex > -1)
               {
                  prevWorldPos = this._staticMapPins[this._selectedMapPinIndex].GetWorldPosition();
                  prevX = this.WorldXToMapX(prevWorldPos.x);
                  prevY = this.WorldYToMapY(prevWorldPos.y);
                  this.UnselectPin();
               }
               this.SelectPin(this._closestPinIndex);
               this.mcHubMapCrosshair.capturedState = true;
               if(allowCenteringOnPin)
               {
                  if(!MapMenu.IsUsingMouse())
                  {
                     this.CenterOnPin(this._closestPinIndex,prevX,prevY,softTransition);
                  }
               }
            }
         }
         else if(this._selectedMapPinIndex > -1)
         {
            this.UnselectPin();
         }
      }
      
      private function GetPinIndexByType(type:String) : int
      {
         for(var i:int = 0; i < this._staticMapPins.length; i++)
         {
            if(this._staticMapPins[i].data.type == type)
            {
               return i;
            }
         }
         return -1;
      }
      
      private function SelectPin(index:int) : void
      {
         if(this._selectedMapPinIndex == index)
         {
            return;
         }
         if(index < 0 || index >= this._staticMapPins.length)
         {
            return;
         }
         this.UnselectPin(false);
         this._selectedMapPinIndex = index;
         this._bufPosX = 0;
         this._bufPosY = 0;
         var currentPin:StaticMapPinDescribed = this._staticMapPins[this._selectedMapPinIndex];
         var currentPinData:StaticMapPinData = currentPin.data as StaticMapPinData;
         this.mcHubMapCrosshair.showLabel(currentPinData.label,true);
         currentPin.mcIcon.visible = false;
         currentPin.tfLabel.visible = false;
         var componentScale:Number = this.GetComponentScale();
         this._selectedPinAvatar = new this._mapPinClass() as StaticMapPinDescribed;
         this._selectedPinAvatar.isAvatar = true;
         this._selectedPinAvatar.SetWorldPosition(currentPinData.posX,currentPinData.posY);
         this._selectedPinAvatar.setData(currentPinData);
         this._selectedPinAvatar.validateNow();
         this.UpdatePositionOfPinAvatar(this.GetScale());
         this.UpdateSizeOfPinAvatar(this.GetComponentScale());
         this._selectedPinAvatar.UpdateHighlighting();
         this._selectedPinAvatar.filters = [new GlowFilter(0,0.8,6,6,2,BitmapFilterQuality.HIGH)];
         if(currentPinData.rotation)
         {
            this._selectedPinAvatar.mcIcon.rotation = currentPinData.rotation;
         }
         else
         {
            this._selectedPinAvatar.mcIcon.rotation = 0;
         }
         this.mcHubMapPinContainer._selectedCanvas.addChild(this._selectedPinAvatar);
         var contextEvent:MapContextEvent = new MapContextEvent(MapContextEvent.CONTEXT_CHANGE);
         contextEvent.active = true;
         contextEvent.mapppinData = currentPinData;
         var tooltipData:Object = {};
         tooltipData.title = currentPinData.label;
         tooltipData.description = currentPinData.description;
         tooltipData.tracked = currentPinData.tracked;
         contextEvent.tooltipData = tooltipData;
         dispatchEvent(contextEvent);
      }
      
      private function UnselectPin(dispatchContextEvent:Boolean = true) : *
      {
         var currentPin:StaticMapPinDescribed = null;
         var contextEvent:MapContextEvent = null;
         if(this._selectedPinAvatar)
         {
            GTweener.removeTweens(this._selectedPinAvatar);
            this.mcHubMapPinContainer._selectedCanvas.removeChild(this._selectedPinAvatar);
            this._selectedPinAvatar = null;
         }
         this.mcHubMapCrosshair.hideLabel(true);
         if(this._selectedMapPinIndex >= 0 && this._selectedMapPinIndex < this._staticMapPins.length)
         {
            currentPin = this._staticMapPins[this._selectedMapPinIndex];
            currentPin.mcIcon.visible = true;
            currentPin.tfLabel.visible = true;
         }
         this._selectedMapPinIndex = -1;
         this._scrollCoef = SCROLL_COEF_MIN;
         if(dispatchContextEvent)
         {
            contextEvent = new MapContextEvent(MapContextEvent.CONTEXT_CHANGE);
            contextEvent.active = false;
            dispatchEvent(contextEvent);
         }
      }
      
      private function MapXToWorldX(mapX:Number) : Number
      {
         var scale:Number = 2 * this._textureSize / this._mapSize;
         return mapX / scale;
      }
      
      private function MapYToWorldY(mapY:Number) : Number
      {
         var scale:Number = 2 * this._textureSize / this._mapSize;
         return -mapY / scale;
      }
      
      private function WorldXToMapX(worldX:Number) : Number
      {
         var scale:Number = 2 * this._textureSize / this._mapSize;
         return worldX * scale;
      }
      
      private function WorldYToMapY(worldY:Number) : Number
      {
         var scale:Number = 2 * this._textureSize / this._mapSize;
         return -worldY * scale;
      }
      
      private function CreatePin(staticMapPinData:StaticMapPinData, index:int, pinScale:Number) : StaticMapPinDescribed
      {
         if(staticMapPinData.type == "")
         {
            return null;
         }
         var staticMapPin:StaticMapPinDescribed = new this._mapPinClass();
         this.setupRenderer(staticMapPin);
         staticMapPin.SetWorldPosition(staticMapPinData.posX,staticMapPinData.posY);
         staticMapPin.UpdateMapPosition2(this.WorldXToMapX(staticMapPinData.posX) * pinScale,this.WorldYToMapY(staticMapPinData.posY) * pinScale);
         staticMapPin.setData(staticMapPinData);
         staticMapPin.InitPingAnimation();
         staticMapPin.UpdateHighlighting();
         this._staticMapPins[index] = staticMapPin;
         staticMapPin.validateNow();
         this.addPinChild(staticMapPin);
         if(staticMapPinData.rotation)
         {
            staticMapPin.mcIcon.rotation = staticMapPinData.rotation;
         }
         else
         {
            staticMapPin.mcIcon.rotation = 0;
         }
         return staticMapPin;
      }
      
      private function CanSelectedPinBeUsed() : Boolean
      {
         var pin:StaticMapPinDescribed = null;
         if(this._selectedMapPinIndex > -1 && this.m_questTrackerInNormalState)
         {
            pin = this._staticMapPins[this._selectedMapPinIndex];
            if(pin)
            {
               return Boolean(pin.data.isFastTravel) || Boolean(pin.data.isQuest);
            }
         }
         return false;
      }
      
      public function UseSelectedPin() : *
      {
         var pin:StaticMapPinDescribed = null;
         var areaId:int = 0;
         var questName:uint = 0;
         var objName:uint = 0;
         if(this._selectedMapPinIndex > -1 && this.m_questTrackerInNormalState)
         {
            pin = this._staticMapPins[this._selectedMapPinIndex];
            if(pin)
            {
               if(pin.data.isFastTravel)
               {
                  areaId = pin.data.areaId ? int(pin.data.areaId) : -1;
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnStaticMapPinUsed",[pin.data.id,areaId]));
               }
               else if(pin.data.isQuest)
               {
                  questName = uint(pin.data.questScriptName);
                  objName = uint(pin.data.objScriptName);
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnTrackQuestFromMappin",[questName,objName]));
               }
            }
         }
      }
      
      private function addPinChild(targetPin:StaticMapPinDescribed) : void
      {
         var pinData:StaticMapPinData = null;
         var targetCanvas:Sprite = null;
         if(targetPin)
         {
            pinData = targetPin.data as StaticMapPinData;
            targetCanvas = this.mcHubMapPinContainer.getPinCanvas(pinData);
            targetCanvas.addChild(targetPin);
         }
      }
      
      private function removePinChild(targetPin:StaticMapPinDescribed) : void
      {
         var pinData:StaticMapPinData = null;
         var targetCanvas:Sprite = null;
         if(targetPin)
         {
            pinData = targetPin.data as StaticMapPinData;
            targetCanvas = this.mcHubMapPinContainer.getPinCanvas(pinData);
            targetCanvas.removeChild(targetPin);
         }
      }
      
      public function RemoveUserMapPin(id:uint) : void
      {
         for(var i:* = int(this._staticMapPins.length - 1); i >= 0; i--)
         {
            if(this._staticMapPins[i].data.isUserPin)
            {
               if(this._staticMapPins[i].data.id == id)
               {
                  this.mcHubMapPreview.removePin(id);
                  PinPointersManager.getInstance().removePinPointer(this._staticMapPins[i]);
                  this.UnselectPin();
                  this.removePinChild(this._staticMapPins[i]);
                  this._staticMapPins.splice(i,1);
                  this.UpdateVisibilityAndPinPositions(false);
                  this.UpdateSelectedMapPin(false);
                  return;
               }
            }
         }
      }
      
      private function CenterOnPosition(posX:Number, posY:Number, animate:Boolean = false) : *
      {
         var restrictedX:Number = NaN;
         var restrictedY:Number = NaN;
         var ANIMATION_INTERVAL:Number = 0.25;
         if(this.isAnimationRunning())
         {
            return;
         }
         if(animate)
         {
            restrictedX = this.mcHubMapZoomContainer.mcHubMapContainer.GetRestrictedX(posX);
            restrictedY = this.mcHubMapZoomContainer.mcHubMapContainer.GetRestrictedY(posY);
            this._animationTween = GTweener.to(this.mcHubMapZoomContainer.mcHubMapContainer,ANIMATION_INTERVAL,{
               "x":restrictedX,
               "y":restrictedY
            },{
               "ease":Sine.easeInOut,
               "onChange":this.handleTransitionChange,
               "onComplete":this.handleTransitionComplete
            });
         }
         else
         {
            this.mcHubMapZoomContainer.mcHubMapContainer.setImmediatePosition(posX,posY);
         }
         this.OnPositionChanged();
         this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
      }
      
      protected function handleTransitionChange(tween:GTween) : *
      {
         this.OnPositionChanged();
         this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
      }
      
      protected function handleTransitionComplete(tween:GTween) : *
      {
         this.OnPositionChanged();
         this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
         this._animationTween.end();
         this._animationTween = null;
         this.UpdateSelectedMapPin(true,false);
      }
      
      public function isAnimationRunning() : Boolean
      {
         return this._animationTween != null;
      }
      
      private function CenterOnTheMiddleOfTheMap() : *
      {
         this.mcHubMapZoomContainer.mcHubMapContainer.x = 0;
         this.mcHubMapZoomContainer.mcHubMapContainer.y = 0;
         this.OnPositionChanged();
         this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
      }
      
      public function IsPlayerPinExist() : Boolean
      {
         return this._playerPinIdx > -1;
      }
      
      public function IsCenteredOnPlayerPin() : Boolean
      {
         if(this._playerPinIdx > -1)
         {
            return this.IsCenteredOnPin(this._playerPinIdx);
         }
         return false;
      }
      
      public function CenterOnPlayer(transitionAnim:Boolean = false, doNotSelect:Boolean = false) : Boolean
      {
         if(this._playerPinIdx > -1)
         {
            this.CenterOnPin(this._playerPinIdx,NaN,NaN,transitionAnim,doNotSelect);
            return true;
         }
         return false;
      }
      
      public function IsQuestPinExist() : Boolean
      {
         return this._questMapPinIndices.length > 0;
      }
      
      public function IsCenteredOnQuestPin() : Boolean
      {
         if(this._questMapPinIndices.length > 0)
         {
            return this.IsCenteredOnPin(this._questMapPinIndices[0]);
         }
         return false;
      }
      
      public function CenterOnQuest(transitionAnim:Boolean = false, doNotSelect:Boolean = false) : Boolean
      {
         if(this._questMapPinIndices.length > 0)
         {
            this.CenterOnPin(this._questMapPinIndices[0],NaN,NaN,transitionAnim,doNotSelect);
            return true;
         }
         return false;
      }
      
      private function IsCenteredOnPin(pinIndex:int) : Boolean
      {
         if(pinIndex < 0 || pinIndex >= this._staticMapPins.length)
         {
            return false;
         }
         var worldPos:Point = this._staticMapPins[pinIndex].GetWorldPosition();
         var p1x:Number = -this.WorldXToMapX(worldPos.x);
         var p1y:Number = -this.WorldYToMapY(worldPos.y);
         var p2x:Number = this.mcHubMapZoomContainer.mcHubMapContainer.x;
         var p2y:Number = this.mcHubMapZoomContainer.mcHubMapContainer.y;
         return Math.pow(p2x - p1x,2) + Math.pow(p2y - p1y,2) < 0.01;
      }
      
      public function CenterOnPin(pinIndex:int, prevX:Number = NaN, prevY:Number = NaN, transitionAnim:Boolean = true, doNotSelect:Boolean = false) : *
      {
         if(pinIndex < 0 || pinIndex >= this._staticMapPins.length)
         {
            return;
         }
         var worldPos:Point = this._staticMapPins[pinIndex].GetWorldPosition();
         var targetX:* = -this.WorldXToMapX(worldPos.x);
         var targetY:* = -this.WorldYToMapY(worldPos.y);
         if(!isNaN(prevX) && !isNaN(prevY))
         {
            this.mcHubMapZoomContainer.mcHubMapContainer.x = -prevX;
            this.mcHubMapZoomContainer.mcHubMapContainer.y = -prevY;
            this.OnPositionChanged();
         }
         if(transitionAnim)
         {
            this.mcHubMapCrosshair.capturedState = false;
            if(!this._ignoreSnapping)
            {
               GTweener.removeTweens(this.mcHubMapZoomContainer.mcHubMapContainer);
               this._snapTween1 = GTweener.to(this.mcHubMapZoomContainer.mcHubMapContainer,0.3,{
                  "x":targetX,
                  "y":targetY
               },{
                  "onComplete":this.handleSnapTween1Complete,
                  "data":{"pinIdx":pinIndex}
               });
               GTweener.removeTweens(this.mcHubMapPinContainer);
               this._snapTween2 = GTweener.to(this.mcHubMapPinContainer,0.3,{
                  "x":targetX * this.GetScale(),
                  "y":targetY * this.GetScale()
               },{"onComplete":this.handleSnap2TweenComplete});
            }
            else
            {
               this.mcHubMapZoomContainer.mcHubMapContainer.x = targetX;
               this.mcHubMapZoomContainer.mcHubMapContainer.y = targetY;
               this.handleSnapTween1Complete(new GTween(null,1,null,{"data":{"pinIdx":pinIndex}}));
               this.mcHubMapPinContainer.mcHubMapContainer.x = targetX;
               this.mcHubMapPinContainer.mcHubMapContainer.y = targetY;
               this.handleSnap2TweenComplete();
            }
         }
         else
         {
            this.mcHubMapZoomContainer.mcHubMapContainer.x = targetX;
            this.mcHubMapZoomContainer.mcHubMapContainer.y = targetY;
            this.OnPositionChanged();
            if(this._menuAnimCompleted)
            {
               this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
            }
            if(this._selectedMapPinIndex != -1)
            {
               this.UnselectPin();
            }
            if(!doNotSelect)
            {
               this.SelectPin(pinIndex);
            }
         }
         this._scrollCoef = SCROLL_COEF_MIN;
      }
      
      protected function handleSnapTween1Complete(tweenInstance:GTween) : void
      {
         this.SelectPin(tweenInstance.data.pinIdx);
         this._snapTween1 = null;
         this._snapTween2 = null;
         this.OnPositionChanged();
         this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
      }
      
      protected function handleSnap2TweenComplete(tweenInstance:GTween = null) : void
      {
         this._snapTween2 = null;
      }
      
      protected function setupRenderer(renderer:IListItemRenderer) : *
      {
         renderer.owner = this;
         renderer.focusTarget = this;
         renderer.tabEnabled = false;
         renderer.doubleClickEnabled = true;
         UIComponent(renderer).visible = true;
      }
      
      protected function cleanUpRenderer(renderer:IListItemRenderer) : *
      {
         renderer.owner = null;
         renderer.focusTarget = null;
         renderer.doubleClickEnabled = false;
      }
      
      private function StartInitialTimer() : *
      {
         this.StopInitialTimer();
         this._initialTimer = new Timer(20);
         this._initialTimer.addEventListener(TimerEvent.TIMER,this.handleInitialTimer,false,0,true);
         this._initialTimer.start();
         this._mapPinDataIndex = -1;
      }
      
      private function StopInitialTimer() : *
      {
         if(this._initialTimer)
         {
            this._initialTimer.removeEventListener(TimerEvent.TIMER,this.handleInitialTimer);
            this._initialTimer.stop();
            this._initialTimer = null;
         }
      }
      
      protected function handleInitialTimer(event:TimerEvent) : void
      {
         if(this._menuAnimCompleted)
         {
            if(this._mapPinDataIndex == -1)
            {
               this.initializeMapPinsProcessing();
            }
            if(this.processMapPins())
            {
               this.finalizeMapPinsProcessing();
               this.StopInitialTimer();
               this.StartShowTimer();
               this.StartUpdateTexturesTimer();
               this.UpdateVisibilityAndPinPositions();
               this.mcHubMapZoomContainer.mcHubMapContainer.ShowTilesFromCurrentLod();
            }
         }
      }
      
      private function StartShowTimer() : *
      {
         this.StopShowTimer();
         this._showMapTimer = new Timer(SHOW_INTERVAL);
         this._showMapTimer.addEventListener(TimerEvent.TIMER,this.handleShowTimer,false,0,true);
         this._showMapTimer.start();
      }
      
      private function StopShowTimer() : *
      {
         if(this._showMapTimer)
         {
            this._showMapTimer.removeEventListener(TimerEvent.TIMER,this.handleShowTimer);
            this._showMapTimer.stop();
            this._showMapTimer = null;
         }
      }
      
      private function handleShowTimer(event:TimerEvent) : void
      {
         this.StopShowTimer();
         this._fadingInCompleted = false;
         this.mcHubMapZoomContainer.mcHubMapContainer.mcGradientContainer.alpha = 0;
         GTweener.removeTweens(this.mcHubMapZoomContainer.mcHubMapContainer.mcGradientContainer);
         GTweener.to(this.mcHubMapZoomContainer.mcHubMapContainer.mcGradientContainer,FADING_GRADIENT_DURATION,{"alpha":1},{"ease":Sine.easeIn});
         this.mcHubMapZoomContainer.mcHubMapContainer.mcLodContainer.alpha = 0;
         GTweener.removeTweens(this.mcHubMapZoomContainer.mcHubMapContainer.mcLodContainer);
         GTweener.to(this.mcHubMapZoomContainer.mcHubMapContainer.mcLodContainer,FADING_TEXTURES_DURATION,{"alpha":1},{
            "ease":Sine.easeIn,
            "onComplete":this.handleFadingInEnded
         });
         this.mcHubMapPinContainer.alpha = 0;
         GTweener.removeTweens(this.mcHubMapPinContainer);
         GTweener.to(this.mcHubMapPinContainer,FADING_GRADIENT_DURATION,{"alpha":1},{"ease":Sine.easeIn});
      }
      
      protected function handleFadingInEnded(tweenInstance:GTween = null) : void
      {
         this._fadingInCompleted = true;
         if(this.funcEnableCategoryPanel != null)
         {
            this.funcEnableCategoryPanel(true);
         }
         if(this.funcEnableQuestTracker != null)
         {
            this.funcEnableQuestTracker(true);
         }
      }
      
      private function StartUpdateTexturesTimer() : *
      {
         this.StopUpdateTexturesTimer();
         this.handleUpdateTexturesTimer(null);
         this._updateTexturesTimer = new Timer(UPDATE_HUB_TEXTURES_INTERVAL,0);
         this._updateTexturesTimer.addEventListener(TimerEvent.TIMER,this.handleUpdateTexturesTimer,false,0,true);
         this._updateTexturesTimer.start();
      }
      
      private function StopUpdateTexturesTimer() : *
      {
         if(this._updateTexturesTimer)
         {
            this._updateTexturesTimer.removeEventListener(TimerEvent.TIMER,this.handleUpdateTexturesTimer);
            this._updateTexturesTimer.stop();
            this._updateTexturesTimer = null;
         }
      }
      
      protected function handleUpdateTexturesTimer(event:TimerEvent) : void
      {
         this.mcHubMapZoomContainer.mcHubMapContainer.ProcessHidingTiles(UPDATE_HUB_TEXTURES_INTERVAL);
      }
      
      private function OnPositionChanged() : *
      {
         this.mcHubMapPinContainer.x = this.mcHubMapZoomContainer.mcHubMapContainer.x * this.GetScale();
         this.mcHubMapPinContainer.y = this.mcHubMapZoomContainer.mcHubMapContainer.y * this.GetScale();
         this.UpdateVisibilityAndPinPositions(false);
         this.UpdateSizeForAreaMapPins(this.GetComponentScale());
         this.UpdateGotoButton(false);
      }
      
      public function UpdateGotoButton(checkGamepad:*) : *
      {
         var type:String = null;
         if(!checkGamepad)
         {
            if(MapMenu.IsUsingGamepad())
            {
               return;
            }
         }
         if(!this.m_questTrackerInNormalState)
         {
            this.showGotoPlayerPin(false);
            this.showGotoQuestPin(false);
            return;
         }
         var foundIndex:int = this.GetNextPinIndexToShow();
         if(foundIndex == -1)
         {
            this.showGotoPlayerPin(false);
            this.showGotoQuestPin(false);
            InputFeedbackManager.updateButtons(this);
         }
         else
         {
            type = this._staticMapPins[foundIndex].data.type;
            if(type == "Player")
            {
               this.showGotoPlayerPin(true);
               this.showGotoQuestPin(false);
               InputFeedbackManager.updateButtons(this);
            }
            else
            {
               this.showGotoPlayerPin(false);
               this.showGotoQuestPin(true);
               InputFeedbackManager.updateButtons(this);
            }
         }
      }
      
      private function UpdateVisibilityAndPinPositions(updatePinPositions:Boolean = true) : *
      {
         var pin:StaticMapPinDescribed = null;
         var pinWorldPos:Point = null;
         var globalCrosshairPosition:* = undefined;
         var globalPinPosition:Point = null;
         var currentPinDistanceSquared:Number = NaN;
         var pinScale:* = this.GetScale();
         this.mcHubMapZoomContainer.mcHubMapContainer.UpdateVisibileArea();
         this._worldLeftBottom.x = this.MapXToWorldX(this.mcHubMapZoomContainer.mcHubMapContainer.GetVisibleAreaLocalLeftBottomPos().x);
         this._worldLeftBottom.y = this.MapYToWorldY(this.mcHubMapZoomContainer.mcHubMapContainer.GetVisibleAreaLocalLeftBottomPos().y);
         this._worldRightTop.x = this.MapXToWorldX(this.mcHubMapZoomContainer.mcHubMapContainer.GetVisibleAreaLocalRightTopPos().x);
         this._worldRightTop.y = this.MapYToWorldY(this.mcHubMapZoomContainer.mcHubMapContainer.GetVisibleAreaLocalRightTopPos().y);
         if(MapMenu.IsUsingMouse())
         {
            globalCrosshairPosition = MapMenu.GetCurrGlobalMousePos();
         }
         else
         {
            globalCrosshairPosition = localToGlobal(POINT_0_0);
         }
         var closestPinDistanceSquared:Number = 1000000;
         this._closestPinIndex = -1;
         for(var i:* = int(this._staticMapPins.length - 1); i >= 0; i--)
         {
            pin = this._staticMapPins[i] as StaticMapPinDescribed;
            if(pin)
            {
               pinWorldPos = pin.GetWorldPosition();
               if(updatePinPositions)
               {
                  pin.UpdateMapPosition2(this.WorldXToMapX(pinWorldPos.x) * pinScale,this.WorldYToMapY(pinWorldPos.y) * pinScale);
               }
               if(pinWorldPos.x >= this._worldLeftBottom.x && pinWorldPos.x <= this._worldRightTop.x && pinWorldPos.y >= this._worldLeftBottom.y && pinWorldPos.y <= this._worldRightTop.y)
               {
                  pin.SetVisibleInArea(true);
                  globalPinPosition = pin.localToGlobal(POINT_0_0);
                  currentPinDistanceSquared = Math2.getSquaredSegmentLength(globalCrosshairPosition,globalPinPosition);
                  if(!pin.isHidden())
                  {
                     if(this._closestPinIndex == -1 || closestPinDistanceSquared > currentPinDistanceSquared || Boolean(closestPinDistanceSquared == currentPinDistanceSquared) && Boolean(pin.data.isFastTravel))
                     {
                        if(currentPinDistanceSquared < SNAP_DISTANCE_SQUARED && !this._ignoreSnapping)
                        {
                           this._closestPinIndex = i;
                           closestPinDistanceSquared = currentPinDistanceSquared;
                        }
                     }
                  }
               }
               else
               {
                  pin.SetVisibleInArea(false);
               }
            }
         }
         this.UpdatePositionOfPinAvatar(pinScale);
         this.UpdateSizeOfPinAvatar(this.GetComponentScale());
         if(this.mcHubMapPreview.CanBeToggled())
         {
            this.mcHubMapPreview.updateVisibleFramePosition(this._worldLeftBottom,this._worldRightTop);
         }
      }
      
      private function UpdatePositionOfPinAvatar(scale:Number) : *
      {
         var worldPos:Point = null;
         if(this._selectedPinAvatar)
         {
            worldPos = this._selectedPinAvatar.GetWorldPosition();
            this._selectedPinAvatar.UpdateMapPosition2(this.WorldXToMapX(worldPos.x) * scale,this.WorldYToMapY(worldPos.y) * scale);
         }
      }
      
      public function screenPointToWorldPoint(screenPoint:Point) : Point
      {
         var localScreenPoint:Point = globalToLocal(screenPoint);
         var mapPos:Point = new Point(-this.mcHubMapZoomContainer.mcHubMapContainer.x + localScreenPoint.x / this.GetScale(),-this.mcHubMapZoomContainer.mcHubMapContainer.y + localScreenPoint.y / this.GetScale());
         return new Point(this.MapXToWorldX(mapPos.x),this.MapYToWorldY(mapPos.y));
      }
      
      public function setUserMapPin(index:int, fromSelectionPanel:Boolean) : *
      {
         var touchPointWorldPos:Point = null;
         var selectedPinWorldPos:Point = null;
         var distSq:Number = NaN;
         var worldPositionForUserPin:Point = null;
         if(this._userPinTouchPoint != null)
         {
            touchPointWorldPos = this.screenPointToWorldPoint(this._userPinTouchPoint);
            worldPositionForUserPin = touchPointWorldPos;
            if(this._selectedMapPinIndex > 0)
            {
               selectedPinWorldPos = this._staticMapPins[this._selectedMapPinIndex].GetWorldPosition();
               distSq = Math2.getSquaredSegmentLength(selectedPinWorldPos,touchPointWorldPos);
               if(distSq < SNAP_DISTANCE_SQUARED)
               {
                  worldPositionForUserPin = new Point(selectedPinWorldPos.x,selectedPinWorldPos.y);
               }
            }
            this._userPinTouchPoint = null;
         }
         else
         {
            worldPositionForUserPin = this.getWorldPositionFromCursor();
         }
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnUserMapPinSet",[worldPositionForUserPin.x,worldPositionForUserPin.y,index,fromSelectionPanel]));
      }
      
      public function OnUserPinPanelClose() : *
      {
         this._userPinTouchPoint = null;
      }
      
      public function getWorldPositionFromCursor() : Point
      {
         var worldPos:Point = null;
         if(this._selectedMapPinIndex > 0)
         {
            worldPos = this._staticMapPins[this._selectedMapPinIndex].GetWorldPosition();
            return new Point(worldPos.x,worldPos.y);
         }
         var mapPos:Point = new Point(-this.mcHubMapZoomContainer.mcHubMapContainer.x + this.mcHubMapCrosshair.x / this.GetScale(),-this.mcHubMapZoomContainer.mcHubMapContainer.y + this.mcHubMapCrosshair.y / this.GetScale());
         return new Point(this.MapXToWorldX(mapPos.x),this.MapYToWorldY(mapPos.y));
      }
      
      private function CenterBetweenQuestAndPlayer() : *
      {
         var foundIndex:int = -1;
         foundIndex = this.GetNextPinIndexToShow();
         if(foundIndex != -1)
         {
            this.CenterOnPin(foundIndex,NaN,NaN,false,false);
            if(MapMenu.IsUsingMouse())
            {
               this.UpdateSelectedMapPin(false);
            }
         }
      }
      
      private function GetNextPinIndexToShow() : int
      {
         var i:* = undefined;
         var j:int = 0;
         var currentIndex:int = 0;
         var currentPos:Point = null;
         var samePosFound:Boolean = false;
         var othertIndex:int = 0;
         var otherPos:Point = null;
         var indices:Vector.<int> = new Vector.<int>();
         var foundIndex:int = -1;
         for(i = 0; i < this._questMapPinIndices.length; i++)
         {
            currentIndex = this._questMapPinIndices[i];
            currentPos = this._staticMapPins[currentIndex].GetWorldPosition();
            samePosFound = false;
            for(j = 0; j < indices.length; j++)
            {
               othertIndex = indices[j];
               otherPos = this._staticMapPins[othertIndex].GetWorldPosition();
               if(currentPos.equals(otherPos))
               {
                  samePosFound = true;
                  break;
               }
            }
            if(!samePosFound)
            {
               indices[indices.length] = this._questMapPinIndices[i];
            }
         }
         if(this._playerPinIdx != -1)
         {
            indices.unshift(this._playerPinIdx);
         }
         if(MapMenu.IsUsingMouse())
         {
            for(i = 0; i < indices.length; i++)
            {
               if(this.IsCenteredOnPin(indices[i]))
               {
                  foundIndex = i;
                  break;
               }
            }
         }
         else
         {
            for(i = 0; i < indices.length; i++)
            {
               if(indices[i] == this._selectedMapPinIndex)
               {
                  foundIndex = i;
                  break;
               }
            }
         }
         if(foundIndex == -1)
         {
            if(indices.length > 0)
            {
               foundIndex = indices[0];
            }
         }
         else
         {
            foundIndex = indices[(foundIndex + 1) % indices.length];
         }
         return foundIndex;
      }
      
      public function getPinPositionByTag(tag:uint) : Object
      {
         for(var i:int = 0; i < this._mapPinDataArray.length; i++)
         {
            if(this._mapPinDataArray[i].id == tag)
            {
               return {
                  "success":true,
                  "x":this._mapPinDataArray[i].posX,
                  "y":this._mapPinDataArray[i].posY
               };
            }
         }
         return {"success":false};
      }
      
      public function showOnlyTooltipByPosition(x:Number, y:Number) : void
      {
         var currentPin:StaticMapPinDescribed = null;
         var currentPinData:StaticMapPinData = null;
         var contextEvent:MapContextEvent = null;
         var tooltipData:Object = null;
         this.UnselectPin(false);
         for(var i:int = 0; i < this._staticMapPins.length; i++)
         {
            if(this._staticMapPins[i].data.posX == x && this._staticMapPins[i].data.posY == y)
            {
               currentPin = this._staticMapPins[i];
               currentPinData = currentPin.data as StaticMapPinData;
               contextEvent = new MapContextEvent(MapContextEvent.CONTEXT_CHANGE);
               contextEvent.active = true;
               contextEvent.mapppinData = currentPinData;
               tooltipData = {};
               tooltipData.title = currentPinData.label;
               tooltipData.description = currentPinData.description;
               tooltipData.tracked = currentPinData.tracked;
               contextEvent.tooltipData = tooltipData;
               dispatchEvent(contextEvent);
               break;
            }
         }
      }
      
      public function showOnlyTooltipByData(data:Object) : void
      {
         this.UnselectPin(false);
         var contextEvent:MapContextEvent = new MapContextEvent(MapContextEvent.CONTEXT_CHANGE);
         contextEvent.active = true;
         contextEvent.mapppinData = null;
         var tooltipData:Object = {};
         tooltipData.title = data.label;
         tooltipData.description = data.description;
         tooltipData.tracked = data.tracked;
         contextEvent.tooltipData = tooltipData;
         dispatchEvent(contextEvent);
      }
      
      public function hideOnlyTooltip() : void
      {
         var contextEvent:MapContextEvent = new MapContextEvent(MapContextEvent.CONTEXT_CHANGE);
         contextEvent.active = false;
         dispatchEvent(contextEvent);
      }
      
      public function setAltHighlightsByTag(tag:uint) : void
      {
         for(var i:int = 0; i < this._staticMapPins.length; i++)
         {
            if(this._staticMapPins[i].data.id == tag)
            {
               this._staticMapPins[i].SetAltHighlight(true);
            }
         }
      }
      
      public function disableAltHighlights() : void
      {
         for(var i:int = 0; i < this._staticMapPins.length; i++)
         {
            this._staticMapPins[i].SetAltHighlight(false);
         }
      }
   }
}

