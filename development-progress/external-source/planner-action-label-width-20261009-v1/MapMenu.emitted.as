package red.game.witcher3.menus.worldmap
{
   import com.gskinner.motion.GTween;
   import com.gskinner.motion.GTweener;
   import com.gskinner.motion.easing.Exponential;
   import flash.display.MovieClip;
   import flash.display.Sprite;
   import flash.events.Event;
   import flash.events.GestureEvent;
   import flash.events.MouseEvent;
   import flash.events.TransformGestureEvent;
   import flash.geom.Point;
   import flash.geom.Rectangle;
   import flash.text.TextField;
   import flash.text.TextFormat;
   import flash.utils.Dictionary;
   import flash.utils.getDefinitionByName;
   import flash.utils.getTimer;
   import red.core.CoreComponent;
   import red.core.CoreMenu;
   import red.core.constants.KeyCode;
   import red.core.events.GameEvent;
   import red.core.events.GestureEventEx;
   import red.game.witcher3.LinearEase;
   import red.game.witcher3.constants.EInputDeviceType;
   import red.game.witcher3.controls.InputFeedbackButton;
   import red.game.witcher3.data.StaticMapPinData;
   import red.game.witcher3.events.ControllerChangeEvent;
   import red.game.witcher3.events.MapContextEvent;
   import red.game.witcher3.managers.InputFeedbackManager;
   import red.game.witcher3.managers.InputManager;
   import red.game.witcher3.tooltips.TooltipMap;
   import red.game.witcher3.utils.CommonUtils;
   import scaleform.clik.constants.InputValue;
   import scaleform.clik.constants.NavigationCode;
   import scaleform.clik.core.UIComponent;
   import scaleform.clik.events.ButtonEvent;
   import scaleform.clik.events.InputEvent;
   import scaleform.clik.ui.InputDetails;
   import scaleform.gfx.Extensions;
   import scaleform.gfx.MouseEventEx;
   
   [SWF(width="1920", height="1080", backgroundColor="#666666", frameRate="24")]
   public class MapMenu extends CoreMenu
   {
      
      public static var m_debugInfo:MapDebugInfo;
      
      private static const ANIM_TIME:Number = 0.22;
      
      public static var m_showDebugBorders:Boolean = false;
      
      private static var m_currGlobalMousePos:Point = new Point();
      
      private static var m_currLocalMousePos:Point = new Point();
      
      private static var m_isUsingGamepad:Boolean = false;
      
      private static var m_isUsingMouse:Boolean = false;
      
      private var wpEntry:InputFeedbackButton;
      
      private var wpPanel:Sprite;
      
      private var wpRows:Array = [];
      
      private var wpData:Array = [];
      
      private var wpObjectives:Array = [];
      
      private var wpQuest:Object;
      
      private var wpInfo:MovieClip;
      
      private var wpFooter:MovieClip;
      
      private var wpUpHint:InputFeedbackButton;
      
      private var wpSelectHint:InputFeedbackButton;
      
      private var wpConfirmHint:InputFeedbackButton;
      
      private var wpBackHint:InputFeedbackButton;
      
      private var wpHintState:String = "";
      
      private var wpLanguageState:String = "";
      
      private var wpIndex:int = 0;
      
      private var wpOpen:Boolean = false;
      
      private var wpDetails:Boolean = false;
      
      private var wpTrackerVisible:Boolean = false;
      
      private var wpReady:Boolean = false;
      
      private var wpMouseReady:Boolean = false;
      
      private var wpQuestTag:uint = 0;
      
      private var wpSnapshotSignature:String = "";
      
      private var wpLastRequest:int = 0;
      
      private var wpRequestPending:Boolean = false;
      
      private var wpRequestAttempts:int = 0;
      
      private var wpFirstRequest:int = -1;
      
      private var wpRequestFailed:Boolean = false;
      
      private var wpHasSnapshot:Boolean = false;
      
      private var wpFocusMessage:String = "";
      
      private var wpRequestId:int = 0;
      
      private var wpAcceptedRequestId:int = 0;
      
      private var wpMinimumRequestId:int = 1;
      
      private var trpRoot:Sprite;
      
      private var trpLine:Sprite;
      
      private var trpMask:Sprite;
      
      private var trpPoints:Array;
      
      private var trpMapSize:Number = 0;
      
      private var trpTextureSize:Number = 0;
      
      private var trpArea:String = "";
      
      private var trpGeneration:int = 0;
      
      private var trpConfigured:Boolean = false;
      
      private var trpGeometry:String = "";
      
      private var trpDiagnosticToken:int = 0;
      
      private var trpDiagnosticCount:int = 0;
      
      private var trpDiagnosticStatus:String = "idle";
      
      private var trpReportedRender:Boolean = false;
      
      private var trpReportedIntersection:int = -1;
      
      private var trdRegistered:Boolean = false;
      
      private var trdActive:Boolean = false;
      
      private var trdPending:Boolean = false;
      
      private var trdReceiving:Boolean = false;
      
      private var trdDispatching:Boolean = false;
      
      private var trdLastToken:int = 0;
      
      private var trdToken:int = 0;
      
      private var trdExpectedGeneration:int = 0;
      
      private var trdExpectedArea:String = "";
      
      private var trdExpectedWorld:String = "";
      
      private var trdRequestedAt:int = -1;
      
      private var trdQueued:Array;
      
      private var wjBrowser:TravelerJournalBrowser = new TravelerJournalBrowser();
      
      private var wjLive:Boolean = false;
      
      private var wjOwner:String = "";
      
      private var wjGeneration:int = 0;
      
      private var wjSeedCounter:int = 0;
      
      private var wjPendingSeed:String = "";
      
      private var wjOwnerWanted:Boolean = false;
      
      private var wjNonce:int = 0;
      
      private var wjRefreshWanted:Boolean = false;
      
      private var wjDetailWanted:Boolean = false;
      
      private var wjWantFocus:Boolean = false;
      
      private var wjRenderWanted:Boolean = false;
      
      private var wjRendering:Boolean = false;
      
      private var wjRequestStarted:int = -1;
      
      private var wjLastTick:int = -1;
      
      private var wjDetailRequest:int = 0;
      
      private var wjDetailContext:String = "";
      
      private var wjDetailQuest:String = "";
      
      private var wjDetailObjective:String = "";
      
      private var wjFocusIntent:Boolean = false;
      
      private var wjFocusFeedback:String = "";
      
      private var wjSelectedQuest:String = "";
      
      private var wjSelectedObjective:String = "";
      
      private var wjClockFailed:Boolean = false;
      
      private var wjDiagnosticRequest:int = 0;
      
      private var wjDiagnosticSeed:String = "";
      
      private var wjDiagnosticCount:int = 0;
      
      private var wjDiagnosticSeen:Object = {};
      
      private var wmAdapter:TravelerManualSelection = new TravelerManualSelection();
      
      private var wmTab:String = "known";
      
      private var wmQueued:Object = null;
      
      private var wmReadWanted:Boolean = false;
      
      private var wmStarted:int = -1;
      
      private var wmPendingCommand:Object = null;
      
      private var wmDiscardConfirm:Boolean = false;
      
      private var wmBeginHeld:Boolean = false;
      
      private var wmKnownIndex:int = 0;
      
      private var wmKnownQuest:String = "";
      
      private var wmKnownId:String = "";
      
      private var wmSelectedIndex:int = 0;
      
      private var wmSelectedQuest:String = "";
      
      private var wmSelectedId:String = "";
      
      private var wmTabs:MovieClip;
      
      private var wmActions:MovieClip;
      
      private var wmSummary:MovieClip;
      
      private var wmKnownButton:InputFeedbackButton;
      
      private var wmSelectedButton:InputFeedbackButton;
      
      private var wmMemberButton:InputFeedbackButton;
      
      private var wmBeginButton:InputFeedbackButton;
      
      private var wmUpButton:InputFeedbackButton;
      
      private var wmDownButton:InputFeedbackButton;
      
      private var wmReceiptCount:int = 0;
      
      private var wmCatalogueIndex:Object = {};
      
      private var wmHintDevice:String = "";
      
      private var wmMove:Object = null;
      
      private var wmDragStage:Object = null;
      
      private var wmSuppressClick:Boolean = false;
      
      private var wmMoveHeld:Boolean = false;
      
      private var wmConfirmHeld:Boolean = false;
      
      private var wmDetailButtons:Array = [];
      
      private var rpAdapter:TravelerRouteCandidateAdapter = new TravelerRouteCandidateAdapter();
      
      private var rpPending:Object = null;
      
      private var rpLastToken:int = 0;
      
      private var rpProjection:Object = null;
      
      private var rpReceipts:int = 0;
      
      private var epPending:Object = null;
      
      private var epCache:Object = null;
      
      private var epLastToken:int = 0;
      
      private var epReceipts:int = 0;
      
      private var ndSelector:TravelerNextDestination;
      
      private var ndFlow:Object = null;
      
      private var ndFollow:Object = null;
      
      private var ndSerial:int = 0;
      
      private var ndFollowNonce:int = 0;
      
      private var ndMessage:String = "";
      
      private var ndMessageQuest:String = "";
      
      private var ndMessageId:String = "";
      
      private var ndReceipts:int = 0;
      
      private var ndNextButton:MovieClip;
      
      private var ndFollowButton:MovieClip;
      
      private var rsActive:Boolean = false;
      
      private var rsSerial:int = 0;
      
      private var rsOwner:String = "";
      
      private var rsGeneration:int = 0;
      
      private var rsPending:Object = null;
      
      private var rsCancellation:Object = null;
      
      private var rsDraft:Object = null;
      
      private var rsReadRequest:int = 0;
      
      private var rsLoad:int = 0;
      
      private var rsRevision:int = 0;
      
      private var rsModule:int = -1;
      
      private var rsIndex:int = 0;
      
      private var rsMessage:String = "";
      
      private var rsDirty:Boolean = false;
      
      private var rsRenderWanted:Boolean = false;
      
      private var rsHeld:Object;
      
      private var rsReceipts:int = 0;
      
      private var rsFields:Array;
      
      private var rsModules:Array;
      
      private var rsPanel:Sprite;
      
      private var rsRows:Array;
      
      private var rsHelp:MovieClip;
      
      private var rsFooter:MovieClip;
      
      private var rsEntry:MovieClip;
      
      private var rsApplyButton:MovieClip;
      
      private var rsBackButton:InputFeedbackButton;
      
      private var ptQueryNeeded:Boolean = true;
      
      private var ptDisposed:Boolean = false;
      
      private var ptRead:int = 0;
      
      private var ptPendingRead:int = 0;
      
      private var ptSerial:int = 0;
      
      private var ptActive:Boolean = false;
      
      private var ptQueued:Boolean = false;
      
      private var ptOpened:Boolean = false;
      
      private var ptStarted:int = 0;
      
      private var ptReleaseSerial:int = 0;
      
      private var cfZone:String = "rows";
      
      private var cfAction:String = "";
      
      private var cfStamp:Object = null;
      
      private var cfHeld:Object = {};
      
      private var cfFrame:MovieClip;
      
      private var cfSettingsConfirm:InputFeedbackButton;
      
      private var cfReceipts:int = 0;
      
      private var dfPending:Object = null;
      
      private var dfCancellation:Object = null;
      
      private var dfSnapshot:Object = null;
      
      private var dfSerial:int = 0;
      
      private var dfSeenRequest:int = 0;
      
      private var dfResultToken:int = 0;
      
      private var dfMessage:String = "";
      
      private var dfReceipts:int = 0;
      
      private var dfManualButton:MovieClip;
      
      private var dfLevelButton:MovieClip;
      
      private var dfRestoreButton:MovieClip;
      
      private var dfRefreshButton:MovieClip;
      
      private var coActive:Boolean = false;
      
      private var coSerial:int = 0;
      
      private var coOwner:String = "";
      
      private var coGeneration:int = 0;
      
      private var coPending:Object = null;
      
      private var coCancel:Object = null;
      
      private var coDraft:Object = null;
      
      private var coRead:int = 0;
      
      private var coLoad:int = 0;
      
      private var coRevision:int = 0;
      
      private var coIndex:int = 0;
      
      private var coDirty:Boolean = false;
      
      private var coUnassign:Boolean = false;
      
      private var coMessage:String = "";
      
      private var coHeld:Object = {};
      
      private var coEntry:MovieClip;
      
      private var coPanel:Sprite;
      
      private var coRows:Array = [];
      
      private var coHelp:MovieClip;
      
      private var coFooter:MovieClip;
      
      private var coEditButton:MovieClip;
      
      private var coClearButton:MovieClip;
      
      private var coApplyButton:MovieClip;
      
      private var coBackButton:MovieClip;
      
      private var coConfirmHint:InputFeedbackButton;
      
      private var coFields:Array = ["runName","branchName","checkpointTitle","checkpointNote"];
      
      private var coLabels:Array = ["plannerRunName","plannerBranchName","plannerCheckpointTitle","plannerCheckpointNote"];
      
      private var jpPlanner:TravelerJourneyPlanner;
      
      private var jpResult:Object = null;
      
      private var jpProjection:Object = null;
      
      private var jpEpoch:int = 0;
      
      private var grPending:Object = null;
      
      private var grCache:Object = null;
      
      private var grLastToken:int = 0;
      
      private const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;
      
      private const GOTO_WORLD_HINT_SHOWN_Y:Number = 870;
      
      private const TOOLTIP_POS:Number = 1006;
      
      private const FAST_TRAVEL_ZOOM:Number = 1;
      
      private const DROPDOWN_POS_LEFT:Number = 138;
      
      private const DROPDOWN_POS_RIGHT:Number = 1200;
      
      private const LAYER_UNIVERSE:* = 0;
      
      private const LAYER_HUB:* = 1;
      
      private const LAYER_INTERIOR:* = 2;
      
      private const MAPNAME_SAFE_PADDING:Number = 10;
      
      public var tfDebugInfo:TextField;
      
      public var mcVisibleArea:MovieClip;
      
      public var mcUniverseMap:red.game.witcher3.menus.worldmap.UniverseMap;
      
      public var mcHubMap:red.game.witcher3.menus.worldmap.HubMap;
      
      public var mcInteriorMap:red.game.witcher3.menus.worldmap.InteriorMap;
      
      public var tooltipAnchor:Sprite;
      
      public var tooltipInstance:red.game.witcher3.tooltips.TooltipMap;
      
      public var userPinPanel:UserPinPanel;
      
      public var userPinPanelBackground:MovieClip;
      
      public var mcHubMapPinPanel:HubMapPinPanel;
      
      public var mcHubMapQuestTracker:MovieClip;
      
      public var mcHubMapQuestTrackerMain:MovieClip;
      
      public var mcGotoWorldMap:MovieClip;
      
      public var mapName:MovieClip;
      
      public var objectivesTitleHint:CurrentQuestMapHint;
      
      public var mcWorldMapButton:MovieClip;
      
      public var mcQTButtons:MovieClip;
      
      private var m_fastTravelPinData:Object;
      
      private var m_trackableMappinTag:uint;
      
      private var m_currentLayer:int = -1;
      
      private var m_currentState:String = "";
      
      private var m_blockNavigation:Boolean;
      
      private var m_loadingState:Boolean;
      
      private var m_action_Zoom:int = -1;
      
      private var m_action_QuestTrack:int = -1;
      
      private var m_action_FastTravel:int = -1;
      
      private var m_action_OpenRegion:int = -1;
      
      private var m_action_PlaceMappin:int = -1;
      
      private var m_action_MappinPanel:int = -1;
      
      private var m_action_Back:int = -1;
      
      private var m_action_NavigateFilters:int = -1;
      
      private var m_action_GotoPlayer:int = -1;
      
      private var m_action_GotoQuest:int = -1;
      
      private var m_action_GotoObjectives:int = -1;
      
      private var m_action_GotoFastTravel:int = -1;
      
      private var m_selectedPinData:StaticMapPinData;
      
      private var m_userPinPanelShown:Boolean;
      
      private var m_invalidateState:String;
      
      private var m_gotoWorldHintShown:Boolean;
      
      private var _pendingMapContext:MapContextEvent;
      
      private var m_isLMBDown:Boolean = false;
      
      private var m_lastLMBPos:Point = new Point();
      
      public var mcPointersCanvas:MovieClip;
      
      public var mcMapHitArea:Sprite;
      
      private var _lastVisitedHub:UniverseArea;
      
      private var cachedAreaName:String;
      
      public function MapMenu()
      {
         super();
         userPinPanel.visible = false;
         userPinPanelBackground.visible = false;
         mcHubMapPinPanel.visible = false;
         mcHubMapQuestTracker.visible = false;
         invalidateControlPanels();
         upToCloseEnabled = false;
         _enableInputValidation = true;
         _restrictDirectClosing = true;
         tfDebugInfo.visible = false;
         m_debugInfo = new MapDebugInfo();
         m_debugInfo.__mapMenu = this;
         mcHubMap.showGotoWorldHint = showGotoWorldHint;
         mcHubMap.showGotoPlayerPin = ShowGotoPlayerButton;
         mcHubMap.showGotoQuestPin = ShowGotoQuestButton;
         mcHubMap.enableUserPinPanel = enableUserPinPanel;
         mcHubMap.funcClearCategoryPanel = clearCategoryPanel;
         mcHubMap.funcInitializeCategoryPanel = initializeCategoryPanel;
         mcHubMap.funcUpdateCategoryPanel = updateCategoryPanel;
         mcHubMap.funcEnableCategoryPanel = enableCategoryPanel;
         mcHubMap.funcAddPinToCategoryPanel = addPinToCategoryPanel;
         mcHubMap.funcEnableQuestTracker = enableQuestTracker;
         mcHubMapPinPanel.funcCenterOnWorldPosition = centerOnWorldPosition;
         mcHubMapPinPanel.funcShowPinsFromCategory = showPinsFromCategory;
         mcHubMapPinPanel.funcIsAnimationRunning = isAnimationRunning;
         userPinPanel.enableUserPinPanel = enableUserPinPanel;
         userPinPanel.setUserMapPin = setUserMapPin;
         mcPointersCanvas.mouseChildren = false;
         mcPointersCanvas.mouseEnabled = false;
         (PinPointersManager.getInstance() as PinPointersManager).init(mcPointersCanvas);
      }
      
      public static function GetCurrGlobalMousePos() : Point
      {
         return m_currGlobalMousePos;
      }
      
      public static function GetCurrLocalMousePos() : Point
      {
         return m_currLocalMousePos;
      }
      
      public static function IsUsingGamepad() : Boolean
      {
         return m_isUsingGamepad;
      }
      
      public static function IsUsingMouse() : Boolean
      {
         return m_isUsingMouse;
      }
      
      private function wpLanguage() : String
      {
         var language:String = CoreComponent.gameLanguage;
         return language ? language.toUpperCase() : "EN";
      }
      
      private function wpText(key:String) : String
      {
         return CommonUtils.getLocalization("the_traveler_planner_" + key);
      }
      
      private function wpMakeRow() : MovieClip
      {
         var symbol:Class = getDefinitionByName("MC_HubMapQuestTracker_ObjSelector") as Class;
         var row:MovieClip = new symbol() as MovieClip;
         row.mouseChildren = false;
         row.buttonMode = true;
         row.addEventListener(MouseEvent.MOUSE_DOWN,wpStopMouse,false,0,true);
         row.addEventListener(MouseEvent.MOUSE_UP,wpStopMouse,false,0,true);
         return row;
      }
      
      private function wpInit() : void
      {
         wpEntry = wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_A,KeyCode.LEFT_MOUSE,wpText("planner"),1);
         wpEntry.clickable = true;
         wpEntry.mouseEnabled = true;
         wpEntry.mouseChildren = true;
         wpEntry.overrideTextColor = -1;
         wpEntry.y = mcQTButtons.btnChangeObj.y;
         wmRefreshPlannerEntry();
         wpEntry.addEventListener(ButtonEvent.CLICK,wpToggleClick,false,0,true);
         wpEntry.addEventListener(GestureEventEx.GESTURE_TAP,wpToggleClick,false,0,true);
         mcQTButtons.btnChangeQuest.addEventListener(ButtonEvent.CLICK,wpNativeTrackerInput,false,1,true);
         mcQTButtons.btnChangeQuest.addEventListener(GestureEventEx.GESTURE_TAP,wpNativeTrackerInput,false,1,true);
         mcQTButtons.btnChangeObj.addEventListener(ButtonEvent.CLICK,wpNativeTrackerInput,false,1,true);
         mcQTButtons.btnChangeObj.addEventListener(GestureEventEx.GESTURE_TAP,wpNativeTrackerInput,false,1,true);
         wpRebuildData();
         wpReady = true;
         wjInit();
         addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);
      }
      
      private function wpEnsurePanel() : void
      {
         if(wpPanel)
         {
            return;
         }
         wpPanel = new Sprite();
         wpPanel.visible = false;
         addChild(wpPanel);
         var i:int = 0;
         while(i < 4)
         {
            var row:MovieClip = wpMakeRow();
            row.name = "wpRow" + i;
            wpPanel.addChild(row);
            row.validateNow();
            row.addEventListener(MouseEvent.MOUSE_OVER,wpRowOver,false,0,true);
            row.addEventListener(MouseEvent.CLICK,wpRowClick,false,0,true);
            wpRows.push(row);
            i++;
         }
         wpInfo = wpMakeRow();
         wpInfo.mouseEnabled = false;
         wpPanel.addChild(wpInfo);
         wpInfo.validateNow();
         wpFooter = wpMakeRow();
         wpFooter.mouseEnabled = false;
         wpPanel.addChild(wpFooter);
         wpFooter.validateNow();
         wpSetText(wpFooter,"",false,true);
         wpFooter["tfObjective"].visible = false;
         wpUpHint = wpMakeHint(wpFooter,NavigationCode.DPAD_UP,KeyCode.UP,"");
         wpSelectHint = wpMakeHint(wpFooter,NavigationCode.DPAD_UP_DOWN,KeyCode.DOWN,wpText("select"));
         wpConfirmHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText("details"));
         wpBackHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_B,KeyCode.ESCAPE,wpText("map"));
      }
      
      private function wpMakeHint(parent:MovieClip, gpad:String, key:int, label:String, scale:Number = 0.75) : InputFeedbackButton
      {
         var symbol:Class = getDefinitionByName("InputFeedbackButtonRef") as Class;
         var button:InputFeedbackButton = new symbol() as InputFeedbackButton;
         parent.addChild(button);
         button.validateNow();
         button.clickable = false;
         button.mouseEnabled = false;
         button.mouseChildren = false;
         button.overrideTextColor = 12959925;
         button.label = label;
         button.scaleX = button.scaleY = scale;
         button.y = 18;
         button.setDataFromStage(gpad,key);
         return button;
      }
      
      private function wpLayoutHints(force:Boolean = false) : void
      {
         wmRefreshHints();
         if(!wpBackHint)
         {
            var entryInput:InputManager = InputManager.getInstance();
            var entryState:String = "entry:" + entryInput.isGamepad() + ":" + entryInput.gamepadType + ":" + entryInput.isMouse() + ":" + wpEntry.visible + ":" + wpLanguage();
            if(force || entryState != wpHintState)
            {
               wpHintState = entryState;
               wpEntry.label = wpText("planner");
               wmRefreshPlannerEntry();
               updateQTButtons();
            }
            return;
         }
         var input:InputManager = InputManager.getInstance();
         var gamepad:Boolean = input.isGamepad();
         var bodyField:TextField = wpInfo["tfObjective"] as TextField;
         var scrollable:Boolean = wpOpen && wpDetails && wpInfo.visible && bodyField.textHeight > bodyField.height - 4;
         var state:String = String(gamepad) + ":" + input.gamepadType + ":" + input.isMouse() + ":" + wpDetails + ":" + scrollable + ":" + wpEntry.visible + ":" + wpLanguage();
         if(!force && state == wpHintState)
         {
            return;
         }
         wpHintState = state;
         wpEntry.label = wpText("planner");
         wpConfirmHint.label = wpText(wmMove != null ? "manualMove" : "details");
         wmRefreshPlannerEntry();
         updateQTButtons();
         wpBackHint.label = wpText(wpDetails || wmDiscardConfirm || wmMove != null ? "list" : "map");
         wpSelectHint.visible = !wpDetails || scrollable;
         wpUpHint.visible = !gamepad && wpSelectHint.visible;
         wpSelectHint.label = wpText(wpDetails ? "scroll" : "select");
         wpConfirmHint.visible = !wpDetails && wpData.length > 0;
         wpBackHint.visible = true;
         cfAdjustHints();
         var left:Number = wpFooter["mcBackground"].x - 420 + 16;
         var cursor:Number = left;
         var line:Number = 0;
         var hints:Array = [wpUpHint,wpSelectHint,wpConfirmHint,wpBackHint];
         var i:int = 0;
         while(i < hints.length)
         {
            var button:InputFeedbackButton = hints[i] as InputFeedbackButton;
            button.updateDataFromStage();
            if(button.visible)
            {
               var width:Number = button.getViewWidth() * button.scaleX;
               if(cursor > left && cursor + width > left + 388)
               {
                  cursor = left;
                  line++;
               }
               button.x = cursor;
               button.y = 18 + line * 34;
               cursor += width + (button == wpUpHint ? 4 : 12);
            }
            i++;
         }
         wpFooter["mcBackground"].height = 36 + line * 34;
         wpFooter["mcBackground"].y = wpFooter["mcBackground"].height / 2;
      }
      
      private function wpUpdateLanguage() : void
      {
         var language:String = wpLanguage();
         if(language == wpLanguageState)
         {
            return;
         }
         wpLanguageState = language;
         wpHintState = "";
         if(wpBackHint)
         {
            wpDrawPreservingScroll();
         }
      }
      
      private function wpStopMouse(event:MouseEvent) : void
      {
         event.stopPropagation();
      }
      
      private function wpRebuildData() : void
      {
      }
      
      private function wpNativeQuestChanged(value:Object) : void
      {
         wjJournalChanged();
      }
      
      private function wpRequestData() : void
      {
         RefreshTravelerJournalBrowser(wjOwner,wjGeneration);
      }
      
      private function wpRequestTick(now:int) : void
      {
      }
      
      private function wpDrawPreservingScroll() : void
      {
         if(!wpInfo)
         {
            return;
         }
         var scroll:int = (wpInfo["tfObjective"] as TextField).scrollV;
         wpDraw();
         (wpInfo["tfObjective"] as TextField).scrollV = scroll;
      }
      
      private function wpReceiveSnapshot(snapshot:Object) : void
      {
      }
      
      private function wpStatus(item:Object) : String
      {
         if(item.state == "unrevealed")
         {
            return wpText("manualUnresolved");
         }
         if(item.state == "completed")
         {
            return wpText("completed");
         }
         if(item.state == "failed")
         {
            return wpText("failed");
         }
         return wpText("active");
      }
      
      private function wpFocusResult(data:Object, located:Boolean) : void
      {
         if(!data.hasOwnProperty("plannerObjectiveTag") || !wpOpen || wpData.length == 0)
         {
            return;
         }
         if(!data.hasOwnProperty("plannerRequestId"))
         {
            return;
         }
         var requestId:int = int(data.plannerRequestId);
         if(requestId < wpMinimumRequestId || requestId < wpAcceptedRequestId || requestId > wpRequestId)
         {
            return;
         }
         if(uint(data.plannerQuestTag) != wpQuestTag || uint(data.plannerObjectiveTag) != uint(wpData[wpIndex].tag))
         {
            return;
         }
         if(wpData[wpIndex].state != "active" || !wpData[wpIndex].hasPin)
         {
            return;
         }
         wpFocusMessage = located ? "focusShown" : "pinOutsideRegion";
         var scroll:int = (wpInfo["tfObjective"] as TextField).scrollV;
         wpDraw();
         (wpInfo["tfObjective"] as TextField).scrollV = scroll;
      }
      
      private function wpScrollDetails(event:MouseEvent) : void
      {
         if(!wpOpen || !wpDetails)
         {
            return;
         }
         event.stopImmediatePropagation();
         var tf:TextField = wpInfo["tfObjective"] as TextField;
         tf.scrollV -= event.delta;
      }
      
      private function wpUpdatePlacement(event:Event) : void
      {
         var hub:Boolean = IsLayer(LAYER_HUB) && !m_loadingState;
         wpEntry.visible = hub;
         if(wpPanel)
         {
            wpPanel.visible = hub && wpOpen;
         }
         wpUpdateLanguage();
         wpLayoutHints();
         var bar:Rectangle = mcQTButtons.mcBackground.getBounds(this);
         if(wpPanel)
         {
            wpPanel.x = bar.right - 20;
            wpPanel.y = bar.bottom + 8;
         }
         if(wpOpen)
         {
            mcHubMapQuestTracker.visible = false;
         }
         if((!hub || m_userPinPanelShown) && wpOpen)
         {
            wpClose();
         }
         wpRequestTick(getTimer());
      }
      
      private function wpToggleClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         if(wpOpen)
         {
            wpClose();
         }
         else
         {
            wpShow();
         }
      }
      
      private function wpNativeTrackerInput(event:Event) : void
      {
         wpClose();
      }
      
      private function wpActivateMouse() : void
      {
         if(wpMouseReady)
         {
            return;
         }
         wpInfo.mouseEnabled = true;
         wpInfo.addEventListener(MouseEvent.MOUSE_WHEEL,wpScrollDetails,false,0,true);
         wpFooter.mouseChildren = true;
         wpConfirmHint.clickable = true;
         wpConfirmHint.mouseEnabled = true;
         wpConfirmHint.mouseChildren = true;
         wpConfirmHint.addEventListener(ButtonEvent.CLICK,wpOpenDetailsClick,false,0,true);
         wpConfirmHint.addEventListener(GestureEventEx.GESTURE_TAP,wpOpenDetailsClick,false,0,true);
         wpBackHint.clickable = true;
         wpBackHint.mouseEnabled = true;
         wpBackHint.mouseChildren = true;
         wpBackHint.addEventListener(ButtonEvent.CLICK,wpBackClick,false,0,true);
         wpBackHint.addEventListener(GestureEventEx.GESTURE_TAP,wpBackClick,false,0,true);
         wpMouseReady = true;
      }
      
      private function wpShow() : void
      {
         if(!wpReady || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown)
         {
            return;
         }
         wjPrepareOpen();
         wpEnsurePanel();
         wpActivateMouse();
         wpRequestFailed = false;
         wpRequestAttempts = 0;
         wpFirstRequest = -1;
         wpLastRequest = getTimer() - 1000;
         wpMinimumRequestId = wpRequestId + 1;
         wpFocusMessage = "";
         wpDetails = false;
         wpDraw();
         wpTrackerVisible = mcHubMapQuestTracker.visible;
         wpOpen = true;
         mcHubMapQuestTracker.visible = false;
         wpPanel.visible = true;
         wpRequestData();
      }
      
      private function wpClose() : void
      {
         cfReset(true);
         ptPaneClosed();
         if(!wpOpen)
         {
            return;
         }
         wjClose();
         wpOpen = false;
         wpRequestPending = false;
         wpDetails = false;
         wpPanel.visible = false;
         mcHubMapQuestTracker.visible = wpTrackerVisible;
      }
      
      private function wpRowOver(event:MouseEvent) : void
      {
         if(wpDetails || wmRowOverHandled())
         {
            return;
         }
         var slot:int = wpRows.indexOf(event.currentTarget);
         if(slot < 0)
         {
            return;
         }
         var index:int = int(wpIndex / 4) * 4 + slot;
         if(index >= wpData.length)
         {
            return;
         }
         wpIndex = index;
         wpFocusMessage = "";
         wpDraw();
      }
      
      private function wpRowClick(event:MouseEvent) : void
      {
         event.stopImmediatePropagation();
         if(wpDetails || wmRowClickHandled())
         {
            return;
         }
         var slot:int = wpRows.indexOf(event.currentTarget);
         if(slot < 0)
         {
            return;
         }
         var index:int = int(wpIndex / 4) * 4 + slot;
         if(index >= wpData.length)
         {
            return;
         }
         wpIndex = index;
         wpFocusMessage = "";
         wpDraw();
         wpFocusSelected();
      }
      
      private function wpOpenDetailsClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         if(wmMove != null)
         {
            wmCommitMove();
            return;
         }
         if(wpOpen && !wpDetails)
         {
            wpConfirm();
         }
      }
      
      private function wpBackClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         if(!wpOpen)
         {
            return;
         }
         if(wmMove != null)
         {
            wmCancelMove(true);
            return;
         }
         if(wmDiscardConfirm)
         {
            wmDiscardConfirm = false;
            wpDrawPreservingScroll();
            return;
         }
         if(wpDetails)
         {
            wpDetails = false;
            wpDraw();
         }
         else
         {
            wpClose();
         }
      }
      
      private function wpSetText(row:MovieClip, text:String, selected:Boolean, body:Boolean = false, width:Number = 420, fontSize:Number = 0, color:int = -1, heightLimit:Number = 0) : void
      {
         row.setData({
            "objectiveName":text,
            "objectiveScriptName":0,
            "highlighted":false,
            "isQuestTracked":false
         });
         row.validateNow();
         var tf:TextField = row["tfObjective"] as TextField;
         var format:TextFormat = tf.defaultTextFormat;
         format.align = CoreComponent.isArabicAligmentMode ? "right" : "left";
         var resolvedFont:Number = 20;
         if(body)
         {
            resolvedFont = 18;
         }
         if(fontSize > 0)
         {
            resolvedFont = fontSize;
         }
         format.size = resolvedFont;
         format.leading = 2;
         tf.defaultTextFormat = format;
         tf.multiline = true;
         tf.wordWrap = true;
         tf.autoSize = "left";
         tf.width = width - 32;
         tf.htmlText = text;
         tf.setTextFormat(format);
         var resolvedColor:uint = 15657439;
         if(body)
         {
            resolvedColor = 12959925;
         }
         if(selected)
         {
            resolvedColor = 16171851;
         }
         if(color >= 0)
         {
            resolvedColor = uint(color);
         }
         tf.textColor = resolvedColor;
         tf.autoSize = "none";
         var heightCap:Number = 90;
         if(body)
         {
            heightCap = 132;
            if(wpDetails)
            {
               heightCap = 320;
            }
         }
         if(heightLimit > 0)
         {
            heightCap = heightLimit;
         }
         tf.height = Math.min(tf.textHeight + 6,heightCap);
         var background:MovieClip = row["mcBackground"] as MovieClip;
         background.width = width;
         background.height = Math.max(32,tf.height + 10);
         background.y = background.height / 2;
         background.alpha = wpDetails ? 1 : 0.95;
         tf.x = background.x - width + 16;
         tf.y = 5;
         var selection:MovieClip = row["mcSelection"] as MovieClip;
         if(selection)
         {
            selection.width = width;
            selection.height = background.height;
            selection.y = 0;
         }
         row["mcPinIcon"].visible = false;
         row["mcTrackIndicator"].visible = false;
         row.selected = selected;
      }
      
      private function wpDraw() : void
      {
         wjSelectCurrent();
         if(!wpBackHint)
         {
            return;
         }
         var page:int = int(wpIndex / 4) * 4;
         var offset:Number = 0;
         var i:int = 0;
         while(i < 4)
         {
            var row:MovieClip = wpRows[i] as MovieClip;
            var index:int = page + i;
            row.visible = !wpDetails && index < wpData.length;
            if(row.visible)
            {
               var item:Object = wpData[index];
               var title:String = String(index + 1) + ". " + item.title;
               if(item.state != "active")
               {
                  title = wpStatus(item) + " · " + item.title;
               }
               wmSetListRow(row,title,item,index == wpIndex);
               row.y = offset;
               offset += (row["mcBackground"] as MovieClip).height + 6;
            }
            i++;
         }
         var selected:Object = wpData.length > 0 ? wpData[wpIndex] : null;
         var info:String = wpText(wpHasSnapshot ? "noKnownObjectives" : "readingJournal");
         if(selected)
         {
            info = String(selected.title) + "<br>" + wpStatus(selected) + " · " + wpQuest.questName;
            if(wpFocusMessage != "")
            {
               info += "<br>" + wpText(wpFocusMessage);
            }
            if(wpQuest.description)
            {
               info += "<br><br>" + wpQuest.description;
            }
            if(wpDetails)
            {
               offset = wpDrawDetailHeaders(selected,offset);
               info = wpDrawDetailContext(selected);
            }
            info += "<br><br>" + wpText("incompleteMission");
         }
         if(wpRequestFailed && !(wpDetails && selected))
         {
            var failure:String = wpText("dataUnavailable");
            info = wpHasSnapshot ? info + "<br><br>" + failure : failure;
         }
         info = wmInfo(info);
         wpSetText(wpInfo,info,false,true,420,0,-1,wmInfoHeight());
         wpInfo.visible = !wpDetails || info != "";
         wpInfo.y = offset + 2;
         wpFooter.y = wpInfo.y + (wpInfo.visible ? wpInfo["mcBackground"].height : 0) + 6;
         wpLayoutHints(true);
         wmDraw();
         cfDraw();
      }
      
      private function wpDrawDetailHeaders(selected:Object, offset:Number) : Number
      {
         var objectiveHeader:MovieClip = wpRows[0] as MovieClip;
         objectiveHeader.visible = true;
         wpSetText(objectiveHeader,String(selected.title),false,false,420,22,16171851,108);
         objectiveHeader.y = offset;
         offset += objectiveHeader["mcBackground"].height + 4;
         var statusText:String = wpStatus(selected);
         if(wpFocusMessage != "")
         {
            statusText += " · " + wpText(wpFocusMessage);
         }
         else if(selected.state == "active" && !selected.hasPin)
         {
            statusText += " · " + wpText("noPin");
         }
         if(wpRequestFailed)
         {
            statusText += "<br>" + wpText("dataUnavailable");
         }
         var feedback:MovieClip = wpRows[1] as MovieClip;
         feedback.visible = true;
         wpSetText(feedback,statusText,false,true,420,16,12959925,84);
         feedback.y = offset;
         offset += feedback["mcBackground"].height + 6;
         var questHeader:MovieClip = wpRows[2] as MovieClip;
         questHeader.visible = true;
         wpSetText(questHeader,String(wpQuest.questName),false,true,420,18,12429954,60);
         questHeader.y = offset;
         return offset + (questHeader["mcBackground"].height + 6);
      }
      
      private function wpDrawDetailContext(selected:Object) : String
      {
         return wjDetailBody(selected);
      }
      
      private function wpConfirm() : void
      {
         if(wpData.length == 0)
         {
            return;
         }
         wpDetails = true;
         wpFocusMessage = "";
         wpDraw();
         wpFocusSelected();
      }
      
      private function wpFocusSelected() : void
      {
         wjRequestSelected();
      }
      
      private function wpHandleInput(event:InputEvent) : Boolean
      {
         if(!wpReady || event.handled || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown)
         {
            return false;
         }
         var d:InputDetails = event.details;
         var down:Boolean = d.value == InputValue.KEY_DOWN;
         var up:Boolean = d.value == InputValue.KEY_UP;
         if(!wpOpen)
         {
            return false;
         }
         if(wmNativeReservedInput(d.code))
         {
            wpClose();
            return false;
         }
         if(cfHandleInput(event))
         {
            return true;
         }
         if(wmHandleInput(event))
         {
            return true;
         }
         var mouser:Boolean = InputManager.getInstance().gamepadType == EInputDeviceType.IDT_Switch2_Mouser;
         var nativeObjective:Boolean = d.code == KeyCode.G || !mouser && d.code == KeyCode.PAD_RIGHT_TRIGGER || mouser && d.code == KeyCode.PAD_RIGHT_STICK_DOWN;
         if(d.code == KeyCode.F || d.code == KeyCode.PAD_LEFT_TRIGGER || nativeObjective)
         {
            wpClose();
            return false;
         }
         if(d.code == KeyCode.ESCAPE || d.code == KeyCode.PAD_B_CIRCLE)
         {
            if(up)
            {
               if(wpDetails)
               {
                  wpDetails = false;
                  wpDraw();
               }
               else
               {
                  wpClose();
               }
            }
         }
         else if(d.code == KeyCode.ENTER || d.code == KeyCode.PAD_A_CROSS)
         {
            if(down && !wpDetails)
            {
               wpConfirm();
            }
         }
         else if(d.code == KeyCode.UP || d.code == KeyCode.PAD_DIGIT_UP)
         {
            if(down && wpDetails)
            {
               --(wpInfo["tfObjective"] as TextField).scrollV;
            }
            else if(down && wpData.length > 0)
            {
               wpIndex = (wpIndex + wpData.length - 1) % wpData.length;
               wpFocusMessage = "";
               wpDraw();
            }
         }
         else
         {
            if(!(d.code == KeyCode.DOWN || d.code == KeyCode.PAD_DIGIT_DOWN))
            {
               return false;
            }
            if(down && wpDetails)
            {
               ++(wpInfo["tfObjective"] as TextField).scrollV;
            }
            else if(down && wpData.length > 0)
            {
               wpIndex = (wpIndex + 1) % wpData.length;
               wpFocusMessage = "";
               wpDraw();
            }
         }
         event.handled = true;
         event.stopImmediatePropagation();
         return true;
      }
      
      private function trpBeginDiagnostics(token:int) : void
      {
         trpDiagnosticToken = token;
         trpDiagnosticCount = 0;
         trpDiagnosticStatus = "request_started";
         trpReportedRender = false;
         trpReportedIntersection = -1;
      }
      
      private function trpReceipt(stageName:String, details:String) : void
      {
         if(trpDiagnosticToken <= 0)
         {
            return;
         }
         trpDiagnosticStatus = "TRAVELER_ROUTE_UI|token=" + trpDiagnosticToken + "|stage=" + stageName + "|" + details;
         if(trpDiagnosticCount >= 16)
         {
            return;
         }
         trpDiagnosticCount += 1;
         trace(trpDiagnosticStatus);
      }
      
      public function GetTravelerRouteProbeStatus() : String
      {
         return trpDiagnosticStatus;
      }
      
      private function trpFail(reason:String) : void
      {
         trpReceipt("clear","reason=" + reason);
         ClearTravelerRouteProbe();
      }
      
      private function trpConfigureMap(mapSize:Number, textureSize:int, imagePath:String) : void
      {
         trpInvalidateMap();
         if(trpGeneration == 2147483647)
         {
            return;
         }
         trpGeneration += 1;
         if(!isFinite(mapSize) || mapSize < 1 || mapSize > 2147483647 || textureSize <= 0 || !imagePath)
         {
            return;
         }
         trpMapSize = int(mapSize);
         trpTextureSize = textureSize;
         trpArea = imagePath;
         trpConfigured = true;
      }
      
      public function GetTravelerRouteProbeGeneration() : int
      {
         if(!trpConfigured)
         {
            return 0;
         }
         return trpGeneration;
      }
      
      public function SetTravelerRouteProbe(points:Array, expectedArea:String, generation:int) : void
      {
         ClearTravelerRouteProbe();
         if(!trpConfigured || generation <= 0 || generation != trpGeneration || expectedArea != trpArea)
         {
            trpFail("display_identity");
            return;
         }
         if(!points || points.length < 2 || points.length > 64 || !IsLayer(LAYER_HUB) || m_loadingState)
         {
            trpFail("display_context_or_count");
            return;
         }
         var copied:Array = [];
         var i:int = 0;
         while(i < points.length)
         {
            var p:Object = points[i];
            if(!p || typeof p != "object" || p is Array || p.source != "the-traveler-owned-fixture")
            {
               trpFail("display_point_record");
               return;
            }
            if(typeof p.x != "number" || typeof p.y != "number" || typeof p.z != "number")
            {
               trpFail("display_point_type");
               return;
            }
            if(!isFinite(p.x) || !isFinite(p.y) || !isFinite(p.z))
            {
               trpFail("display_point_nonfinite");
               return;
            }
            if(Math.abs(p.x) > 1000000 || Math.abs(p.y) > 1000000 || Math.abs(p.z) > 1000000)
            {
               trpFail("display_point_envelope");
               return;
            }
            copied.push({
               "x":p.x,
               "y":p.y,
               "z":p.z,
               "source":p.source
            });
            i++;
         }
         if(!mcHubMap || !mcHubMap.mcHubMapPinContainer || mcHubMap.mcHubMapPinContainer.parent != mcHubMap)
         {
            trpFail("display_pin_parent");
            return;
         }
         if(!mcHubMap.mcHubMapZoomContainer || !mcHubMap.mcHubMapZoomContainer.mcHubMapContainer || !mcVisibleArea)
         {
            trpFail("display_container_missing");
            return;
         }
         trpRoot = new Sprite();
         trpRoot.name = "theTravelerOwnedRouteProbe";
         trpRoot.mouseEnabled = false;
         trpRoot.mouseChildren = false;
         trpLine = new Sprite();
         trpLine.mouseEnabled = false;
         trpLine.mouseChildren = false;
         trpMask = new Sprite();
         trpMask.mouseEnabled = false;
         trpMask.mouseChildren = false;
         trpRoot.addChild(trpLine);
         trpRoot.addChild(trpMask);
         trpLine.mask = trpMask;
         mcHubMap.addChild(trpRoot);
         trpPoints = copied;
         var crosshairIndex:int = -1;
         if(mcHubMap.mcHubMapCrosshair && mcHubMap.mcHubMapCrosshair.parent == mcHubMap)
         {
            crosshairIndex = mcHubMap.getChildIndex(mcHubMap.mcHubMapCrosshair);
         }
         trpReceipt("display_attached","count=" + copied.length + "|root_index=" + mcHubMap.getChildIndex(trpRoot) + "|pin_index=" + mcHubMap.getChildIndex(mcHubMap.mcHubMapPinContainer) + "|crosshair_index=" + crosshairIndex + "|placement=above-native-markers");
         trpRender();
         if(trpRoot)
         {
            addEventListener(Event.ENTER_FRAME,trpFrame,false,0,true);
         }
      }
      
      public function ClearTravelerRouteProbe() : void
      {
         removeEventListener(Event.ENTER_FRAME,trpFrame);
         if(trpLine)
         {
            trpLine.mask = null;
         }
         if(trpRoot && trpRoot.parent)
         {
            trpRoot.parent.removeChild(trpRoot);
         }
         trpRoot = null;
         trpLine = null;
         trpMask = null;
         trpPoints = null;
         trpGeometry = "";
      }
      
      private function trpInvalidateMap() : void
      {
         ClearTravelerRouteProbe();
         trpConfigured = false;
         trpArea = "";
         trpMapSize = 0;
         trpTextureSize = 0;
      }
      
      private function trpClose() : void
      {
         trpInvalidateMap();
      }
      
      private function trpFrame(event:Event) : void
      {
         if(!IsLayer(LAYER_HUB) || m_loadingState || !trpConfigured)
         {
            trpFail("render_context");
            return;
         }
         trpRender();
      }
      
      private function trpRender() : void
      {
         if(!trpRoot || !trpPoints || !mcHubMap || trpRoot.parent != mcHubMap || !mcHubMap.mcHubMapZoomContainer || !mcHubMap.mcHubMapZoomContainer.mcHubMapContainer || !mcVisibleArea)
         {
            trpFail("render_hierarchy");
            return;
         }
         var container:Object = mcHubMap.mcHubMapZoomContainer.mcHubMapContainer;
         var bounds:Rectangle = mcVisibleArea.getBounds(trpRoot);
         if(!isFinite(bounds.x) || !isFinite(bounds.y) || !isFinite(bounds.width) || !isFinite(bounds.height) || bounds.width <= 0 || bounds.height <= 0)
         {
            trpFail("render_viewport");
            return;
         }
         var signature:String = bounds.x + "," + bounds.y + "," + bounds.width + "," + bounds.height;
         var projected:Array = [];
         var minX:Number = Number.POSITIVE_INFINITY;
         var minY:Number = Number.POSITIVE_INFINITY;
         var maxX:Number = Number.NEGATIVE_INFINITY;
         var maxY:Number = Number.NEGATIVE_INFINITY;
         var worldToMap:Number = 2 * trpTextureSize / trpMapSize;
         var i:int = 0;
         while(i < trpPoints.length)
         {
            var world:Object = trpPoints[i];
            var global:Point = container.localToGlobal(new Point(world.x * worldToMap,-world.y * worldToMap));
            var local:Point = trpRoot.globalToLocal(global);
            if(!isFinite(local.x) || !isFinite(local.y))
            {
               trpFail("render_projection_nonfinite");
               return;
            }
            minX = Math.min(minX,local.x);
            minY = Math.min(minY,local.y);
            maxX = Math.max(maxX,local.x);
            maxY = Math.max(maxY,local.y);
            projected.push(local);
            signature += ";" + local.x + "," + local.y;
            i++;
         }
         if(signature == trpGeometry)
         {
            return;
         }
         trpGeometry = signature;
         trpMask.graphics.clear();
         trpMask.graphics.beginFill(16777215,1);
         trpMask.graphics.drawRect(bounds.x,bounds.y,bounds.width,bounds.height);
         trpMask.graphics.endFill();
         trpLine.graphics.clear();
         trpLine.graphics.lineStyle(3,15251544,0.9);
         trpLine.graphics.moveTo(projected[0].x,projected[0].y);
         i = 1;
         while(i < projected.length)
         {
            trpLine.graphics.lineTo(projected[i].x,projected[i].y);
            i++;
         }
         trpLine.graphics.beginFill(15251544,0.95);
         trpLine.graphics.drawCircle(projected[0].x,projected[0].y,3.5);
         trpLine.graphics.drawCircle(projected[projected.length - 1].x,projected[projected.length - 1].y,3.5);
         trpLine.graphics.endFill();
         var intersection:int = maxX + 3.5 >= bounds.x && minX - 3.5 <= bounds.x + bounds.width && maxY + 3.5 >= bounds.y && minY - 3.5 <= bounds.y + bounds.height ? 1 : 0;
         if(!trpReportedRender || intersection != trpReportedIntersection)
         {
            trpReportedRender = true;
            trpReportedIntersection = intersection;
            trpReceipt("draw_commands_issued","count=" + projected.length + "|projected_bounds=" + minX + "," + minY + "," + maxX + "," + maxY + "|viewport=" + bounds.x + "," + bounds.y + "," + bounds.width + "," + bounds.height + "|viewport_aabb_intersection=" + intersection + "|root_visible=" + trpRoot.visible + "|root_alpha=" + trpRoot.alpha + "|hub_visible=" + mcHubMap.visible + "|hub_alpha=" + mcHubMap.alpha + "|line_visible=" + trpLine.visible + "|line_alpha=" + trpLine.alpha + "|owned_mask=" + (trpLine.mask == trpMask));
         }
      }
      
      private function trdInit() : void
      {
         trdCancel();
         trdActive = true;
         addEventListener(Event.REMOVED_FROM_STAGE,trdRemoved,false,0,true);
         if(trdRegistered)
         {
            return;
         }
         trdRegistered = true;
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.traveler.route.probe",[trdReceive]));
      }
      
      private function trdInteger(value:Object, minimum:Number, maximum:Number) : Boolean
      {
         return typeof value == "number" && Boolean(isFinite(value)) && value >= minimum && value <= maximum && Math.floor(value) == value;
      }
      
      private function trdContext() : Boolean
      {
         return trdActive && stage != null && trpConfigured && trdExpectedGeneration > 0 && trpGeneration == trdExpectedGeneration && trpArea == trdExpectedArea && IsLayer(LAYER_HUB) && !m_loadingState;
      }
      
      private function trdFresh() : Boolean
      {
         var now:Number = getTimer();
         if(!trdInteger(now,0,2147483647) || trdRequestedAt < 0 || now < trdRequestedAt)
         {
            return false;
         }
         return now - trdRequestedAt <= 2000;
      }
      
      private function trdCancel(reason:String = "cancel") : void
      {
         var oldToken:int = trdPending ? trdToken : 0;
         if(trdPending || trdQueued || trpRoot)
         {
            trpReceipt("clear","reason=" + reason);
         }
         removeEventListener(Event.ENTER_FRAME,trdFrame);
         trdPending = false;
         trdQueued = null;
         trdToken = 0;
         trdExpectedGeneration = 0;
         trdExpectedArea = "";
         trdExpectedWorld = "";
         trdRequestedAt = -1;
         ClearTravelerRouteProbe();
         if(oldToken > 0)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnTravelerRouteProbeCancel",[oldToken]));
         }
      }
      
      private function trdClose() : void
      {
         trdCancel("close");
         trdActive = false;
         removeEventListener(Event.REMOVED_FROM_STAGE,trdRemoved);
      }
      
      private function trdRemoved(event:Event) : void
      {
         if(event.target != this)
         {
            return;
         }
         trdClose();
         trpClose();
      }
      
      private function trdRejectAccepted(token:int, reason:String) : void
      {
         trpReceipt("rejected","reason=" + reason);
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnTravelerRouteProbeRejected",[token,reason]));
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnTravelerRouteProbeCancel",[token]));
      }
      
      public function RequestTravelerRouteProbe(token:int, worldPath:String, dx:int, dy:int, mapSize:Number, textureSize:int, imagePath:String) : void
      {
         var now:Number;
         if(!trdInteger(token,1,2147483647) || token <= trdLastToken)
         {
            return;
         }
         trdLastToken = token;
         trdCancel("new_request");
         trpBeginDiagnostics(token);
         if(!trdActive)
         {
            trdRejectAccepted(token,"inactive");
            return;
         }
         if(stage == null)
         {
            trdRejectAccepted(token,"stage_unavailable");
            return;
         }
         if(!IsLayer(LAYER_HUB))
         {
            trdRejectAccepted(token,"wrong_layer");
            return;
         }
         if(m_loadingState)
         {
            trdRejectAccepted(token,"loading");
            return;
         }
         if(typeof worldPath != "string" || !worldPath || worldPath.length > 512)
         {
            trdRejectAccepted(token,"invalid_world");
            return;
         }
         if(!trdInteger(dx,-2,2) || !trdInteger(dy,-2,2) || dx == 0 && dy == 0)
         {
            trdRejectAccepted(token,"invalid_target");
            return;
         }
         if(typeof mapSize != "number" || !isFinite(mapSize) || mapSize < 1 || mapSize > 2147483647)
         {
            trdRejectAccepted(token,"invalid_map_size");
            return;
         }
         if(!trdInteger(textureSize,1,2147483647))
         {
            trdRejectAccepted(token,"invalid_texture_size");
            return;
         }
         if(typeof imagePath != "string" || !imagePath || imagePath.length > 512)
         {
            trdRejectAccepted(token,"invalid_image_path");
            return;
         }
         now = getTimer();
         if(!trdInteger(now,0,2147483647))
         {
            trdRejectAccepted(token,"invalid_clock");
            return;
         }
         trpConfigureMap(mapSize,textureSize,imagePath);
         if(!trpConfigured)
         {
            trdRejectAccepted(token,"map_configuration_unavailable");
            return;
         }
         trdToken = token;
         trdExpectedGeneration = trpGeneration;
         trdExpectedArea = trpArea;
         trdExpectedWorld = worldPath;
         trdRequestedAt = now;
         trdPending = true;
         addEventListener(Event.ENTER_FRAME,trdFrame,false,0,true);
         trpReceipt("request_dispatched","generation=" + trdExpectedGeneration);
         trdDispatching = true;
         try
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnTravelerRouteProbeRequest",[token,trdExpectedGeneration,trdExpectedArea,worldPath,dx,dy]));
         }
         finally
         {
            trdDispatching = false;
         }
      }
      
      private function trdReceive(data:Object) : void
      {
         if(trdReceiving)
         {
            return;
         }
         trpReceipt("receive_called","pending=" + trdPending + "|data_type=" + typeof data + "|array=" + (data is Array));
         trdReceiving = true;
         try
         {
            trdReceiveChecked(data);
         }
         finally
         {
            trdReceiving = false;
         }
      }
      
      private function trdReceiveChecked(data:Object) : void
      {
         if(!trdPending || !data || typeof data != "object" || data is Array)
         {
            return;
         }
         var token:int = trdToken;
         var generation:int = trdExpectedGeneration;
         var area:String = trdExpectedArea;
         var world:String = trdExpectedWorld;
         var responseToken:Object = data.token;
         var responseGeneration:Object = data.generation;
         if(!trdInteger(responseToken,1,2147483647) || !trdInteger(responseGeneration,1,2147483647))
         {
            trpReceipt("receive_ignored","reason=invalid_identity_type_or_value|token_type=" + typeof responseToken + "|generation_type=" + typeof responseGeneration);
            return;
         }
         if(responseToken != token || responseGeneration != generation)
         {
            trpReceipt("receive_ignored","reason=foreign_identity");
            return;
         }
         var image:Object = data.imagePath;
         var responseWorld:Object = data.worldPath;
         var status:Object = data.status;
         var records:Object = data.points;
         if(!trdSameSession(token,generation,area,world))
         {
            return;
         }
         if(typeof image == "string" && image != area)
         {
            return;
         }
         if(typeof responseWorld == "string" && responseWorld != world)
         {
            return;
         }
         trpReceipt("received_matching","records_type=" + typeof records + "|array=" + (records is Array) + "|count=" + (records is Array ? records.length : -1) + "|status_type=" + typeof status);
         if(!trdContext())
         {
            trdCancel("driver_context");
            return;
         }
         if(!trdFresh())
         {
            trdCancel("freshness");
            return;
         }
         if(typeof image != "string" || typeof responseWorld != "string" || typeof status != "string" || status != "ok" || !(records is Array) || records.length < 2 || records.length > 25)
         {
            trdCancel("response_metadata_or_count");
            return;
         }
         var count:int = int(records.length);
         var copied:Array = [];
         var i:int = 0;
         while(i < count)
         {
            var p:Object = records[i];
            if(!p || typeof p != "object" || p is Array)
            {
               if(trdSameSession(token,generation,area,world))
               {
                  trdCancel("response_point_record");
               }
               return;
            }
            var x:Object = p.x;
            var y:Object = p.y;
            var z:Object = p.z;
            var marker:Object = p.source;
            if(typeof marker != "string" || marker != "the-traveler-owned-fixture" || typeof x != "number" || typeof y != "number" || typeof z != "number" || !isFinite(x) || !isFinite(y) || !isFinite(z) || Math.abs(x) > 1000000 || Math.abs(y) > 1000000 || Math.abs(z) > 1000000)
            {
               if(trdSameSession(token,generation,area,world))
               {
                  trdCancel("response_point_values");
               }
               return;
            }
            copied.push({
               "x":x,
               "y":y,
               "z":z,
               "source":marker
            });
            i++;
         }
         if(!trdSameSession(token,generation,area,world))
         {
            return;
         }
         if(!trdContext())
         {
            trdCancel("driver_context");
            return;
         }
         if(!trdFresh())
         {
            trdCancel("freshness");
            return;
         }
         trdQueued = copied;
         trpReceipt("queued","count=" + copied.length);
      }
      
      private function trdSameSession(token:int, generation:int, area:String, world:String) : Boolean
      {
         return trdPending && trdToken == token && trdExpectedGeneration == generation && trdExpectedArea == area && trdExpectedWorld == world;
      }
      
      private function trdFrame(event:Event) : void
      {
         if(trdDispatching || trdReceiving)
         {
            return;
         }
         if(!trdPending)
         {
            removeEventListener(Event.ENTER_FRAME,trdFrame);
            return;
         }
         if(!trdContext())
         {
            trdCancel("driver_context");
            return;
         }
         if(!trdFresh())
         {
            trdCancel("freshness");
            return;
         }
         if(!trdQueued)
         {
            return;
         }
         var copied:Array = trdQueued;
         var area:String = trdExpectedArea;
         var generation:int = trdExpectedGeneration;
         trdQueued = null;
         trdPending = false;
         removeEventListener(Event.ENTER_FRAME,trdFrame);
         trpReceipt("frame_consumed","count=" + copied.length + "|generation=" + generation);
         SetTravelerRouteProbe(copied,area,generation);
      }
      
      private function wjStartDiagnostics(request:int) : void
      {
         wjDiagnosticRequest = request;
         wjDiagnosticCount = 0;
         wjDiagnosticSeen = {};
      }
      
      private function wjDiagnosticCode(value:String) : String
      {
         return value == null ? "none" : value.replace(/[^A-Za-z0-9_.:-]/g,"_").substr(0,80);
      }
      
      private function wjReceipt(stageName:String, reason:String, count:int = -1, incoming:int = 0) : void
      {
         if(wjDiagnosticCount >= 16)
         {
            return;
         }
         var transition:String = "$" + stageName + "|" + reason + "|" + count + "|" + incoming + "|" + wjGeneration;
         if(wjDiagnosticSeen[transition] === true)
         {
            return;
         }
         wjDiagnosticSeen[transition] = true;
         ++wjDiagnosticCount;
         trace("TRAVELER_JOURNAL_UI|stage=" + wjDiagnosticCode(stageName) + "|request=" + wjDiagnosticRequest + "|owner=" + wjDiagnosticCode(wjOwner) + "|generation=" + wjGeneration + "|seed=" + wjDiagnosticCode(wjDiagnosticSeed) + "|reason=" + wjDiagnosticCode(reason) + "|count=" + count + "|incoming=" + incoming);
      }
      
      private function wjIncomingToken(envelope:Object) : int
      {
         return envelope != null && typeof envelope == "object" && !(envelope is Array) && wjInteger(envelope.requestId,1) ? int(envelope.requestId) : 0;
      }
      
      private function wjInteger(value:Object, minimum:Number) : Boolean
      {
         return typeof value == "number" && Boolean(isFinite(Number(value))) && Number(value) >= minimum && Number(value) <= 2147483647 && Math.floor(Number(value)) == Number(value);
      }
      
      private function wjUsable() : Boolean
      {
         return wjLive && stage != null && wpOpen && wpReady && IsLayer(LAYER_HUB) && !m_loadingState && !m_blockNavigation && !m_userPinPanelShown;
      }
      
      private function wjInit() : void
      {
         rpInit();
         if(wjLive)
         {
            return;
         }
         wjLive = true;
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.manual.selection",[wmReceive]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.journal.catalogue",[wjReceiveCatalogue]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.objective.details",[wjReceiveDetails]));
         addEventListener(Event.ENTER_FRAME,wjFrame,false,0,true);
         addEventListener(Event.REMOVED_FROM_STAGE,wjRemoved,false,0,true);
      }
      
      private function wjNextNonce() : int
      {
         if(wjNonce == 2147483647)
         {
            return 0;
         }
         ++wjNonce;
         return wjNonce;
      }
      
      private function wjCancelDetail() : void
      {
         var nonce:int = wjDetailRequest;
         var requestContext:String = wjDetailContext;
         wjDetailRequest = 0;
         wjDetailContext = wjDetailQuest = wjDetailObjective = "";
         wjFocusIntent = false;
         wjFocusFeedback = "";
         if(nonce > 0)
         {
            wjReceipt("detail_cancel","owned_request",-1,nonce);
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelJournalBrowserRequest",[nonce,requestContext]));
         }
      }
      
      private function wjPrepareOpen() : void
      {
         wjCancelDetail();
         wjBrowser.close();
         wjPendingSeed = "";
         wjOwnerWanted = true;
         wjRefreshWanted = wjDetailWanted = wjWantFocus = false;
         wjRequestStarted = wjLastTick = -1;
         wjClockFailed = false;
         wjSelectedQuest = wjSelectedObjective = "";
         wpHasSnapshot = false;
         wpData = [];
         wpQuest = {
            "questName":"",
            "description":"",
            "objectives":[]
         };
         wpQuestTag = 0;
      }
      
      public function ConfigureTravelerJournalBrowser(seed:Object, sourceOwner:Object, bindingGeneration:Object) : void
      {
         if(typeof seed != "string" || seed !== wjPendingSeed || wjPendingSeed == "")
         {
            wjReceipt("configure_rejected","foreign_seed");
            return;
         }
         wjPendingSeed = "";
         if(!wjUsable())
         {
            wjReceipt("configure_rejected","map_unavailable");
            return;
         }
         if(typeof sourceOwner != "string" || sourceOwner.length > 80 || !/^journal-browser:[1-9][0-9]*$/.test(String(sourceOwner)) || !wjInteger(bindingGeneration,1))
         {
            wjReceipt("configure_rejected","invalid_owner_generation");
            return;
         }
         var result:Object = wjBrowser.open(sourceOwner,bindingGeneration);
         if(result.applied !== true)
         {
            wjReceipt("configure_rejected",String(result.reason));
            return;
         }
         wmBind(sourceOwner,bindingGeneration);
         wjOwner = String(sourceOwner);
         wjGeneration = int(bindingGeneration);
         wjRequestStarted = -1;
         wjRefreshWanted = true;
         wjRenderWanted = true;
         wjReceipt("configure_accepted","owned_binding");
      }
      
      private function wjClose() : void
      {
         coClose();
         rsClose(false);
         ndReset();
         rpCancel();
         var hadContext:Boolean = wjBrowser.getView().phase != "closed" || wjPendingSeed != "" || wjOwnerWanted || wjDetailRequest > 0;
         if(hadContext)
         {
            wjReceipt("close","owned_context");
         }
         wmClose();
         wjCancelDetail();
         var oldOwner:String = wjOwner;
         var oldGeneration:int = wjGeneration;
         wjBrowser.close();
         wjPendingSeed = "";
         wjOwnerWanted = wjRefreshWanted = wjDetailWanted = wjWantFocus = wjRenderWanted = false;
         wjRequestStarted = -1;
         if(oldOwner != "" && oldGeneration > 0)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCloseJournalBrowser",[oldOwner,oldGeneration]));
         }
      }
      
      private function wjInvalidate(reason:String = "map_context_changed") : void
      {
         wjReceipt("context_invalidated",reason);
         wjClose();
         wpHasSnapshot = false;
         wpData = [];
         wpQuest = {
            "questName":"",
            "description":"",
            "objectives":[]
         };
         wpRequestFailed = wpOpen;
         wjRenderWanted = wpOpen;
      }
      
      private function wjDestroy() : void
      {
         if(!wjLive)
         {
            return;
         }
         wjClose();
         wjLive = false;
         removeEventListener(Event.ENTER_FRAME,wjFrame);
         removeEventListener(Event.REMOVED_FROM_STAGE,wjRemoved);
      }
      
      private function wjRemoved(event:Event) : void
      {
         wjDestroy();
      }
      
      private function wjReceiveCatalogue(envelope:Object) : void
      {
         var incoming:int = wjIncomingToken(envelope);
         wjReceipt("catalogue_receive","callback",-1,incoming);
         if(!wjUsable())
         {
            wjReceipt("catalogue_rejected","map_unavailable",-1,incoming);
            return;
         }
         var result:Object = wjBrowser.acceptSnapshot(envelope);
         wmCatalogueReceive(envelope);
         wjReceipt(result.applied === true ? "catalogue_accepted" : "catalogue_rejected",result.applied === true ? "complete_snapshot" : String(result.reason),result.applied === true ? int(wjBrowser.getView().count) : -1,incoming);
         if(result.applied === true)
         {
            wpRequestFailed = false;
            wpRequestAttempts = 0;
            wjRequestStarted = -1;
            wjRenderWanted = true;
         }
         else if(wjBrowser.getView().phase == "failed")
         {
            wpRequestFailed = true;
            wjRequestStarted = -1;
            wjRenderWanted = true;
         }
      }
      
      private function wjReceiveDetails(envelope:Object) : void
      {
         var incoming:int = wjIncomingToken(envelope);
         wjReceipt("details_receive","callback",-1,incoming);
         if(!wjUsable())
         {
            wjReceipt("details_rejected","map_unavailable",-1,incoming);
            return;
         }
         var result:Object = wjBrowser.acceptDetails(envelope);
         wjReceipt(result.applied === true ? "details_accepted" : "details_rejected",result.applied === true ? "native_prose" : String(result.reason),-1,incoming);
         if(result.applied === true || wjBrowser.getView().detailsPhase == "failed" || wjBrowser.getView().phase == "failed")
         {
            if(result.applied === true)
            {
               wpRequestFailed = false;
            }
            wjRequestStarted = -1;
            wjRenderWanted = true;
            if(wjBrowser.getView().phase == "failed")
            {
               wjCancelDetail();
               wpRequestFailed = true;
            }
            if(wjBrowser.getView().detailsPhase == "failed")
            {
               wjDetailWanted = wjWantFocus = false;
               wpRequestFailed = true;
               if(wjBrowser.getView().detailsNativeReason == "no_pin")
               {
                  wjFocusFeedback = "noPin";
               }
            }
         }
      }
      
      public function RefreshTravelerJournalBrowser(sourceOwner:Object, bindingGeneration:Object) : void
      {
         if(!wjUsable() || wjClockFailed || wjOwnerWanted || wjPendingSeed != "" || typeof sourceOwner != "string" || sourceOwner !== wjOwner || wjOwner == "" || !wjInteger(bindingGeneration,1) || bindingGeneration !== wjGeneration)
         {
            wjReceipt("refresh_rejected","stale_or_invalid");
            return;
         }
         wjReceipt("refresh_accepted","owned_binding");
         wjClose();
         wjPrepareOpen();
         wpDrawPreservingScroll();
      }
      
      private function wjJournalChanged() : void
      {
         if(!wjUsable())
         {
            return;
         }
         wjInvalidate("native_quest_notification");
         wpDrawPreservingScroll();
      }
      
      private function wjFrame(event:Event) : void
      {
         if(!wjUsable() || wjClockFailed)
         {
            return;
         }
         var now:int = getTimer();
         if(now < 0 || wjLastTick >= 0 && now < wjLastTick)
         {
            wjReceipt("request_failed","invalid_clock");
            wjClose();
            wjClockFailed = true;
            wpHasSnapshot = false;
            wpRequestFailed = true;
            wpData = [];
            wpDrawPreservingScroll();
            return;
         }
         wjLastTick = now;
         if(wmFrame(now))
         {
            return;
         }
         if(wjRequestStarted >= 0 && now - wjRequestStarted >= 3000)
         {
            wjReceipt("request_failed","timeout");
            var timed:Object = wjBrowser.getView();
            if(timed.phase == "refreshing")
            {
               wjBrowser.failRefresh(timed.requestId,timed.context);
            }
            if(timed.detailsPhase == "pending")
            {
               wjBrowser.failDetailsRefresh(wjDetailRequest,wjDetailContext);
            }
            wjCancelDetail();
            wjPendingSeed = "";
            wjRequestStarted = -1;
            wpRequestFailed = true;
            wjRenderWanted = true;
         }
         if(wjRenderWanted)
         {
            wjRenderWanted = false;
            wjPublishRows();
         }
         if(wjOwnerWanted && wjPendingSeed == "")
         {
            if(wjSeedCounter == 2147483647)
            {
               return;
            }
            wjOwnerWanted = false;
            ++wjSeedCounter;
            wjPendingSeed = "open:" + wjSeedCounter;
            wjDiagnosticSeed = wjPendingSeed;
            wjStartDiagnostics(0);
            wjReceipt("open_dispatch","owned_seed");
            wjRequestStarted = now;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerOpenJournalBrowser",[wjPendingSeed]));
            return;
         }
         if(wjRefreshWanted && wjOwner != "" && wjPendingSeed == "" && !(wjDetailWanted && wjBrowser.getView().fresh === true))
         {
            var nonce:int = wjNextNonce();
            if(nonce == 0)
            {
               return;
            }
            wjCancelDetail();
            if(!wmCatalogueStart(nonce))
            {
               wjRefreshWanted = false;
               return;
            }
            var request:Object = wjBrowser.beginRefresh(nonce);
            if(request.applied !== true)
            {
               wjRefreshWanted = false;
               return;
            }
            wjRefreshWanted = false;
            wjDetailWanted = wjWantFocus = false;
            wjRequestStarted = now;
            wpHasSnapshot = false;
            wpData = [];
            wjRenderWanted = true;
            wjStartDiagnostics(nonce);
            wjReceipt("catalogue_dispatch","explicit_read");
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestJournalCatalogue",[request.requestId,request.context]));
            return;
         }
         if(wjDetailWanted && wjBrowser.getView().fresh === true)
         {
            var detailNonce:int = wjNextNonce();
            if(detailNonce == 0)
            {
               return;
            }
            var detailsRequest:Object = wjBrowser.beginDetails(detailNonce);
            wjDetailWanted = false;
            if(detailsRequest.applied !== true)
            {
               return;
            }
            wjCancelDetail();
            wjDetailRequest = detailsRequest.requestId;
            wjDetailContext = detailsRequest.context;
            wjDetailQuest = detailsRequest.questId;
            wjDetailObjective = detailsRequest.objectiveId;
            wjFocusIntent = wjWantFocus;
            wjWantFocus = false;
            wjRequestStarted = now;
            wjStartDiagnostics(detailNonce);
            wjReceipt(wjFocusIntent ? "focus_dispatch" : "details_dispatch","explicit_read");
            dispatchEvent(new GameEvent(GameEvent.CALL,wjFocusIntent ? "OnPlannerFocusCatalogueObjective" : "OnPlannerRequestObjectiveDetails",[wjDetailQuest,wjDetailObjective,wjDetailRequest,wjDetailContext]));
         }
      }
      
      private function wjPublishRows() : void
      {
         var view:Object = wjBrowser.getView();
         wpData = [];
         wpHasSnapshot = view.fresh === true;
         if(wpHasSnapshot)
         {
            var offset:int = 0;
            while(offset < view.count)
            {
               var page:Object = wjBrowser.getPage(offset,16);
               if(page.applied !== true)
               {
                  wpData = [];
                  wpHasSnapshot = false;
                  break;
               }
               wpData = wpData.concat(page.rows);
               offset += 16;
            }
            wpIndex = 0;
            var i:int = 0;
            while(i < wpData.length)
            {
               if(wpData[i].id === view.selectedId && wpData[i].questId === view.selectedQuestId)
               {
                  wpIndex = i;
                  break;
               }
               i++;
            }
         }
         if(!wpHasSnapshot)
         {
            wpQuest = {
               "questName":"",
               "description":"",
               "objectives":[]
            };
         }
         wmPublishRows();
         wjReceipt("draw_rows",wpHasSnapshot ? "native_draw_commands_issued" : "no_fresh_rows",wpData.length);
      }
      
      private function wjSelectCurrent() : void
      {
         if(wjRendering || !wjUsable() || wpData.length == 0 || wjBrowser.getView().fresh !== true)
         {
            return;
         }
         wjRendering = true;
         var item:Object = wpData[wpIndex];
         if(!wmSelectAllowed(item))
         {
            wjCancelDetail();
            wjDetailWanted = wjWantFocus = false;
            wjSelectedQuest = wjSelectedObjective = "";
            wpQuest = {
               "questName":"",
               "description":"",
               "objectives":[]
            };
            wpFocusMessage = "";
            wjRendering = false;
            return;
         }
         if(item.questId !== wjSelectedQuest || item.id !== wjSelectedObjective || wjBrowser.getView().detailsPhase == "unrequested")
         {
            wjCancelDetail();
            wjBrowser.select(item.questId,item.id);
            wjSelectedQuest = item.questId;
            wjSelectedObjective = item.id;
            wjDetailWanted = true;
            wjWantFocus = false;
            wpFocusMessage = "";
         }
         var view:Object = wjBrowser.getView();
         var related:Array = [];
         var i:int = 0;
         while(i < wpData.length)
         {
            if(wpData[i].questId === item.questId)
            {
               related.push(wpData[i]);
            }
            i++;
         }
         wpQuest = {
            "questName":item.questTitle,
            "description":(view.details != null ? view.details.description : ""),
            "objectives":related
         };
         wpFocusMessage = wjFocusFeedback;
         wjRendering = false;
      }
      
      private function wjRequestSelected() : void
      {
         if(!wjUsable() || wpData.length == 0 || wjBrowser.getView().fresh !== true)
         {
            return;
         }
         wjSelectCurrent();
         var item:Object = wpData[wpIndex];
         if(!wmSelectAllowed(item))
         {
            wjCancelDetail();
            wjDetailWanted = wjWantFocus = false;
            return;
         }
         wjDetailWanted = true;
         wjWantFocus = wmFocusAllowed() && item.available === true && item.hasPin === true;
      }
      
      private function wjOwnFocusCurrent(data:Object) : Boolean
      {
         if(!wjUsable() || !wjFocusIntent || wjDetailRequest <= 0 || data == null || typeof data != "object" || data is Array || !wjInteger(data.travelerDetailRequestId,1) || data.travelerDetailRequestId !== wjDetailRequest || data.travelerDetailContext !== wjDetailContext || data.travelerDetailQuestId !== wjDetailQuest || data.travelerDetailObjectiveId !== wjDetailObjective || !(data.array is Array) || data.array.length < 1 || data.array.length > 128)
         {
            return false;
         }
         if(!wmFocusAllowed())
         {
            return false;
         }
         var view:Object = wjBrowser.getView();
         if(view.fresh !== true || view.detailsPhase != "pending" || view.selectedId !== wjDetailObjective || view.selectedQuestId !== wjDetailQuest || view.selected == null || view.selected.available !== true || view.selected.hasPin !== true)
         {
            return false;
         }
         var i:int = 0;
         while(i < data.array.length)
         {
            if(typeof data.array[i] != "number" || !isFinite(Number(data.array[i])) || Number(data.array[i]) < -2147483648 || Number(data.array[i]) > 2147483647 || Math.floor(Number(data.array[i])) != Number(data.array[i]))
            {
               return false;
            }
            i++;
         }
         return true;
      }
      
      private function wjFocusResult(data:Object, located:Boolean) : void
      {
         if(!wjOwnFocusCurrent(data))
         {
            return;
         }
         wjReceipt("focus_ack",located ? "stock_pin_found" : "stock_pin_absent",-1,wjDetailRequest);
         wjFocusIntent = false;
         wjFocusFeedback = located ? "focusShown" : "pinOutsideRegion";
         wjRenderWanted = true;
      }
      
      private function wjDetailBody(selected:Object) : String
      {
         var info:String = wpQuest.description ? String(wpQuest.description) : "";
         var related:Array = wpQuest.objectives as Array;
         if(related)
         {
            var i:int = 0;
            while(i < related.length)
            {
               var item:Object = related[i];
               if(!(item.id === selected.id && item.questId === selected.questId))
               {
                  info += (info != "" ? "<br><br>" : "") + "· " + item.title + " · " + wpStatus(item);
               }
               i++;
            }
         }
         return info;
      }
      
      private function wmReceipt(stageName:String, reason:String) : void
      {
         if(wmReceiptCount >= 16)
         {
            return;
         }
         ++wmReceiptCount;
         var view:Object = wmAdapter.getView();
         trace("TRAVELER_MANUAL_UI|stage=" + wjDiagnosticCode(stageName) + "|request=" + view.requestId + "|owner=" + wjDiagnosticCode(wjOwner) + "|generation=" + wjGeneration + "|reason=" + wjDiagnosticCode(reason) + "|tab=" + wmTab + "|dependencies=unknown|navigation=false");
      }
      
      private function wmBind(sourceOwner:Object, bindingGeneration:Object) : void
      {
         coClose();
         cfReset(false);
         rsClose(false);
         ndReset();
         rpCancel();
         wmCancelMove(false);
         var opened:Object = wmAdapter.open(sourceOwner,bindingGeneration);
         if(opened.applied !== true)
         {
            return;
         }
         wmQueued = {"action":"describe"};
         wmCatalogueIndex = {};
         wmReadWanted = wmDiscardConfirm = wmBeginHeld = false;
         wmMoveHeld = wmConfirmHeld = false;
         wmStarted = -1;
         wmPendingCommand = null;
         wmReceiptCount = 0;
         wmReceipt("bound","metadata_required");
      }
      
      private function wmClose() : void
      {
         coClose();
         rsClose(false);
         ndReset();
         rpCancel();
         wmCancelMove(false);
         var cancelled:Object = wmAdapter.close();
         wmQueued = null;
         wmReadWanted = wmDiscardConfirm = wmBeginHeld = false;
         wmMoveHeld = wmConfirmHeld = false;
         wmPendingCommand = null;
         wmStarted = -1;
         wmCatalogueIndex = {};
         if(cancelled.event != null)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,cancelled.event,cancelled.args));
         }
      }
      
      private function wmCatalogueStart(nonce:int) : Boolean
      {
         var result:Object = wmAdapter.beginCatalogue(nonce);
         if(result.applied === true)
         {
            wmCancelMove(false);
            wmCatalogueIndex = {};
         }
         return result.applied === true;
      }
      
      private function wmCatalogueReceive(envelope:Object) : void
      {
         var result:Object = wmAdapter.acceptCatalogue(envelope);
         if(result.applied !== true)
         {
            return;
         }
         var index:Object = {};
         var view:Object = wmAdapter.getView().known;
         var offset:int = 0;
         while(offset < view.count)
         {
            var page:Object = wmAdapter.getKnownPage(offset,16);
            var i:int = 0;
            while(i < page.rows.length)
            {
               var row:Object = page.rows[i];
               if(index["$" + row.questId] == null)
               {
                  index["$" + row.questId] = {};
               }
               index["$" + row.questId]["$" + row.id] = row;
               i++;
            }
            offset += 16;
         }
         wmCatalogueIndex = index;
      }
      
      private function wmReceive(envelope:Object) : void
      {
         if(!wjUsable())
         {
            return;
         }
         var result:Object = wmAdapter.accept(envelope);
         if(result.reason == "foreign_response" || result.reason == "no_pending_request" || result.reason == "superseded_response")
         {
            return;
         }
         wmCancelMove(false);
         wmReceipt(result.applied === true ? "accepted" : "rejected",result.applied === true ? "native_selection" : String(result.reason));
         wmStarted = -1;
         wmPendingCommand = null;
         wmDiscardConfirm = false;
         if(result.applied === true)
         {
            var view:Object = wmAdapter.getView();
            if(view.phase == "metadata" && view.initialized === true)
            {
               wmReadWanted = true;
            }
         }
         wjRenderWanted = true;
      }
      
      private function wmFrame(now:int) : Boolean
      {
         if(!wjUsable())
         {
            return false;
         }
         if(wmMove != null && !wmMoveCurrent())
         {
            wmCancelMove(false);
         }
         if(wmStarted >= 0 && now - wmStarted >= 3000 && wmPendingCommand != null)
         {
            var expired:Object = wmPendingCommand;
            wmAdapter.failRequest(expired.requestId,expired.context);
            wmPendingCommand = null;
            wmQueued = null;
            wmStarted = -1;
            wmReadWanted = false;
            wjRenderWanted = true;
            wmReceipt("timeout","outcome_unknown");
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelManualSelectionRequest",[expired.requestId,expired.context]));
            return true;
         }
         if(wmPendingCommand != null)
         {
            return false;
         }
         if(wmQueued == null && wmReadWanted)
         {
            wmCancelMove(false);
            wmQueued = {"action":"read"};
            wmReadWanted = false;
         }
         if(wmQueued == null || wjPendingSeed != "" || wjOwner == "")
         {
            return false;
         }
         var queued:Object = wmQueued;
         wmQueued = null;
         if(queued.moveFence != null && !wmFenceCurrent(queued.moveFence))
         {
            wmReceipt("move_cancelled","selection_changed");
            wjRenderWanted = true;
            return false;
         }
         var nonce:int = wjNextNonce();
         if(nonce == 0)
         {
            return false;
         }
         if(queued.action == "describe")
         {
            var command:Object = wmAdapter.describe(nonce);
         }
         else if(queued.action == "read")
         {
            command = wmAdapter.read(nonce);
         }
         else if(queued.action == "begin")
         {
            command = wmAdapter.beginEmpty(nonce,queued.discard);
         }
         else if(queued.action == "add")
         {
            command = wmAdapter.add(nonce,queued.questId,queued.id);
         }
         else if(queued.action == "remove")
         {
            command = wmAdapter.remove(nonce,queued.questId,queued.id);
         }
         else
         {
            command = wmAdapter.move(nonce,queued.questId,queued.id,queued.target);
         }
         if(command.applied !== true)
         {
            wmReceipt("command_rejected",String(command.reason));
            wjRenderWanted = true;
            return false;
         }
         wmReceiptCount = 0;
         wmPendingCommand = command;
         wmStarted = now;
         wjCancelDetail();
         wjDetailWanted = wjWantFocus = false;
         wmReceipt("dispatch",String(queued.action));
         dispatchEvent(new GameEvent(GameEvent.CALL,command.event,command.args));
         wjRenderWanted = true;
         return true;
      }
      
      private function wmQueue(action:String) : void
      {
         if(!wjUsable() || wpDetails || wmMove != null || wmQueued != null || wmPendingCommand != null)
         {
            return;
         }
         var view:Object = wmAdapter.getView();
         if(action == "begin")
         {
            if(wmTab != "selected")
            {
               return;
            }
            if(view.metadataFresh !== true || view.initialized === true)
            {
               return;
            }
            if(view.selectedCount > 0 && !wmDiscardConfirm)
            {
               wmDiscardConfirm = true;
               wjCancelDetail();
               wjDetailWanted = wjWantFocus = false;
               wpDrawPreservingScroll();
               return;
            }
            wmQueued = {
               "action":"begin",
               "discard":wmDiscardConfirm
            };
            wmDiscardConfirm = false;
         }
         else
         {
            if(wpData.length == 0)
            {
               return;
            }
            var item:Object = wpData[wpIndex];
            if(action == "add" && (wmTab != "known" || !wmCanAdd(view,item)))
            {
               return;
            }
            if(action != "add" && wmTab != "selected")
            {
               return;
            }
            var target:int = wpIndex;
            if(action == "up")
            {
               target--;
            }
            if(action == "down")
            {
               target++;
            }
            wmQueued = {
               "action":(action == "up" || action == "down" ? "move" : action),
               "questId":item.questId,
               "id":item.id,
               "target":target
            };
         }
         wmReceipt("queued",action);
      }
      
      private function wmSwitch(tab:String) : void
      {
         if(!wjUsable() || wpDetails || tab != "known" && tab != "selected" || tab == wmTab)
         {
            return;
         }
         wmCancelMove(false);
         if(wmTab == "known")
         {
            wmKnownIndex = wpIndex;
         }
         else
         {
            wmSelectedIndex = wpIndex;
         }
         wjCancelDetail();
         wjDetailWanted = wjWantFocus = false;
         wmDiscardConfirm = false;
         wmTab = tab;
         wmReceipt("tab",tab);
         wmPublishRows();
      }
      
      private function wmPublishRows() : void
      {
         if(wmTab == "selected")
         {
            var view:Object = wmAdapter.getView();
            wpData = [];
            wpHasSnapshot = view.selectedFresh === true;
            if(wpHasSnapshot)
            {
               var i:int = 0;
               while(i < view.selected.length)
               {
                  var row:Object = view.selected[i];
                  var nativeRow:Object = wmKnownPair(row.questId,row.id);
                  wpData.push({
                     "questId":row.questId,
                     "id":row.id,
                     "title":(row.title != "" ? row.title : wpText("manualUnresolved")),
                     "questTitle":row.questTitle,
                     "state":row.state,
                     "questState":row.questState,
                     "completed":row.completed,
                     "available":row.nativeAvailable,
                     "resolved":row.resolved,
                     "proseFresh":row.proseFresh,
                     "hasPin":row.resolved && row.proseFresh && nativeRow != null && nativeRow.hasPin === true
                  });
                  i++;
               }
            }
            wpIndex = wmSelectedIndex;
            var j:int = 0;
            while(j < wpData.length)
            {
               if(wpData[j].questId === wmSelectedQuest && wpData[j].id === wmSelectedId)
               {
                  wpIndex = j;
                  break;
               }
               j++;
            }
         }
         else
         {
            var known:Object = wjBrowser.getView();
            wpData = [];
            wpHasSnapshot = known.fresh === true;
            if(wpHasSnapshot)
            {
               var offset:int = 0;
               while(offset < known.count)
               {
                  wpData = wpData.concat(wjBrowser.getPage(offset,16).rows);
                  offset += 16;
               }
            }
            wpIndex = wmKnownIndex;
            var k:int = 0;
            while(k < wpData.length)
            {
               if(wpData[k].questId === wmKnownQuest && wpData[k].id === wmKnownId)
               {
                  wpIndex = k;
                  break;
               }
               k++;
            }
         }
         if(wpIndex < 0)
         {
            wpIndex = 0;
         }
         if(wpIndex >= wpData.length)
         {
            wpIndex = wpData.length > 0 ? wpData.length - 1 : 0;
         }
         if(!wpHasSnapshot || wpData.length == 0)
         {
            wpQuest = {
               "questName":"",
               "description":"",
               "objectives":[]
            };
         }
         if(wpPanel)
         {
            wpDrawPreservingScroll();
         }
      }
      
      private function wmKnownPair(questId:String, id:String) : Object
      {
         var view:Object = wjBrowser.getView();
         if(view.fresh !== true || wmAdapter.getView().known.fresh !== true)
         {
            return null;
         }
         var quest:Object = wmCatalogueIndex["$" + questId];
         return quest != null && quest["$" + id] != null ? quest["$" + id] : null;
      }
      
      private function wmSelectAllowed(item:Object) : Boolean
      {
         if(wmTab == "known")
         {
            wmKnownIndex = wpIndex;
            wmKnownQuest = item.questId;
            wmKnownId = item.id;
            return true;
         }
         wmSelectedIndex = wpIndex;
         wmSelectedQuest = item.questId;
         wmSelectedId = item.id;
         return wmAdapter.getView().selectedFresh === true && item.resolved === true && item.proseFresh === true && wmKnownPair(item.questId,item.id) != null;
      }
      
      private function wmCanAdd(view:Object, item:Object) : Boolean
      {
         if(view.selectedFresh !== true || view.known.fresh !== true || view.selectedCount >= 64 || item == null || item.available !== true && item.completed !== true)
         {
            return false;
         }
         var i:int = 0;
         while(i < view.selected.length)
         {
            if(view.selected[i].questId === item.questId && view.selected[i].id === item.id)
            {
               return false;
            }
            i++;
         }
         return true;
      }
      
      private function wmFocusAllowed() : Boolean
      {
         if(wmMove != null)
         {
            return false;
         }
         if(wmTab == "known")
         {
            return true;
         }
         if(wpData.length == 0 || wmDiscardConfirm || wmPendingCommand != null)
         {
            return false;
         }
         var item:Object = wpData[wpIndex];
         return wmSelectAllowed(item) && item.available === true && item.hasPin === true;
      }
      
      private function wmFenceCurrent(fence:Object) : Boolean
      {
         if(fence == null || !wjUsable() || wpDetails || wmTab != "selected")
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         if(view.selectedFresh !== true || view.initialized !== true || view.owner !== fence.owner || view.bindingGeneration !== fence.generation || view.runtimeEpoch !== fence.epoch || view.revision !== fence.revision)
         {
            return false;
         }
         var index:int = int(fence.origin);
         return index >= 0 && index < view.selected.length && view.selected[index].questId === fence.questId && view.selected[index].id === fence.id;
      }
      
      private function wmMoveCurrent() : Boolean
      {
         return wmMove != null && wmQueued == null && wmPendingCommand == null && wmFenceCurrent(wmMove);
      }
      
      private function wmStartMove(pointer:Boolean = false, x:Number = 0, y:Number = 0) : Boolean
      {
         if(!wjUsable() || wpDetails || wmTab != "selected" || wmDiscardConfirm || wmQueued != null || wmPendingCommand != null || wmMove != null || wpData.length < 2)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         if(view.selectedFresh !== true || view.initialized !== true || wpIndex < 0 || wpIndex >= view.selected.length)
         {
            return false;
         }
         var item:Object = view.selected[wpIndex];
         wmMove = {
            "owner":view.owner,
            "generation":view.bindingGeneration,
            "epoch":view.runtimeEpoch,
            "revision":view.revision,
            "questId":item.questId,
            "id":item.id,
            "origin":wpIndex,
            "target":wpIndex,
            "pointer":pointer,
            "dragging":false,
            "x":x,
            "y":y
         };
         wjCancelDetail();
         wjDetailWanted = wjWantFocus = false;
         if(pointer)
         {
            wmDragStage = stage;
            wmDragStage.addEventListener(MouseEvent.MOUSE_MOVE,wmDragMove,true,2,true);
            wmDragStage.addEventListener(MouseEvent.MOUSE_UP,wmDragEnd,true,2,true);
            wmDragStage.addEventListener(Event.MOUSE_LEAVE,wmDragLeave,false,2,true);
         }
         else
         {
            wmReceipt("move_started","explicit_selection");
            wpDrawPreservingScroll();
         }
         return true;
      }
      
      private function wmCancelMove(restore:Boolean = true) : void
      {
         var previous:Object = wmMove;
         if(previous != null && previous.pointer === true && previous.dragging === true)
         {
            wmSuppressClick = true;
         }
         wmMove = null;
         if(wmDragStage != null)
         {
            wmDragStage.removeEventListener(MouseEvent.MOUSE_MOVE,wmDragMove,true);
            wmDragStage.removeEventListener(MouseEvent.MOUSE_UP,wmDragEnd,true);
            wmDragStage.removeEventListener(Event.MOUSE_LEAVE,wmDragLeave);
            wmDragStage = null;
         }
         if(restore && previous != null && wpData.length > 0)
         {
            wpIndex = Math.min(int(previous.origin),wpData.length - 1);
            wpDrawPreservingScroll();
         }
      }
      
      private function wmMoveTarget(target:int) : void
      {
         if(!wmMoveCurrent())
         {
            wmCancelMove(false);
            return;
         }
         wmMove.target = Math.max(0,Math.min(target,wpData.length - 1));
         wpIndex = int(wmMove.target);
         wpFocusMessage = "";
         wpDrawPreservingScroll();
      }
      
      private function wmCommitMove() : void
      {
         if(!wmMoveCurrent())
         {
            wmCancelMove(false);
            return;
         }
         var move:Object = wmMove;
         wmCancelMove(false);
         if(move.target != move.origin)
         {
            wmQueued = {
               "action":"move",
               "questId":move.questId,
               "id":move.id,
               "target":int(move.target),
               "moveFence":move
            };
            wmSelectedQuest = move.questId;
            wmSelectedId = move.id;
            wmReceipt("queued","move");
         }
         else
         {
            wpDrawPreservingScroll();
         }
      }
      
      private function wmPointerIndex(event:MouseEvent) : int
      {
         var i:int = 0;
         while(i < wpRows.length)
         {
            if(wpRows[i].visible && wpRows[i].hitTestPoint(event.stageX,event.stageY,true))
            {
               var index:int = int(wpIndex / 4) * 4 + i;
               if(index < wpData.length)
               {
                  return index;
               }
            }
            i++;
         }
         return -1;
      }
      
      private function wmRowDown(event:MouseEvent) : void
      {
         ndPointerCancel(event);
         wmSuppressClick = false;
         if(!wjUsable() || wpDetails || wmMove != null)
         {
            return;
         }
         var slot:int = wpRows.indexOf(event.currentTarget);
         var index:int = int(wpIndex / 4) * 4 + slot;
         if(slot < 0 || index >= wpData.length)
         {
            return;
         }
         wpIndex = index;
         wmStartMove(true,event.stageX,event.stageY);
         event.stopImmediatePropagation();
      }
      
      private function wmDragMove(event:MouseEvent) : void
      {
         if(wmMove == null || wmMove.pointer !== true)
         {
            return;
         }
         if(!wmMoveCurrent() || !event.buttonDown)
         {
            wmSuppressClick = true;
            wmCancelMove(true);
            return;
         }
         var dx:Number = event.stageX - Number(wmMove.x);
         var dy:Number = event.stageY - Number(wmMove.y);
         if(wmMove.dragging !== true && dx * dx + dy * dy < 36)
         {
            return;
         }
         wmMove.dragging = true;
         var index:int = wmPointerIndex(event);
         if(index >= 0)
         {
            wmMoveTarget(index);
         }
         event.stopImmediatePropagation();
      }
      
      private function wmDragEnd(event:MouseEvent) : void
      {
         if(wmMove == null || wmMove.pointer !== true)
         {
            return;
         }
         var dragged:Boolean = wmMove.dragging === true;
         var index:int = wmPointerIndex(event);
         if(dragged)
         {
            wmSuppressClick = true;
            if(index >= 0 && wmMoveCurrent())
            {
               wmMoveTarget(index);
               wmCommitMove();
            }
            else
            {
               wmCancelMove(true);
            }
            event.stopImmediatePropagation();
         }
         else
         {
            wmCancelMove(false);
         }
      }
      
      private function wmDragLeave(event:Event) : void
      {
         wmSuppressClick = true;
         wmCancelMove(true);
      }
      
      private function wmRowOverHandled() : Boolean
      {
         return wmMove != null;
      }
      
      private function wmRowClickHandled() : Boolean
      {
         if(wmSuppressClick)
         {
            wmSuppressClick = false;
            return true;
         }
         return wmMove != null;
      }
      
      private function wmRowWheel(event:MouseEvent) : void
      {
         ndPointerCancel(event);
         if(!wjUsable() || wpDetails || wmDiscardConfirm || wpData.length == 0 || event.delta == 0)
         {
            return;
         }
         event.stopImmediatePropagation();
         var target:int = wpIndex;
         if(event.delta > 0)
         {
            target -= 4;
         }
         else
         {
            target += 4;
         }
         target = Math.max(0,Math.min(target,wpData.length - 1));
         if(wmMove != null)
         {
            wmMoveTarget(target);
         }
         else
         {
            wpIndex = target;
            wpFocusMessage = "";
            wpDrawPreservingScroll();
         }
      }
      
      private function wmDetailPointerDown(event:MouseEvent) : void
      {
         wmSuppressClick = false;
         event.stopPropagation();
      }
      
      private function wmRowDetailsClick(event:Event) : void
      {
         ndPointerCancel(event);
         event.stopImmediatePropagation();
         if(!wjUsable() || wpDetails || wmMove != null || wmDiscardConfirm)
         {
            return;
         }
         var slot:int = wmDetailButtons.indexOf(event.currentTarget);
         var index:int = int(wpIndex / 4) * 4 + slot;
         if(slot < 0 || index >= wpData.length)
         {
            return;
         }
         wpIndex = index;
         if(!wmSelectAllowed(wpData[index]))
         {
            wpDrawPreservingScroll();
            return;
         }
         wpConfirm();
      }
      
      private function wmDetailsAvailable(index:int) : Boolean
      {
         if(index < 0 || index >= wpData.length || !wpHasSnapshot)
         {
            return false;
         }
         if(wmTab == "known")
         {
            return true;
         }
         var item:Object = wpData[index];
         return wmAdapter.getView().selectedFresh === true && item.resolved === true && item.proseFresh === true && wmKnownPair(item.questId,item.id) != null;
      }
      
      private function wmFitDetails(detail:InputFeedbackButton, row:MovieClip) : void
      {
         detail.updateDataFromStage();
         var width:Number = detail.getViewWidth();
         if(width > 0)
         {
            var scale:Number = Math.min(0.75,40 / width);
            detail.scaleX = detail.scaleY = scale;
         }
         detail.x = row["mcBackground"].x - 44;
         detail.y = row["mcBackground"].height / 2;
      }
      
      private function wmEnsureControls() : void
      {
         if(wmTabs || !wpPanel)
         {
            return;
         }
         wmTabs = wpMakeRow();
         wpPanel.addChild(wmTabs);
         wmTabs.validateNow();
         wpSetText(wmTabs,"",false,true);
         wmTabs["tfObjective"].visible = false;
         wmKnownButton = wmHint(wmTabs,NavigationCode.DPAD_LEFT,KeyCode.LEFT,"manualKnown");
         wmSelectedButton = wmHint(wmTabs,NavigationCode.DPAD_RIGHT,KeyCode.RIGHT,"manualSelected");
         wmKnownButton.addEventListener(ButtonEvent.CLICK,wmKnownClick,false,0,true);
         wmSelectedButton.addEventListener(ButtonEvent.CLICK,wmSelectedClick,false,0,true);
         wmSummary = wpMakeRow();
         wpPanel.addChild(wmSummary);
         wmSummary.validateNow();
         wmSummary.mouseEnabled = false;
         wmActions = wpMakeRow();
         wpPanel.addChild(wmActions);
         wmActions.validateNow();
         wpSetText(wmActions,"",false,true);
         wmActions["tfObjective"].visible = false;
         wmMemberButton = wmHint(wmActions,NavigationCode.GAMEPAD_X,KeyCode.X,"manualAdd");
         wmBeginButton = wmHint(wmActions,NavigationCode.GAMEPAD_Y,KeyCode.Y,"manualNewList");
         wmUpButton = wmHint(wmActions,NavigationCode.GAMEPAD_L3,KeyCode.COMMA,"manualMoveUp");
         wmDownButton = wmHint(wmActions,NavigationCode.GAMEPAD_R3,KeyCode.PERIOD,"manualMoveDown");
         wmMemberButton.addEventListener(ButtonEvent.CLICK,wmMemberClick,false,0,true);
         wmBeginButton.addEventListener(ButtonEvent.CLICK,wmBeginClick,false,0,true);
         wmUpButton.addEventListener(ButtonEvent.CLICK,wmUpClick,false,0,true);
         wmDownButton.addEventListener(ButtonEvent.CLICK,wmDownClick,false,0,true);
         var i:int = 0;
         while(i < wpRows.length)
         {
            var row:MovieClip = wpRows[i] as MovieClip;
            row.mouseChildren = true;
            row["tfObjective"].mouseEnabled = false;
            row["tfObjective"].selectable = false;
            row.addEventListener(MouseEvent.MOUSE_DOWN,wmRowDown,false,2,true);
            row.addEventListener(MouseEvent.MOUSE_WHEEL,wmRowWheel,false,2,true);
            var detail:InputFeedbackButton = wmHint(row,NavigationCode.GAMEPAD_A,KeyCode.ENTER,"details");
            detail.label = "";
            detail.addEventListener(MouseEvent.MOUSE_DOWN,wmDetailPointerDown,false,3,true);
            detail.addEventListener(ButtonEvent.CLICK,wmRowDetailsClick,false,3,true);
            wmDetailButtons.push(detail);
            i++;
         }
      }
      
      private function wmHint(parent:MovieClip, pad:String, key:int, label:String) : InputFeedbackButton
      {
         var hint:InputFeedbackButton = wpMakeHint(parent,pad,key,wpText(label));
         hint.clickable = hint.mouseEnabled = hint.mouseChildren = true;
         parent.mouseEnabled = parent.mouseChildren = true;
         return hint;
      }
      
      private function wmKnownClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         wmSwitch("known");
      }
      
      private function wmSelectedClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         wmSwitch("selected");
      }
      
      private function wmMemberClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         wmQueue(wmTab == "known" ? "add" : "remove");
      }
      
      private function wmBeginClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         if(wmAdapter.getView().initialized === true)
         {
            wmStartMove();
         }
         else
         {
            wmQueue("begin");
         }
      }
      
      private function wmUpClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         wmQueue("up");
      }
      
      private function wmDownClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         wmQueue("down");
      }
      
      private function wmLayout(buttons:Array, row:MovieClip) : void
      {
         var cursor:Number = row["mcBackground"].x - 420 + 16;
         var left:Number = cursor;
         var line:int = 0;
         var i:int = 0;
         while(i < buttons.length)
         {
            var hint:InputFeedbackButton = buttons[i] as InputFeedbackButton;
            hint.updateDataFromStage();
            if((hint == wmUpButton || hint == wmDownButton) && InputManager.getInstance().isGamepad())
            {
               wmHideShortcut(hint);
            }
            if(hint.visible)
            {
               var width:Number = hint.getViewWidth() * hint.scaleX;
               if(cursor > left && cursor + width > left + 388)
               {
                  cursor = left;
                  line++;
               }
               hint.x = cursor;
               hint.y = 18 + line * 34;
               cursor += width + 12;
            }
            i++;
         }
         row["mcBackground"].height = 36 + line * 34;
         row["mcBackground"].y = row["mcBackground"].height / 2;
      }
      
      private function wmEscape(text:String) : String
      {
         return text.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
      }
      
      private function wmSetListRow(row:MovieClip, title:String, item:Object, selected:Boolean) : void
      {
         title = dfRowTitle(title,item);
         var context:String = item.questTitle ? String(item.questTitle) : "";
         var text:String = wmEscape(title);
         if(context != "")
         {
            text += "<br>" + wmEscape(context);
         }
         wpSetText(row,text,selected,false,372,20,-1,120);
         row["mcBackground"].width = 420;
         row["mcSelection"].width = 420;
         row["tfObjective"].x = row["mcBackground"].x - 420 + 16;
         if(context != "")
         {
            var format:TextFormat = new TextFormat();
            format.size = 16;
            format.color = 12429954;
            var field:TextField = row["tfObjective"] as TextField;
            var start:int = title.length + 1;
            var end:int = start + context.length;
            var limit:int = field.length;
            if(start < limit)
            {
               if(end > limit)
               {
                  end = limit;
               }
               field.setTextFormat(format,start,end);
            }
         }
      }
      
      private function wmSubstitute(key:String, a:int, b:int, c:int = 0) : String
      {
         return wpText(key).split("{0}").join(String(a)).split("{1}").join(String(b)).split("{2}").join(String(c));
      }
      
      private function wmSummaryText() : String
      {
         if(!wpHasSnapshot)
         {
            var view:Object = wmAdapter.getView();
            if(wmTab == "selected" && view.metadataFresh === true)
            {
               return wpText("manualSelected") + " · " + view.selectedCount + " / 64";
            }
            if(view.phase == "failed")
            {
               return wpText("dataUnavailable");
            }
            return wpText("readingJournal");
         }
         var seen:Object = {};
         var quests:int = 0;
         var i:int = 0;
         while(i < wpData.length)
         {
            var key:String = "$" + wpData[i].questId;
            if(seen[key] !== true)
            {
               seen[key] = true;
               quests++;
            }
            i++;
         }
         var count:int = int(wpData.length);
         var first:int = 0;
         var last:int = 0;
         if(count > 0)
         {
            first = int(wpIndex / 4) * 4 + 1;
            last = Math.min(first + 3,count);
         }
         var text:String = wmSubstitute("manualKnownSummary",count,quests);
         if(wmTab == "selected")
         {
            text = wpText("manualSelected") + " · " + count + " / 64";
         }
         if(count > 0)
         {
            text += "<br>" + wmSubstitute("manualListRange",first,last,count);
         }
         if(wmTab == "known")
         {
            text += "<br>" + wpText("manualKnownHelp");
         }
         return text;
      }
      
      private function wmDraw() : void
      {
         coEnsure();
         if(!wpPanel || !wpOpen)
         {
            return;
         }
         wmEnsureControls();
         ndEnsureControls();
         dfDrawControls();
         wmTabs.visible = wmActions.visible = wmSummary.visible = !wpDetails;
         if(wpDetails)
         {
            var hiddenSlot:int = 0;
            while(hiddenSlot < wmDetailButtons.length)
            {
               wmDetailButtons[hiddenSlot].visible = false;
               hiddenSlot++;
            }
            ndDrawDetails();
            return;
         }
         wmKnownButton.label = wpText("manualKnown");
         wmSelectedButton.label = wpText("manualSelected");
         wmKnownButton.overrideTextColor = wmTab == "known" ? 16171851 : 12959925;
         wmSelectedButton.overrideTextColor = wmTab == "selected" ? 16171851 : 12959925;
         rsLayoutTabs();
         wmTabs.y = 0;
         var shift:Number = wmTabs["mcBackground"].height + 6;
         wpSetText(wmSummary,wmSummaryText(),false,true,420,16,12959925,90);
         wmSummary.y = shift;
         shift += wmSummary["mcBackground"].height + 6;
         var i:int = 0;
         while(i < wpRows.length)
         {
            if(wpRows[i].visible)
            {
               wpRows[i].y += shift;
            }
            i++;
         }
         var slot:int = 0;
         while(slot < wmDetailButtons.length)
         {
            var detail:InputFeedbackButton = wmDetailButtons[slot] as InputFeedbackButton;
            var detailRow:MovieClip = wpRows[slot] as MovieClip;
            detail.visible = detailRow.visible && wmMove == null && !wmDiscardConfirm && wmDetailsAvailable(int(wpIndex / 4) * 4 + slot);
            wmFitDetails(detail,detailRow);
            slot++;
         }
         wpInfo.y += shift;
         wpFooter.y += shift;
         var view:Object = wmAdapter.getView();
         var idle:Boolean = wmMove == null && wmQueued == null && wmPendingCommand == null && !wmDiscardConfirm;
         var item:Object = wpData.length > 0 ? wpData[wpIndex] : null;
         wmMemberButton.label = wpText(wmTab == "known" ? "manualAdd" : "manualRemove");
         wmMemberButton.visible = idle && !wpDetails && view.selectedFresh === true && item != null && (wmTab == "selected" || wmCanAdd(view,item));
         wmBeginButton.label = wpText(view.selectedCount > 0 ? "manualDiscard" : "manualNewList");
         wmBeginButton.visible = wmTab == "selected" && wmQueued == null && wmPendingCommand == null && view.metadataFresh === true && view.initialized === false;
         if(idle && wmTab == "selected" && view.selectedFresh === true && view.initialized === true && wpData.length > 1)
         {
            wmBeginButton.label = wpText("manualMove");
            wmBeginButton.visible = true;
         }
         wmUpButton.label = wpText("manualMoveUp");
         wmDownButton.label = wpText("manualMoveDown");
         wmUpButton.visible = idle && wmTab == "selected" && view.selectedFresh === true && wpData.length > 0 && wpIndex > 0;
         wmDownButton.visible = idle && wmTab == "selected" && view.selectedFresh === true && wpData.length > 0 && wpIndex + 1 < wpData.length;
         ndDrawControls();
         ndLayoutActions([wmMemberButton,wmBeginButton,wmUpButton,wmDownButton,ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton],wmActions);
         wmActions.y = wpFooter.y + wpFooter["mcBackground"].height + 6;
         wmActions.visible = wmMemberButton.visible || wmBeginButton.visible || wmUpButton.visible || wmDownButton.visible || ndNextButton.visible || ndFollowButton.visible || dfManualButton.visible || dfLevelButton.visible || dfRestoreButton.visible || dfRefreshButton.visible;
         rsDraw();
         coDraw();
      }
      
      private function wmInfoHeight() : Number
      {
         if(!wpDetails && wmTab == "selected" && wpData.length == 0)
         {
            return 320;
         }
         return 0;
      }
      
      private function wmInfo(info:String) : String
      {
         if(!wpDetails && wmTab == "known" && wmQueued == null && wmPendingCommand == null)
         {
            var knownView:Object = wmAdapter.getView();
            if(knownView.metadataFresh === true && knownView.initialized === false && knownView.selectedCount == 0)
            {
               info = wpText("manualSelected") + "<br>" + wpText("manualStartHelp") + "<br><br>" + info;
            }
         }
         if(wmTab == "selected")
         {
            var view:Object = wmAdapter.getView();
            if(wmMove != null)
            {
               info = wmSubstitute("manualMoveTarget",int(wmMove.target) + 1,wpData.length);
            }
            else if(wmDiscardConfirm)
            {
               info = wpText("manualDiscardConfirm");
            }
            else if(wmPendingCommand != null || wmQueued != null)
            {
               info = wpText("manualPending");
            }
            else if(view.phase == "failed")
            {
               info = wpText("dataUnavailable");
            }
            else if(view.metadataFresh === true && view.initialized === false && view.selectedCount > 0)
            {
               info = wpText("manualDiscardConfirm");
            }
            else if(wpData.length == 0)
            {
               info = wpText("manualEmptySelection");
               if(view.metadataFresh === true && view.initialized === false)
               {
                  info += "<br><br>" + wpText("manualStartHelp");
               }
               else if(view.selectedFresh === true)
               {
                  info += "<br><br>" + wpText("manualAddHelp");
               }
            }
            info += "<br><br>" + wpText("manualOrderUnverified") + "<br>" + wpText("manualDependenciesUnknown") + "<br>" + wpText("manualRouteUnavailable");
         }
         return dfInfo(ndInfo(info));
      }
      
      private function wmRefreshHints() : void
      {
         if(rsEntry != null)
         {
            ndSetAction(rsEntry,"runSettingsTitle");
         }
         ndRefreshHints();
         if(!wmTabs || !wpOpen)
         {
            return;
         }
         var input:InputManager = InputManager.getInstance();
         var device:String = String(input.isGamepad()) + ":" + input.gamepadType + ":" + input.isMouse() + ":" + wpLanguage();
         if(device == wmHintDevice)
         {
            return;
         }
         wmHintDevice = device;
         var hints:Array = [wmKnownButton,wmSelectedButton,wmMemberButton,wmBeginButton,wmUpButton,wmDownButton].concat(wmDetailButtons);
         var i:int = 0;
         while(i < hints.length)
         {
            (hints[i] as InputFeedbackButton).updateDataFromStage();
            i++;
         }
         if(input.isGamepad())
         {
            wmHideShortcut(wmUpButton);
            wmHideShortcut(wmDownButton);
         }
         var slot:int = 0;
         while(slot < wmDetailButtons.length)
         {
            wmFitDetails(wmDetailButtons[slot] as InputFeedbackButton,wpRows[slot] as MovieClip);
            slot++;
         }
      }
      
      private function wmNativeReservedInput(code:int) : Boolean
      {
         return code == KeyCode.P || code == KeyCode.B || code == KeyCode.G || code == KeyCode.I || code == KeyCode.J || code == KeyCode.K || code == KeyCode.L || code == KeyCode.M || code == KeyCode.N || code == KeyCode.O || code == KeyCode.C || code == KeyCode.F || code == KeyCode.H || code == KeyCode.Q || code == KeyCode.Z || code == KeyCode.V || code == KeyCode.TAB || code == KeyCode.SPACE || code == KeyCode.E || code == KeyCode.W || code == KeyCode.A || code == KeyCode.S || code == KeyCode.D || code == KeyCode.EQUAL || code == KeyCode.MINUS || code == KeyCode.NUMPAD_ADD || code == KeyCode.NUMPAD_SUBTRACT || code == KeyCode.PAGE_UP || code == KeyCode.PAGE_DOWN || code == KeyCode.NUMBER_1 || code == KeyCode.NUMBER_2 || code == KeyCode.NUMBER_3 || code == KeyCode.NUMPAD_1 || code == KeyCode.NUMPAD_2 || code == KeyCode.NUMPAD_3 || code == KeyCode.PAD_LEFT_SHOULDER || code == KeyCode.PAD_RIGHT_SHOULDER || code == KeyCode.PAD_LEFT_TRIGGER || code == KeyCode.PAD_RIGHT_TRIGGER || code == KeyCode.PAD_LEFT_THUMB || code == KeyCode
         .PAD_RIGHT_THUMB || code == KeyCode.PAD_RIGHT_STICK_DOWN;
      }
      
      private function wmHideShortcut(hint:InputFeedbackButton) : void
      {
         if(!hint)
         {
            return;
         }
         var names:Array = ["mcIconXbox","mcIconPS","mcIconPS4","mcIconPS5","mcIconSteam","mcIconSwitch","mcKeyboardIcon","mcMouseIcon","tfKeyLabel"];
         var i:int = 0;
         while(i < names.length)
         {
            var glyph:Object = hint[names[i]];
            if(glyph)
            {
               glyph.visible = false;
            }
            i++;
         }
         var field:TextField = hint["textField"] as TextField;
         if(field)
         {
            field.x = 0;
            var hit:Object = hint["mcClickRect"];
            if(hit)
            {
               hit.x = 0;
               hit.width = field.textWidth + 16;
            }
         }
      }
      
      private function wmRefreshPlannerEntry() : void
      {
         wpEntry.updateDataFromStage();
         wmHideShortcut(wpEntry);
      }
      
      private function wmHandleInput(event:InputEvent) : Boolean
      {
         if(coHandleInput(event))
         {
            return true;
         }
         if(rsHandleInput(event))
         {
            return true;
         }
         if(ndHandleInput(event))
         {
            return true;
         }
         if(!wjUsable())
         {
            return false;
         }
         var d:InputDetails = event.details;
         if(wmNativeReservedInput(d.code) || !cfStandardCode(d.code))
         {
            return false;
         }
         var down:Boolean = d.value == InputValue.KEY_DOWN;
         var up:Boolean = d.value == InputValue.KEY_UP;
         if(up && (d.code == KeyCode.Y || d.code == KeyCode.PAD_Y_TRIANGLE))
         {
            wmMoveHeld = false;
         }
         var confirm:Boolean = d.code == KeyCode.ENTER || d.code == KeyCode.PAD_A_CROSS;
         if(confirm && wmConfirmHeld)
         {
            if(up)
            {
               wmConfirmHeld = false;
            }
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(wmMove != null)
         {
            if(!wmMoveCurrent())
            {
               wmCancelMove(false);
            }
            else if(confirm && down)
            {
               wmConfirmHeld = true;
               wmCommitMove();
            }
            else if((d.code == KeyCode.ESCAPE || d.code == KeyCode.PAD_B_CIRCLE) && up)
            {
               wmCancelMove(true);
            }
            else if(down && (d.code == KeyCode.UP || d.code == KeyCode.PAD_DIGIT_UP))
            {
               wmMoveTarget(wpIndex - 1);
            }
            else
            {
               if(!(down && (d.code == KeyCode.DOWN || d.code == KeyCode.PAD_DIGIT_DOWN)))
               {
                  return false;
               }
               wmMoveTarget(wpIndex + 1);
            }
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(up && (d.code == KeyCode.Y || d.code == KeyCode.PAD_Y_TRIANGLE))
         {
            wmBeginHeld = false;
         }
         var owned:Boolean = false;
         if(wmDiscardConfirm && (d.code == KeyCode.ESCAPE || d.code == KeyCode.PAD_B_CIRCLE))
         {
            if(up)
            {
               wmDiscardConfirm = false;
               wpDrawPreservingScroll();
            }
            owned = true;
         }
         else if(!wpDetails)
         {
            if(d.code == KeyCode.LEFT || d.code == KeyCode.PAD_DIGIT_LEFT)
            {
               if(down)
               {
                  wmSwitch("known");
               }
               owned = true;
            }
            else if(d.code == KeyCode.RIGHT || d.code == KeyCode.PAD_DIGIT_RIGHT)
            {
               if(down)
               {
                  wmSwitch("selected");
               }
               owned = true;
            }
            else if(d.code == KeyCode.X || d.code == KeyCode.PAD_X_SQUARE)
            {
               if(down)
               {
                  wmQueue(wmTab == "known" ? "add" : "remove");
               }
               owned = true;
            }
            else if(d.code == KeyCode.Y || d.code == KeyCode.PAD_Y_TRIANGLE)
            {
               if(wmTab == "selected" && wmAdapter.getView().initialized === true)
               {
                  if(down && !wmMoveHeld)
                  {
                     wmMoveHeld = true;
                     wmStartMove();
                  }
               }
               else if(down && !wmBeginHeld)
               {
                  wmBeginHeld = true;
                  wmQueue("begin");
               }
               owned = true;
            }
            else if(d.code == KeyCode.COMMA)
            {
               if(down)
               {
                  wmQueue("up");
               }
               owned = true;
            }
            else if(d.code == KeyCode.PERIOD)
            {
               if(down)
               {
                  wmQueue("down");
               }
               owned = true;
            }
         }
         if(!owned)
         {
            return false;
         }
         event.handled = true;
         event.stopImmediatePropagation();
         return true;
      }
      
      private function rpReceipt(stageName:String, reason:String) : void
      {
         if(rpReceipts >= 8)
         {
            return;
         }
         ++rpReceipts;
         trace("TRAVELER_ROUTE_POLICY_UI|stage=" + wjDiagnosticCode(stageName) + "|request=" + (rpPending != null ? rpPending.token : 0) + "|reason=" + wjDiagnosticCode(reason) + "|rows=" + (rpProjection != null ? rpProjection.rows.length : 0) + "|navigation=false");
      }
      
      private function rpInit() : void
      {
         epInit();
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.route.policy",[rpReceive]));
      }
      
      private function rpCancel() : void
      {
         jpReset();
         epCancel();
         var old:Object = rpPending;
         rpPending = null;
         rpProjection = null;
         removeEventListener(Event.ENTER_FRAME,rpFrame);
         if(old != null)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelRoutePolicyRequest",[old.token,old.context]));
         }
      }
      
      private function rpCurrent(pending:Object) : Boolean
      {
         if(rpPending !== pending || !wpOpen || !wjLive || stage == null)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         var now:int = getTimer();
         return now >= pending.started && now - pending.started <= 2000 && view.owner === pending.owner && view.bindingGeneration === pending.generation && view.bindingEpoch === pending.bindingEpoch && view.known.fresh === true && view.known.requestId === pending.catalogueRequestId && view.known.context === pending.catalogueContext && (!pending.selectionOnly || view.selectedFresh === true && view.runtimeEpoch === pending.runtimeEpoch && view.revision === pending.revision);
      }
      
      public function RequestTravelerRouteCandidatePolicy(token:Object, selectionOnly:Object) : Boolean
      {
         if(typeof token != "number" || !isFinite(Number(token)) || token <= rpLastToken || token > 2147483647 || Math.floor(Number(token)) != Number(token) || typeof selectionOnly != "boolean")
         {
            return false;
         }
         rpLastToken = int(token);
         rpCancel();
         if(rpLastToken !== int(token) || rpPending != null)
         {
            return false;
         }
         rpReceipts = 0;
         if(!wpOpen || !wjLive || stage == null)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         if(view.known.fresh !== true || view.owner !== wjOwner || view.bindingGeneration !== wjGeneration || selectionOnly && view.selectedFresh !== true)
         {
            return false;
         }
         var started:int = getTimer();
         if(started < 0 || rpLastToken !== int(token) || rpPending != null || !wpOpen || !wjLive || stage == null)
         {
            return false;
         }
         rpPending = {
            "token":int(token),
            "owner":view.owner,
            "generation":view.bindingGeneration,
            "bindingEpoch":view.bindingEpoch,
            "catalogueRequestId":view.known.requestId,
            "catalogueContext":view.known.context,
            "selectionOnly":selectionOnly,
            "runtimeEpoch":view.runtimeEpoch,
            "revision":view.revision,
            "context":view.owner + ":g:" + view.bindingGeneration + ":route-policy",
            "started":started
         };
         addEventListener(Event.ENTER_FRAME,rpFrame,false,0,true);
         rpReceipt("request","pending");
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBeginRoutePolicy",[int(token),selectionOnly,view.owner,view.bindingGeneration]));
         return true;
      }
      
      public function ConfigureTravelerRoutePolicyRequest(token:Object, selectionOnly:Object, loadSerial:Object, savedRevision:Object) : Boolean
      {
         var pending:Object = rpPending;
         if(pending == null || token !== pending.token || selectionOnly !== pending.selectionOnly || !rpCurrent(pending) || pending.hasOwnProperty("checkpointLoadSerial"))
         {
            return false;
         }
         if(typeof loadSerial != "number" || !isFinite(Number(loadSerial)) || loadSerial < 1 || loadSerial > 2147483647 || Math.floor(Number(loadSerial)) != Number(loadSerial) || typeof savedRevision != "number" || !isFinite(Number(savedRevision)) || savedRevision < 0 || savedRevision > 2147483647 || Math.floor(Number(savedRevision)) != Number(savedRevision))
         {
            return false;
         }
         pending.checkpointLoadSerial = int(loadSerial);
         pending.checkpointRevision = int(savedRevision);
         pending.requestQueued = true;
         rpReceipt("queued","checkpoint_configured");
         return true;
      }
      
      private function rpFrame(event:Event) : void
      {
         var pending:Object = rpPending;
         if(pending == null)
         {
            return;
         }
         var now:int = getTimer();
         if(!rpCurrent(pending) || now < pending.started || now - pending.started > 2000)
         {
            rpReceipt("cancelled","stale_or_timeout");
            if(rpPending === pending)
            {
               rpCancel();
            }
            return;
         }
         if(pending.requestQueued === true && pending.requestDispatched !== true)
         {
            pending.requestQueued = false;
            pending.requestDispatched = true;
            rpReceipt("dispatch","checkpoint_configured");
            if(!rpCurrent(pending))
            {
               if(rpPending === pending)
               {
                  rpCancel();
               }
               return;
            }
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestRoutePolicy",[pending.token,pending.context,pending.owner,pending.generation,pending.checkpointLoadSerial,pending.checkpointRevision]));
         }
      }
      
      private function rpReceive(data:Object) : void
      {
         var pending:Object = rpPending;
         if(pending == null || pending.requestDispatched !== true || data == null || typeof data != "object" || data is Array || data.requestId !== pending.token || data.context !== pending.context || data.owner !== pending.owner || data.bindingGeneration !== pending.generation)
         {
            return;
         }
         rpReceipt("received","matching");
         if(!rpCurrent(pending))
         {
            if(rpPending === pending)
            {
               rpCancel();
            }
            return;
         }
         if(!pending.hasOwnProperty("checkpointLoadSerial") || data.checkpointLoadSerial !== pending.checkpointLoadSerial || data.checkpointRevision !== pending.checkpointRevision || data.schemaVersion !== 1 || typeof data.success != "boolean" || typeof data.reason != "string" || data.reason.length > 128 || typeof data.checkpointLoadSerial != "number" || !isFinite(Number(data.checkpointLoadSerial)) || data.checkpointLoadSerial < 1 || data.checkpointLoadSerial > 2147483647 || Math.floor(Number(data.checkpointLoadSerial)) != Number(data.checkpointLoadSerial) || typeof data.checkpointRevision != "number" || !isFinite(Number(data.checkpointRevision)) || data.checkpointRevision < 0 || data.checkpointRevision > 2147483647 || Math.floor(Number(data.checkpointRevision)) != Number(data.checkpointRevision) || data.success !== true || data.reason !== "")
         {
            rpReceipt("rejected","invalid_or_failed_policy");
            if(rpPending === pending)
            {
               rpCancel();
            }
            return;
         }
         var loadSerial:int = int(data.checkpointLoadSerial);
         var savedRevision:int = int(data.checkpointRevision);
         var settings:Object = {
            "respectLevels":data.respectLevels,
            "levelMargin":data.levelMargin,
            "includeRevealedLocations":data.includeRevealedLocations,
            "informationScope":data.informationScope,
            "geraltLevel":data.geraltLevel
         };
         var projection:Object = rpAdapter.project(wmAdapter,settings,[],pending.selectionOnly);
         if(!rpCurrent(pending))
         {
            if(rpPending === pending)
            {
               rpCancel();
            }
            return;
         }
         if(projection.applied !== true)
         {
            rpReceipt("rejected",projection.reason);
            if(rpPending === pending)
            {
               rpCancel();
            }
            return;
         }
         projection.checkpointLoadSerial = loadSerial;
         projection.checkpointRevision = savedRevision;
         rpProjection = projection;
         rpReceipt("projected","candidate_policy_only");
         rpPending = null;
         removeEventListener(Event.ENTER_FRAME,rpFrame);
         jpConsumeProjection(projection,data);
      }
      
      public function GetTravelerRouteCandidateProjection() : Object
      {
         if(rpProjection == null)
         {
            return {
               "applied":false,
               "reason":"explicit_policy_request_required",
               "rows":[],
               "canNavigate":false
            };
         }
         var view:Object = wmAdapter.getView();
         if(!wpOpen || !wjLive || stage == null || view.known.fresh !== true || view.owner !== rpProjection.owner || view.bindingGeneration !== rpProjection.bindingGeneration || view.known.requestId !== rpProjection.catalogueRequestId || view.known.context !== rpProjection.catalogueContext || rpProjection.mode == "manual" && (view.selectedFresh !== true || view.runtimeEpoch !== rpProjection.runtimeEpoch || view.revision !== rpProjection.revision))
         {
            rpProjection = null;
            return {
               "applied":false,
               "reason":"projection_stale",
               "rows":[],
               "canNavigate":false
            };
         }
         var rows:Array = [];
         var i:int = 0;
         while(i < rpProjection.rows.length)
         {
            var copy:Object = {};
            for(var key:String in rpProjection.rows[i])
            {
               copy[key] = rpProjection.rows[i][key];
            }
            rows.push(copy);
            i++;
         }
         return epDecorateProjection({
            "applied":true,
            "rows":rows,
            "nextCandidate":rpProjection.nextCandidate,
            "mode":rpProjection.mode,
            "checkpointLoadSerial":rpProjection.checkpointLoadSerial,
            "checkpointRevision":rpProjection.checkpointRevision,
            "canNavigate":false,
            "optimized":false,
            "fullCatalogue":false,
            "policyFreshnessVerified":false,
            "requiresFreshPolicyRequest":true
         });
      }
      
      private function epReceipt(stageName:String, reason:String, count:int = 0) : void
      {
         if(epReceipts >= 8)
         {
            return;
         }
         ++epReceipts;
         trace("TRAVELER_ENDPOINT_UI|stage=" + wjDiagnosticCode(stageName) + "|request=" + (epPending != null ? epPending.token : epLastToken) + "|reason=" + wjDiagnosticCode(reason) + "|count=" + count + "|navigation=false");
      }
      
      private function epInit() : void
      {
         grInit();
         ndInit();
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.objective.endpoints",[epReceive]));
      }
      
      private function epCancel() : void
      {
         grReset();
         var previous:Object = epPending;
         epPending = null;
         epCache = null;
         removeEventListener(Event.ENTER_FRAME,epFrame);
         if(previous != null && previous.dispatched === true)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelObjectiveEndpoints",[previous.token,previous.owner,previous.generation]));
         }
      }
      
      private function epInt(value:Object, minimum:int, maximum:int) : Boolean
      {
         return typeof value == "number" && Boolean(isFinite(Number(value))) && value >= minimum && value <= maximum && Math.floor(Number(value)) == Number(value);
      }
      
      private function epScalar(value:Object, minimum:Number, maximum:Number) : Boolean
      {
         return typeof value == "number" && Boolean(isFinite(Number(value))) && value >= minimum && value <= maximum;
      }
      
      private function epCurrent(intent:Object) : Boolean
      {
         if(intent == null || !wpOpen || !wjLive || stage == null || rpProjection !== intent.projection || !rpProjection || wpIndex < 0 || wpIndex >= wpData.length)
         {
            return false;
         }
         var row:Object = wpData[wpIndex];
         if(row.questId !== intent.questId || row.id !== intent.objectiveId || wmTab !== intent.tab)
         {
            return false;
         }
         var current:Object = wmAdapter.getView();
         return current.owner === intent.owner && current.bindingGeneration === intent.generation && current.bindingEpoch === intent.bindingEpoch && current.known.fresh === true && current.known.requestId === intent.catalogueRequest && current.known.context === intent.catalogueContext && (intent.mode != "manual" || current.selectedFresh === true && current.runtimeEpoch === intent.runtimeEpoch && current.revision === intent.revision) && wpOpen && wjLive && stage != null && rpProjection === intent.projection;
      }
      
      public function RequestTravelerObjectiveEndpoints(token:Object) : Boolean
      {
         if(!epInt(token,1,2147483647) || token <= epLastToken)
         {
            return false;
         }
         epLastToken = int(token);
         epReceipts = 0;
         epCancel();
         if(epLastToken !== int(token) || epPending != null)
         {
            return false;
         }
         epReceipt("request_attempt","explicit_selected_row");
         if(rpProjection == null || !wpOpen || !wjLive || stage == null || wpIndex < 0 || wpIndex >= wpData.length)
         {
            epReceipt("request_rejected","fresh_policy_or_row_required");
            return false;
         }
         var projection:Object = rpProjection;
         var current:Object = wmAdapter.getView();
         var row:Object = wpData[wpIndex];
         if(!epInt(projection.checkpointLoadSerial,1,2147483647) || !epInt(projection.checkpointRevision,0,2147483647) || projection.owner !== current.owner || projection.bindingGeneration !== current.bindingGeneration || projection.catalogueRequestId !== current.known.requestId || projection.catalogueContext !== current.known.context)
         {
            epReceipt("request_rejected","stale_policy");
            return false;
         }
         var matched:Boolean = false;
         var i:int = 0;
         while(i < projection.rows.length)
         {
            if(projection.rows[i].questId === row.questId && projection.rows[i].id === row.id)
            {
               matched = true;
            }
            i++;
         }
         if(!matched)
         {
            epReceipt("request_rejected","pair_not_in_policy");
            return false;
         }
         var started:int = getTimer();
         var intent:Object = {
            "token":int(token),
            "projection":projection,
            "owner":current.owner,
            "generation":current.bindingGeneration,
            "bindingEpoch":current.bindingEpoch,
            "catalogueRequest":current.known.requestId,
            "catalogueContext":current.known.context,
            "loadSerial":projection.checkpointLoadSerial,
            "savedRevision":projection.checkpointRevision,
            "questId":row.questId,
            "objectiveId":row.id,
            "mode":projection.mode,
            "tab":wmTab,
            "runtimeEpoch":current.runtimeEpoch,
            "revision":current.revision,
            "started":started,
            "dispatched":false
         };
         if(started < 0 || !epCurrent(intent) || epLastToken !== int(token) || epPending != null)
         {
            return false;
         }
         epPending = intent;
         epReceipts = 0;
         addEventListener(Event.ENTER_FRAME,epFrame,false,0,true);
         epReceipt("queued","explicit_selected_row");
         return true;
      }
      
      private function epFrame(event:Event) : void
      {
         var intent:Object = epPending;
         if(intent == null)
         {
            return;
         }
         var now:int = getTimer();
         if(now < intent.started || now - intent.started > 2000 || !epCurrent(intent))
         {
            if(epPending === intent)
            {
               epReceipt("cancelled","stale_or_timeout");
               epCancel();
            }
            return;
         }
         if(epPending !== intent)
         {
            return;
         }
         if(intent.dispatched === true)
         {
            return;
         }
         intent.dispatched = true;
         epReceipt("dispatch","native_endpoint_read");
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestObjectiveEndpoints",[intent.token,intent.questId,intent.objectiveId,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext,intent.loadSerial,intent.savedRevision]));
      }
      
      private function epReject(intent:Object, reason:String) : void
      {
         if(epPending === intent)
         {
            epReceipt("rejected",reason);
            epCancel();
         }
      }
      
      private function epReceive(data:Object) : void
      {
         var intent:Object = epPending;
         if(intent == null || intent.dispatched !== true || data == null || typeof data != "object" || data is Array || data.requestId !== intent.token || data.owner !== intent.owner || data.bindingGeneration !== intent.generation || data.questId !== intent.questId || data.objectiveId !== intent.objectiveId)
         {
            return;
         }
         epReceipt("received","matching");
         var now:int = getTimer();
         if(!epCurrent(intent) || now < intent.started || now - intent.started > 2000)
         {
            epReject(intent,"stale_or_timeout");
            return;
         }
         if(data.schemaVersion !== 1 || data.catalogueRequestId !== intent.catalogueRequest || data.catalogueContext !== intent.catalogueContext || data.checkpointLoadSerial !== intent.loadSerial || data.checkpointRevision !== intent.savedRevision || typeof data.success != "boolean" || typeof data.reason != "string" || data.reason.length > 128 || typeof data.kind != "string" || typeof data.worldPath != "string" || data.worldPath.length > 1024 || data.catalogueCorrelationVerified !== false || data.groundVerified !== false || data.canNavigate !== false || !(data.endpoints is Array) || data.endpoints.length > 32)
         {
            epReject(intent,"invalid_envelope");
            return;
         }
         if(data.success !== true || data.reason !== "")
         {
            epReject(intent,"native_read_failed");
            return;
         }
         var kind:String = data.kind;
         var path:String = data.worldPath;
         if(kind != "native_markers" && kind != "no_pin" && kind != "inactive_objective" && kind != "outside_current_world" && kind != "no_visible_native_pin")
         {
            epReject(intent,"invalid_kind");
            return;
         }
         var records:Array = data.endpoints;
         if(kind == "native_markers" && (records.length == 0 || path.length == 0) || kind != "native_markers" && records.length != 0)
         {
            epReject(intent,"invalid_geometry_kind");
            return;
         }
         var points:Array = [];
         var seen:Object = {};
         var i:int = 0;
         while(i < records.length)
         {
            var record:Object = records[i];
            if(record == null || typeof record != "object" || record is Array)
            {
               epReject(intent,"invalid_marker");
               return;
            }
            var tag:Object = record.pinTag;
            var markerPath:Object = record.worldPath;
            var markerKind:Object = record.kind;
            var x:Object = record.x;
            var y:Object = record.y;
            var z:Object = record.z;
            var authored:Object = record.authoredRadius;
            var radius:Object = record.radius;
            var visible:Object = record.visibleRadius;
            var known:Object = record.known;
            var discovered:Object = record.discovered;
            if(typeof tag != "string" || tag.length < 1 || tag.length > 1024 || seen["$" + tag] === true || markerPath !== path || !epScalar(x,-1000000,1000000) || !epScalar(y,-1000000,1000000) || !epScalar(z,-1000000,1000000) || !epScalar(authored,0,100000) || !epScalar(radius,0,100000) || !epScalar(visible,0,100000) || typeof known != "boolean" || typeof discovered != "boolean" || !known && !discovered || markerKind !== (authored > 0 || radius > 0 || visible > 0 ? "search_area" : "point_marker"))
            {
               epReject(intent,"invalid_marker");
               return;
            }
            seen["$" + tag] = true;
            points.push({
               "pinTag":tag,
               "worldPath":path,
               "kind":markerKind,
               "x":x,
               "y":y,
               "z":z,
               "authoredRadius":authored,
               "radius":radius,
               "visibleRadius":visible,
               "known":known,
               "discovered":discovered
            });
            i++;
         }
         now = getTimer();
         if(!epCurrent(intent) || epPending !== intent || now < intent.started || now - intent.started > 2000)
         {
            epReject(intent,"superseded_read");
            return;
         }
         epCache = {
            "intent":intent,
            "kind":kind,
            "worldPath":path,
            "endpoints":points
         };
         epReceipt("accepted","native_marker_snapshot",points.length);
         epPending = null;
         removeEventListener(Event.ENTER_FRAME,epFrame);
         grQueue();
      }
      
      public function GetTravelerObjectiveEndpoints() : Object
      {
         if(epCache == null || !epCurrent(epCache.intent))
         {
            epCache = null;
            return {
               "applied":false,
               "reason":"fresh_endpoint_request_required",
               "endpoints":[],
               "canNavigate":false
            };
         }
         var copied:Array = [];
         var i:int = 0;
         while(i < epCache.endpoints.length)
         {
            var point:Object = {};
            for(var key:String in epCache.endpoints[i])
            {
               point[key] = epCache.endpoints[i][key];
            }
            copied.push(point);
            i++;
         }
         return {
            "applied":true,
            "questId":epCache.intent.questId,
            "objectiveId":epCache.intent.objectiveId,
            "kind":epCache.kind,
            "worldPath":epCache.worldPath,
            "endpoints":copied,
            "acceptedCatalogueCorrelated":true,
            "checkpointLoadSerial":epCache.intent.loadSerial,
            "checkpointRevision":epCache.intent.savedRevision,
            "nativeFreshnessVerified":false,
            "requiresFreshEndpointRequest":true,
            "canNavigate":false,
            "groundVerified":false
         };
      }
      
      private function epDecorateProjection(projection:Object) : Object
      {
         var location:Object = GetTravelerObjectiveEndpoints();
         if(projection.applied !== true || location.applied !== true || projection.checkpointLoadSerial !== location.checkpointLoadSerial || projection.checkpointRevision !== location.checkpointRevision)
         {
            return projection;
         }
         var i:int = 0;
         while(i < projection.rows.length)
         {
            var row:Object = projection.rows[i];
            if(!(row.questId !== location.questId || row.id !== location.objectiveId))
            {
               row.nativeEndpointKind = location.kind;
               row.nativeEndpointWorldPath = location.worldPath;
               row.nativeEndpoints = location.endpoints;
               row.locationVerified = location.kind == "native_markers" && location.endpoints.length > 0;
               row.endpointFreshnessVerified = false;
               row.requiresFreshEndpointRequest = true;
            }
            i++;
         }
         return projection;
      }
      
      private function ndReceipt(stageName:String, reason:String) : void
      {
         if(ndReceipts >= 12)
         {
            return;
         }
         ++ndReceipts;
         trace("TRAVELER_DESTINATION_UI|stage=" + wjDiagnosticCode(stageName) + "|intent=" + ndSerial + "|reason=" + wjDiagnosticCode(reason) + "|navigation=false");
      }
      
      private function ndInit() : void
      {
         coInit();
         dfInit();
         rsInit();
         if(ndSelector == null)
         {
            ndSelector = new TravelerNextDestination();
         }
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.objective.follow",[ndReceiveFollow]));
      }
      
      private function ndCancel() : void
      {
         dfAbortNext();
         var old:Object = ndFollow;
         ndFlow = ndFollow = null;
         removeEventListener(Event.ENTER_FRAME,ndFrame);
         if(old != null)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelObjectiveFollow",[old.token,old.context]));
         }
      }
      
      private function ndReset() : void
      {
         dfReset();
         ndMessage = ndMessageQuest = ndMessageId = "";
         ndCancel();
      }
      
      private function ndNonce() : int
      {
         var floor:Number = Math.max(wjNonce,rpLastToken,epLastToken,ndFollowNonce);
         if(floor >= 2147483647)
         {
            return 0;
         }
         wjNonce = int(floor) + 1;
         return wjNonce;
      }
      
      private function ndCapture(serial:int) : Object
      {
         if(coActive)
         {
            return null;
         }
         if(rsActive)
         {
            return null;
         }
         if(!wjUsable() || wmMove != null || wmDiscardConfirm || wmQueued != null || wmPendingCommand != null || wpData.length == 0)
         {
            return null;
         }
         var view:Object = wmAdapter.getView();
         if(view.known.fresh !== true || wmTab == "selected" && view.selectedFresh !== true)
         {
            return null;
         }
         var row:Object = wpData[wpIndex];
         return {
            "serial":serial,
            "owner":view.owner,
            "generation":view.bindingGeneration,
            "bindingEpoch":view.bindingEpoch,
            "tab":wmTab,
            "details":wpDetails,
            "questId":row.questId,
            "id":row.id,
            "runtimeEpoch":view.runtimeEpoch,
            "revision":view.revision,
            "catalogueRequest":view.known.requestId,
            "catalogueContext":view.known.context,
            "started":getTimer()
         };
      }
      
      private function ndCurrent(intent:Object) : Boolean
      {
         if(intent == null || ndSerial !== intent.serial || !wjUsable() || wmTab !== intent.tab || wpDetails !== intent.details || wmMove != null || wmDiscardConfirm || wmQueued != null || wmPendingCommand != null || wpIndex < 0 || wpIndex >= wpData.length)
         {
            return false;
         }
         var row:Object = wpData[wpIndex];
         if(row.questId !== intent.questId || row.id !== intent.id)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         return view.owner === intent.owner && view.bindingGeneration === intent.generation && view.bindingEpoch === intent.bindingEpoch && view.known.fresh === true && view.known.requestId === intent.catalogueRequest && view.known.context === intent.catalogueContext && (intent.tab != "selected" || view.runtimeEpoch === intent.runtimeEpoch && view.revision === intent.revision) && ndSerial === intent.serial && wjUsable() && wpIndex >= 0 && wpIndex < wpData.length && wpData[wpIndex].questId === intent.questId && wpData[wpIndex].id === intent.id;
      }
      
      private function ndRefreshCurrent(intent:Object) : Boolean
      {
         if(intent == null || ndSerial !== intent.serial || !wjUsable() || wmTab !== intent.tab || wpDetails !== intent.details || wmMove != null || wmDiscardConfirm || wmQueued != null || wmPendingCommand != null && wmPendingCommand.action != "read")
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         return view.owner === intent.owner && view.bindingGeneration === intent.generation && view.bindingEpoch === intent.bindingEpoch && (intent.tab != "selected" || view.runtimeEpoch === intent.runtimeEpoch && view.revision === intent.revision) && ndSerial === intent.serial && wjUsable();
      }
      
      private function ndEnd(intent:Object, key:String, reason:String, nativeReply:Boolean = false) : void
      {
         if(ndFlow !== intent && ndFollow !== intent)
         {
            return;
         }
         ndMessage = key;
         ndMessageQuest = intent.questId;
         ndMessageId = intent.id;
         if(nativeReply && ndFollow === intent)
         {
            ndFollow = null;
         }
         ndReceipt("finished",reason);
         ndCancel();
         wjRenderWanted = true;
      }
      
      public function RequestTravelerNextDestination() : Boolean
      {
         if(ndSerial == 2147483647)
         {
            return false;
         }
         var serial:int = ++ndSerial;
         ndCancel();
         if(ndSerial !== serial || ndFlow != null || ndFollow != null)
         {
            return false;
         }
         var intent:Object = ndCapture(serial);
         if(intent == null || intent.started < 0 || ndSerial !== serial || ndFlow != null || ndFollow != null)
         {
            return false;
         }
         intent.phase = "refresh";
         ndFlow = intent;
         ndMessage = "destinationPending";
         ndReceipts = 0;
         wjCancelDetail();
         if(ndFlow !== intent || ndSerial !== serial || !ndCurrent(intent))
         {
            return false;
         }
         wjDetailWanted = wjWantFocus = false;
         wjRefreshWanted = true;
         if(intent.tab == "selected")
         {
            wmReadWanted = true;
         }
         addEventListener(Event.ENTER_FRAME,ndFrame,false,0,true);
         ndReceipt("next_requested","explicit_refresh");
         wjRenderWanted = true;
         return true;
      }
      
      private function ndFrame(event:Event) : void
      {
         var intent:Object = ndFlow != null ? ndFlow : ndFollow;
         if(intent == null)
         {
            return;
         }
         var now:int = getTimer();
         var refreshing:Boolean = intent === ndFlow && intent.phase == "refresh";
         if(now < intent.started || now - intent.started > 6000 || !(refreshing ? ndRefreshCurrent(intent) : ndCurrent(intent)))
         {
            ndEnd(intent,"destinationBlocked","context_or_timeout");
            return;
         }
         if(refreshing && wmPendingCommand != null)
         {
            return;
         }
         if(ndFollow === intent)
         {
            if(intent.queued === true && intent.dispatched !== true)
            {
               var view:Object = wmAdapter.getView();
               if(view.known.fresh !== true || view.known.requestId !== intent.catalogueRequest || view.known.context !== intent.catalogueContext)
               {
                  ndEnd(intent,"destinationFollowFailed","catalogue_changed");
                  return;
               }
               intent.queued = false;
               intent.dispatched = true;
               if(ndFollow !== intent || !ndCurrent(intent))
               {
                  return;
               }
               ndReceipt("follow_dispatch","explicit_follow");
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerRequestObjectiveFollow",[intent.token,intent.context,intent.owner,intent.generation,intent.loadSerial,intent.savedRevision]));
            }
            return;
         }
         if(intent.phase == "refresh")
         {
            var current:Object = wmAdapter.getView();
            if(current.known.fresh !== true || current.known.requestId <= intent.catalogueRequest || wjRefreshWanted || intent.tab == "selected" && current.selectedFresh !== true)
            {
               return;
            }
            intent.catalogueRequest = current.known.requestId;
            intent.catalogueContext = current.known.context;
            if(wpData.length == 0)
            {
               ndEnd(intent,"destinationNone","no_remaining_candidate");
               return;
            }
            intent.questId = wpData[wpIndex].questId;
            intent.id = wpData[wpIndex].id;
            var token:int = ndNonce();
            if(token == 0 || ndFlow !== intent)
            {
               ndEnd(intent,"destinationBlocked","nonce_exhausted");
               return;
            }
            intent.policyToken = token;
            intent.phase = "policy";
            if(!RequestTravelerRouteCandidatePolicy(token,intent.tab == "selected"))
            {
               ndEnd(intent,"destinationBlocked","policy_unavailable");
            }
            return;
         }
         if(intent.phase == "policy")
         {
            if(rpLastToken !== intent.policyToken)
            {
               ndEnd(intent,"destinationBlocked","policy_superseded");
               return;
            }
            if(rpPending != null)
            {
               return;
            }
            if(rpProjection == null)
            {
               ndEnd(intent,"destinationBlocked","policy_failed");
               return;
            }
            if(intent.deferralToken == null)
            {
               var deferralToken:int = ndNonce();
               intent.deferralToken = deferralToken;
               if(deferralToken <= 0 || !dfRequestRead("next",intent,deferralToken))
               {
                  ndEnd(intent,"destinationBlocked","deferral_read_unavailable");
               }
               return;
            }
            if(dfPending != null && dfPending.token === intent.deferralToken)
            {
               return;
            }
            var chosen:Object = dfGuide(rpProjection,int(intent.deferralToken));
            if(ndFlow !== intent || !ndCurrent(intent))
            {
               return;
            }
            if(chosen.applied !== true || chosen.destination == null)
            {
               ndEnd(intent,chosen.reason == "choice_required" ? "destinationChoice" : (chosen.reason == "no_remaining_candidate" ? "destinationNone" : "destinationBlocked"),String(chosen.reason));
               return;
            }
            var index:int = -1;
            var i:int = 0;
            while(i < wpData.length)
            {
               if(wpData[i].questId === chosen.destination.questId && wpData[i].id === chosen.destination.id)
               {
                  index = i;
               }
               i++;
            }
            if(index < 0)
            {
               ndEnd(intent,"destinationBlocked","pair_not_in_current_rows");
               return;
            }
            wpIndex = index;
            if(!wmSelectAllowed(wpData[index]))
            {
               ndEnd(intent,"destinationBlocked","selected_goal_unresolved");
               return;
            }
            intent.questId = chosen.destination.questId;
            intent.id = chosen.destination.id;
            intent.details = true;
            intent.phase = "endpoints";
            wpConfirm();
            var endpointToken:int = ndNonce();
            if(ndFlow !== intent || !ndCurrent(intent))
            {
               return;
            }
            if(endpointToken != 0 && intent.tab == "selected" && !gsAuthorizeNext(intent,endpointToken,chosen.destination.orderIndex))
            {
               ndEnd(intent,"destinationBlocked","selected_origin_unavailable");
               return;
            }
            if(ndFlow !== intent || !ndCurrent(intent))
            {
               return;
            }
            if(endpointToken == 0 || !RequestTravelerObjectiveEndpoints(endpointToken))
            {
               ndEnd(intent,"destinationBlocked","endpoint_request_unavailable");
               return;
            }
            if(ndFlow !== intent)
            {
               return;
            }
            intent.endpointToken = endpointToken;
            ndReceipt("destination_selected","ordered_candidate");
            return;
         }
         if(intent.phase == "endpoints")
         {
            if(epLastToken !== intent.endpointToken)
            {
               ndEnd(intent,"destinationBlocked","endpoint_superseded");
               return;
            }
            if(epPending != null)
            {
               return;
            }
            var location:Object = GetTravelerObjectiveEndpoints();
            if(ndFlow !== intent || !ndCurrent(intent))
            {
               return;
            }
            if(location.applied !== true || location.questId !== intent.questId || location.objectiveId !== intent.id)
            {
               ndEnd(intent,"destinationBlocked","endpoint_failed");
               return;
            }
            var key:String = location.kind == "no_pin" ? "noPin" : (location.kind == "outside_current_world" || location.kind == "no_visible_native_pin" ? "pinOutsideRegion" : (location.kind == "inactive_objective" ? "destinationBlocked" : ""));
            ndEnd(intent,key,"native_endpoint_accepted");
         }
      }
      
      public function RequestTravelerObjectiveFollow() : Boolean
      {
         if(!wpDetails || ndSerial == 2147483647)
         {
            return false;
         }
         var serial:int = ++ndSerial;
         ndCancel();
         if(ndSerial !== serial || ndFlow != null || ndFollow != null)
         {
            return false;
         }
         var intent:Object = ndCapture(serial);
         var known:Object = intent != null ? wmKnownPair(intent.questId,intent.id) : null;
         if(intent == null || intent.started < 0 || known == null || known.available !== true || known.state != "active" || known.questState != "active")
         {
            return false;
         }
         var token:int = ndNonce();
         if(token == 0 || ndSerial !== serial || ndFlow != null || ndFollow != null)
         {
            return false;
         }
         intent.token = token;
         intent.context = intent.owner + ":g:" + intent.generation + ":follow";
         intent.queued = false;
         intent.dispatched = false;
         ndFollowNonce = token;
         ndFollow = intent;
         ndMessage = "destinationPending";
         ndReceipts = 0;
         addEventListener(Event.ENTER_FRAME,ndFrame,false,0,true);
         ndReceipt("follow_begin","explicit_follow");
         wjRenderWanted = true;
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBeginObjectiveFollow",[token,intent.questId,intent.id,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext]));
         return true;
      }
      
      public function ConfigureTravelerObjectiveFollow(token:Object, loadSerial:Object, savedRevision:Object) : Boolean
      {
         var intent:Object = ndFollow;
         if(intent == null || token !== intent.token || intent.queued === true || intent.dispatched === true || !ndCurrent(intent) || !epInt(loadSerial,1,2147483647) || !epInt(savedRevision,0,2147483647))
         {
            return false;
         }
         intent.loadSerial = int(loadSerial);
         intent.savedRevision = int(savedRevision);
         intent.queued = true;
         ndReceipt("follow_queued","checkpoint_configured");
         return true;
      }
      
      private function ndReceiveFollow(data:Object) : void
      {
         var intent:Object = ndFollow;
         if(intent == null || intent.dispatched !== true || data == null || data is Array || data.requestId !== intent.token || data.context !== intent.context || data.owner !== intent.owner || data.bindingGeneration !== intent.generation || data.questId !== intent.questId || data.objectiveId !== intent.id)
         {
            return;
         }
         var now:int = getTimer();
         if(now < intent.started || now - intent.started > 6000 || !ndCurrent(intent) || data.schemaVersion !== 1 || data.catalogueRequestId !== intent.catalogueRequest || data.catalogueContext !== intent.catalogueContext || data.checkpointLoadSerial !== intent.loadSerial || data.checkpointRevision !== intent.savedRevision || typeof data.success != "boolean" || typeof data.reason != "string" || data.reason.length > 128 || typeof data.trackSubmitted != "boolean" || typeof data.highlightSubmitted != "boolean" || typeof data.highlightAccepted != "boolean" || typeof data.trackObserved != "boolean" || typeof data.highlightObserved != "boolean" || data.trackObserved && !data.trackSubmitted || data.highlightObserved && !data.highlightSubmitted || data.highlightAccepted && !data.highlightSubmitted)
         {
            ndEnd(intent,"destinationFollowFailed","invalid_follow_outcome",true);
            return;
         }
         var success:Boolean = data.success === true && data.reason == "" && data.trackSubmitted === true && data.highlightSubmitted === true && data.highlightAccepted === true && data.trackObserved === true && data.highlightObserved === true;
         now = getTimer();
         if(ndFollow !== intent)
         {
            return;
         }
         if(now < intent.started || now - intent.started > 6000 || !ndCurrent(intent))
         {
            ndEnd(intent,"destinationFollowFailed","stale_follow_outcome",true);
            return;
         }
         ndEnd(intent,success ? "destinationFollowed" : "destinationFollowFailed",success ? "native_follow_observed" : "follow_unconfirmed",true);
         if(ndSerial === intent.serial && ndFlow == null && ndFollow == null && ndCurrent(intent))
         {
            wjDetailWanted = true;
            wjWantFocus = false;
         }
      }
      
      private function ndMakeAction(parent:MovieClip, label:String) : MovieClip
      {
         var row:MovieClip = wpMakeRow();
         parent.addChild(row);
         row.validateNow();
         row["ndPlainAction"] = true;
         row.mouseEnabled = true;
         row.mouseChildren = false;
         parent.mouseEnabled = parent.mouseChildren = true;
         ndSetAction(row,label);
         return row;
      }
      
      private function ndSetAction(row:MovieClip, label:String) : void
      {
         wpSetText(row,wmEscape(wpText(label)),false,false,388,18,-1,90);
         var width:Number = Math.min(388,Math.max(88,Math.ceil(Number(row["tfObjective"].textWidth)) + 36));
         row["mcBackground"].x = width;
         wpSetText(row,wmEscape(wpText(label)),false,false,width,18,-1,90);
         row["ndActionWidth"] = width;
         if(row["mcPinIcon"] != null)
         {
            row["mcPinIcon"].visible = false;
         }
         if(row["mcTrackIndicator"] != null)
         {
            row["mcTrackIndicator"].visible = false;
         }
         if(row["mcSelection"] != null)
         {
            row["mcSelection"].visible = false;
         }
      }
      
      private function ndLayoutActions(buttons:Array, row:MovieClip) : void
      {
         var left:Number = row["mcBackground"].x - 420 + 16;
         var cursor:Number = left;
         var top:Number = 0;
         var lineHeight:Number = 36;
         var i:int = 0;
         while(i < buttons.length)
         {
            var button:MovieClip = buttons[i] as MovieClip;
            var plain:Boolean = button["ndPlainAction"] === true;
            var hint:InputFeedbackButton = plain ? null : button as InputFeedbackButton;
            if(hint != null)
            {
               hint.updateDataFromStage();
               if((hint == wmUpButton || hint == wmDownButton) && InputManager.getInstance().isGamepad())
               {
                  wmHideShortcut(hint);
               }
            }
            if(button.visible)
            {
               var width:Number = plain ? Number(button["ndActionWidth"]) : hint.getViewWidth() * hint.scaleX;
               var height:Number = plain ? Number(button["mcBackground"].height) : 36;
               if(cursor > left && cursor + width > left + 388)
               {
                  cursor = left;
                  top += lineHeight + 6;
                  lineHeight = 36;
               }
               button.x = cursor;
               button.y = plain ? top : top + 18;
               lineHeight = Math.max(lineHeight,height);
               cursor += width + 12;
            }
            i++;
         }
         row["mcBackground"].height = top + lineHeight;
         row["mcBackground"].y = row["mcBackground"].height / 2;
      }
      
      private function ndEnsureControls() : void
      {
         if(ndNextButton != null || wmActions == null)
         {
            return;
         }
         ndNextButton = ndMakeAction(wmActions,"destinationNext");
         ndFollowButton = ndMakeAction(wmActions,"destinationFollow");
         ndNextButton.addEventListener(MouseEvent.CLICK,ndNextClick,false,0,true);
         ndFollowButton.addEventListener(MouseEvent.CLICK,ndFollowClick,false,0,true);
      }
      
      private function ndNextClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         RequestTravelerNextDestination();
      }
      
      private function ndFollowClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         RequestTravelerObjectiveFollow();
      }
      
      private function ndDrawControls() : void
      {
         if(ndNextButton == null)
         {
            return;
         }
         var view:Object = wmAdapter.getView();
         var idle:Boolean = ndFlow == null && ndFollow == null && wmMove == null && wmQueued == null && wmPendingCommand == null && !wmDiscardConfirm;
         ndSetAction(ndNextButton,"destinationNext");
         ndSetAction(ndFollowButton,"destinationFollow");
         ndNextButton.visible = idle && wpOpen && wpData.length > 0 && view.known.fresh === true && (wmTab != "selected" || view.selectedFresh === true);
         var row:Object = wpData.length > 0 ? wmKnownPair(wpData[wpIndex].questId,wpData[wpIndex].id) : null;
         ndFollowButton.visible = idle && wpDetails && row != null && row.available === true && row.state == "active" && row.questState == "active";
      }
      
      private function ndDrawDetails() : void
      {
         if(coEntry != null)
         {
            coEntry.visible = false;
         }
         dfDrawControls();
         if(rsEntry != null)
         {
            rsEntry.visible = false;
         }
         ndDrawControls();
         wmMemberButton.visible = wmBeginButton.visible = wmUpButton.visible = wmDownButton.visible = false;
         ndLayoutActions([ndNextButton,ndFollowButton,dfManualButton,dfLevelButton,dfRestoreButton,dfRefreshButton],wmActions);
         wmActions.y = wpFooter.y + wpFooter["mcBackground"].height + 6;
         wmActions.visible = ndNextButton.visible || ndFollowButton.visible || dfManualButton.visible || dfLevelButton.visible || dfRestoreButton.visible || dfRefreshButton.visible;
      }
      
      private function ndHandleInput(event:InputEvent) : Boolean
      {
         if(!wjUsable() || event.handled || wmMove != null || wmDiscardConfirm)
         {
            return false;
         }
         var d:InputDetails = event.details;
         if((ndFlow != null || ndFollow != null) && (d.value == InputValue.KEY_DOWN || d.value == InputValue.KEY_UP))
         {
            ndCancel();
         }
         return false;
      }
      
      private function ndInfo(info:String) : String
      {
         var shown:Boolean = ndMessage == "destinationPending" && (ndFlow != null || ndFollow != null);
         if(!shown && ndMessage != "" && wpData.length > 0)
         {
            shown = wpData[wpIndex].questId === ndMessageQuest && wpData[wpIndex].id === ndMessageId;
         }
         return shown ? wpText(ndMessage) + "<br><br>" + info : info;
      }
      
      private function ndPointerCancel(event:Event) : void
      {
         if(ndFlow != null || ndFollow != null)
         {
            ndCancel();
         }
      }
      
      private function ndRefreshHints() : void
      {
         if(ndNextButton == null)
         {
            return;
         }
         ndSetAction(ndNextButton,"destinationNext");
         ndSetAction(ndFollowButton,"destinationFollow");
      }
      
      private function rsReceipt(stageName:String, reason:String) : void
      {
         if(rsReceipts >= 16)
         {
            return;
         }
         ++rsReceipts;
         trace("TRAVELER_RUN_SETTINGS_UI|stage=" + wjDiagnosticCode(stageName) + "|request=" + (rsPending != null ? rsPending.token : rsReadRequest) + "|owner=" + wjDiagnosticCode(rsOwner) + "|generation=" + rsGeneration + "|reason=" + wjDiagnosticCode(reason) + "|navigation=false");
      }
      
      private function rsInit() : void
      {
         rsFields = ["respectLevels","levelMargin","fastTravelMode","fastTravelThresholdMetres","ordinaryTravelMode","allowBoatShortcuts","preserveDestination","allowMeditation","includeRevealedLocations","informationScope","manualOrdering"];
         rsModules = [[0,1,9,8,10,6],[2,3,4,5],[7]];
         rsHeld = {};
         rsRows = [];
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.run.preferences",[rsReceive]));
         addEventListener(Event.ENTER_FRAME,rsFrame,false,0,true);
      }
      
      private function rsValues(value:Object, requireThreshold:Boolean = true) : Object
      {
         if(value == null || value is Array)
         {
            return null;
         }
         var out:Object = {};
         var i:int = 0;
         while(i < rsFields.length)
         {
            var field:String = rsFields[i];
            var item:Object = value[field];
            if(i == 1 || i == 2 || i == 3 || i == 4 || i == 9)
            {
               var maximum:int = i == 1 ? 100 : (i == 3 ? 1000000 : (i == 4 ? 3 : (i == 9 ? 1 : 2)));
               if(!epInt(item,0,maximum))
               {
                  return null;
               }
               out[field] = int(item);
            }
            else
            {
               if(typeof item != "boolean")
               {
                  return null;
               }
               out[field] = item;
            }
            i++;
         }
         if(requireThreshold && out.fastTravelMode == 1 && out.fastTravelThresholdMetres <= 0)
         {
            return null;
         }
         return out;
      }
      
      private function rsCurrent() : Boolean
      {
         return rsActive && wjUsable() && !wpDetails && rsOwner == wjOwner && rsGeneration == wjGeneration;
      }
      
      public function OpenTravelerRunPreferences() : Boolean
      {
         if(coActive)
         {
            coClose();
         }
         if(!wjUsable() || wpDetails || wmMove != null || wmDiscardConfirm || wmQueued != null || wmPendingCommand != null || wjOwner == "" || rsSerial == 2147483647)
         {
            return false;
         }
         rsClose(false);
         ++rsSerial;
         rsOwner = wjOwner;
         rsGeneration = wjGeneration;
         rsActive = true;
         rsDraft = null;
         rsReadRequest = rsLoad = rsRevision = 0;
         rsModule = -1;
         rsIndex = 0;
         rsDirty = false;
         rsMessage = "runSettingsPending";
         rsReceipts = 0;
         rsHeld = {};
         var token:int = ndNonce();
         var started:int = getTimer();
         if(token <= 0 || started < 0)
         {
            rsClose(false);
            return false;
         }
         rsPending = {
            "token":token,
            "kind":"read",
            "serial":rsSerial,
            "owner":rsOwner,
            "generation":rsGeneration,
            "started":started,
            "queued":true,
            "dispatched":false,
            "cleaned":false
         };
         rsReceipt("opened","explicit_read");
         wjRenderWanted = true;
         rsRenderWanted = true;
         return true;
      }
      
      private function rsClose(redraw:Boolean = true) : void
      {
         var token:int = rsPending != null ? int(rsPending.token) : rsReadRequest;
         if(token > 0)
         {
            rsCancellation = {
               "token":token,
               "owner":rsOwner,
               "generation":rsGeneration
            };
         }
         rsActive = false;
         rsPending = null;
         rsDraft = null;
         rsReadRequest = rsLoad = rsRevision = 0;
         rsDirty = false;
         if(rsPanel)
         {
            rsPanel.visible = false;
         }
         if(redraw)
         {
            wjRenderWanted = true;
         }
      }
      
      private function rsFrame(event:Event) : void
      {
         var cancel:Object = rsCancellation;
         rsCancellation = null;
         if(cancel != null)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelRunPreferences",[cancel.token,cancel.owner,cancel.generation]));
         }
         if(!rsActive)
         {
            return;
         }
         if(!rsCurrent())
         {
            rsReceipt("closed","context_changed");
            rsClose();
            return;
         }
         var intent:Object = rsPending;
         if(intent != null)
         {
            var now:int = getTimer();
            if(now < intent.started || now - intent.started > 5000)
            {
               rsReceipt("failed","timeout");
               rsMessage = "runSettingsFailed";
               rsDraft = null;
               rsCloseRequest();
               wjRenderWanted = true;
               return;
            }
            if(intent.cleaned !== true)
            {
               intent.cleaned = true;
               ndReset();
               if(rsPending !== intent || !rsCurrent())
               {
                  return;
               }
               rpCancel();
               if(rsPending !== intent || !rsCurrent())
               {
                  return;
               }
               epCancel();
               if(rsPending !== intent || !rsCurrent())
               {
                  return;
               }
               wjCancelDetail();
               if(rsPending !== intent || !rsCurrent())
               {
                  return;
               }
               wjDetailWanted = wjWantFocus = false;
            }
            if(intent.queued === true && intent.dispatched !== true)
            {
               intent.queued = false;
               intent.dispatched = true;
               rsReceipt("dispatch",intent.kind);
               if(intent.kind == "read")
               {
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadRunPreferences",[intent.token,intent.owner,intent.generation]));
               }
               else
               {
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyRunPreferences",[intent.token,intent.owner,intent.generation,intent.readRequest,intent.load,intent.revision,intent.payload]));
               }
            }
         }
         if(rsRenderWanted)
         {
            rsRenderWanted = false;
            rsDraw();
         }
      }
      
      private function rsCloseRequest() : void
      {
         if(rsPending != null)
         {
            rsCancellation = {
               "token":rsPending.token,
               "owner":rsPending.owner,
               "generation":rsPending.generation
            };
         }
         rsPending = null;
         rsReadRequest = 0;
      }
      
      private function rsReceive(data:Object) : void
      {
         var intent:Object = rsPending;
         if(intent == null || intent.dispatched !== true || data == null || data is Array)
         {
            return;
         }
         var token:Object = data.requestId;
         var owner:Object = data.owner;
         var generation:Object = data.bindingGeneration;
         if(token !== intent.token || owner !== intent.owner || generation !== intent.generation)
         {
            rsReceipt("ignored","foreign_reply");
            return;
         }
         var schema:Object = data.schemaVersion;
         var kind:Object = data.kind;
         var success:Object = data.success;
         var reason:Object = data.reason;
         var load:Object = data.checkpointLoadSerial;
         var revision:Object = data.checkpointRevision;
         var applied:Object = data.applied;
         var values:Object = rsValues(data);
         var now:int = getTimer();
         if(rsPending !== intent || !rsCurrent())
         {
            return;
         }
         if(schema !== 1 || kind !== intent.kind || typeof success != "boolean" || typeof reason != "string" || reason.length > 96 || !epInt(load,1,2147483647) || !epInt(revision,0,2147483647) || now < intent.started || now - intent.started > 5000 || typeof applied != "boolean" || intent.kind == "read" && applied !== false || success && (reason != "" || values == null) || intent.kind == "apply" && (success && (applied !== true || load !== intent.load || revision !== intent.revision + 1)))
         {
            rsCancellation = {
               "token":intent.token,
               "owner":intent.owner,
               "generation":intent.generation
            };
            rsPending = null;
            rsReadRequest = 0;
            rsDraft = null;
            rsMessage = "runSettingsFailed";
            rsReceipt("rejected","invalid_or_uncertain_reply");
            wjRenderWanted = true;
            return;
         }
         rsPending = null;
         if(!success)
         {
            rsCancellation = {
               "token":intent.token,
               "owner":intent.owner,
               "generation":intent.generation
            };
            rsDraft = null;
            rsReadRequest = 0;
            rsMessage = "runSettingsFailed";
            rsReceipt("failed",reason);
            wjRenderWanted = true;
            return;
         }
         rsDraft = values;
         rsLoad = int(load);
         rsRevision = int(revision);
         rsDirty = false;
         if(intent.kind == "read")
         {
            rsReadRequest = int(token);
            rsMessage = "runSettingsScope";
         }
         else
         {
            rsReadRequest = 0;
            rsMessage = "runSettingsSaved";
         }
         rsReceipt("accepted",intent.kind);
         wjRenderWanted = true;
      }
      
      private function rsPayload(value:Object) : String
      {
         var valid:Object = rsValues(value);
         if(valid == null)
         {
            return "";
         }
         var parts:Array = [];
         var i:int = 0;
         while(i < rsFields.length)
         {
            parts.push(typeof valid[rsFields[i]] == "boolean" ? (valid[rsFields[i]] ? "1" : "0") : String(valid[rsFields[i]]));
            i++;
         }
         var text:String = parts.join("|");
         return text.length <= 96 ? text : "";
      }
      
      public function ApplyTravelerRunPreferences() : Boolean
      {
         if(!rsCurrent() || rsPending != null || rsReadRequest <= 0 || rsRevision >= 2147483647)
         {
            return false;
         }
         var payload:String = rsPayload(rsDraft);
         if(payload == "")
         {
            return false;
         }
         var token:int = ndNonce();
         var started:int = getTimer();
         if(token <= 0 || started < 0 || !rsCurrent() || rsPending != null)
         {
            return false;
         }
         rsPending = {
            "token":token,
            "kind":"apply",
            "serial":rsSerial,
            "owner":rsOwner,
            "generation":rsGeneration,
            "started":started,
            "queued":true,
            "dispatched":false,
            "cleaned":true,
            "readRequest":rsReadRequest,
            "load":rsLoad,
            "revision":rsRevision,
            "payload":payload
         };
         rsMessage = "runSettingsPending";
         rsReceipt("apply_queued","explicit_apply");
         wjRenderWanted = true;
         return true;
      }
      
      private function rsAdjust(direction:int) : Boolean
      {
         if(!rsCurrent() || rsDraft == null || rsPending != null || rsReadRequest <= 0 || rsModule < 0 || direction != 1 && direction != -1)
         {
            return false;
         }
         var fieldIndex:int = int(rsModules[rsModule][rsIndex]);
         var name:String = rsFields[fieldIndex];
         var value:Object = rsDraft[name];
         if(typeof value == "boolean")
         {
            rsDraft[name] = !value;
         }
         else
         {
            var limit:int = fieldIndex == 1 ? 100 : (fieldIndex == 3 ? 1000000 : (fieldIndex == 4 ? 3 : (fieldIndex == 9 ? 1 : 2)));
            var step:int = fieldIndex == 3 ? 100 : 1;
            var next:int = int(value) + direction * step;
            if(fieldIndex == 1 || fieldIndex == 3)
            {
               next = Math.max(0,Math.min(limit,next));
            }
            else if(next < 0)
            {
               next = limit;
            }
            else if(next > limit)
            {
               next = 0;
            }
            rsDraft[name] = next;
         }
         rsDirty = true;
         rsMessage = "runSettingsScope";
         rsRenderWanted = true;
         rsReceipt("draft_changed",name);
         return true;
      }
      
      private function rsLabels(field:int) : String
      {
         var value:Object = rsDraft[rsFields[field]];
         if(typeof value == "boolean")
         {
            return wpText(value ? "runSettingsOn" : "runSettingsOff");
         }
         if(field == 2)
         {
            return wpText(["runSettingsEnabled","runSettingsThresholdMode","runSettingsDisabled"][int(value)]);
         }
         if(field == 4)
         {
            return wpText(["runSettingsFastest","runSettingsCurrent","runSettingsHorse","runSettingsFoot"][int(value)]);
         }
         if(field == 9)
         {
            return wpText(value == 0 ? "runSettingsNatural" : "runSettingsFull");
         }
         return String(value);
      }
      
      private function rsEnsureControls() : void
      {
         if(rsEntry == null && wmTabs != null)
         {
            rsEntry = ndMakeAction(wmTabs,"runSettingsTitle");
            rsEntry.addEventListener(MouseEvent.CLICK,rsEntryClick,false,0,true);
         }
         if(rsPanel != null || !wpPanel)
         {
            return;
         }
         rsPanel = new Sprite();
         rsPanel.visible = false;
         wpPanel.addChild(rsPanel);
         var i:int = 0;
         while(i < 4)
         {
            var row:MovieClip = wpMakeRow();
            rsPanel.addChild(row);
            row.validateNow();
            row.addEventListener(MouseEvent.CLICK,rsRowClick,false,0,true);
            row.addEventListener(MouseEvent.MOUSE_WHEEL,rsWheel,false,0,true);
            rsRows.push(row);
            i++;
         }
         rsHelp = wpMakeRow();
         rsPanel.addChild(rsHelp);
         rsHelp.validateNow();
         rsHelp.mouseEnabled = false;
         rsFooter = wpMakeRow();
         rsPanel.addChild(rsFooter);
         rsFooter.validateNow();
         wpSetText(rsFooter,"",false,true);
         rsFooter["tfObjective"].visible = false;
         rsApplyButton = ndMakeAction(rsFooter,"runSettingsApply");
         rsBackButton = wmHint(rsFooter,NavigationCode.GAMEPAD_B,KeyCode.ESCAPE,"runSettingsCancel");
         rsApplyButton.addEventListener(MouseEvent.CLICK,rsApplyClick,false,0,true);
         rsBackButton.addEventListener(ButtonEvent.CLICK,rsBackClick,false,0,true);
      }
      
      private function rsLayoutTabs() : void
      {
         coEnsure();
         if(coEntry != null)
         {
            ndSetAction(coEntry,"plannerMetadataTitle");
            coEntry.visible = wpOpen && !wpDetails && !rsActive && !coActive;
         }
         rsEnsureControls();
         if(rsEntry != null)
         {
            ndSetAction(rsEntry,"runSettingsTitle");
            rsEntry.visible = wpOpen && !wpDetails && !rsActive && wjOwner != "";
            if(!rsActive && !wpDetails)
            {
               ndLayoutActions([wmKnownButton,wmSelectedButton,rsEntry,coEntry],wmTabs);
            }
         }
      }
      
      private function rsDraw() : void
      {
         rsEnsureControls();
         rsLayoutTabs();
         if(rsPanel == null)
         {
            return;
         }
         rsPanel.visible = rsActive && rsCurrent();
         if(!rsPanel.visible)
         {
            return;
         }
         var j:int = 0;
         while(j < wpRows.length)
         {
            (wpRows[j] as MovieClip).visible = false;
            j++;
         }
         j = 0;
         while(j < wmDetailButtons.length)
         {
            (wmDetailButtons[j] as InputFeedbackButton).visible = false;
            j++;
         }
         wpInfo.visible = wpFooter.visible = wmTabs.visible = wmActions.visible = wmSummary.visible = false;
         var keys:Array = rsModule < 0 ? ["runSettingsGoals","runSettingsTravel","runSettingsWaiting"] : rsModules[rsModule];
         var first:int = rsModule < 0 ? 0 : int(rsIndex / 4) * 4;
         var offset:Number = 0;
         j = 0;
         while(j < 4)
         {
            var own:MovieClip = rsRows[j] as MovieClip;
            var index:int = first + j;
            own.visible = rsDraft != null && index < keys.length;
            if(own.visible)
            {
               var text:String = rsModule < 0 ? wpText(keys[index]) : wpText("runSetting" + rsFields[int(keys[index])]) + ": " + rsLabels(int(keys[index]));
               wpSetText(own,wmEscape(text),index == rsIndex,false,420,20,-1,108);
               own.y = offset;
               offset += own["mcBackground"].height + 6;
            }
            j++;
         }
         var help:String = wpText("runSettingsTitle") + "<br><br>" + wpText(rsMessage != "" ? rsMessage : "runSettingsScope");
         if(rsModule == 1 || rsModule == 2 || rsModule == 0 && (int(rsModules[0][rsIndex]) == 6 || int(rsModules[0][rsIndex]) == 10))
         {
            help += "<br><br>" + wpText("runSettingsDormant");
         }
         if(rsDraft != null && rsDraft.fastTravelMode == 1 && rsDraft.fastTravelThresholdMetres <= 0)
         {
            help += "<br><br>" + wpText("runSettingsThresholdRequired");
         }
         if(rsModule >= 0)
         {
            help += "<br><br>" + wpText("runSettingsChange");
         }
         wpSetText(rsHelp,help,false,true,420,18,-1,240);
         rsHelp.y = offset;
         rsFooter.y = offset + rsHelp["mcBackground"].height + 6;
         ndSetAction(rsApplyButton,rsReadRequest > 0 ? "runSettingsApply" : "runSettingsEdit");
         rsApplyButton.visible = rsDraft != null && rsPending == null && (rsReadRequest == 0 || rsValues(rsDraft) != null && rsRevision < 2147483647);
         rsBackButton.label = wpText(rsModule < 0 ? "runSettingsCancel" : "list");
         ndLayoutActions([rsApplyButton,rsBackButton],rsFooter);
      }
      
      private function rsEntryClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         OpenTravelerRunPreferences();
      }
      
      private function rsApplyClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         if(rsReadRequest == 0 && rsDraft != null && rsPending == null)
         {
            OpenTravelerRunPreferences();
         }
         else
         {
            ApplyTravelerRunPreferences();
         }
      }
      
      private function rsBackClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         rsBack();
      }
      
      private function rsBack() : void
      {
         if(rsModule >= 0)
         {
            rsModule = -1;
            rsIndex = 0;
            rsRenderWanted = true;
         }
         else
         {
            rsReceipt("closed","user_cancel");
            rsClose();
         }
      }
      
      private function rsActivate() : void
      {
         if(!rsCurrent() || rsDraft == null || rsPending != null)
         {
            return;
         }
         if(rsModule < 0)
         {
            rsModule = rsIndex;
            rsIndex = 0;
            rsRenderWanted = true;
         }
         else
         {
            rsAdjust(1);
         }
      }
      
      private function rsRowClick(event:MouseEvent) : void
      {
         event.stopImmediatePropagation();
         var slot:int = rsRows.indexOf(event.currentTarget);
         if(slot < 0 || !rsCurrent() || rsDraft == null)
         {
            return;
         }
         var index:int = (rsModule < 0 ? 0 : int(rsIndex / 4) * 4) + slot;
         var length:int = int(rsModule < 0 ? 3 : rsModules[rsModule].length);
         if(index >= length)
         {
            return;
         }
         rsIndex = index;
         rsActivate();
         rsRenderWanted = true;
      }
      
      private function rsNavigate(direction:int) : void
      {
         if(rsDraft == null || rsPending != null)
         {
            return;
         }
         var length:int = int(rsModule < 0 ? 3 : rsModules[rsModule].length);
         rsIndex = Math.max(0,Math.min(length - 1,rsIndex + direction));
         rsRenderWanted = true;
      }
      
      private function rsWheel(event:MouseEvent) : void
      {
         event.stopImmediatePropagation();
         if(rsCurrent())
         {
            rsNavigate(event.delta > 0 ? -1 : 1);
         }
      }
      
      private function rsHandleInput(event:InputEvent) : Boolean
      {
         if(!wjUsable() || event.handled || !rsActive)
         {
            return false;
         }
         var d:InputDetails = event.details;
         var down:Boolean = d.value == InputValue.KEY_DOWN;
         var up:Boolean = d.value == InputValue.KEY_UP;
         var back:Boolean = d.code == KeyCode.ESCAPE || d.code == KeyCode.PAD_B_CIRCLE;
         var activate:Boolean = d.code == KeyCode.ENTER || d.code == KeyCode.PAD_A_CROSS;
         var previous:Boolean = d.code == KeyCode.UP || d.code == KeyCode.PAD_DIGIT_UP;
         var next:Boolean = d.code == KeyCode.DOWN || d.code == KeyCode.PAD_DIGIT_DOWN;
         var left:Boolean = d.code == KeyCode.LEFT || d.code == KeyCode.PAD_DIGIT_LEFT;
         var right:Boolean = d.code == KeyCode.RIGHT || d.code == KeyCode.PAD_DIGIT_RIGHT;
         if(!back && !activate && !previous && !next && !left && !right)
         {
            return false;
         }
         if(!down && !up)
         {
            return false;
         }
         var key:String = "$" + d.code;
         if(up)
         {
            delete rsHeld[key];
         }
         if(down && rsHeld[key] !== true)
         {
            rsHeld[key] = true;
            if(back)
            {
               rsBack();
            }
            else if(activate)
            {
               rsActivate();
            }
            else if(previous)
            {
               rsNavigate(-1);
            }
            else if(next)
            {
               rsNavigate(1);
            }
            else if(left)
            {
               rsAdjust(-1);
            }
            else if(right)
            {
               rsAdjust(1);
            }
         }
         event.handled = true;
         event.stopImmediatePropagation();
         return true;
      }
      
      private function ptInit() : void
      {
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.destination",[ptReceive]));
         addEventListener(Event.ENTER_FRAME,ptFrame,false,0,true);
      }
      
      private function ptReceive(value:Object) : void
      {
         if(ptDisposed || value == null || value.schemaVersion !== 1 || !(value.requestId is int) || !(value.intentSerial is int) || !(value.active is Boolean))
         {
            return;
         }
         var request:int = int(value.requestId);
         var serial:int = int(value.intentSerial);
         var active:Boolean = Boolean(value.active);
         if(request < 0 || serial <= 0 || serial < ptSerial || request > 0 && request != ptPendingRead)
         {
            return;
         }
         if(serial == ptSerial && active != ptActive)
         {
            return;
         }
         if(request > 0)
         {
            ptPendingRead = 0;
         }
         if(serial == ptSerial)
         {
            return;
         }
         ptSerial = serial;
         ptActive = active;
         ptQueued = true;
         ptStarted = getTimer();
      }
      
      private function ptFrame(event:Event) : void
      {
         if(ptDisposed)
         {
            return;
         }
         if(ptQueryNeeded)
         {
            ptQueryNeeded = false;
            if(ptRead >= 2147483647)
            {
               return;
            }
            ++ptRead;
            ptPendingRead = ptRead;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadDestination",[ptRead]));
            return;
         }
         if(ptReleaseSerial > 0)
         {
            var release:int = ptReleaseSerial;
            ptReleaseSerial = 0;
            if(ptRead >= 2147483647)
            {
               return;
            }
            ++ptRead;
            ptPendingRead = ptRead;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReleaseDestination",[ptRead,release]));
            return;
         }
         if(!ptQueued)
         {
            return;
         }
         if(!ptActive)
         {
            ptQueued = false;
            if(ptOpened)
            {
               ptOpened = false;
               wpClose();
            }
            return;
         }
         var now:int = getTimer();
         if(now < ptStarted || now - ptStarted > 10000)
         {
            ptQueued = false;
            return;
         }
         if(!wpReady || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown)
         {
            return;
         }
         ptQueued = false;
         if(!wpOpen)
         {
            wpShow();
         }
         ptOpened = wpOpen;
      }
      
      private function ptPaneClosed() : void
      {
         if(ptOpened && !ptDisposed)
         {
            ptOpened = false;
            if(ptActive)
            {
               ptReleaseSerial = ptSerial;
            }
         }
      }
      
      private function ptDispose() : void
      {
         ptDisposed = true;
         ptQueued = false;
         ptQueryNeeded = false;
         ptPendingRead = 0;
         ptOpened = false;
         ptReleaseSerial = 0;
         removeEventListener(Event.ENTER_FRAME,ptFrame);
      }
      
      private function cfReceipt(stageName:String) : void
      {
         if(cfReceipts >= 16)
         {
            return;
         }
         ++cfReceipts;
         trace("TRAVELER_CONTROLLER_FOCUS_UI|stage=" + stageName + "|owner=" + wjOwner + "|generation=" + wjGeneration + "|zone=" + cfZone + "|action=" + cfAction);
      }
      
      private function cfReset(clearHeld:Boolean = false) : void
      {
         if(coConfirmHint != null)
         {
            coConfirmHint.visible = false;
         }
         cfZone = "rows";
         cfAction = "";
         cfStamp = null;
         if(clearHeld)
         {
            cfHeld = {};
            cfReceipts = 0;
         }
         if(cfFrame != null)
         {
            cfFrame.visible = false;
         }
         if(cfSettingsConfirm != null)
         {
            cfSettingsConfirm.visible = false;
         }
         if(wpConfirmHint != null)
         {
            wpConfirmHint.clickable = wpConfirmHint.mouseEnabled = wpConfirmHint.mouseChildren = wpMouseReady;
            wpConfirmHint.label = wpText("details");
            wpConfirmHint.visible = !wpDetails && wpData.length > 0;
         }
      }
      
      private function cfInvalidate() : void
      {
         cfReset(false);
         cfZone = "stale";
         cfReceipt("stale");
      }
      
      private function cfStandardCode(code:int) : Boolean
      {
         return code == KeyCode.ENTER || code == KeyCode.PAD_A_CROSS || code == KeyCode.ESCAPE || code == KeyCode.PAD_B_CIRCLE || code == KeyCode.UP || code == KeyCode.PAD_DIGIT_UP || code == KeyCode.DOWN || code == KeyCode.PAD_DIGIT_DOWN || code == KeyCode.LEFT || code == KeyCode.PAD_DIGIT_LEFT || code == KeyCode.RIGHT || code == KeyCode.PAD_DIGIT_RIGHT;
      }
      
      private function cfMouseReset(event:MouseEvent) : void
      {
         cfReset(false);
         wjRenderWanted = true;
      }
      
      private function cfCapture() : Object
      {
         if(!wjUsable())
         {
            return null;
         }
         var view:Object = wmAdapter.getView();
         var row:Object = wpData.length > 0 && wpIndex >= 0 && wpIndex < wpData.length ? wpData[wpIndex] : null;
         return {
            "owner":wjOwner,
            "generation":wjGeneration,
            "bindingEpoch":view.bindingEpoch,
            "knownRequest":view.known.requestId,
            "knownContext":view.known.context,
            "knownFresh":view.known.fresh,
            "selectedFresh":view.selectedFresh,
            "epoch":view.runtimeEpoch,
            "revision":view.revision,
            "tab":wmTab,
            "index":wpIndex,
            "questId":(row != null ? row.questId : ""),
            "id":(row != null ? row.id : ""),
            "details":wpDetails,
            "metadata":coActive,
            "metadataSerial":coSerial,
            "metadataRead":coRead,
            "metadataLoad":coLoad,
            "metadataRevision":coRevision,
            "metadataIndex":coIndex,
            "settings":rsActive,
            "settingsSerial":rsSerial,
            "settingsRead":rsReadRequest,
            "settingsLoad":rsLoad,
            "settingsRevision":rsRevision,
            "settingsModule":rsModule,
            "settingsIndex":rsIndex,
            "deferralSerial":dfSerial,
            "deferralRead":(dfSnapshot != null ? dfSnapshot.readRequest : 0),
            "deferralLoad":(dfSnapshot != null ? dfSnapshot.loadSerial : 0),
            "deferralCheckpoint":(dfSnapshot != null ? dfSnapshot.checkpointRevision : 0),
            "deferralComponent":(dfSnapshot != null ? dfSnapshot.deferralRevision : 0)
         };
      }
      
      private function cfCurrent(stamp:Object) : Boolean
      {
         if(stamp == null || !wjUsable())
         {
            return false;
         }
         var current:Object = cfCapture();
         if(current == null)
         {
            return false;
         }
         var keys:Array = ["owner","generation","bindingEpoch","knownRequest","knownContext","knownFresh","selectedFresh","epoch","revision","tab","index","questId","id","details","metadata","metadataSerial","metadataRead","metadataLoad","metadataRevision","metadataIndex","settings","settingsSerial","settingsRead","settingsLoad","settingsRevision","settingsModule","settingsIndex","deferralSerial","deferralRead","deferralLoad","deferralCheckpoint","deferralComponent"];
         var i:int = 0;
         while(i < keys.length)
         {
            if(current[keys[i]] !== stamp[keys[i]])
            {
               return false;
            }
            i++;
         }
         return true;
      }
      
      private function cfActions() : Array
      {
         var all:Array = [];
         if(!wjUsable() || wmMove != null || wmDiscardConfirm)
         {
            return all;
         }
         if(coActive)
         {
            if(!coCurrent() || coPending != null)
            {
               return all;
            }
            all = [{
               "key":"metadataEdit",
               "button":coEditButton,
               "label":"plannerMetadataEdit"
            },{
               "key":"metadataClear",
               "button":coClearButton,
               "label":(coIndex < 2 ? "plannerMetadataUnassign" : "plannerMetadataClear")
            },{
               "key":"metadataApply",
               "button":coApplyButton,
               "label":"runSettingsApply"
            },{
               "key":"metadataBack",
               "button":coBackButton,
               "label":"runSettingsCancel"
            }];
         }
         else if(rsActive)
         {
            if(!rsCurrent() || rsPending != null)
            {
               return all;
            }
            all = [{
               "key":"settingsApply",
               "button":rsApplyButton,
               "label":(rsReadRequest > 0 ? "runSettingsApply" : "runSettingsEdit")
            },{
               "key":"settingsBack",
               "button":rsBackButton,
               "label":(rsModule < 0 ? "runSettingsCancel" : "list")
            }];
         }
         else
         {
            if(!wpDetails)
            {
               all = [{
                  "key":"known",
                  "button":wmKnownButton,
                  "label":"manualKnown"
               },{
                  "key":"selected",
                  "button":wmSelectedButton,
                  "label":"manualSelected"
               },{
                  "key":"settings",
                  "button":rsEntry,
                  "label":"runSettingsTitle"
               },{
                  "key":"metadata",
                  "button":coEntry,
                  "label":"plannerMetadataTitle"
               }];
            }
            var view:Object = wmAdapter.getView();
            all = all.concat([{
               "key":"member",
               "button":wmMemberButton,
               "label":(wmTab == "known" ? "manualAdd" : "manualRemove")
            },{
               "key":"begin",
               "button":wmBeginButton,
               "label":(view.initialized === true ? "manualMove" : (view.selectedCount > 0 ? "manualDiscard" : "manualNewList"))
            },{
               "key":"up",
               "button":wmUpButton,
               "label":"manualMoveUp"
            },{
               "key":"down",
               "button":wmDownButton,
               "label":"manualMoveDown"
            },{
               "key":"next",
               "button":ndNextButton,
               "label":"destinationNext"
            },{
               "key":"follow",
               "button":ndFollowButton,
               "label":"destinationFollow"
            },{
               "key":"deferManual",
               "button":dfManualButton,
               "label":"deferralManual"
            },{
               "key":"deferLevel",
               "button":dfLevelButton,
               "label":"deferralLevel"
            },{
               "key":"restore",
               "button":dfRestoreButton,
               "label":"deferralRestore"
            },{
               "key":"refreshDeferrals",
               "button":dfRefreshButton,
               "label":"deferralRefresh"
            }]);
         }
         var visible:Array = [];
         var i:int = 0;
         while(i < all.length)
         {
            var button:MovieClip = all[i].button as MovieClip;
            if(button != null && button.visible && button["enabled"] !== false)
            {
               visible.push(all[i]);
            }
            i++;
         }
         return visible;
      }
      
      private function cfSelectedAction() : Object
      {
         var actions:Array = cfActions();
         var i:int = 0;
         while(i < actions.length)
         {
            if(actions[i].key === cfAction)
            {
               return actions[i];
            }
            i++;
         }
         return null;
      }
      
      private function cfEnterActions() : void
      {
         var actions:Array = cfActions();
         if(actions.length == 0)
         {
            return;
         }
         var stamp:Object = cfCapture();
         if(stamp == null)
         {
            return;
         }
         cfStamp = stamp;
         cfAction = actions[0].key;
         cfZone = "actions";
         cfReceipt("focus_enter");
         wpDrawPreservingScroll();
      }
      
      private function cfNavigateActions(direction:int) : void
      {
         var actions:Array = cfActions();
         if(actions.length == 0)
         {
            cfInvalidate();
            return;
         }
         var index:int = -1;
         var i:int = 0;
         while(i < actions.length)
         {
            if(actions[i].key === cfAction)
            {
               index = i;
            }
            i++;
         }
         if(index < 0)
         {
            cfInvalidate();
            return;
         }
         index = (index + actions.length + direction) % actions.length;
         cfAction = actions[index].key;
         cfReceipt("focus_move");
         wpDrawPreservingScroll();
      }
      
      private function cfActivate() : void
      {
         var stamp:Object = cfStamp;
         var action:Object = cfSelectedAction();
         if(!cfCurrent(stamp) || action == null)
         {
            cfReset(false);
            return;
         }
         var key:String = action.key;
         cfReceipt("activate");
         cfReset(false);
         wjRenderWanted = true;
         if(key == "known")
         {
            wmSwitch("known");
         }
         else if(key == "selected")
         {
            wmSwitch("selected");
         }
         else if(key == "metadata")
         {
            OpenTravelerCheckpointOverview();
         }
         else if(key == "metadataEdit")
         {
            coQueue("text");
         }
         else if(key == "metadataClear")
         {
            coClear();
         }
         else if(key == "metadataApply")
         {
            coQueue("apply");
         }
         else if(key == "metadataBack")
         {
            coClose();
         }
         else if(key == "settings")
         {
            OpenTravelerRunPreferences();
         }
         else if(key == "member")
         {
            wmQueue(wmTab == "known" ? "add" : "remove");
         }
         else if(key == "begin")
         {
            if(wmAdapter.getView().initialized === true)
            {
               wmStartMove();
            }
            else
            {
               wmQueue("begin");
            }
         }
         else if(key == "up")
         {
            wmQueue("up");
         }
         else if(key == "down")
         {
            wmQueue("down");
         }
         else if(key == "next")
         {
            RequestTravelerNextDestination();
         }
         else if(key == "follow")
         {
            RequestTravelerObjectiveFollow();
         }
         else if(key == "deferManual")
         {
            dfApply("manual");
         }
         else if(key == "deferLevel")
         {
            dfApply("next_level");
         }
         else if(key == "restore")
         {
            dfApply("restore");
         }
         else if(key == "refreshDeferrals")
         {
            dfRequestRead();
         }
         else if(key == "settingsApply")
         {
            if(rsReadRequest == 0 && rsDraft != null && rsPending == null)
            {
               OpenTravelerRunPreferences();
            }
            else
            {
               ApplyTravelerRunPreferences();
            }
         }
         else if(key == "settingsBack")
         {
            rsBack();
         }
      }
      
      private function cfHandleInput(event:InputEvent) : Boolean
      {
         if(!wjUsable() || event.handled)
         {
            return false;
         }
         var d:InputDetails = event.details;
         if(wmNativeReservedInput(d.code))
         {
            return false;
         }
         var down:Boolean = d.value == InputValue.KEY_DOWN;
         var up:Boolean = d.value == InputValue.KEY_UP;
         var confirm:Boolean = d.code == KeyCode.ENTER || d.code == KeyCode.PAD_A_CROSS;
         var back:Boolean = d.code == KeyCode.ESCAPE || d.code == KeyCode.PAD_B_CIRCLE;
         var left:Boolean = d.code == KeyCode.LEFT || d.code == KeyCode.PAD_DIGIT_LEFT;
         var right:Boolean = d.code == KeyCode.RIGHT || d.code == KeyCode.PAD_DIGIT_RIGHT;
         var previous:Boolean = d.code == KeyCode.UP || d.code == KeyCode.PAD_DIGIT_UP;
         var next:Boolean = d.code == KeyCode.DOWN || d.code == KeyCode.PAD_DIGIT_DOWN;
         if(!down && !up || !confirm && !back && !left && !right && !previous && !next)
         {
            return false;
         }
         var held:String = "$" + d.code;
         if(cfHeld[held] === true)
         {
            if(up)
            {
               delete cfHeld[held];
            }
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(cfZone == "stale")
         {
            if(down)
            {
               cfHeld[held] = true;
            }
            cfReset(false);
            wjRenderWanted = true;
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(up && coHeld[held] === true)
         {
            delete coHeld[held];
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(up && rsHeld[held] === true)
         {
            delete rsHeld[held];
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(wmMove != null)
         {
            return false;
         }
         var before:Object = cfCapture();
         var priorStamp:Object = cfStamp;
         var priorZone:String = cfZone;
         ndHandleInput(event);
         if(!cfCurrent(before) || cfStamp !== priorStamp || cfZone !== priorZone)
         {
            event.handled = true;
            event.stopImmediatePropagation();
            return true;
         }
         if(wmDiscardConfirm)
         {
            if(!confirm)
            {
               return false;
            }
            if(down)
            {
               cfHeld[held] = true;
               wmQueue("begin");
            }
         }
         else if(cfZone == "actions")
         {
            if(!cfCurrent(cfStamp))
            {
               if(down)
               {
                  cfHeld[held] = true;
               }
               cfReset(false);
               wjRenderWanted = true;
            }
            else if(down)
            {
               cfHeld[held] = true;
               if(confirm)
               {
                  cfActivate();
               }
               else if(back || left)
               {
                  cfReset(false);
                  wpDrawPreservingScroll();
               }
               else
               {
                  cfNavigateActions(previous ? -1 : 1);
               }
            }
         }
         else
         {
            var enter:Boolean = (left || right) && !rsActive;
            if(rsActive && rsDraft != null && rsPending == null)
            {
               var count:int = int(rsModule < 0 ? 3 : rsModules[rsModule].length);
               enter = rsModule < 0 && (left || right) || next && rsIndex == count - 1 || previous && rsIndex == 0;
            }
            if(!enter)
            {
               return false;
            }
            if(down)
            {
               cfHeld[held] = true;
               cfEnterActions();
            }
         }
         event.handled = true;
         event.stopImmediatePropagation();
         return true;
      }
      
      private function cfAdjustHints() : void
      {
         if(wmDiscardConfirm)
         {
            wpConfirmHint.visible = true;
            wpConfirmHint.label = wpText("manualDiscard");
            wpConfirmHint.clickable = wpConfirmHint.mouseEnabled = wpConfirmHint.mouseChildren = false;
            return;
         }
         if(cfZone != "actions" || coActive || rsActive || !cfCurrent(cfStamp))
         {
            return;
         }
         var action:Object = cfSelectedAction();
         if(action == null)
         {
            return;
         }
         wpConfirmHint.visible = true;
         wpConfirmHint.label = wpText(action.label);
         wpConfirmHint.clickable = wpConfirmHint.mouseEnabled = wpConfirmHint.mouseChildren = false;
         wpBackHint.label = wpText("list");
         wpSelectHint.visible = true;
         wpSelectHint.label = wpText("select");
      }
      
      private function cfDraw() : void
      {
         if(!wpPanel || !wpOpen)
         {
            cfReset(false);
            return;
         }
         var hints:Array = [wmKnownButton,wmSelectedButton,wmMemberButton,wmBeginButton,wmUpButton,wmDownButton];
         var h:int = 0;
         while(h < hints.length)
         {
            wmHideShortcut(hints[h] as InputFeedbackButton);
            h++;
         }
         if(cfZone != "actions")
         {
            if(cfFrame != null)
            {
               cfFrame.visible = false;
            }
            return;
         }
         if(!cfCurrent(cfStamp))
         {
            cfInvalidate();
            return;
         }
         var action:Object = cfSelectedAction();
         if(action == null)
         {
            cfInvalidate();
            return;
         }
         if(cfFrame == null)
         {
            cfReceipt("frame_before");
            cfFrame = wpMakeRow();
            wpPanel.addChild(cfFrame);
            cfFrame.validateNow();
            cfReceipt("frame_after");
            cfFrame.mouseEnabled = cfFrame.mouseChildren = false;
            wpPanel.addEventListener(MouseEvent.MOUSE_DOWN,cfMouseReset,true,3,true);
         }
         var button:MovieClip = action.button as MovieClip;
         var box:Rectangle = button.getBounds(wpPanel);
         if(box.width <= 0 || box.height <= 0 || box.width > 600 || box.height > 180)
         {
            cfInvalidate();
            return;
         }
         cfFrame.x = box.x;
         cfFrame.y = box.y;
         cfFrame["tfObjective"].visible = false;
         cfFrame["mcBackground"].visible = false;
         cfFrame["mcPinIcon"].visible = cfFrame["mcTrackIndicator"].visible = false;
         cfFrame.selected = true;
         cfFrame["mcSelection"].x = -4;
         cfFrame["mcSelection"].y = -4;
         cfFrame["mcSelection"].width = box.width + 8;
         cfFrame["mcSelection"].height = box.height + 8;
         var frameBox:Rectangle = cfFrame["mcSelection"].getBounds(wpPanel);
         cfFrame.x += box.x - 4 - frameBox.x;
         cfFrame.y += box.y - 4 - frameBox.y;
         cfFrame.visible = true;
         if(coActive)
         {
            var metadataRow:int = 0;
            while(metadataRow < coRows.length)
            {
               (coRows[metadataRow] as MovieClip).selected = false;
               metadataRow++;
            }
            if(coConfirmHint == null)
            {
               coConfirmHint = wpMakeHint(coFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText(action.label));
            }
            coConfirmHint.visible = true;
            coConfirmHint.label = wpText(action.label);
            coConfirmHint.clickable = coConfirmHint.mouseEnabled = coConfirmHint.mouseChildren = false;
            ndLayoutActions([coEditButton,coClearButton,coApplyButton,coBackButton,coConfirmHint],coFooter);
         }
         else if(!rsActive)
         {
            if(!wpDetails)
            {
               var i:int = 0;
               while(i < wpRows.length)
               {
                  (wpRows[i] as MovieClip).selected = false;
                  i++;
               }
            }
         }
         else
         {
            var j:int = 0;
            while(j < rsRows.length)
            {
               (rsRows[j] as MovieClip).selected = false;
               j++;
            }
            if(cfSettingsConfirm == null)
            {
               cfSettingsConfirm = wpMakeHint(rsFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText(action.label));
            }
            cfSettingsConfirm.visible = true;
            cfSettingsConfirm.label = wpText(action.label);
            ndLayoutActions([rsApplyButton,rsBackButton,cfSettingsConfirm],rsFooter);
         }
      }
      
      private function dfReceipt(stageName:String, reason:String) : void
      {
         if(dfReceipts >= 16)
         {
            return;
         }
         ++dfReceipts;
         trace("TRAVELER_DEFERRAL_UI|stage=" + wjDiagnosticCode(stageName) + "|request=" + (dfPending != null ? dfPending.token : dfResultToken) + "|reason=" + wjDiagnosticCode(reason) + "|count=" + (dfSnapshot != null ? dfSnapshot.records.length : 0) + "|navigation=false|metadata_only=true");
      }
      
      private function dfInit() : void
      {
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.deferrals",[dfReceive]));
         addEventListener(Event.ENTER_FRAME,dfFrame,false,0,true);
      }
      
      private function dfRetire(cancel:Boolean = true) : void
      {
         var old:Object = dfPending;
         dfPending = null;
         if(cancel && old != null)
         {
            dfCancellation = {
               "token":old.token,
               "context":old.context
            };
         }
      }
      
      private function dfReset() : void
      {
         dfRetire();
         dfSnapshot = null;
         dfSeenRequest = dfResultToken = 0;
         dfMessage = "";
         if(dfSerial < 2147483647)
         {
            ++dfSerial;
         }
         if(dfManualButton != null)
         {
            dfManualButton.visible = dfLevelButton.visible = dfRestoreButton.visible = dfRefreshButton.visible = false;
         }
      }
      
      private function dfDispose() : void
      {
         dfReset();
         removeEventListener(Event.ENTER_FRAME,dfFrame);
      }
      
      private function dfAbortNext() : void
      {
         if(dfPending != null && dfPending.purpose == "next")
         {
            dfRetire();
         }
      }
      
      private function dfBinding(intent:Object) : Boolean
      {
         if(intent == null || !wjUsable() || rsActive || intent.serial !== dfSerial)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         return view.owner === intent.owner && view.bindingGeneration === intent.generation && view.known.fresh === true && view.known.requestId === intent.catalogueRequest && view.known.context === intent.catalogueContext && intent.serial === dfSerial && wjUsable();
      }
      
      private function dfCurrent(intent:Object) : Boolean
      {
         if(!dfBinding(intent))
         {
            return false;
         }
         if(intent.purpose == "next")
         {
            return ndFlow === intent.destination && ndCurrent(intent.destination) && rpProjection != null && rpProjection.checkpointLoadSerial === intent.load && rpProjection.checkpointRevision === intent.revision;
         }
         if(intent.kind == "apply")
         {
            var view:Object = wmAdapter.getView();
            return wmTab == "selected" && view.selectedFresh === true && view.runtimeEpoch === intent.epoch && view.revision === intent.membershipRevision && wpIndex >= 0 && wpIndex < wpData.length && wpData[wpIndex].questId === intent.questId && wpData[wpIndex].id === intent.id && wmMove == null && wmQueued == null && wmPendingCommand == null && !wmDiscardConfirm;
         }
         return true;
      }
      
      private function dfCacheCurrent() : Boolean
      {
         if(dfSnapshot == null || !wjUsable() || rsActive)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         return view.owner === dfSnapshot.owner && view.bindingGeneration === dfSnapshot.generation && view.known.fresh === true && view.known.requestId === dfSnapshot.catalogueRequest && view.known.context === dfSnapshot.catalogueContext;
      }
      
      private function dfRequestRead(purpose:String = "ui", destination:Object = null, token:int = 0) : Boolean
      {
         if(!wjUsable() || rsActive || dfPending != null && dfPending.kind == "apply" || dfSerial == 2147483647)
         {
            return false;
         }
         var before:int = dfSerial;
         var previous:Object = dfPending;
         var view:Object = wmAdapter.getView();
         if(view.known.fresh !== true || purpose != "ui" && purpose != "next")
         {
            return false;
         }
         if(purpose == "next" && (destination == null || ndFlow !== destination || rpProjection == null))
         {
            return false;
         }
         if(token == 0)
         {
            token = ndNonce();
         }
         var started:int = getTimer();
         if(token <= 0 || started < 0 || dfSerial !== before || dfPending !== previous || !wjUsable() || rsActive)
         {
            return false;
         }
         dfRetire();
         ++dfSerial;
         dfSnapshot = null;
         dfResultToken = 0;
         dfSeenRequest = view.known.requestId;
         dfMessage = "deferralPending";
         dfReceipts = 0;
         dfPending = {
            "kind":"read",
            "purpose":purpose,
            "token":token,
            "serial":dfSerial,
            "owner":view.owner,
            "generation":view.bindingGeneration,
            "catalogueRequest":view.known.requestId,
            "catalogueContext":view.known.context,
            "context":view.owner + ":g:" + view.bindingGeneration + ":deferrals",
            "started":started,
            "dispatched":false,
            "destination":destination,
            "load":(purpose == "next" ? rpProjection.checkpointLoadSerial : 0),
            "revision":(purpose == "next" ? rpProjection.checkpointRevision : 0),
            "questId":"",
            "id":""
         };
         dfReceipt("queued","read");
         wjRenderWanted = true;
         return true;
      }
      
      private function dfApply(action:String) : Boolean
      {
         if(action != "manual" && action != "next_level" && action != "restore")
         {
            return false;
         }
         var saved:Object = dfSnapshot;
         var before:int = dfSerial;
         var current:Boolean = dfCacheCurrent();
         if(dfSnapshot !== saved || dfSerial !== before)
         {
            return false;
         }
         if(dfPending != null || !current || dfSnapshot.readRequest <= 0 || dfSerial == 2147483647 || wmTab != "selected" || wpIndex < 0 || wpIndex >= wpData.length || ndFlow != null || ndFollow != null || wmMove != null || wmQueued != null || wmPendingCommand != null || wmDiscardConfirm)
         {
            return false;
         }
         var view:Object = wmAdapter.getView();
         var row:Object = wpData[wpIndex];
         if(view.selectedFresh !== true || action != "restore" && (row.resolved !== true || row.available !== true || row.completed === true))
         {
            return false;
         }
         var record:Object = dfRecord(row);
         if(action == "restore" ? record == null : record != null)
         {
            return false;
         }
         var token:int = ndNonce();
         var started:int = getTimer();
         if(token <= 0 || started < 0 || dfSerial !== before || dfPending != null || dfSnapshot !== saved || !wjUsable() || rsActive || wpIndex < 0 || wpIndex >= wpData.length || wpData[wpIndex] !== row)
         {
            return false;
         }
         ++dfSerial;
         dfPending = {
            "kind":"apply",
            "purpose":"ui",
            "action":action,
            "token":token,
            "serial":dfSerial,
            "owner":view.owner,
            "generation":view.bindingGeneration,
            "catalogueRequest":view.known.requestId,
            "catalogueContext":view.known.context,
            "context":view.owner + ":g:" + view.bindingGeneration + ":deferrals",
            "started":started,
            "dispatched":false,
            "readRequest":dfSnapshot.readRequest,
            "load":dfSnapshot.loadSerial,
            "revision":dfSnapshot.checkpointRevision,
            "deferralRevision":dfSnapshot.deferralRevision,
            "questId":row.questId,
            "id":row.id,
            "epoch":view.runtimeEpoch,
            "membershipRevision":view.revision
         };
         dfSnapshot = null;
         dfResultToken = 0;
         dfMessage = "deferralPending";
         dfReceipts = 0;
         dfReceipt("queued",action);
         wjRenderWanted = true;
         return true;
      }
      
      private function dfFrame(event:Event) : void
      {
         var cancel:Object = dfCancellation;
         dfCancellation = null;
         if(cancel != null)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelDeferralRequest",[cancel.token,cancel.context]));
         }
         var intent:Object = dfPending;
         if(intent == null)
         {
            return;
         }
         var now:int = getTimer();
         var current:Boolean = dfCurrent(intent);
         if(dfPending !== intent)
         {
            return;
         }
         if(now < intent.started || now - intent.started > 5000 || !current)
         {
            dfMessage = "deferralFailed";
            dfSnapshot = null;
            dfResultToken = intent.token;
            dfReceipt("rejected","context_or_timeout");
            dfRetire();
            wjRenderWanted = true;
            return;
         }
         if(intent.dispatched === true)
         {
            return;
         }
         if(intent.kind == "apply")
         {
            wjCancelDetail();
            if(dfPending !== intent || !dfCurrent(intent))
            {
               return;
            }
            wjDetailWanted = wjWantFocus = false;
            rpCancel();
            if(dfPending !== intent || !dfCurrent(intent))
            {
               return;
            }
            epCancel();
            if(dfPending !== intent || !dfCurrent(intent))
            {
               return;
            }
         }
         intent.dispatched = true;
         dfReceipt("dispatch",intent.kind);
         if(intent.kind == "read")
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadDeferrals",[intent.token,intent.context,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext]));
         }
         else
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyDeferral",[intent.token,intent.context,intent.owner,intent.generation,intent.readRequest,intent.load,intent.revision,intent.deferralRevision,intent.questId,intent.id,intent.action]));
         }
      }
      
      private function dfReceive(data:Object) : void
      {
         var intent:Object = dfPending;
         if(intent == null || intent.dispatched !== true || data == null || data is Array)
         {
            return;
         }
         var token:Object = data.requestId;
         var context:Object = data.context;
         var owner:Object = data.owner;
         var generation:Object = data.bindingGeneration;
         if(token !== intent.token || context !== intent.context || owner !== intent.owner || generation !== intent.generation)
         {
            return;
         }
         var schema:Object = data.schemaVersion;
         var kind:Object = data.kind;
         var success:Object = data.success;
         var reason:Object = data.reason;
         var applied:Object = data.applied;
         var catalogue:Object = data.catalogueRequestId;
         var catalogueContext:Object = data.catalogueContext;
         var load:Object = data.loadSerial;
         var revision:Object = data.checkpointRevision;
         var deferralRevision:Object = data.deferralRevision;
         var questId:Object = data.questId;
         var id:Object = data.objectiveId;
         var action:Object = data.action;
         var playerLevel:Object = data.playerLevel;
         var levelSource:Object = data.levelSource;
         var incoming:Object = data.records;
         var visits:Object = data.visitHistory;
         var records:Array = [];
         var history:Array = [];
         var valid:Boolean = incoming is Array && visits is Array;
         var count:int = int(valid ? incoming.length : 0);
         var visitCount:int = int(valid ? visits.length : 0);
         if(count > 64 || visitCount > 256)
         {
            valid = false;
         }
         if(valid)
         {
            var i:int = 0;
            while(i < count)
            {
               var item:Object = incoming[i];
               if(item == null || item is Array)
               {
                  valid = false;
                  break;
               }
               records.push({
                  "questId":item.questId,
                  "objectiveId":item.objectiveId,
                  "condition":item.condition,
                  "level":item.level,
                  "regionId":item.regionId,
                  "visitSerial":item.visitSerial
               });
               i++;
            }
            i = 0;
            while(i < visitCount && valid)
            {
               item = visits[i];
               if(item == null || item is Array)
               {
                  valid = false;
                  break;
               }
               history.push({
                  "regionId":item.regionId,
                  "visitSerial":item.visitSerial
               });
               i++;
            }
            if(incoming.length !== count || visits.length !== visitCount)
            {
               valid = false;
            }
         }
         var now:int = getTimer();
         if(dfPending !== intent || !dfCurrent(intent))
         {
            return;
         }
         if(schema !== 1 || kind !== intent.kind || typeof success != "boolean" || typeof applied != "boolean" || typeof reason != "string" || reason.length > 96 || catalogue !== intent.catalogueRequest || catalogueContext !== intent.catalogueContext || questId !== intent.questId || id !== intent.id || !epInt(load,1,2147483647) || !epInt(revision,0,2147483647) || !epInt(deferralRevision,0,2147483647) || deferralRevision > revision || now < intent.started || now - intent.started > 5000 || !valid || !success && (count != 0 || visitCount != 0) || intent.kind == "read" && applied !== false || success && (reason !== "" || !epInt(playerLevel,1,1000) || levelSource !== "native_player_level") || intent.kind == "apply" && action !== intent.action || success && intent.kind == "apply" && (applied !== true || load !== intent.load || revision !== intent.revision + 1 || deferralRevision !== intent.deferralRevision + 1) || success && intent.purpose == "next" && (load !== intent.load || revision !== intent.revision))
         {
            dfSnapshot = null;
            dfResultToken = intent.token;
            dfMessage = "deferralFailed";
            dfReceipt("rejected","invalid_or_uncertain_reply");
            dfRetire();
            wjRenderWanted = true;
            return;
         }
         var snapshot:Object = {
            "schemaVersion":1,
            "success":true,
            "loadSerial":load,
            "checkpointRevision":revision,
            "deferralRevision":deferralRevision,
            "records":records,
            "visitHistory":history,
            "playerLevel":playerLevel,
            "owner":intent.owner,
            "generation":intent.generation,
            "catalogueRequest":intent.catalogueRequest,
            "catalogueContext":intent.catalogueContext,
            "readRequest":(intent.kind == "read" ? intent.token : 0)
         };
         if(success)
         {
            var checker:TravelerDeferredStops = new TravelerDeferredStops();
            var begun:Object = checker.start(intent.owner,int(load));
            if(begun.applied !== true || checker.restoreCheckpoint(snapshot,intent.owner,int(begun.revision)).applied !== true)
            {
               dfSnapshot = null;
               dfResultToken = intent.token;
               dfMessage = "deferralFailed";
               dfReceipt("rejected","invalid_metadata");
               dfRetire();
               wjRenderWanted = true;
               return;
            }
         }
         if(dfPending !== intent || !dfCurrent(intent))
         {
            return;
         }
         dfPending = null;
         dfResultToken = intent.token;
         dfSnapshot = success ? snapshot : null;
         dfMessage = success ? (intent.kind == "apply" ? "deferralApplied" : "") : "deferralFailed";
         dfReceipt(success ? "accepted" : "failed",reason);
         wjRenderWanted = true;
      }
      
      private function dfGuide(projection:Object, token:int) : Object
      {
         var saved:Object = dfSnapshot;
         var serial:int = dfSerial;
         if(dfPending != null || dfResultToken !== token || !dfCacheCurrent() || projection == null || projection.checkpointLoadSerial !== dfSnapshot.loadSerial || projection.checkpointRevision !== dfSnapshot.checkpointRevision)
         {
            return {
               "applied":false,
               "reason":"deferral_context_unavailable"
            };
         }
         var core:TravelerDeferredStops = new TravelerDeferredStops();
         var begun:Object = core.start(dfSnapshot.owner,int(dfSnapshot.loadSerial));
         if(begun.applied !== true || core.restoreCheckpoint(dfSnapshot,dfSnapshot.owner,int(begun.revision)).applied !== true)
         {
            return {
               "applied":false,
               "reason":"invalid_deferrals"
            };
         }
         var refreshed:Object = core.refresh({
            "runOwner":dfSnapshot.owner,
            "loadSerial":dfSnapshot.loadSerial,
            "sequence":1,
            "projection":projection,
            "playerLevel":dfSnapshot.playerLevel,
            "regionVisits":[],
            "constraints":[]
         });
         if(refreshed.applied !== true)
         {
            return refreshed;
         }
         var result:Object = core.guidance(int(refreshed.sequence),int(refreshed.revision));
         if(dfSnapshot !== saved || dfSerial !== serial || !dfCacheCurrent() || dfResultToken !== token)
         {
            return {
               "applied":false,
               "reason":"superseded_deferrals"
            };
         }
         return result;
      }
      
      private function dfRecord(row:Object) : Object
      {
         if(row == null || !dfCacheCurrent())
         {
            return null;
         }
         var i:int = 0;
         while(i < dfSnapshot.records.length)
         {
            var record:Object = dfSnapshot.records[i];
            if(record.questId === row.questId && record.objectiveId === row.id && !(record.condition == "next_level" && dfSnapshot.playerLevel > record.level))
            {
               return record;
            }
            i++;
         }
         return null;
      }
      
      private function dfRowTitle(title:String, row:Object) : String
      {
         return wmTab == "selected" && dfRecord(row) != null ? title + " · " + wpText("deferralBadge") : title;
      }
      
      private function dfInfo(info:String) : String
      {
         if(wmTab != "selected")
         {
            return info;
         }
         var row:Object = wpData.length > 0 ? wpData[wpIndex] : null;
         var record:Object = dfRecord(row);
         var message:String = record != null ? wpText(record.condition == "next_level" ? "deferralLevelInfo" : "deferralManualInfo") + "<br>" + wpText("deferralWarning") : "";
         if(dfMessage != "")
         {
            message = wpText(dfMessage) + (message != "" ? "<br>" + message : "");
         }
         return message != "" ? message + "<br><br>" + info : info;
      }
      
      private function dfEnsureControls() : void
      {
         if(dfManualButton != null || wmActions == null)
         {
            return;
         }
         dfManualButton = ndMakeAction(wmActions,"deferralManual");
         dfLevelButton = ndMakeAction(wmActions,"deferralLevel");
         dfRestoreButton = ndMakeAction(wmActions,"deferralRestore");
         dfRefreshButton = ndMakeAction(wmActions,"deferralRefresh");
         dfManualButton.addEventListener(MouseEvent.CLICK,dfManualClick,false,0,true);
         dfLevelButton.addEventListener(MouseEvent.CLICK,dfLevelClick,false,0,true);
         dfRestoreButton.addEventListener(MouseEvent.CLICK,dfRestoreClick,false,0,true);
         dfRefreshButton.addEventListener(MouseEvent.CLICK,dfRefreshClick,false,0,true);
      }
      
      private function dfManualClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         dfApply("manual");
      }
      
      private function dfLevelClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         dfApply("next_level");
      }
      
      private function dfRestoreClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         dfApply("restore");
      }
      
      private function dfRefreshClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         dfRequestRead();
      }
      
      private function dfDrawControls() : void
      {
         dfEnsureControls();
         if(dfManualButton == null)
         {
            return;
         }
         ndSetAction(dfManualButton,"deferralManual");
         ndSetAction(dfLevelButton,"deferralLevel");
         ndSetAction(dfRestoreButton,"deferralRestore");
         ndSetAction(dfRefreshButton,"deferralRefresh");
         var view:Object = wmAdapter.getView();
         var idle:Boolean = wjUsable() && !rsActive && wmTab == "selected" && view.selectedFresh === true && dfPending == null && ndFlow == null && ndFollow == null && wmMove == null && wmQueued == null && wmPendingCommand == null && !wmDiscardConfirm;
         var row:Object = wpData.length > 0 ? wpData[wpIndex] : null;
         var record:Object = dfRecord(row);
         var writable:Boolean = idle && dfCacheCurrent() && dfSnapshot.readRequest > 0 && row != null;
         dfManualButton.visible = dfLevelButton.visible = writable && record == null && row.resolved === true && row.available === true && row.completed !== true;
         dfRestoreButton.visible = writable && record != null;
         dfRefreshButton.visible = idle;
         if(idle && view.known.fresh === true && dfSeenRequest !== view.known.requestId)
         {
            dfRequestRead();
         }
      }
      
      private function coInit() : void
      {
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.checkpoint.overview",[coReceive]));
         addEventListener(Event.ENTER_FRAME,coFrame,false,0,true);
      }
      
      private function coCurrent() : Boolean
      {
         return coActive && wjUsable() && !wpDetails && coOwner == wjOwner && coGeneration == wjGeneration;
      }
      
      private function coValues(data:Object) : Object
      {
         if(data == null || data is Array)
         {
            return null;
         }
         var out:Object = {};
         var i:int = 0;
         while(i < coFields.length)
         {
            var field:String = coFields[i];
            var value:Object = data[field];
            var limit:int = i < 2 ? 96 : (i == 2 ? 160 : 2048);
            if(typeof value != "string" || value.length > limit)
            {
               return null;
            }
            out[field] = value;
            i++;
         }
         return out;
      }
      
      private function coClose() : void
      {
         var token:int = coPending != null ? int(coPending.token) : coRead;
         if(token > 0)
         {
            coCancel = {
               "token":token,
               "owner":coOwner,
               "generation":coGeneration
            };
         }
         coActive = false;
         coPending = null;
         coDraft = null;
         coRead = coLoad = coRevision = 0;
         coDirty = coUnassign = false;
         if(coPanel != null)
         {
            coPanel.visible = false;
         }
         wjRenderWanted = true;
      }
      
      public function OpenTravelerCheckpointOverview() : Boolean
      {
         if(!wjUsable() || wpDetails || wmMove != null || wmQueued != null || wmPendingCommand != null || wmDiscardConfirm || coSerial == 2147483647)
         {
            return false;
         }
         coClose();
         ++coSerial;
         coActive = true;
         coOwner = wjOwner;
         coGeneration = wjGeneration;
         coIndex = 0;
         coHeld = {};
         coMessage = "plannerMetadataPending";
         var serial:int = coSerial;
         var token:int = ndNonce();
         var started:int = getTimer();
         if(coSerial != serial || !coCurrent() || coPending != null)
         {
            return false;
         }
         if(token <= 0 || started < 0)
         {
            coClose();
            return false;
         }
         coPending = {
            "token":token,
            "kind":"read",
            "serial":serial,
            "owner":coOwner,
            "generation":coGeneration,
            "started":started,
            "dispatched":false,
            "cleaned":false
         };
         return true;
      }
      
      private function coQueue(kind:String) : Boolean
      {
         if(!coCurrent() || coPending != null || coDraft == null || coRead <= 0 || coIndex < 0 || coIndex >= 4 || kind != "text" && kind != "apply")
         {
            return false;
         }
         var serial:int = coSerial;
         var draft:Object = coDraft;
         var read:int = coRead;
         var values:Object = coValues(draft);
         var field:String = coFields[coIndex];
         if(values == null)
         {
            return false;
         }
         if(kind == "apply" && (!coDirty || coRevision == 2147483647 || values.runName == "" != (values.branchName == "")))
         {
            return false;
         }
         var token:int = ndNonce();
         var started:int = getTimer();
         if(coSerial != serial || coDraft !== draft || coRead != read || coPending != null || !coCurrent())
         {
            return false;
         }
         if(token <= 0 || started < 0)
         {
            return false;
         }
         coPending = {
            "token":token,
            "kind":kind,
            "serial":serial,
            "owner":coOwner,
            "generation":coGeneration,
            "started":started,
            "dispatched":false,
            "cleaned":true,
            "read":read,
            "load":coLoad,
            "revision":coRevision,
            "field":field,
            "values":values,
            "unassign":coUnassign
         };
         coMessage = "plannerMetadataPending";
         wjRenderWanted = true;
         return true;
      }
      
      private function coFrame(event:Event) : void
      {
         var cancel:Object = coCancel;
         coCancel = null;
         if(cancel != null)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelCheckpointOverview",[cancel.token,cancel.owner,cancel.generation]));
         }
         if(!coActive)
         {
            return;
         }
         var intent:Object = coPending;
         if(intent == null)
         {
            if(!coCurrent())
            {
               coClose();
            }
            return;
         }
         var now:int = getTimer();
         var current:Boolean = coCurrent();
         if(coPending !== intent)
         {
            return;
         }
         if(!current || now < intent.started || now - intent.started > 120000)
         {
            coCancel = {
               "token":intent.token,
               "owner":intent.owner,
               "generation":intent.generation
            };
            coPending = null;
            coDraft = null;
            coRead = 0;
            coMessage = "plannerMetadataFailed";
            wjRenderWanted = true;
            return;
         }
         if(intent.cleaned !== true)
         {
            intent.cleaned = true;
            rsClose(false);
            if(coPending !== intent || !coCurrent())
            {
               return;
            }
            ndReset();
            if(coPending !== intent || !coCurrent())
            {
               return;
            }
            wjCancelDetail();
            if(coPending !== intent || !coCurrent())
            {
               return;
            }
         }
         if(intent.dispatched === true)
         {
            return;
         }
         intent.dispatched = true;
         if(intent.kind == "read")
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerReadCheckpointOverview",[intent.token,intent.owner,intent.generation]));
         }
         else if(intent.kind == "text")
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerEditCheckpointLabel",[intent.token,intent.owner,intent.generation,intent.read,intent.load,intent.revision,intent.field,intent.values[intent.field]]));
         }
         else
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerApplyCheckpointOverview",[intent.token,intent.owner,intent.generation,intent.read,intent.load,intent.revision,intent.values.runName,intent.values.branchName,intent.values.checkpointTitle,intent.values.checkpointNote,intent.unassign]));
         }
      }
      
      private function coReceive(data:Object) : void
      {
         var intent:Object = coPending;
         if(intent == null || intent.dispatched !== true || data == null || data is Array)
         {
            return;
         }
         var token:Object = data.requestId;
         var owner:Object = data.owner;
         var generation:Object = data.bindingGeneration;
         if(token !== intent.token || owner !== intent.owner || generation !== intent.generation)
         {
            return;
         }
         var schema:Object = data.schemaVersion;
         var kind:Object = data.kind;
         var success:Object = data.success;
         var reason:Object = data.reason;
         var load:Object = data.loadSerial;
         var revision:Object = data.checkpointRevision;
         var applied:Object = data.applied;
         var values:Object = coValues(data);
         var field:Object = data.field;
         var text:Object = data.text;
         var assigned:Object = data.associationAssigned;
         var initialized:Object = data.initialized;
         var count:Object = data.stopCount;
         var savePhase:Object = data.nativeSavePhase;
         var saveRevision:Object = data.nativeSaveRevision;
         var now:int = getTimer();
         var current:Boolean = coCurrent();
         if(coPending !== intent || !current)
         {
            return;
         }
         var valid:Boolean = schema === 1 && kind === intent.kind && typeof success == "boolean" && typeof applied == "boolean" && typeof reason == "string" && reason.length <= 96 && epInt(load,1,2147483647) && epInt(revision,0,2147483647) && now >= intent.started && now - intent.started <= 120000 && (kind == "apply" || applied === false) && (!success || reason == "" && values != null && assigned === (values.runName != "" && values.branchName != "") && values.runName == "" === (values.branchName == "") && typeof assigned == "boolean" && typeof initialized == "boolean" && epInt(count,0,64) && epInt(savePhase,0,4) && epInt(saveRevision,0,2147483647)) && (!success || kind == "read" || load === intent.load && revision === (kind == "apply" ? intent.revision + 1 : intent.revision)) && (!success || kind != "apply" || applied === true) && (kind != "text" || field === intent.field && typeof text == "string" && text.length <= (field == "checkpointNote" ? 2048 : (field == "checkpointTitle" ? 160 : 96)));
         if(!valid)
         {
            coCancel = {
               "token":intent.token,
               "owner":intent.owner,
               "generation":intent.generation
            };
            coPending = null;
            coDraft = null;
            coRead = 0;
            coMessage = "plannerMetadataFailed";
            wjRenderWanted = true;
            return;
         }
         coPending = null;
         if(!success)
         {
            if(kind == "text" && applied === false && load === intent.load && revision === intent.revision && (reason == "input_cancelled" || reason == "invalid_labels"))
            {
               coMessage = "plannerMetadataScope";
            }
            else
            {
               coDraft = null;
               coRead = 0;
               coMessage = "plannerMetadataFailed";
            }
            wjRenderWanted = true;
            return;
         }
         coLoad = int(load);
         coRevision = int(revision);
         if(kind == "read")
         {
            coDraft = values;
            coRead = int(token);
            coDirty = coUnassign = false;
            coMessage = "plannerMetadataScope";
         }
         else if(kind == "text")
         {
            coDraft[intent.field] = text;
            coDirty = true;
            coMessage = "plannerMetadataScope";
         }
         else
         {
            coDraft = values;
            coRead = 0;
            coDirty = coUnassign = false;
            coMessage = "plannerMetadataApplied";
         }
         wjRenderWanted = true;
      }
      
      private function coClear() : void
      {
         if(!coCurrent() || coDraft == null || coPending != null || coRead <= 0)
         {
            return;
         }
         if(coIndex < 2)
         {
            coDraft.runName = "";
            coDraft.branchName = "";
            coUnassign = true;
         }
         else
         {
            coDraft[coFields[coIndex]] = "";
         }
         coDirty = true;
         coMessage = "plannerMetadataScope";
         wjRenderWanted = true;
      }
      
      private function coEnsure() : void
      {
         if(coEntry == null && wmTabs != null)
         {
            coEntry = ndMakeAction(wmTabs,"plannerMetadataTitle");
            coEntry.addEventListener(MouseEvent.CLICK,coEntryClick,false,0,true);
         }
         if(coPanel != null || !wpPanel)
         {
            return;
         }
         coPanel = new Sprite();
         wpPanel.addChild(coPanel);
         coPanel.visible = false;
         var i:int = 0;
         while(i < 4)
         {
            var row:MovieClip = wpMakeRow();
            coPanel.addChild(row);
            row.validateNow();
            row.addEventListener(MouseEvent.CLICK,coRowClick,false,0,true);
            coRows.push(row);
            i++;
         }
         coHelp = wpMakeRow();
         coPanel.addChild(coHelp);
         coHelp.validateNow();
         coHelp.mouseEnabled = coHelp.mouseChildren = false;
         coFooter = wpMakeRow();
         coPanel.addChild(coFooter);
         coFooter.validateNow();
         wpSetText(coFooter,"",false,true);
         coFooter["tfObjective"].visible = false;
         coEditButton = ndMakeAction(coFooter,"plannerMetadataEdit");
         coClearButton = ndMakeAction(coFooter,"plannerMetadataClear");
         coApplyButton = ndMakeAction(coFooter,"runSettingsApply");
         coBackButton = ndMakeAction(coFooter,"runSettingsCancel");
         coEditButton.addEventListener(MouseEvent.CLICK,coEditClick,false,0,true);
         coClearButton.addEventListener(MouseEvent.CLICK,coClearClick,false,0,true);
         coApplyButton.addEventListener(MouseEvent.CLICK,coApplyClick,false,0,true);
         coBackButton.addEventListener(MouseEvent.CLICK,coBackClick,false,0,true);
      }
      
      private function coDraw() : void
      {
         coEnsure();
         if(coPanel == null)
         {
            return;
         }
         coEntry.visible = wpOpen && !wpDetails && !rsActive && !coActive;
         coPanel.visible = coCurrent();
         if(!coPanel.visible)
         {
            return;
         }
         var i:int = 0;
         while(i < wpRows.length)
         {
            wpRows[i].visible = false;
            i++;
         }
         i = 0;
         while(i < wmDetailButtons.length)
         {
            wmDetailButtons[i].visible = false;
            i++;
         }
         wmTabs.visible = wmActions.visible = wmSummary.visible = wpInfo.visible = wpFooter.visible = false;
         var offset:Number = 0;
         i = 0;
         while(i < 4)
         {
            var row:MovieClip = coRows[i] as MovieClip;
            row.visible = coDraft != null;
            if(row.visible)
            {
               var value:String = coDraft[coFields[i]];
               if(value.length > 120)
               {
                  value = value.substr(0,120) + "...";
               }
               wpSetText(row,wmEscape(wpText(coLabels[i]) + ": " + (value != "" ? value : wpText("plannerMetadataUnassigned"))),i == coIndex,false,420,18,-1,84);
               row.y = offset;
               offset += row["mcBackground"].height + 6;
            }
            i++;
         }
         wpSetText(coHelp,wpText("plannerMetadataTitle") + "<br><br>" + wpText(coMessage),false,true,420,18,-1,240);
         coHelp.y = offset;
         coFooter.y = offset + coHelp["mcBackground"].height + 6;
         var enabled:Boolean = coDraft != null && coPending == null && coRead > 0;
         coEditButton.visible = coClearButton.visible = enabled;
         coApplyButton.visible = enabled && coDirty;
         coBackButton.visible = true;
         ndSetAction(coEditButton,"plannerMetadataEdit");
         ndSetAction(coClearButton,coIndex < 2 ? "plannerMetadataUnassign" : "plannerMetadataClear");
         ndSetAction(coApplyButton,"runSettingsApply");
         ndSetAction(coBackButton,"runSettingsCancel");
         if(coConfirmHint != null)
         {
            coConfirmHint.visible = false;
         }
         ndLayoutActions([coEditButton,coClearButton,coApplyButton,coBackButton],coFooter);
      }
      
      private function coEntryClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         OpenTravelerCheckpointOverview();
      }
      
      private function coEditClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         coQueue("text");
      }
      
      private function coClearClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         coClear();
      }
      
      private function coApplyClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         coQueue("apply");
      }
      
      private function coBackClick(event:Event) : void
      {
         event.stopImmediatePropagation();
         coClose();
      }
      
      private function coRowClick(event:MouseEvent) : void
      {
         event.stopImmediatePropagation();
         var index:int = coRows.indexOf(event.currentTarget);
         if(index >= 0 && coCurrent() && coPending == null)
         {
            coIndex = index;
            wjRenderWanted = true;
         }
      }
      
      private function coHandleInput(event:InputEvent) : Boolean
      {
         if(!coCurrent() || event.handled || wmNativeReservedInput(event.details.code))
         {
            return false;
         }
         var code:int = event.details.code;
         var down:Boolean = event.details.value == InputValue.KEY_DOWN;
         var up:Boolean = event.details.value == InputValue.KEY_UP;
         if(!down && !up)
         {
            return false;
         }
         var confirm:Boolean = code == KeyCode.ENTER || code == KeyCode.PAD_A_CROSS;
         var back:Boolean = code == KeyCode.ESCAPE || code == KeyCode.PAD_B_CIRCLE;
         var previous:Boolean = code == KeyCode.UP || code == KeyCode.PAD_DIGIT_UP;
         var next:Boolean = code == KeyCode.DOWN || code == KeyCode.PAD_DIGIT_DOWN;
         if(!confirm && !back && !previous && !next)
         {
            return false;
         }
         var key:String = "$" + code;
         if(up)
         {
            delete coHeld[key];
         }
         else if(coHeld[key] !== true)
         {
            coHeld[key] = true;
            if(back)
            {
               coClose();
            }
            else if(coPending == null && coDraft != null)
            {
               if(confirm)
               {
                  coQueue("text");
               }
               else
               {
                  coIndex = Math.max(0,Math.min(3,coIndex + (next ? 1 : -1)));
               }
            }
            wjRenderWanted = true;
         }
         event.handled = true;
         event.stopImmediatePropagation();
         return true;
      }
      
      private function jpReset() : void
      {
         jpResult = null;
         jpProjection = null;
         if(jpEpoch < 2147483647)
         {
            ++jpEpoch;
         }
      }
      
      private function jpConsumeProjection(projection:Object, data:Object) : void
      {
         var epoch:int = jpEpoch;
         if(rpProjection !== projection || projection == null || data == null || jpEpoch == 2147483647)
         {
            return;
         }
         var options:Object = {
            "fastTravelMode":data.fastTravelMode,
            "fastTravelThresholdMetres":data.fastTravelThresholdMetres,
            "ordinaryTravelMode":data.ordinaryTravelMode,
            "allowBoatShortcuts":data.allowBoatShortcuts,
            "preserveDestination":data.preserveDestination,
            "currentMode":"unknown",
            "destination":null
         };
         if(rpProjection !== projection || jpEpoch !== epoch)
         {
            return;
         }
         projection.loadSerial = projection.checkpointLoadSerial;
         if(jpPlanner == null)
         {
            jpPlanner = new TravelerJourneyPlanner();
         }
         var result:Object = jpPlanner.plan(projection,null,null,options);
         if(rpProjection !== projection || jpEpoch !== epoch || !wpOpen || !wjLive || stage == null)
         {
            return;
         }
         jpProjection = projection;
         jpResult = result;
         trace("TRAVELER_JOURNEY_UI|stage=planned|request=" + data.requestId + "|rows=" + (result.rows != null ? result.rows.length : 0) + "|cost_known=" + (result.travelCostKnown === true) + "|navigation=false");
      }
      
      private function jpCopy(value:Object, depth:int) : Object
      {
         if(depth > 8)
         {
            return null;
         }
         if(value == null || typeof value != "object")
         {
            return value;
         }
         if(value is Array)
         {
            var list:Array = [];
            if(value.length > 8192)
            {
               return null;
            }
            var i:int = 0;
            while(i < value.length)
            {
               list.push(jpCopy(value[i],depth + 1));
               i++;
            }
            return list;
         }
         var output:Object = {};
         var count:int = 0;
         for(var key:String in value)
         {
            if(++count > 64)
            {
               return null;
            }
            output[key] = jpCopy(value[key],depth + 1);
         }
         return output;
      }
      
      public function GetTravelerJourneyPlan() : Object
      {
         if(jpResult == null || jpProjection == null || rpProjection !== jpProjection)
         {
            return {
               "applied":false,
               "reason":"fresh_policy_request_required",
               "rows":[],
               "legs":[],
               "canNavigate":false
            };
         }
         var projected:Object = GetTravelerRouteCandidateProjection();
         if(projected.applied !== true || projected.checkpointLoadSerial !== jpProjection.checkpointLoadSerial || projected.checkpointRevision !== jpProjection.checkpointRevision)
         {
            jpReset();
            return {
               "applied":false,
               "reason":"journey_stale",
               "rows":[],
               "legs":[],
               "canNavigate":false
            };
         }
         var result:Object = jpCopy(jpResult,0);
         result.requiresFreshPolicyRequest = true;
         result.policyFreshnessVerified = false;
         result.nativeTraversalProducerAvailable = false;
         return result;
      }
      
      private function grInit() : void
      {
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.ground.route",[grReceive]));
      }
      
      private function grReset() : void
      {
         var old:Object = grPending;
         grPending = grCache = null;
         removeEventListener(Event.ENTER_FRAME,grFrame);
         if(old != null && old.begun === true)
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerCancelGroundRoute",[old.token,old.context]));
         }
      }
      
      private function grCurrent(intent:Object) : Boolean
      {
         if(intent == null || epCache !== intent.cache || !epCurrent(intent.cache.intent))
         {
            return false;
         }
         var now:int = getTimer();
         return grPending === intent && now >= intent.started && now - intent.started <= 120000 && epCache === intent.cache;
      }
      
      private function grQueue() : void
      {
         var cache:Object = epCache;
         grReset();
         if(cache == null || epCache !== cache || !epCurrent(cache.intent) || cache.kind != "native_markers" || cache.endpoints.length != 1 || cache.endpoints[0].kind != "point_marker")
         {
            return;
         }
         var source:Object = cache.intent;
         if(source.token <= grLastToken)
         {
            return;
         }
         grLastToken = source.token;
         var intent:Object = {
            "cache":cache,
            "token":source.token,
            "context":source.owner + ":g:" + source.generation + ":ground-route",
            "started":getTimer(),
            "begun":false,
            "waiting":false,
            "sequence":0
         };
         if(!epCurrent(source) || epCache !== cache || grLastToken !== source.token || grPending != null || intent.started < 0)
         {
            return;
         }
         grPending = intent;
         addEventListener(Event.ENTER_FRAME,grFrame,false,0,true);
      }
      
      private function grFrame(event:Event) : void
      {
         var intent:Object = grPending;
         if(intent == null)
         {
            return;
         }
         if(!grCurrent(intent))
         {
            if(grPending === intent)
            {
               grReset();
            }
            return;
         }
         if(intent.waiting === true)
         {
            return;
         }
         var source:Object = intent.cache.intent;
         if(intent.begun !== true)
         {
            intent.begun = true;
            intent.waiting = true;
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerBeginGroundRoute",[intent.token,intent.context,source.questId,source.objectiveId,intent.cache.endpoints[0].pinTag,source.owner,source.generation,source.catalogueRequest,source.catalogueContext,source.loadSerial,source.savedRevision]));
            return;
         }
         if(intent.sequence >= 8192)
         {
            grReset();
            return;
         }
         var _loc4_:Object = intent;
         var _loc5_:Number = Number(_loc4_.sequence) + 1;
         _loc4_.sequence = _loc5_;
         intent.waiting = true;
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerStepGroundRoute",[intent.token,intent.context,intent.sequence]));
      }
      
      private function grStatusKnown(value:Object) : Boolean
      {
         return typeof value == "string" && ["pending","complete","outside_streamed_range","no_path_within_streamed_corridor","frontier_cap","corridor_changed","invalid_position","already_near_marker","outside_local_range","outside_original_z_band","context_changed","invalid_work_or_cap","invalid_clock","frame_budget_or_context","endpoint_not_walkable","endpoint_floor_mismatch","call_cap","invalid_edge_length","no_path_within_local_corridor","invalid_parent_chain","route_point_bound","endpoint_unavailable","endpoint_changed"].indexOf(value) >= 0;
      }
      
      private function grReject(intent:Object) : void
      {
         if(grPending === intent)
         {
            grReset();
         }
      }
      
      private function grReceive(data:Object) : void
      {
         var intent:Object = grPending;
         if(intent == null || intent.waiting !== true || data == null || typeof data != "object" || data is Array || data.requestId !== intent.token || data.context !== intent.context || data.sequence !== intent.sequence)
         {
            return;
         }
         var source:Object = intent.cache.intent;
         data = {
            "schemaVersion":data.schemaVersion,
            "requestId":data.requestId,
            "context":data.context,
            "sequence":data.sequence,
            "owner":data.owner,
            "bindingGeneration":data.bindingGeneration,
            "catalogueRequestId":data.catalogueRequestId,
            "catalogueContext":data.catalogueContext,
            "checkpointLoadSerial":data.checkpointLoadSerial,
            "checkpointRevision":data.checkpointRevision,
            "questId":data.questId,
            "objectiveId":data.objectiveId,
            "pinTag":data.pinTag,
            "worldPath":data.worldPath,
            "scope":data.scope,
            "status":data.status,
            "complete":data.complete,
            "durationKnown":data.durationKnown,
            "globalRouteVerified":data.globalRouteVerified,
            "canNavigate":data.canNavigate,
            "nativeCalls":data.nativeCalls,
            "metres":data.metres,
            "points":data.points
         };
         if(!grCurrent(intent))
         {
            if(grPending === intent)
            {
               grReset();
            }
            return;
         }
         if(data.schemaVersion !== 1 || data.owner !== source.owner || data.bindingGeneration !== source.generation || data.catalogueRequestId !== source.catalogueRequest || data.catalogueContext !== source.catalogueContext || data.checkpointLoadSerial !== source.loadSerial || data.checkpointRevision !== source.savedRevision || data.questId !== source.questId || data.objectiveId !== source.objectiveId || data.pinTag !== intent.cache.endpoints[0].pinTag || data.worldPath !== intent.cache.worldPath || data.scope !== "verified_local_corridor" || !grStatusKnown(data.status) || typeof data.complete != "boolean" || data.complete !== (data.status == "complete") || data.durationKnown !== false || data.globalRouteVerified !== false || data.canNavigate !== false || !epInt(data.nativeCalls,0,24000) || !epScalar(data.metres,0,1000000) || !(data.points is Array) || data.points.length > 64 || data.complete && data.points.length < 2 || !data.complete && data.points.length != 0)
         {
            grReject(intent);
            return;
         }
         var count:int = int(data.points.length);
         var points:Array = [];
         var i:int = 0;
         while(i < count)
         {
            var incoming:Object = data.points[i];
            if(incoming == null || incoming is Array)
            {
               grReject(intent);
               return;
            }
            incoming = {
               "x":incoming.x,
               "y":incoming.y,
               "z":incoming.z
            };
            if(!epScalar(incoming.x,-1000000,1000000) || !epScalar(incoming.y,-1000000,1000000) || !epScalar(incoming.z,-1000000,1000000))
            {
               grReject(intent);
               return;
            }
            points.push({
               "x":incoming.x,
               "y":incoming.y,
               "z":incoming.z
            });
            i++;
         }
         var finalCount:int = int(data.points.length);
         if(finalCount != count || !grCurrent(intent) || grPending !== intent)
         {
            return;
         }
         if(data.complete)
         {
            var marker:Object = intent.cache.endpoints[0];
            var last:Object = points[points.length - 1];
            if(last.x !== marker.x || last.y !== marker.y || Math.abs(last.z - marker.z) > 0.6 || data.metres <= 0)
            {
               grReject(intent);
               return;
            }
            grCache = {
               "cache":intent.cache,
               "status":data.status,
               "requestId":intent.token,
               "sequence":intent.sequence,
               "points":points,
               "metres":data.metres,
               "nativeCalls":data.nativeCalls
            };
            grPending = null;
            removeEventListener(Event.ENTER_FRAME,grFrame);
         }
         else if(data.status == "pending")
         {
            intent.waiting = false;
         }
         else
         {
            grCache = {
               "cache":intent.cache,
               "status":data.status,
               "requestId":intent.token,
               "sequence":intent.sequence,
               "points":[],
               "metres":0,
               "nativeCalls":data.nativeCalls
            };
            grPending = null;
            removeEventListener(Event.ENTER_FRAME,grFrame);
         }
         if(intent.sequence % 64 == 0 || data.status != "pending")
         {
            trace("TRAVELER_GROUND_ROUTE_UI|request=" + intent.token + "|sequence=" + intent.sequence + "|status=" + data.status + "|points=" + points.length + "|global_route=false|duration_known=false");
         }
      }
      
      public function GetTravelerGroundRoute() : Object
      {
         if(grCache == null || epCache !== grCache.cache || !epCurrent(grCache.cache.intent))
         {
            return {
               "applied":false,
               "reason":"fresh_endpoint_route_required",
               "points":[],
               "canNavigate":false
            };
         }
         var points:Array = [];
         var i:int = 0;
         while(i < grCache.points.length)
         {
            points.push({
               "x":grCache.points[i].x,
               "y":grCache.points[i].y,
               "z":grCache.points[i].z
            });
            i++;
         }
         return {
            "applied":true,
            "status":grCache.status,
            "requestId":grCache.requestId,
            "sequence":grCache.sequence,
            "questId":grCache.cache.intent.questId,
            "objectiveId":grCache.cache.intent.objectiveId,
            "worldPath":grCache.cache.worldPath,
            "scope":"verified_local_corridor",
            "points":points,
            "metres":grCache.metres,
            "nativeCalls":grCache.nativeCalls,
            "durationKnown":false,
            "globalRouteVerified":false,
            "canNavigate":false,
            "nativeFreshnessVerified":false
         };
      }
      
      private function gsAuthorizeNext(intent:Object, endpointToken:int, ordinal:Object) : Boolean
      {
         var projection:Object = rpProjection;
         var deferred:Object = dfSnapshot;
         if(intent == null || ndFlow !== intent || !ndCurrent(intent) || intent.tab != "selected" || endpointToken <= 0 || projection == null || projection.mode !== "manual" || deferred == null || !dfCacheCurrent() || rpLastToken !== intent.policyToken || dfResultToken !== intent.deferralToken || !epInt(ordinal,0,63) || !epInt(projection.checkpointLoadSerial,1,2147483647) || !epInt(projection.checkpointRevision,0,2147483647) || deferred.loadSerial !== projection.checkpointLoadSerial || deferred.checkpointRevision !== projection.checkpointRevision || !epInt(deferred.deferralRevision,0,2147483647))
         {
            return false;
         }
         var chosen:Object = dfGuide(projection,int(intent.deferralToken));
         if(ndFlow !== intent || rpProjection !== projection || dfSnapshot !== deferred || !ndCurrent(intent) || chosen.applied !== true || chosen.destination == null || chosen.destination.questId !== intent.questId || chosen.destination.id !== intent.id || chosen.destination.orderIndex !== ordinal)
         {
            return false;
         }
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlannerMarkSelectedGroundOrigin",[endpointToken,intent.questId,intent.id,int(ordinal),intent.policyToken,intent.owner,intent.generation,intent.catalogueRequest,intent.catalogueContext,int(projection.checkpointLoadSerial),int(projection.checkpointRevision),int(deferred.deferralRevision)]));
         return ndFlow === intent && rpProjection === projection && dfSnapshot === deferred && ndCurrent(intent) && dfCacheCurrent() && rpLastToken === intent.policyToken && dfResultToken === intent.deferralToken;
      }
      
      override protected function configUI() : void
      {
         super.configUI();
         trdInit();
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnConfigUI"));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.name.set",[setMapName]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.current.area.id",[setCurrentArea]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.current.area.name",[setCurrentName]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.quest.name",[setCurrentQuest]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.objectives",[setCurrentObjectives]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.quests.new",[setQuestsNew]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.quest.new.objective",[setNewQuestAndObjectives]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.hubs.custom",[handleCustomHubs]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.quest.tracker.state",[setQuestTrackerState]));
         dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.show.pin.from.list",[tryShowingAPinFromList]));
         _inputHandlers.push(mcUniverseMap);
         _inputHandlers.push(mcHubMap);
         _inputHandlers.push(mcInteriorMap);
         stage.addEventListener(InputEvent.INPUT,handleInput,false,0,true);
         mcMapHitArea.doubleClickEnabled = true;
         mcMapHitArea.addEventListener(MouseEvent.MOUSE_DOWN,onMouseDown,false,0,true);
         mcMapHitArea.addEventListener(MouseEvent.CLICK,onMouseClick,false,0,true);
         mcMapHitArea.addEventListener(MouseEvent.DOUBLE_CLICK,onMouseDoubleClick,false,0,true);
         mcMapHitArea.addEventListener(MouseEvent.MOUSE_UP,onMouseUp,false,0,true);
         mcMapHitArea.addEventListener(MouseEvent.MOUSE_MOVE,onMouseMove,false,0,true);
         mcMapHitArea.addEventListener(MouseEvent.MOUSE_WHEEL,onMouseWheel,false,0,true);
         mcMapHitArea.addEventListener(TransformGestureEvent.GESTURE_ZOOM,onGestureZoom,false,0,true);
         mcMapHitArea.addEventListener(TransformGestureEvent.GESTURE_PAN,onGesturePan,false,0,true);
         mcMapHitArea.addEventListener(GestureEventEx.GESTURE_TAP,onGestureTap,false,0,true);
         mcMapHitArea.addEventListener(GestureEventEx.GESTURE_PRESS,onGesturePress,false,0,true);
         mcMapHitArea.addEventListener(GestureEventEx.GESTURE_DOUBLE_TAP,onGestureDoubleTap,false,0,true);
         userPinPanelBackground.addEventListener(MouseEvent.MOUSE_DOWN,onUserPinBackgroundClickOrTouch,false,0,true);
         userPinPanelBackground.addEventListener(GestureEventEx.GESTURE_TAP,onUserPinBackgroundClickOrTouch,false,0,true);
         userPinPanelBackground.addEventListener(GestureEventEx.GESTURE_PRESS,onUserPinBackgroundClickOrTouch,false,0,true);
         userPinPanelBackground.addEventListener(MouseEvent.MOUSE_MOVE,onUserPinBackgroundMouseMove,false,0,true);
         userPinPanel.addEventListener(MouseEvent.MOUSE_MOVE,onUserPinBackgroundMouseMove,false,0,true);
         mcHubMap.addEventListener(MapContextEvent.CONTEXT_CHANGE,handleMapContext,false,0,true);
         mcHubMap.addEventListener(Event.CHANGE,handleHubMapUpdated,false,0,true);
         mcUniverseMap.addEventListener(MapContextEvent.CONTEXT_CHANGE,handleMapContext,false,0,true);
         initializeKeyboardButtons();
         if(!Extensions.isScaleform)
         {
            debugData();
         }
         var tfCloseHint:TextField = mcGotoWorldMap["textField"] as TextField;
         var btnCloseHint:InputFeedbackButton = mcGotoWorldMap["button"] as InputFeedbackButton;
         tfCloseHint.text = "[[panel_map_title_worldmap]]";
         btnCloseHint.label = "";
         btnCloseHint.setDataFromStage(NavigationCode.GAMEPAD_RSTICK_DOWN,-1);
         if(m_action_NavigateFilters < 0)
         {
            m_action_NavigateFilters = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_DPAD_ALL,-1,"panel_map_navigate_filters");
         }
         UpdateLayers(LAYER_HUB,true);
         updateKeyboardButtons();
         initializeQTButtons();
         wpInit();
         ptInit();
      }
      
      override protected function handleShowAnimComplete(instTween:GTween) : void
      {
         super.handleShowAnimComplete(instTween);
         mcHubMap.SetMenuAnimCompleted();
      }
      
      public function setDefaultMapPostion(defX:Number, defY:Number) : void
      {
         mcHubMap.setDefaultPosition(defX,defY);
      }
      
      public function isGotoWorldHintFullyVisible() : Boolean
      {
         if(!mcGotoWorldMap.visible)
         {
            return false;
         }
         return mcGotoWorldMap.y <= GOTO_WORLD_HINT_SHOWN_Y;
      }
      
      public function showGotoWorldHint(value:Boolean) : void
      {
         if(value && !m_gotoWorldHintShown)
         {
            mcGotoWorldMap.visible = true;
            GTweener.removeTweens(mcGotoWorldMap);
            GTweener.to(mcGotoWorldMap,0.5,{"y":GOTO_WORLD_HINT_SHOWN_Y},{"ease":Exponential.easeOut});
            m_gotoWorldHintShown = true;
         }
         else if(!value && m_gotoWorldHintShown)
         {
            GTweener.removeTweens(mcGotoWorldMap);
            GTweener.to(mcGotoWorldMap,0.5,{"y":GOTO_WORLD_HINT_HIDDEN_Y},{
               "ease":Exponential.easeOut,
               "onComplete":handleGotoWorldHintHidden
            });
            m_gotoWorldHintShown = false;
         }
      }
      
      public function setUserMapPin(index:int, fromSelectionPanel:Boolean) : void
      {
         mcHubMap.setUserMapPin(index,fromSelectionPanel);
      }
      
      private function updateKeyboardButtons() : void
      {
         var show:Boolean = IsLayer(LAYER_HUB) && !m_isUsingGamepad;
         if(IsLayer(LAYER_HUB))
         {
            mcWorldMapButton.btnWorldMap.label = "[[panel_map_title_worldmap]]";
         }
         else if(_lastVisitedHub)
         {
            mcWorldMapButton.btnWorldMap.label = "[[map_location_" + _lastVisitedHub.GetWorldName() + "]]";
         }
         mcWorldMapButton.btnWorldMap.updateDataFromStage();
         var buttonWidth:Number = Number(mcWorldMapButton.btnWorldMap.getViewWidth());
         var backgroundWidth:Number = buttonWidth + 2 * 20;
         var backgroundWidthDiff:Number = backgroundWidth - mcWorldMapButton.mcBackground.width;
         mcWorldMapButton.btnWorldMap.x = -buttonWidth;
         mcWorldMapButton.mcBackground.x -= backgroundWidthDiff;
         mcWorldMapButton.mcBackground.width = backgroundWidth;
      }
      
      private function initializeQTButtons() : void
      {
         mcQTButtons.btnChangeQuest.clickable = true;
         mcQTButtons.btnChangeQuest.setDataFromStage(NavigationCode.GAMEPAD_L2,KeyCode.F);
         mcQTButtons.btnChangeQuest.visible = true;
         mcQTButtons.btnChangeQuest.addEventListener(ButtonEvent.CLICK,handleChangeQuestClickOrTap,false,0,true);
         mcQTButtons.btnChangeQuest.addEventListener(GestureEventEx.GESTURE_TAP,handleChangeQuestClickOrTap,false,0,true);
         mcQTButtons.btnChangeQuest.label = "[[panel_button_map_change_quest]]";
         mcQTButtons.btnChangeQuest.validateNow();
         mcQTButtons.btnChangeQuest.x = -mcQTButtons.btnChangeQuest.getViewWidth();
         mcQTButtons.btnChangeObj.clickable = true;
         mcQTButtons.btnChangeObj.setDataFromStage(getChangeObjectiveGPadNavCode(),KeyCode.G);
         mcQTButtons.btnChangeObj.visible = true;
         mcQTButtons.btnChangeObj.addEventListener(ButtonEvent.CLICK,handleChangeObjClickOrTap,false,0,true);
         mcQTButtons.btnChangeObj.addEventListener(GestureEventEx.GESTURE_TAP,handleChangeObjClickOrTap,false,0,true);
         mcQTButtons.btnChangeObj.label = "[[panel_button_map_change_objective]]";
         mcQTButtons.btnChangeObj.validateNow();
         mcQTButtons.btnChangeObj.x = mcQTButtons.btnChangeQuest.x + mcQTButtons.btnChangeQuest.getViewWidth() - mcQTButtons.btnChangeObj.getViewWidth();
         updateQTButtons();
      }
      
      private function updateQTButtons() : void
      {
         mcQTButtons.btnChangeObj.updateDataFromStage();
         mcQTButtons.btnChangeQuest.updateDataFromStage();
         var gap:Number = 10;
         var plannerWidth:Number = wpEntry && wpEntry.visible ? wpEntry.getViewWidth() * wpEntry.scaleX : 0;
         var objectiveWidth:Number = Number(mcQTButtons.btnChangeObj.getViewWidth());
         var questWidth:Number = Number(mcQTButtons.btnChangeQuest.getViewWidth());
         var plannerSlot:Number = plannerWidth > 0 ? plannerWidth + gap : 0;
         var backgroundWidth:Number = questWidth + gap + objectiveWidth + plannerSlot + 40;
         var difference:Number = backgroundWidth - mcQTButtons.mcBackground.width;
         mcQTButtons.mcBackground.x -= difference;
         mcQTButtons.mcBackground.width = backgroundWidth;
         if(wpEntry)
         {
            wpEntry.x = -plannerWidth;
         }
         mcQTButtons.btnChangeObj.x = -plannerSlot - objectiveWidth;
         mcQTButtons.btnChangeQuest.x = mcQTButtons.btnChangeObj.x - gap - questWidth;
      }
      
      private function initializeKeyboardButtons() : void
      {
         var isSwitchPlatform:Boolean = (InputManager.getInstance() as InputManager).isSwitchPlatform();
         mcWorldMapButton.btnWorldMap.clickable = true;
         mcWorldMapButton.btnWorldMap.setDataFromStage(isSwitchPlatform ? NavigationCode.GAMEPAD_X : NavigationCode.GAMEPAD_Y,KeyCode.SPACE);
         mcWorldMapButton.btnWorldMap.visible = true;
         mcWorldMapButton.btnWorldMap.addEventListener(ButtonEvent.CLICK,handleWorldMapButtonClickOrTap,false,0,true);
         mcWorldMapButton.btnWorldMap.addEventListener(GestureEventEx.GESTURE_TAP,handleWorldMapButtonClickOrTap,false,0,true);
         mcWorldMapButton.btnWorldMap.validateNow();
         mcWorldMapButton.btnWorldMap.x = -mcWorldMapButton.btnWorldMap.getViewWidth();
      }
      
      public function handleWorldMapButtonClickOrTap(event:Event) : void
      {
         if(IsLayer(LAYER_HUB))
         {
            if(mcHubMap.CanProcessInput())
            {
               switchMap();
            }
         }
         else if(IsLayer(LAYER_UNIVERSE))
         {
            if(mcUniverseMap.CanProcessInput())
            {
               switchMap(true);
            }
         }
      }
      
      public function handleChangeObjClickOrTap(event:Event) : void
      {
         if(IsLayer(LAYER_HUB))
         {
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnCycleObjectivesDefault"));
         }
      }
      
      public function handleChangeQuestClickOrTap(event:Event) : void
      {
         var hubState:* = mcHubMapQuestTracker.GetState();
         if(IsLayer(LAYER_HUB))
         {
            if(hubState == "normal")
            {
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["quest"]));
            }
            else
            {
               dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["normal"]));
            }
         }
      }
      
      override protected function handleControllerChanged(event:ControllerChangeEvent) : void
      {
         super.handleControllerChanged(event);
         m_isUsingGamepad = (InputManager.getInstance() as InputManager).isGamepad();
         m_isUsingMouse = (InputManager.getInstance() as InputManager).isMouse();
         mcUniverseMap.OnControllerChanged(m_isUsingGamepad,m_isUsingMouse);
         mcHubMap.OnControllerChanged(m_isUsingGamepad,m_isUsingMouse);
         mcHubMapPinPanel.OnControllerChanged(m_isUsingGamepad,m_isUsingMouse);
         if(m_action_PlaceMappin > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_PlaceMappin);
            m_action_PlaceMappin = InputFeedbackManager.appendButton(this,getWaypointGPadNavCode(),KeyCode.RIGHT_MOUSE,"panel_map_open_waypoint_panel");
         }
         if(m_action_MappinPanel > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_MappinPanel);
            m_action_MappinPanel = InputFeedbackManager.appendButton(this,getWaypointGPadNavCode(),KeyCode.RIGHT_MOUSE,"panel_map_place_waypoint",true);
         }
         mcQTButtons.btnChangeObj.setDataFromStage(getChangeObjectiveGPadNavCode(),KeyCode.G);
         InputFeedbackManager.updateButtons(this);
         updateKeyboardButtons();
         updateQTButtons();
      }
      
      private function handleGotoWorldHintHidden(tweenInstance:GTween) : void
      {
         mcGotoWorldMap.visible = false;
      }
      
      public function RemoveUserMapPin(id:uint) : void
      {
         if(IsLayer(LAYER_HUB))
         {
            mcHubMap.RemoveUserMapPin(id);
            removePinFromCategoryPanel(id);
         }
      }
      
      public function SetMapZooms(minZoom:Number, maxZoom:Number, zoom12:Number, zoom23:Number, zoom34:Number) : void
      {
         mcHubMap.SetMapZooms(minZoom,maxZoom,zoom12,zoom23,zoom34);
      }
      
      public function SetMapVisibilityBoundaries(minX:int, maxX:int, minY:int, maxY:int, gradientScale:Number) : void
      {
         mcHubMap.SetMapVisibilityBoundaries(minX,maxX,minY,maxY,gradientScale);
      }
      
      public function SetMapScrollingBoundaries(minX:int, maxX:int, minY:int, maxY:int) : void
      {
         mcHubMap.SetMapScrollingBoundaries(minX,maxX,minY,maxY);
      }
      
      public function SetMapSettings(mapSize:Number, tileCount:int, textureSize:int, minLod:int, maxLod:int, imagePath:String, previewAvailable:Boolean, previewMode:int) : void
      {
         coClose();
         rsClose(false);
         ndReset();
         rpCancel();
         trdCancel("map_settings");
         wjInvalidate("map_settings");
         mcHubMap.SetMapSettings(mapSize,tileCount,textureSize,minLod,maxLod,imagePath,mcVisibleArea,previewAvailable,previewMode);
         trpConfigureMap(mapSize,textureSize,imagePath);
      }
      
      public function ReinitializeMap() : void
      {
         trdCancel("reinitialize");
         trpInvalidateMap();
         wjInvalidate("map_reinitialize");
         mcHubMap.ReinitializeMap();
      }
      
      public function EnableDebugMode(enable:Boolean) : void
      {
         if(tfDebugInfo)
         {
            tfDebugInfo.visible = enable;
         }
      }
      
      public function EnableUnlimitedZoom(enable:Boolean) : void
      {
         mcHubMap.EnableUnlimitedZoom(enable);
      }
      
      public function EnableManualLod(enable:Boolean) : void
      {
         mcHubMap.EnableManualLod(enable);
      }
      
      public function ShowBorders(enable:Boolean) : void
      {
         m_showDebugBorders = enable;
         mcHubMap.UpdateDebugBorders();
      }
      
      public function ShowToussaint(show:Boolean) : void
      {
         mcUniverseMap.mcUniverseMapContainer.mcToussaint.visible = show;
         mcUniverseMap.mcUniverseMapContainer.mcToussaint.enabled = show;
         mcUniverseMap.mcUniverseMapContainer.mcToussaint_mask.enabled = show;
      }
      
      public function SetHighlightedMapPin(tag:int) : void
      {
         mcHubMap.setHighlightedMapPin(tag);
      }
      
      protected function setCurrentQuest(value:Object) : void
      {
         mcHubMapQuestTracker.setCurrentQuest(value);
         wpNativeQuestChanged(value);
      }
      
      protected function setCurrentObjectives(value:Object) : void
      {
         mcHubMapQuestTracker.setCurrentObjectives(value as Array);
         wpObjectives = value ? (value as Array).concat() : [];
         wpRebuildData();
      }
      
      protected function setQuestsNew(value:Object) : void
      {
         mcHubMapQuestTracker.setQuestsNew(value as Array);
      }
      
      protected function setNewQuestAndObjectives(value:Object) : void
      {
         mcHubMapQuestTracker.setNewQuestAndObjectives(value);
      }
      
      protected function setMapName(value:String) : void
      {
         var targetTextField:TextField = mapName["textField"];
         targetTextField.text = value;
         targetTextField.text = CommonUtils.toUpperCaseSafe(targetTextField.text);
         var bgArea:MovieClip = mapName["mcBackgroundArea"];
         var oldWidth:Number = bgArea.width;
         bgArea.width = targetTextField.textWidth + 2 * MAPNAME_SAFE_PADDING;
         mapName.x -= (oldWidth - bgArea.width) / 2;
      }
      
      protected function setCurrentArea(areaId:int) : void
      {
         coClose();
         rsClose(false);
         ndReset();
         rpCancel();
         trdCancel("current_area");
         trpInvalidateMap();
         wjInvalidate("map_area");
         mcHubMap.setCurrentAreaId(areaId);
      }
      
      protected function setCurrentName(areaName:String) : void
      {
         _lastVisitedHub = mcUniverseMap.mcUniverseMapContainer.GetHubMapByName(areaName);
         cachedAreaName = areaName;
      }
      
      override public function setMenuState(value:String) : void
      {
         super.setMenuState(value);
         removeEventListener(Event.ENTER_FRAME,handleStateValidate,false);
         addEventListener(Event.ENTER_FRAME,handleStateValidate,false,1,true);
         m_invalidateState = value;
      }
      
      private function handleStateValidate(event:Event) : void
      {
         removeEventListener(Event.ENTER_FRAME,handleStateValidate,false);
         applyState(m_invalidateState);
      }
      
      private function getWaypointGPadNavCode() : String
      {
         if((InputManager.getInstance() as InputManager).isSwitchPlatform())
         {
            return (InputManager.getInstance() as InputManager).gamepadType == EInputDeviceType.IDT_Switch2_Mouser ? NavigationCode.GAMEPAD_R2 : NavigationCode.GAMEPAD_Y;
         }
         return NavigationCode.GAMEPAD_X;
      }
      
      private function getChangeObjectiveGPadNavCode() : String
      {
         if((InputManager.getInstance() as InputManager).isSwitchPlatform() && (InputManager.getInstance() as InputManager).gamepadType == EInputDeviceType.IDT_Switch2_Mouser)
         {
            return NavigationCode.GAMEPAD_RSTICK_HOLD;
         }
         return NavigationCode.GAMEPAD_R2;
      }
      
      private function applyState(stateName:String, changeMapLayer:Boolean = false) : void
      {
         if(stateName != m_currentState)
         {
            deactivateContext();
            m_currentState = stateName;
            invalidateControlPanels();
            m_blockNavigation = false;
            if(changeMapLayer)
            {
               UpdateLayers(LAYER_HUB);
            }
            if(IsLayer(LAYER_HUB))
            {
               if(m_action_Zoom < 0)
               {
                  m_action_Zoom = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_RSTICK_SCROLL,KeyCode.MOUSE_SCROLL,"panel_button_common_zoom");
               }
               if(m_action_PlaceMappin < 0)
               {
                  m_action_PlaceMappin = InputFeedbackManager.appendButton(this,getWaypointGPadNavCode(),KeyCode.RIGHT_MOUSE,"panel_map_open_waypoint_panel");
               }
               if(m_action_MappinPanel < 0)
               {
                  m_action_MappinPanel = InputFeedbackManager.appendButton(this,getWaypointGPadNavCode(),KeyCode.RIGHT_MOUSE,"panel_map_place_waypoint",true);
               }
               updateGotoPinButton();
               InputFeedbackManager.updateButtons(this);
            }
            if(IsLayer(LAYER_UNIVERSE))
            {
               mcUniverseMap.updateAreaSelection();
            }
         }
      }
      
      private function handleHubMapUpdated(event:Event) : void
      {
         updateGotoPinButton();
         InputFeedbackManager.updateButtons(this);
      }
      
      public function enableUserPinPanel(value:Boolean, stagePositionForUserPin:Point = null) : void
      {
         if(!value && IsLayer(LAYER_HUB))
         {
            mcHubMap.OnUserPinPanelClose();
         }
         if(m_userPinPanelShown != value)
         {
            if(value)
            {
               if(!mcVisibleArea.hitTestPoint(stagePositionForUserPin.x,stagePositionForUserPin.y))
               {
                  return;
               }
               userPinPanel.btnClose.x = -userPinPanel.btnClose.getViewWidth() / 2;
            }
            m_userPinPanelShown = value;
            userPinPanel.visible = m_userPinPanelShown;
            userPinPanel.enabled = m_userPinPanelShown;
            userPinPanel.focused = m_userPinPanelShown ? 1 : 0;
            userPinPanelBackground.visible = m_userPinPanelShown;
            if(value)
            {
               var centerPosX:* = stagePositionForUserPin.x;
               var centerPosY:int = stagePositionForUserPin.y;
               if(centerPosX - userPinPanel.width / 2 < mcVisibleArea.x - mcVisibleArea.width / 2)
               {
                  centerPosX = mcVisibleArea.x - mcVisibleArea.width / 2 + userPinPanel.width / 2;
               }
               else if(centerPosX + userPinPanel.width / 2 > mcVisibleArea.x + mcVisibleArea.width / 2)
               {
                  centerPosX = mcVisibleArea.x + mcVisibleArea.width / 2 - userPinPanel.width / 2;
               }
               if(m_isUsingMouse)
               {
                  var finalPosX:* = centerPosX;
                  var finalPosY:int = centerPosY;
               }
               else
               {
                  finalPosX = centerPosX;
                  finalPosY = centerPosY - 30;
               }
               userPinPanel.x = finalPosX;
               userPinPanel.y = finalPosY;
            }
         }
      }
      
      private function invalidateControlPanels() : void
      {
         m_blockNavigation = false;
         if(m_action_Zoom > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_Zoom);
            m_action_Zoom = -1;
         }
         if(m_action_PlaceMappin > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_PlaceMappin);
            m_action_PlaceMappin = -1;
         }
         if(m_action_MappinPanel > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_MappinPanel);
            m_action_MappinPanel = -1;
         }
         InputFeedbackManager.updateButtons(this);
         deactivateContext();
      }
      
      private function handleMapContext(event:MapContextEvent) : void
      {
         _pendingMapContext = event;
         removeEventListener(Event.ENTER_FRAME,pendingMapContextUpdate,false);
         addEventListener(Event.ENTER_FRAME,pendingMapContextUpdate,false,0,true);
      }
      
      private function pendingMapContextUpdate(event:Event) : void
      {
         removeEventListener(Event.ENTER_FRAME,pendingMapContextUpdate,false);
         if(_pendingMapContext)
         {
            if(!_pendingMapContext.active)
            {
               deactivateContext();
            }
            else
            {
               activateContext(_pendingMapContext);
            }
         }
      }
      
      private function deactivateContext() : void
      {
         tooltipInstance.HideTooltip();
         m_trackableMappinTag = 0;
         m_selectedPinData = null;
         cleanUpContextButtons();
         updateGotoPinButton();
         InputFeedbackManager.updateButtons(this);
      }
      
      private function cleanUpContextButtons() : void
      {
         if(m_action_QuestTrack > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_QuestTrack);
            m_action_QuestTrack = -1;
         }
         if(m_action_FastTravel > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_FastTravel);
            m_action_FastTravel = -1;
         }
         if(m_action_OpenRegion > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_OpenRegion);
            m_action_OpenRegion = -1;
         }
      }
      
      private function activateContext(event:MapContextEvent) : void
      {
         try
         {
            tooltipInstance.ShowTooltip(event.tooltipData,isArabicAligmentMode);
            tooltipInstance.y = TOOLTIP_POS - tooltipInstance.actualHeight;
            m_selectedPinData = event.mapppinData;
            cleanUpContextButtons();
            if(event.tooltipData && event.tooltipData.openRegion)
            {
               if(m_action_OpenRegion < 0)
               {
                  m_action_OpenRegion = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_A,KeyCode.E,"panel_button_map_open");
               }
            }
            else if(event.mapppinData.isFastTravel && mcHubMapQuestTracker.GetState() == "normal")
            {
               if(m_action_FastTravel < 0)
               {
                  m_action_FastTravel = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_A,KeyCode.E,"panel_button_map_fasttravel");
               }
            }
            else
            {
               m_trackableMappinTag = 0;
               if(m_action_QuestTrack > 0)
               {
                  InputFeedbackManager.removeButton(this,m_action_QuestTrack);
                  m_action_QuestTrack = -1;
               }
            }
            updateGotoPinButton();
            InputFeedbackManager.updateButtons(this);
         }
         catch(er:Error)
         {
            updateGotoPinButton();
            InputFeedbackManager.updateButtons(this);
         }
      }
      
      private function updateGotoPinButton() : void
      {
         var isSwitch2Mouser:Boolean = (InputManager.getInstance() as InputManager).gamepadType == EInputDeviceType.IDT_Switch2_Mouser;
         if(IsLayer(LAYER_HUB) && MapMenu.IsUsingMouse() && !isSwitch2Mouser)
         {
            return;
         }
         ShowGotoPlayerButton(false);
         ShowGotoQuestButton(false);
         if(!IsLayer(LAYER_HUB))
         {
            return;
         }
         mcHubMap.UpdateGotoButton(true);
      }
      
      private function ShowGotoPlayerButton(show:Boolean) : void
      {
         if(show && m_action_GotoPlayer < 0)
         {
            m_action_GotoPlayer = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_LSTICK_HOLD,KeyCode.TAB,"panel_map_goto_player_pin");
         }
         else if(!show && m_action_GotoPlayer > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_GotoPlayer);
            m_action_GotoPlayer = -1;
         }
      }
      
      private function ShowGotoQuestButton(show:Boolean) : void
      {
         if(show && m_action_GotoQuest < 0)
         {
            m_action_GotoQuest = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_LSTICK_HOLD,KeyCode.TAB,"panel_map_goto_quest_pin");
         }
         else if(!show && m_action_GotoQuest > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_GotoQuest);
            m_action_GotoQuest = -1;
         }
      }
      
      private function IsLayer(layer:int) : Boolean
      {
         return m_currentLayer == layer;
      }
      
      private function GetCurrentMapLayer() : BaseMap
      {
         switch(m_currentLayer)
         {
            case LAYER_UNIVERSE:
               return mcUniverseMap;
            case LAYER_HUB:
               return mcHubMap;
            case LAYER_INTERIOR:
               return mcInteriorMap;
            default:
               return null;
         }
      }
      
      private function UpdateLayers(layer:int, force:Boolean = false) : void
      {
         if(layer < LAYER_UNIVERSE || layer > LAYER_INTERIOR)
         {
            throw new Error("Minimap Wrong layer FFS! (" + layer + ")");
         }
         if(m_currentLayer == layer)
         {
            return;
         }
         deactivateContext();
         m_currentLayer = layer;
         mcUniverseMap.Enable(m_currentLayer == LAYER_UNIVERSE,force);
         mcHubMap.Enable(m_currentLayer == LAYER_HUB,force);
         mcInteriorMap.Enable(m_currentLayer == LAYER_INTERIOR,force);
         mcQTButtons.visible = IsLayer(LAYER_HUB);
         (PinPointersManager.getInstance() as PinPointersManager).disabled = m_currentLayer != LAYER_HUB;
      }
      
      override public function handleInput(event:InputEvent) : void
      {
         CommonUtils.fixupKeyCode(event.details);
         if(wpHandleInput(event))
         {
            return;
         }
         if(m_userPinPanelShown)
         {
            userPinPanel.handleInput(event);
            event.handled = true;
            event.stopImmediatePropagation();
            return;
         }
         if(event.handled)
         {
            return;
         }
         var details:InputDetails = event.details;
         CommonUtils.fixupKeyCode(details);
         if(event.handled || m_blockNavigation)
         {
            return;
         }
         if(mcHubMapPinPanel.visible)
         {
            mcHubMapPinPanel.handleInput(event);
         }
         if(mcHubMapQuestTracker.visible)
         {
            mcHubMapQuestTracker.handleInput(event);
         }
         var keyDown:Boolean = details.value == InputValue.KEY_DOWN;
         var keyUp:Boolean = details.value == InputValue.KEY_UP;
         var keyPress:Boolean = details.value == InputValue.KEY_DOWN || details.value == InputValue.KEY_HOLD;
         var isSwitchPlatform:Boolean = (InputManager.getInstance() as InputManager).isSwitchPlatform();
         var isSwitch2Mouser:Boolean = (InputManager.getInstance() as InputManager).gamepadType == EInputDeviceType.IDT_Switch2_Mouser;
         var hubState:* = mcHubMapQuestTracker.GetState();
         switch(details.code)
         {
            case KeyCode.SPACE:
               if(keyDown)
               {
                  if(IsLayer(LAYER_UNIVERSE))
                  {
                     if(mcUniverseMap.CanProcessInput())
                     {
                        switchMap(true);
                     }
                  }
                  else if(IsLayer(LAYER_HUB))
                  {
                     if(mcHubMap.CanProcessInput())
                     {
                        switchMap();
                        dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["normal"]));
                     }
                  }
               }
               break;
            case KeyCode.E:
            case KeyCode.ENTER:
            case KeyCode.PAD_A_CROSS:
               if(IsLayer(LAYER_UNIVERSE) && keyDown)
               {
                  if(mcUniverseMap.CanProcessInput())
                  {
                     switchMap();
                  }
               }
               else if(IsLayer(LAYER_HUB))
               {
                  if(hubState == "normal" && keyDown)
                  {
                     if(mcHubMap.CanProcessInput() && m_trackableMappinTag)
                     {
                        dispatchEvent(new GameEvent(GameEvent.CALL,"OnTrackQuest",[m_trackableMappinTag]));
                     }
                  }
                  else if(hubState == "quest" && keyUp)
                  {
                     mcHubMapQuestTracker.setTrackCurrentQuest();
                  }
                  else if(hubState == "objective" && keyUp)
                  {
                     mcHubMapQuestTracker.setTrackCurrentObjective();
                  }
               }
               break;
            case KeyCode.ESCAPE:
            case KeyCode.PAD_B_CIRCLE:
               if((hubState == "normal" || IsLayer(LAYER_UNIVERSE)) && keyUp)
               {
                  hideAnimation();
               }
               else if(keyUp)
               {
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["normal"]));
               }
               break;
            case KeyCode.H:
               if(hubState != "normal")
               {
                  mcHubMapQuestTracker.OpenQuestInJournal();
               }
               break;
            case KeyCode.PAD_Y_TRIANGLE:
            case KeyCode.PAD_X_SQUARE:
               if(keyDown && (isSwitchPlatform && details.code == KeyCode.PAD_X_SQUARE || !isSwitchPlatform && details.code == KeyCode.PAD_Y_TRIANGLE))
               {
                  if(IsLayer(LAYER_UNIVERSE))
                  {
                     if(mcUniverseMap.CanProcessInput())
                     {
                        switchMap(true);
                     }
                  }
                  else if(IsLayer(LAYER_HUB))
                  {
                     if(mcHubMap.CanProcessInput())
                     {
                        dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["normal"]));
                        switchMap();
                     }
                  }
               }
               else if(keyDown && (isSwitchPlatform && details.code == KeyCode.PAD_Y_TRIANGLE || !isSwitchPlatform && details.code == KeyCode.PAD_X_SQUARE))
               {
                  if(hubState != "normal")
                  {
                     mcHubMapQuestTracker.OpenQuestInJournal();
                  }
               }
               break;
            case KeyCode.PAD_RIGHT_STICK_UP:
               if(IsLayer(LAYER_UNIVERSE) && keyDown)
               {
                  if(mcUniverseMap.CanProcessInput())
                  {
                     switchMap();
                  }
               }
               break;
            case KeyCode.G:
            case KeyCode.PAD_RIGHT_TRIGGER:
            case KeyCode.PAD_RIGHT_STICK_DOWN:
               if(IsLayer(LAYER_HUB) && keyDown && hubState == "normal" && (details.code == KeyCode.G || isSwitch2Mouser && details.code == KeyCode.PAD_RIGHT_STICK_DOWN || !isSwitch2Mouser && details.code == KeyCode.PAD_RIGHT_TRIGGER))
               {
                  dispatchEvent(new GameEvent(GameEvent.CALL,"OnCycleObjectivesDefault"));
               }
               break;
            case KeyCode.F:
            case KeyCode.PAD_LEFT_TRIGGER:
               if(IsLayer(LAYER_HUB) && keyDown)
               {
                  if(hubState == "normal")
                  {
                     dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["quest"]));
                  }
                  else
                  {
                     dispatchEvent(new GameEvent(GameEvent.CALL,"OnRequestQuestTrackerState",["normal"]));
                  }
               }
         }
         for each(var handler:UIComponent in _inputHandlers)
         {
            if(event.handled)
            {
               event.stopImmediatePropagation();
               return;
            }
            if(handler.enabled)
            {
               handler.handleInput(event);
            }
         }
      }
      
      override public function handleDebugInput(event:InputEvent) : void
      {
         if(event.handled)
         {
            return;
         }
         if(!mcHubMap.CanProcessInput())
         {
            return;
         }
         var details:InputDetails = event.details;
         switch(details.code)
         {
            case KeyCode.NUMPAD_4:
               if(details.value == InputValue.KEY_UP && IsLayer(LAYER_HUB))
               {
                  if(m_selectedPinData)
                  {
                     dispatchEvent(new GameEvent(GameEvent.CALL,"OnDebugTeleportToHighlightedMappin",[m_selectedPinData.posX,m_selectedPinData.posY]));
                     event.handled = true;
                  }
               }
               return;
            default:
               return;
         }
      }
      
      override protected function handleInputNavigate(event:InputEvent) : void
      {
         if(m_loadingState)
         {
            event.handled = true;
            event.stopImmediatePropagation();
            return;
         }
         super.handleInputNavigate(event);
      }
      
      protected function switchMap(goToLastHub:Boolean = false, useExternalPoint:Boolean = false, point:Point = null) : void
      {
         if(IsLayer(LAYER_HUB))
         {
            showGotoWorldHint(false);
            UpdateLayers(LAYER_UNIVERSE);
            mcUniverseMap.centerCurrentArea(false);
            trace("Minimap @@@@@ switchMap");
            forceMouseMove();
            mcUniverseMap.updateAreaSelection(true);
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnSwitchToWorldMap"));
            dispatchEvent(new GameEvent(GameEvent.CALL,"OnPlaySoundEvent",["gui_global_panel_close"]));
            if(m_action_Zoom > 0)
            {
               InputFeedbackManager.removeButton(this,m_action_Zoom);
               m_action_Zoom = -1;
            }
            if(m_action_NavigateFilters > 0)
            {
               InputFeedbackManager.removeButton(this,m_action_NavigateFilters);
               m_action_NavigateFilters = -1;
            }
            if(m_action_PlaceMappin > 0)
            {
               InputFeedbackManager.removeButton(this,m_action_PlaceMappin);
               m_action_PlaceMappin = -1;
            }
            if(m_action_MappinPanel > 0)
            {
               InputFeedbackManager.removeButton(this,m_action_MappinPanel);
               m_action_MappinPanel = -1;
            }
            if(m_action_Back > 0)
            {
               InputFeedbackManager.removeButton(this,m_action_Back);
               m_action_Back = -1;
            }
         }
         else
         {
            var canGoToHubMap:Boolean = goToLastHub ? mcUniverseMap.GoToHubMap(_lastVisitedHub) : mcUniverseMap.GoToSelectedHubMap(useExternalPoint,point);
            if(canGoToHubMap)
            {
               UpdateLayers(LAYER_HUB);
               DoHubMapButtonSetup();
               InputFeedbackManager.updateButtons(this);
            }
         }
         InputFeedbackManager.updateButtons(this);
         updateGotoPinButton();
         updateKeyboardButtons();
      }
      
      private function DoHubMapButtonSetup() : void
      {
         if(m_action_Zoom > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_Zoom);
            m_action_Zoom = -1;
         }
         if(m_action_NavigateFilters > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_NavigateFilters);
            m_action_NavigateFilters = -1;
         }
         if(m_action_PlaceMappin > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_PlaceMappin);
            m_action_PlaceMappin = -1;
         }
         if(m_action_MappinPanel > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_MappinPanel);
            m_action_MappinPanel = -1;
         }
         if(m_action_Back > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_Back);
            m_action_Back = -1;
         }
         InputFeedbackManager.updateButtons(this);
         var hubState:* = mcHubMapQuestTracker.GetState();
         if(m_action_Zoom < 0 && IsLayer(LAYER_HUB))
         {
            m_action_Zoom = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_RSTICK_SCROLL,1002,"panel_button_common_zoom");
         }
         if(m_action_NavigateFilters < 0 && hubState == "normal" && IsLayer(LAYER_HUB))
         {
            m_action_NavigateFilters = InputFeedbackManager.appendButton(this,NavigationCode.GAMEPAD_DPAD_ALL,-1,"panel_map_navigate_filters");
         }
         if(m_action_PlaceMappin < 0 && hubState == "normal" && IsLayer(LAYER_HUB))
         {
            m_action_PlaceMappin = InputFeedbackManager.appendButton(this,getWaypointGPadNavCode(),KeyCode.RIGHT_MOUSE,"panel_map_open_waypoint_panel");
         }
         if(m_action_MappinPanel < 0 && hubState == "normal" && IsLayer(LAYER_HUB))
         {
            m_action_MappinPanel = InputFeedbackManager.appendButton(this,getWaypointGPadNavCode(),KeyCode.RIGHT_MOUSE,"panel_map_place_waypoint",true);
         }
         if(m_action_Back < 0 && hubState != "normal")
         {
            m_action_Back = InputFeedbackManager.appendButton(this,"",KeyCode.ESCAPE,"panel_mainmenu_back");
         }
         InputFeedbackManager.updateButtons(this);
      }
      
      private function panMap(x:Number, y:Number) : void
      {
         if(IsLayer(LAYER_UNIVERSE))
         {
            if(mcUniverseMap.CanProcessInput())
            {
               mcUniverseMap.ScrollMap(x,y);
            }
         }
         else if(IsLayer(LAYER_HUB))
         {
            if(mcHubMap.CanProcessInput())
            {
               mcHubMap.scrollMap(x,y);
            }
         }
      }
      
      private function onMouseClick(event:MouseEvent) : void
      {
         if(m_blockNavigation)
         {
            return;
         }
         var eventEx:MouseEventEx = event as MouseEventEx;
         if(eventEx && eventEx.buttonIdx == MouseEventEx.LEFT_BUTTON)
         {
            if(IsLayer(LAYER_UNIVERSE))
            {
               if(mcUniverseMap.CanProcessInput())
               {
                  switchMap();
               }
            }
         }
      }
      
      private function onMouseDoubleClick(event:MouseEvent) : void
      {
         if(m_blockNavigation)
         {
            return;
         }
         var eventEx:MouseEventEx = event as MouseEventEx;
         if(eventEx && eventEx.buttonIdx == MouseEventEx.LEFT_BUTTON)
         {
            if(IsLayer(LAYER_HUB))
            {
               if(mcHubMap.CanProcessInput())
               {
                  mcHubMap.OnMouseDoubleDown(eventEx.buttonIdx,new Point(event.stageX,event.stageY));
               }
            }
         }
      }
      
      private function onMouseDown(event:MouseEvent) : void
      {
         mcWorldMapButton.btnWorldMap.mouseEnabled = false;
         mcWorldMapButton.btnWorldMap.mouseChildren = false;
         updateMouseCoords(event.stageX,event.stageY,event.localX,event.localY);
         if(m_blockNavigation)
         {
            return;
         }
         var eventEx:MouseEventEx = event as MouseEventEx;
         if(eventEx)
         {
            if(eventEx.buttonIdx == MouseEventEx.LEFT_BUTTON)
            {
               m_isLMBDown = true;
               m_lastLMBPos.x = event.stageX;
               m_lastLMBPos.y = event.stageY;
               mcHubMapQuestTracker.enableMouse(false);
               mcHubMapPinPanel.enableMouse(false);
               mcWorldMapButton.mouseEnabled = false;
               mcWorldMapButton.mouseChildren = false;
            }
            else if(eventEx.buttonIdx == MouseEventEx.MIDDLE_BUTTON)
            {
               if(IsLayer(LAYER_HUB))
               {
                  if(mcHubMap.CanProcessInput())
                  {
                     switchMap();
                     return;
                  }
               }
               else if(IsLayer(LAYER_UNIVERSE))
               {
                  if(mcUniverseMap.CanProcessInput())
                  {
                     switchMap(true);
                     return;
                  }
               }
            }
         }
         if(IsLayer(LAYER_HUB))
         {
            mcHubMap.OnMouseDown(eventEx.buttonIdx,m_currGlobalMousePos);
         }
      }
      
      private function onMouseUp(event:MouseEvent) : void
      {
         mcWorldMapButton.btnWorldMap.mouseEnabled = true;
         mcWorldMapButton.btnWorldMap.mouseChildren = true;
         updateMouseCoords(event.stageX,event.stageY,event.localX,event.localY);
         if(m_blockNavigation)
         {
            return;
         }
         var eventEx:MouseEventEx = event as MouseEventEx;
         if(eventEx && eventEx.buttonIdx == MouseEventEx.LEFT_BUTTON)
         {
            m_isLMBDown = false;
            mcHubMapQuestTracker.enableMouse(true);
            mcHubMapPinPanel.enableMouse(true);
            mcWorldMapButton.mouseEnabled = true;
            mcWorldMapButton.mouseChildren = true;
         }
         if(IsLayer(LAYER_HUB))
         {
            mcHubMap.OnMouseUp(eventEx.buttonIdx,m_currGlobalMousePos);
         }
      }
      
      private function onMouseMove(event:MouseEvent) : void
      {
         updateMouseCoords(event.stageX,event.stageY,event.localX,event.localY);
         if(IsLayer(LAYER_UNIVERSE))
         {
            mcUniverseMap.OnMouseMove(m_currGlobalMousePos);
         }
         else if(IsLayer(LAYER_HUB))
         {
            mcHubMap.OnMouseMove(m_currGlobalMousePos);
            if(mcHubMapPinPanel.visible)
            {
               mcHubMapPinPanel.OnMouseMoveFromParent(m_currGlobalMousePos);
               mcHubMapQuestTracker.OnMouseMoveFromParent(m_currGlobalMousePos);
            }
         }
         if(m_blockNavigation)
         {
            return;
         }
         if(m_isLMBDown)
         {
            var deltaX:* = event.stageX - m_lastLMBPos.x;
            var deltaY:* = event.stageY - m_lastLMBPos.y;
            m_lastLMBPos.x = event.stageX;
            m_lastLMBPos.y = event.stageY;
            panMap(deltaX,deltaY);
         }
      }
      
      private function onMouseWheel(event:MouseEvent) : void
      {
         if(m_blockNavigation)
         {
            return;
         }
         var currentMapLayer:BaseMap = GetCurrentMapLayer();
         if(currentMapLayer)
         {
            var zoomIn:Boolean = event.delta > 0;
            currentMapLayer.Zoom(zoomIn);
         }
      }
      
      private function onGestureZoom(event:TransformGestureEvent) : void
      {
         var currentMapLayer:BaseMap = GetCurrentMapLayer();
         if(currentMapLayer)
         {
            currentMapLayer.ZoomByFactor(event.scaleX);
         }
      }
      
      private function onGesturePan(event:TransformGestureEvent) : void
      {
         var handled:Boolean = false;
         if(IsLayer(LAYER_HUB))
         {
            handled = mcHubMap.onGesturePan(event);
         }
         if(!handled)
         {
            panMap(event.offsetX,event.offsetY);
         }
      }
      
      private function onGestureTap(event:GestureEvent) : void
      {
         if(m_blockNavigation)
         {
            return;
         }
         if(!mcVisibleArea.hitTestPoint(event.stageX,event.stageY))
         {
            return;
         }
         if(IsLayer(LAYER_UNIVERSE))
         {
            if(mcUniverseMap.CanProcessInput())
            {
               var cursorPos:Point = new Point();
               cursorPos.x = event.stageX;
               cursorPos.y = event.stageY;
               var sameArea:Boolean = mcUniverseMap.updateAreaSelection(false,true,cursorPos);
               if(sameArea)
               {
                  switchMap(false,true,cursorPos);
               }
               else
               {
                  mcUniverseMap.centerCurrentArea();
               }
            }
         }
         else if(IsLayer(LAYER_HUB) && !m_userPinPanelShown)
         {
            if(mcHubMap.CanProcessInput())
            {
               mcHubMap.onGestureTap(event);
            }
         }
      }
      
      private function onGesturePress(event:GestureEvent) : void
      {
         if(IsLayer(LAYER_HUB) && mcHubMap.CanProcessInput() && event.phase == "begin")
         {
            mcHubMap.onGesturePress(event);
         }
      }
      
      private function onGestureDoubleTap(event:GestureEvent) : void
      {
         if(IsLayer(LAYER_HUB) && mcHubMap.CanProcessInput())
         {
            mcHubMap.onDoubleTapGesture(event);
         }
      }
      
      private function onUserPinBackgroundClickOrTouch(event:Event) : void
      {
         enableUserPinPanel(false);
      }
      
      private function onUserPinBackgroundMouseMove(event:MouseEvent) : void
      {
         updateMouseCoords(event.stageX,event.stageY,event.localX,event.localY);
      }
      
      private function updateMouseCoords(stageX:Number, stageY:Number, localX:Number, localY:Number) : void
      {
         m_currGlobalMousePos.x = stageX;
         m_currGlobalMousePos.y = stageY;
         m_currLocalMousePos.x = localX;
         m_currLocalMousePos.y = localY;
      }
      
      private function forceMouseMove() : void
      {
         if(m_isUsingMouse)
         {
            mcUniverseMap.OnMouseMove(m_currGlobalMousePos);
         }
      }
      
      override protected function get menuName() : String
      {
         return "MapMenu";
      }
      
      override protected function closeMenu() : void
      {
         dfDispose();
         ptDispose();
         trdClose();
         trpClose();
         wpClose();
         wjDestroy();
         removeEventListener(Event.ENTER_FRAME,wpUpdatePlacement);
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnCloseMenu"));
      }
      
      public function clearCategoryPanel() : void
      {
         mcHubMapPinPanel.clearCategoryPanel();
      }
      
      public function initializeCategoryPanel() : void
      {
         mcHubMapPinPanel.initializeCategoryPanel();
         dispatchEvent(new GameEvent(GameEvent.CALL,"OnSetInitialFilters"));
      }
      
      public function updateCategoryPanel() : void
      {
         mcHubMapPinPanel.updateCategoryPanel();
      }
      
      public function enableCategoryPanel(value:Boolean) : void
      {
         mcHubMapPinPanel.x = value ? 146 : -300;
         mcHubMapPinPanel.alpha = value ? 1 : 0;
         mcHubMapPinPanel.visible = value;
      }
      
      public function enableQuestTracker(value:Boolean) : void
      {
         if(value)
         {
            if(!mcHubMapQuestTracker.canBeShown())
            {
               return;
            }
         }
         mcHubMapQuestTracker.visible = value;
      }
      
      public function addPinToCategoryPanel(pinData:StaticMapPinData) : void
      {
         mcHubMapPinPanel.addPinInstance(pinData);
      }
      
      public function removePinFromCategoryPanel(id:uint) : void
      {
         mcHubMapPinPanel.removePinInstance(id);
         updateCategoryPanel();
      }
      
      public function centerOnWorldPosition(worldPos:Point, animate:Boolean = false) : void
      {
         mcHubMap.centerOnWorldPosition(worldPos,animate);
      }
      
      public function showPinsFromCategory(pins:Array, showUserPins:Boolean, showFastTravelPins:Boolean, showQuestPins:Boolean, disabledPins:Dictionary, onStart:Boolean) : void
      {
         mcHubMap.showPinsFromCategory(pins,showUserPins,showFastTravelPins,showQuestPins,disabledPins,onStart);
      }
      
      public function isAnimationRunning() : Boolean
      {
         return mcHubMap.isAnimationRunning();
      }
      
      protected function debugData() : void
      {
      }
      
      public function __UpdateDebugInfo() : void
      {
         if(tfDebugInfo)
         {
            var info:String = "Current LOD: " + m_debugInfo._currentLod + " (" + m_debugInfo._minLod + ", " + m_debugInfo._maxLod + ")" + "<BR>Zoom: " + m_debugInfo._zoom.toFixed(2) + "<BR>Visible tiles: " + m_debugInfo._visibleTiles + "<BR>Scroll posX: " + m_debugInfo._scrollX.toFixed(2) + "<BR>Scroll posY: " + m_debugInfo._scrollY.toFixed(2) + "<BR>Center: " + m_debugInfo._pointedTileX + " " + m_debugInfo._pointedTileY + "<BR>Min tile: " + m_debugInfo._pointedMinTileX + " " + m_debugInfo._pointedMinTileY + "<BR>Max tile: " + m_debugInfo._pointedMaxTileX + " " + m_debugInfo._pointedMaxTileY + "<BR>";
            var zoomBoundaries:Vector.<ZoomBoundary> = mcHubMap.GetZoomBoundaries();
            if(zoomBoundaries)
            {
               var i:* = 0;
               while(i < zoomBoundaries.length)
               {
                  if(zoomBoundaries[i].IsValid())
                  {
                     info += "<BR>LOD" + (i + 1) + " - (" + zoomBoundaries[i]._min.toFixed(2) + ", " + zoomBoundaries[i]._max.toFixed(2) + ")";
                  }
                  i++;
               }
            }
            info += "<BR>";
            var lod:* = m_debugInfo._minLod;
            while(lod <= m_debugInfo._maxLod)
            {
               if(lod == 1)
               {
                  info += lod + ": " + m_debugInfo._lod1Visible + " " + m_debugInfo._lod1Invisible + "<BR>";
               }
               if(lod == 2)
               {
                  info += lod + ": " + m_debugInfo._lod2Visible + " " + m_debugInfo._lod2Invisible + "<BR>";
               }
               if(lod == 3)
               {
                  info += lod + ": " + m_debugInfo._lod3Visible + " " + m_debugInfo._lod3Invisible + "<BR>";
               }
               if(lod == 4)
               {
                  info += lod + ": " + m_debugInfo._lod4Visible + " " + m_debugInfo._lod4Invisible + "<BR>";
               }
               lod++;
            }
            tfDebugInfo.htmlText = info;
         }
      }
      
      protected function handleCustomHubs(value:Object) : void
      {
         this.mcUniverseMap.mcUniverseMapContainer.addCustomHubs(value as Array);
      }
      
      public function SetHubMapPinPanelVisibleWithAnim(vis:Boolean) : void
      {
         GTweener.removeTweens(mcHubMapPinPanel);
         if(vis)
         {
            mcHubMapPinPanel.visible = true;
            GTweener.to(mcHubMapPinPanel,ANIM_TIME,{
               "alpha":1,
               "x":146
            },{"ease":LinearEase.easeOut});
         }
         else
         {
            GTweener.to(mcHubMapPinPanel,ANIM_TIME,{
               "alpha":0,
               "x":-300
            },{
               "ease":LinearEase.easeIn,
               "onComplete":OnetHubMapPinPanelVisibleComplete
            });
         }
      }
      
      public function OnetHubMapPinPanelVisibleComplete() : void
      {
         if(mcHubMapPinPanel.alpha == 0)
         {
            mcHubMapPinPanel.visible = false;
         }
      }
      
      public function setQuestTrackerState(state:String) : void
      {
         mcHubMapQuestTracker.SetState(state);
         mcHubMapPinPanel._inputEnabled = state == "normal";
         mcHubMap.m_questTrackerInNormalState = state == "normal";
         SetHubMapPinPanelVisibleWithAnim(state == "normal" && IsLayer(LAYER_HUB));
         if(m_action_FastTravel > 0)
         {
            InputFeedbackManager.removeButton(this,m_action_FastTravel);
            m_action_FastTravel = -1;
         }
         if(state != "normal")
         {
            ShowGotoPlayerButton(false);
            ShowGotoQuestButton(false);
         }
         else
         {
            mcHubMap.UpdateGotoButton(true);
            mcHubMap.disableAltHighlights();
         }
         DoHubMapButtonSetup();
      }
      
      public function tryShowingAPinFromList(data:Object) : *
      {
         var array:Array;
         var pinArray:Vector.<Object>;
         var i:int;
         var tag:uint;
         var pin:Object;
         if(data && data.hasOwnProperty("travelerDetailRequestId") && !wjOwnFocusCurrent(data))
         {
            wjReceipt("focus_rejected","stale_or_invalid",-1,wjInteger(data.travelerDetailRequestId,1) ? int(data.travelerDetailRequestId) : 0);
            return;
         }
         mcHubMap.disableAltHighlights();
         array = data.array;
         pinArray = new Vector.<Object>();
         i = 0;
         while(i < array.length)
         {
            tag = uint(array[i]);
            pin = mcHubMap.getPinPositionByTag(tag);
            mcHubMap.setAltHighlightsByTag(tag);
            if(pin.success)
            {
               pinArray.push(pin);
            }
            i++;
         }
         pinArray.sort(function(a:Object, b:Object):*
         {
            var axDelta:Number = a.x - mcHubMap.m_playerWorldPosX;
            var ayDelta:Number = a.y - mcHubMap.m_playerWorldPosX;
            var aDist:Number = axDelta * axDelta + ayDelta * ayDelta;
            var bxDelta:Number = b.x - mcHubMap.m_playerWorldPosX;
            var byDelta:Number = b.y - mcHubMap.m_playerWorldPosX;
            var bDist:Number = bxDelta * bxDelta + byDelta * byDelta;
            return aDist - bDist;
         });
         if(pinArray.length > 0)
         {
            centerOnWorldPosition(new Point(pinArray[0].x,pinArray[0].y),true);
            mcHubMap.showOnlyTooltipByPosition(pinArray[0].x,pinArray[0].y);
         }
         else if(data.hasOwnProperty("fallbackData"))
         {
            mcHubMap.showOnlyTooltipByData(data.fallbackData);
         }
         else
         {
            mcHubMap.hideOnlyTooltip();
         }
         wpFocusResult(data,pinArray.length > 0);
         wjFocusResult(data,pinArray.length > 0);
      }
   }
}

import red.game.witcher3.menus.worldmap.MapMenu;

class MapDebugInfo
{
   
   public var __mapMenu:MapMenu;
   
   public var _currentLod:int = -1;
   
   public var _minLod:int = -1;
   
   public var _maxLod:int = -1;
   
   public var _zoom:Number;
   
   public var _visibleTiles:int = 0;
   
   public var _scrollX:Number;
   
   public var _scrollY:Number;
   
   public var _pointedTileX:int = -1;
   
   public var _pointedTileY:int = -1;
   
   public var _pointedMinTileX:int = -1;
   
   public var _pointedMinTileY:int = -1;
   
   public var _pointedMaxTileX:int = -1;
   
   public var _pointedMaxTileY:int = -1;
   
   public var _lod1Visible:int = 0;
   
   public var _lod1Invisible:int = 0;
   
   public var _lod2Visible:int = 0;
   
   public var _lod2Invisible:int = 0;
   
   public var _lod3Visible:int = 0;
   
   public var _lod3Invisible:int = 0;
   
   public var _lod4Visible:int = 0;
   
   public var _lod4Invisible:int = 0;
   
   public function MapDebugInfo()
   {
      super();
   }
   
   public function __DebugInfo_SetCurrentLod(lod:int) : void
   {
      _currentLod = lod;
      __mapMenu.__UpdateDebugInfo();
   }
   
   public function __DebugInfo_SetMinMaxLod(minLod:int, maxLod:int) : void
   {
      _minLod = minLod;
      _maxLod = maxLod;
      __mapMenu.__UpdateDebugInfo();
   }
   
   public function __DebugInfo_SetZoom(zoom:Number) : void
   {
      _zoom = zoom;
      __mapMenu.__UpdateDebugInfo();
   }
   
   public function __DebugInfo_SetScroll(sx:Number, sy:Number) : void
   {
      _scrollX = -sx;
      _scrollY = -sy;
      __mapMenu.__UpdateDebugInfo();
   }
   
   public function __DebugInfo_SetPointedTile(ptx:int, pty:int) : void
   {
      _pointedTileX = ptx;
      _pointedTileY = pty;
      __mapMenu.__UpdateDebugInfo();
   }
   
   public function __DebugInfo_SetVisibleAndPointedTiles(tiles:int, mintx:int, minty:int, maxtx:int, maxty:int) : void
   {
      _visibleTiles = tiles;
      _pointedMinTileX = mintx;
      _pointedMinTileY = minty;
      _pointedMaxTileX = maxtx;
      _pointedMaxTileY = maxty;
      __mapMenu.__UpdateDebugInfo();
   }
   
   public function __DebugInfo_SetTileStats(lod:int, tilesVisible:int, tilesInvisible:int) : void
   {
      if(lod == 1)
      {
         _lod1Visible = tilesVisible;
         _lod1Invisible = tilesInvisible;
      }
      else if(lod == 2)
      {
         _lod2Visible = tilesVisible;
         _lod2Invisible = tilesInvisible;
      }
      else if(lod == 3)
      {
         _lod3Visible = tilesVisible;
         _lod3Invisible = tilesInvisible;
      }
      else if(lod == 4)
      {
         _lod4Visible = tilesVisible;
         _lod4Invisible = tilesInvisible;
      }
   }
}

Extensions.enabled = true;
Extensions.noInvisibleAdvance = true;

