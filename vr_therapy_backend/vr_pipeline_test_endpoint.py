"""
VR Pipeline Test Endpoint with Real-Time WebSocket Logging - FIXED VERSION
============================================================================

CRITICAL FIX: WebSocket 403 error resolved by ensuring websocket.accept() 
is called immediately without any prior checks or operations.

Changes made:
1. websocket.accept() is now the ABSOLUTE FIRST operation
2. All validation happens AFTER connection is accepted
3. Proper error messages sent over WebSocket instead of rejecting connection
4. Better connection lifecycle management
"""

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import asyncio
import json
import uuid
import logging

# Import services and utilities
from auth_utils import get_current_admin
from database import db_manager
from services import (
    whisper_service, mistral_service, deepseek_service,
    bert_tagger_service, t5_analyzer_service, cnn_scoring_service
)

logger = logging.getLogger(__name__)

# Create router
pipeline_test_router = APIRouter(
    prefix="/api/v1/test",
    tags=["Pipeline Testing"]
)


# ============================================================================
# ENUMS & MODELS
# ============================================================================

class TestStep(str, Enum):
    """Test pipeline steps"""
    HEALTH_CHECK = "health_check"
    USER_LOGIN = "user_login"
    CONVERSATION = "conversation"
    BERT_TAGGING = "bert_tagging"
    T5_ANALYSIS = "t5_analysis"
    SIMULATION_SELECTION = "simulation_selection"
    SIMULATION_CONFIRMATION = "simulation_confirmation"
    QUESTIONNAIRE = "questionnaire"
    FINAL_REPORT = "final_report"


class LogLevel(str, Enum):
    """Log levels"""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    STEP = "step"


class TestStatus(str, Enum):
    """Test status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================================
# WEBSOCKET CONNECTION MANAGER
# ============================================================================

class PipelineTestConnectionManager:
    """Manages WebSocket connections for pipeline tests"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, test_id: str, websocket: WebSocket):
        """Accept and store WebSocket connection"""
        await websocket.accept()
        self.active_connections[test_id] = websocket
        logger.info(f"WebSocket connected for test: {test_id}")
    
    def disconnect(self, test_id: str):
        """Remove WebSocket connection"""
        if test_id in self.active_connections:
            del self.active_connections[test_id]
            logger.info(f"WebSocket disconnected for test: {test_id}")
    
    async def send_log(self, test_id: str, log_data: Dict[str, Any]):
        """Send log message to WebSocket client"""
        if test_id in self.active_connections:
            try:
                await self.active_connections[test_id].send_json(log_data)
            except Exception as e:
                logger.error(f"Failed to send log to {test_id}: {e}")
                self.disconnect(test_id)


# Initialize manager
ws_manager = PipelineTestConnectionManager()


# ============================================================================
# TEST RUNNER CLASS
# ============================================================================

class VRPipelineTestRunner:
    """Runs complete VR pipeline test with real-time logging"""
    
    # Test conversation data
    CONVERSATION = [
        {
            "user": "Hi, I've been feeling really anxious lately. I can't seem to calm down.",
        },
        {
            "user": "It's mainly about work. My boss keeps giving me impossible deadlines and I feel overwhelmed.",
        }
    ]
    
    # Post-questionnaire answers (high score)
    QUESTIONNAIRE_ANSWERS = [
        "I feel much more relaxed and calm after this session. The conversation really helped me understand my situation better.",
        "I feel healthier mentally. The session gave me clarity and I feel less burdened.",
        "Yes, definitely! I feel like I can think more clearly now and my anxiety has reduced significantly.",
        "I feel much more confident in handling my work stress now. I have some strategies to try.",
        "I feel hopeful and relieved. The session was very comforting.",
        "Everything met my expectations. I'm very satisfied with the experience."
    ]
    
    def __init__(self, test_id: str):
        self.test_id = test_id
        self.session_id: Optional[str] = None
        self.user_id: Optional[str] = None
        self.user_name: Optional[str] = None
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.status = TestStatus.PENDING
        self.current_step: Optional[TestStep] = None
        self.results = {
            "test_id": test_id,
            "steps_completed": [],
            "steps_failed": [],
            "total_duration": None,
            "session_id": None,
            "report_id": None
        }
    
    async def log(self, level: LogLevel, message: str, data: Optional[Dict] = None):
        """Send log message via WebSocket"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level.value,
            "message": message,
            "step": self.current_step.value if self.current_step else None,
            "data": data or {}
        }
        await ws_manager.send_log(self.test_id, log_data)
    
    async def log_step(self, step: TestStep, title: str):
        """Log step header"""
        self.current_step = step
        await self.log(LogLevel.STEP, title, {
            "step": step.value,
            "step_number": list(TestStep).index(step) + 1,
            "total_steps": len(TestStep)
        })
    
    async def log_success(self, message: str, data: Optional[Dict] = None):
        """Log success message"""
        await self.log(LogLevel.SUCCESS, message, data)
    
    async def log_error(self, message: str, data: Optional[Dict] = None):
        """Log error message"""
        await self.log(LogLevel.ERROR, message, data)
    
    async def log_info(self, message: str, data: Optional[Dict] = None):
        """Log info message"""
        await self.log(LogLevel.INFO, message, data)
    
    async def log_warning(self, message: str, data: Optional[Dict] = None):
        """Log warning message"""
        await self.log(LogLevel.WARNING, message, data)
    
    def record_success(self, step: TestStep, details: str):
        """Record successful step"""
        self.results["steps_completed"].append({
            "step": step.value,
            "details": details,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def record_failure(self, step: TestStep, error: str):
        """Record failed step"""
        self.results["steps_failed"].append({
            "step": step.value,
            "error": error,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    # ========================================================================
    # TEST STEPS
    # ========================================================================
    
    async def test_health_check(self) -> bool:
        """Step 0: Health Check"""
        await self.log_step(TestStep.HEALTH_CHECK, "Running Health Check")
        
        try:
            # Check database
            db_connected = await db_manager.check_connection()
            await self.log_info(f"Database: {'[OK] Connected' if db_connected else '[FAIL] Disconnected'}")
            
            # Check models
            models = {
                "Mistral": mistral_service.is_loaded,
                "BERT": bert_tagger_service.is_loaded,
                "T5": t5_analyzer_service.is_loaded,
                "CNN": cnn_scoring_service.is_loaded
            }
            
            for model_name, is_loaded in models.items():
                await self.log_info(f"{model_name}: {'[OK] Loaded' if is_loaded else '[FAIL] Not Loaded'}")
            
            # Check API services
            deepseek_ok = await deepseek_service.check_health()
            await self.log_info(f"DeepSeek API: {'[OK] Available' if deepseek_ok else '[FAIL] Unavailable'}")
            
            # Overall check
            all_ok = db_connected and all(models.values()) and deepseek_ok
            
            if all_ok:
                await self.log_success("All systems operational")
                self.record_success(TestStep.HEALTH_CHECK, "All services running")
                return True
            else:
                await self.log_error("Some services are unavailable")
                self.record_failure(TestStep.HEALTH_CHECK, "Service check failed")
                return False
            
        except Exception as e:
            await self.log_error(f"Health check failed: {str(e)}")
            self.record_failure(TestStep.HEALTH_CHECK, str(e))
            return False
    
    async def test_user_login(self) -> bool:
        """Step 1: User Login"""
        await self.log_step(TestStep.USER_LOGIN, "Testing User Login")
        
        try:
            # Generate test user
            import time
            self.user_id = f"TEST_USER_{int(time.time())}"
            self.user_name = "Pipeline Test User"
            
            await self.log_info(f"Creating test user: {self.user_name}")
            await self.log_info(f"User ID: {self.user_id}")
            
            # Verify or create user
            user = await db_manager.verify_vr_user(self.user_name, self.user_id)
            
            if not user:
                await self.log_info("User not found, creating new user...")
                user = await db_manager.create_vr_user(self.user_name, self.user_id)
            
            # Create session
            session_data = {
                "user_id": self.user_id,
                "user_name": self.user_name,
                "session_type": "vr",
                "metadata": {
                    "test_run": True,
                    "test_id": self.test_id
                }
            }
            
            session = await db_manager.create_session(session_data)
            self.session_id = session["session_id"]
            
            await self.log_success(f"Session created: {self.session_id}")
            self.record_success(TestStep.USER_LOGIN, f"Session: {self.session_id}")
            return True
            
        except Exception as e:
            await self.log_error(f"Login failed: {str(e)}")
            self.record_failure(TestStep.USER_LOGIN, str(e))
            return False
    
    async def test_conversation(self) -> bool:
        """Step 2: Conversation Flow"""
        await self.log_step(TestStep.CONVERSATION, "Testing Conversation Flow")
        
        try:
            await self.log_info(f"Starting conversation with {len(self.CONVERSATION)} exchanges")
            
            for i, exchange in enumerate(self.CONVERSATION, 1):
                await self.log_info(f"Exchange {i}/{len(self.CONVERSATION)}")
                await self.log_info(f"User: {exchange['user']}")
                
                # Save user message
                await db_manager.add_conversation_message(
                    self.session_id,
                    role="user",
                    content=exchange['user'],
                    tags=[]
                )
                
                # Get conversation history
                session = await db_manager.get_session(self.session_id)
                conversation_history = session.get("conversation", [])
                
                # Generate response with Mistral
                await self.log_info("Generating response with Mistral...")
                mistral_response = await mistral_service.generate_response(
                    exchange['user'],
                    conversation_history
                )
                
                # Refine with DeepSeek
                await self.log_info("Refining response with DeepSeek...")
                try:
                    refined_response = await deepseek_service.refine_response(
                        mistral_response,
                        exchange['user'],
                        conversation_history=conversation_history,
                        tags=[]
                    )
                except Exception:
                    refined_response = mistral_response
                
                # Save assistant response
                await db_manager.add_conversation_message(
                    self.session_id,
                    role="assistant",
                    content=refined_response,
                    tags=[]
                )
                
                await self.log_success(f"Assistant: {refined_response[:100]}...")
                
                # Small delay between exchanges
                await asyncio.sleep(1)
            
            await self.log_success("Conversation completed successfully")
            self.record_success(TestStep.CONVERSATION, f"{len(self.CONVERSATION)} exchanges")
            return True
            
        except Exception as e:
            await self.log_error(f"Conversation failed: {str(e)}")
            self.record_failure(TestStep.CONVERSATION, str(e))
            return False
    
    async def test_bert_tagging(self) -> bool:
        """Step 3: BERT Tagging"""
        await self.log_step(TestStep.BERT_TAGGING, "Testing BERT Tagging")
        
        try:
            await self.log_info("Applying BERT tags to conversation...")
            
            # Get conversation
            session = await db_manager.get_session(self.session_id)
            conversation = session.get("conversation", [])
            
            # Tag user messages
            tagged_convo = []
            all_tags = set()
            
            for msg in conversation:
                if msg["role"] == "user":
                    tags = await bert_tagger_service.tag_message(msg["content"])
                    msg_copy = msg.copy()
                    msg_copy["tags"] = tags
                    tagged_convo.append(msg_copy)
                    all_tags.update(tags)
                    
                    await self.log_info(f"Tagged: \"{msg['content'][:50]}...\" -> {tags}")
            
            # Update session
            await db_manager.update_session(self.session_id, {
                "conversation": conversation,
                "tagged_conversation": tagged_convo
            })
            
            await self.log_success(f"Tagged {len(tagged_convo)} messages")
            await self.log_info(f"Unique tags: {', '.join(all_tags) if all_tags else 'None'}")
            
            self.record_success(TestStep.BERT_TAGGING, f"Tags: {', '.join(all_tags)}")
            return True
            
        except Exception as e:
            await self.log_error(f"Tagging failed: {str(e)}")
            self.record_failure(TestStep.BERT_TAGGING, str(e))
            return False
    
    async def test_t5_analysis(self) -> bool:
        """Step 4: T5 Analysis"""
        await self.log_step(TestStep.T5_ANALYSIS, "Testing T5 Analysis")
        
        try:
            await self.log_info("Analyzing conversation with T5...")
            
            # Get conversation
            session = await db_manager.get_session(self.session_id)
            conversation = session.get("conversation", [])
            
            # Analyze
            analysis_result = await t5_analyzer_service.analyze_conversation(conversation)
            
            # Save analysis
            await db_manager.update_session(self.session_id, {
                "analysis": {
                    "underlying_cause": analysis_result["underlying_cause"],
                    "conversation_summary": analysis_result["conversation_summary"],
                    "aggregated_therapy_tags": analysis_result["aggregated_therapy_tags"],
                    "timestamp": datetime.utcnow().isoformat()
                }
            })
            
            await self.log_success("Analysis completed")
            await self.log_info(f"Underlying Cause: {analysis_result['underlying_cause'][:100]}...")
            await self.log_info(f"Summary: {analysis_result['conversation_summary'][:100]}...")
            await self.log_info(f"Tags: {', '.join(analysis_result['aggregated_therapy_tags'])}")
            
            self.record_success(TestStep.T5_ANALYSIS, "Analysis completed")
            return True
            
        except Exception as e:
            await self.log_error(f"Analysis failed: {str(e)}")
            self.record_failure(TestStep.T5_ANALYSIS, str(e))
            return False
    
    async def test_simulation_selection(self) -> bool:
        """Step 5: Simulation Selection"""
        await self.log_step(TestStep.SIMULATION_SELECTION, "Testing Simulation Selection")
        
        try:
            await self.log_info("Selecting appropriate simulation...")
            
            # Get analysis
            session = await db_manager.get_session(self.session_id)
            analysis = session.get("analysis", {})
            conversation = session.get("conversation", [])
            
            # Select simulation
            simulation_selection = await deepseek_service.select_simulation(
                underlying_cause=analysis["underlying_cause"],
                conversation_summary=analysis["conversation_summary"],
                therapy_tags=analysis["aggregated_therapy_tags"],
                said=" ".join(m["content"] for m in conversation if m["role"] == "user")
            )
            
            # Save selection
            is_available = simulation_selection["simulation_type"] == "Relaxation and Stress Relief"
            
            await db_manager.update_session(self.session_id, {
                "simulation_selection": simulation_selection,
                "simulation_available": is_available
            })
            
            await self.log_success("Simulation selected")
            await self.log_info(f"Type: {simulation_selection['simulation_type']}")
            await self.log_info(f"Intensity: {simulation_selection['intensity']}")
            await self.log_info(f"Available: {'Yes' if is_available else 'No'}")
            
            self.record_success(TestStep.SIMULATION_SELECTION, simulation_selection['simulation_type'])
            return True
            
        except Exception as e:
            await self.log_error(f"Simulation selection failed: {str(e)}")
            self.record_failure(TestStep.SIMULATION_SELECTION, str(e))
            return False
    
    async def test_simulation_confirmation(self) -> bool:
        """Step 6: Simulation Confirmation"""
        await self.log_step(TestStep.SIMULATION_CONFIRMATION, "Testing Simulation Confirmation")
        
        try:
            await self.log_info("User confirms simulation (OK)...")
            
            # Get simulation code (always use Relaxation for test)
            from services import simulation_service
            simulation_code = await simulation_service.get_simulation_code(
                simulation_type="Relaxation and Stress Relief"
            )
            
            # Save confirmation
            await db_manager.update_session(self.session_id, {
                "user_accepted_simulation": True,
                "simulation_code": simulation_code,
                "simulation_completed": True,
                "simulation_end_time": datetime.utcnow().isoformat()
            })
            
            await self.log_success("Simulation confirmed and completed")
            await self.log_info(f"Code: {simulation_code[:50]}...")
            
            self.record_success(TestStep.SIMULATION_CONFIRMATION, "Simulation completed")
            return True
            
        except Exception as e:
            await self.log_error(f"Simulation confirmation failed: {str(e)}")
            self.record_failure(TestStep.SIMULATION_CONFIRMATION, str(e))
            return False
    
    async def test_questionnaire(self) -> bool:
        """Step 7: Post-Questionnaire"""
        await self.log_step(TestStep.QUESTIONNAIRE, "Testing Post-Questionnaire")
        
        try:
            await self.log_info(f"Submitting {len(self.QUESTIONNAIRE_ANSWERS)} answers...")
            
            # Score answers
            question_scores = []
            raw_scores = []
            
            for i, answer in enumerate(self.QUESTIONNAIRE_ANSWERS, 1):
                score = await cnn_scoring_service.score_answer(i, answer)
                raw_scores.append(score)
                
                question_scores.append({
                    "question": str(i),
                    "answer": answer,
                    "score": float(score)
                })
                
                await self.log_info(f"Q{i}: {score:.1f}/100")
            
            # Calculate final score
            final_score = await cnn_scoring_service.calculate_final_score(raw_scores)
            
            # Determine outcome
            if final_score >= 80:
                outcome = "relieved_calm"
                recommendation = "Session was highly effective. User achieved relief and calmness."
            elif 50 <= final_score < 80:
                outcome = "normal"
                recommendation = "Session was moderately effective. User is in normal state."
            else:
                outcome = "doctor_referral"
                recommendation = "Professional consultation recommended."
            
            # Save questionnaire
            from database import ensure_str_keys
            questionnaire_data = {
                "question_scores": question_scores,
                "weights_applied": {str(k): float(v) for k, v in cnn_scoring_service.question_weights.items()},
                "final_score": float(final_score),
                "outcome": outcome,
                "recommendation": recommendation,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await db_manager.update_session(
                self.session_id,
                ensure_str_keys({"post_questionnaire": questionnaire_data})
            )
            
            await self.log_success(f"Final Score: {final_score:.2f}/100")
            await self.log_info(f"Outcome: {outcome.replace('_', ' ').title()}")
            
            self.record_success(TestStep.QUESTIONNAIRE, f"Score: {final_score:.2f}")
            return True
            
        except Exception as e:
            await self.log_error(f"Questionnaire failed: {str(e)}")
            self.record_failure(TestStep.QUESTIONNAIRE, str(e))
            return False
    
    async def test_final_report(self) -> bool:
        """Step 8: Final Report"""
        await self.log_step(TestStep.FINAL_REPORT, "Testing Final Report Generation")
        
        try:
            await self.log_info("Generating final report...")
            
            # Get session
            session = await db_manager.get_session(self.session_id)
            
            # Calculate duration
            start_time = session.get("start_time")
            end_time = datetime.utcnow().isoformat()
            
            start_dt = datetime.fromisoformat(start_time)
            end_dt = datetime.fromisoformat(end_time)
            duration_minutes = (end_dt - start_dt).total_seconds() / 60
            
            # Get data
            post_q = session.get("post_questionnaire", {})
            analysis = session.get("analysis", {})
            simulation = session.get("simulation_selection", {})
            
            # Build report
            from database import ensure_str_keys
            final_report = {
                "report_id": f"REPORT_{self.session_id}",
                "generated_at": datetime.utcnow().isoformat(),
                "user_info": {
                    "user_id": self.user_id,
                    "user_name": self.user_name
                },
                "session_info": {
                    "session_id": self.session_id,
                    "start_time": start_time,
                    "end_time": end_time,
                    "duration_minutes": round(duration_minutes, 2)
                },
                "conversation": {
                    "conversation_id": session.get("conversation_id"),
                    "messages": session.get("conversation", []),
                    "message_count": len(session.get("conversation", []))
                },
                "analysis": analysis,
                "simulation": {
                    "type": simulation.get("simulation_type", "N/A"),
                    "intensity": simulation.get("intensity", "N/A"),
                    "code": session.get("simulation_code", "N/A"),
                    "user_accepted": session.get("user_accepted_simulation", False),
                    "completed": session.get("simulation_completed", False)
                },
                "questionnaire": post_q,
                "final_assessment": {
                    "score": post_q.get("final_score", 0),
                    "outcome": post_q.get("outcome", "N/A"),
                    "recommendation": post_q.get("recommendation", "N/A")
                }
            }
            
            final_report = ensure_str_keys(final_report)
            
            # Save report
            report = await db_manager.save_final_report(self.session_id, final_report)
            report_id = report["report_id"]
            
            # Mark session completed
            await db_manager.update_session(self.session_id, {
                "status": "completed",
                "end_time": end_time
            })
            
            await self.log_success(f"Report generated: {report_id}")
            await self.log_info(f"Duration: {duration_minutes:.1f} minutes")
            await self.log_info(f"Score: {post_q.get('final_score', 0):.2f}/100")
            
            self.results["report_id"] = report_id
            self.record_success(TestStep.FINAL_REPORT, report_id)
            return True
            
        except Exception as e:
            await self.log_error(f"Report generation failed: {str(e)}")
            self.record_failure(TestStep.FINAL_REPORT, str(e))
            return False
    
    # ========================================================================
    # MAIN TEST RUNNER
    # ========================================================================
    
    async def run(self):
        """Run complete pipeline test"""
        self.start_time = datetime.utcnow()
        self.status = TestStatus.RUNNING
        self.results["session_id"] = self.session_id
        
        await self.log_info("=" * 80)
        await self.log_info("VR THERAPY PIPELINE TEST STARTED")
        await self.log_info("=" * 80)
        
        # Define test steps
        steps = [
            ("Health Check", self.test_health_check),
            ("User Login", self.test_user_login),
            ("Conversation", self.test_conversation),
            ("BERT Tagging", self.test_bert_tagging),
            ("T5 Analysis", self.test_t5_analysis),
            ("Simulation Selection", self.test_simulation_selection),
            ("Simulation Confirmation", self.test_simulation_confirmation),
            ("Post-Questionnaire", self.test_questionnaire),
            ("Final Report", self.test_final_report)
        ]
        
        # Run all steps
        for step_name, step_func in steps:
            success = await step_func()
            
            if not success:
                await self.log_error(f"{step_name} failed! Stopping pipeline.")
                self.status = TestStatus.FAILED
                break
            
            # Small delay between steps
            await asyncio.sleep(0.5)
        else:
            # All steps completed
            self.status = TestStatus.COMPLETED
        
        # Calculate final results
        self.end_time = datetime.utcnow()
        duration = (self.end_time - self.start_time).total_seconds()
        self.results["total_duration"] = duration
        
        # Send summary
        await self.log_info("=" * 80)
        await self.log_info("TEST SUMMARY")
        await self.log_info("=" * 80)
        await self.log_info(f"Status: {self.status.value.upper()}")
        await self.log_info(f"Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
        await self.log_info(f"Steps Completed: {len(self.results['steps_completed'])}")
        await self.log_info(f"Steps Failed: {len(self.results['steps_failed'])}")
        
        if self.status == TestStatus.COMPLETED:
            await self.log_success("[OK] ALL TESTS PASSED! [OK]")
        else:
            await self.log_error("[FAIL] SOME TESTS FAILED [FAIL]")
        
        # Send final results
        await ws_manager.send_log(self.test_id, {
            "type": "complete",
            "status": self.status.value,
            "results": self.results
        })
        
        return self.results


# ============================================================================
# ACTIVE TESTS STORAGE
# ============================================================================

active_tests: Dict[str, VRPipelineTestRunner] = {}


# ============================================================================
# API ENDPOINTS
# ============================================================================

@pipeline_test_router.post("/pipeline/start", dependencies=[Depends(get_current_admin)])
async def start_pipeline_test():
    """
    Start a new VR pipeline test.
    Returns test_id for WebSocket connection.
    """
    try:
        # Generate test ID
        test_id = str(uuid.uuid4())
        
        # Create test runner
        runner = VRPipelineTestRunner(test_id)
        active_tests[test_id] = runner
        
        logger.info(f"Pipeline test started: {test_id}")
        
        return JSONResponse({
            "test_id": test_id,
            "status": "initiated",
            "websocket_url": f"/api/v1/test/ws/pipeline-test/{test_id}",
            "message": "Test initiated. Connect to WebSocket to receive live logs."
        })
        
    except Exception as e:
        logger.error(f"Failed to start pipeline test: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@pipeline_test_router.get("/pipeline/{test_id}/status", dependencies=[Depends(get_current_admin)])
async def get_test_status(test_id: str):
    """Get current status of a pipeline test"""
    if test_id not in active_tests:
        raise HTTPException(status_code=404, detail="Test not found")
    
    runner = active_tests[test_id]
    
    return {
        "test_id": test_id,
        "status": runner.status.value,
        "current_step": runner.current_step.value if runner.current_step else None,
        "session_id": runner.session_id,
        "start_time": runner.start_time.isoformat() if runner.start_time else None,
        "end_time": runner.end_time.isoformat() if runner.end_time else None,
        "steps_completed": len(runner.results["steps_completed"]),
        "steps_failed": len(runner.results["steps_failed"])
    }


@pipeline_test_router.get("/pipeline/{test_id}/results", dependencies=[Depends(get_current_admin)])
async def get_test_results(test_id: str):
    """Get final results of a completed pipeline test"""
    if test_id not in active_tests:
        raise HTTPException(status_code=404, detail="Test not found")
    
    runner = active_tests[test_id]
    
    if runner.status not in [TestStatus.COMPLETED, TestStatus.FAILED]:
        raise HTTPException(status_code=400, detail="Test not yet completed")
    
    return runner.results


@pipeline_test_router.websocket("/ws/pipeline-test/{test_id}")
async def pipeline_test_websocket(websocket: WebSocket, test_id: str):
    """
    WebSocket endpoint for receiving live test logs.
    
    CRITICAL FIX: Accept connection IMMEDIATELY to prevent 403 errors.
    All validation happens AFTER connection is accepted.
    """
    # ⚡ CRITICAL: This MUST be the absolute first operation
    await websocket.accept()
    logger.info(f"[OK] WebSocket connection accepted for test: {test_id}")
    
    try:
        # Store connection
        ws_manager.active_connections[test_id] = websocket
        
        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "test_id": test_id,
            "message": "WebSocket connected successfully",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # NOW validate test ID (after connection is accepted)
        if test_id not in active_tests:
            logger.error(f"[FAIL] Test not found: {test_id}")
            await websocket.send_json({
                "type": "error",
                "level": "error",
                "message": "Test ID not found. Please start a new test via POST /api/v1/test/pipeline/start",
                "timestamp": datetime.utcnow().isoformat()
            })
            # Give client time to read error before closing
            await asyncio.sleep(2)
            return
        
        runner = active_tests[test_id]
        logger.info(f"[OK] Test runner found: {test_id}")
        
        # Send ready status
        await websocket.send_json({
            "type": "ready",
            "test_id": test_id,
            "message": "Starting pipeline test execution...",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Start test execution in background
        test_task = asyncio.create_task(runner.run())
        logger.info(f"🚀 Test execution started: {test_id}")
        
        # Keep connection alive and listen for client messages
        while True:
            try:
                # Wait for messages with timeout
                data = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                
                if data == "stop":
                    await websocket.send_json({
                        "type": "info",
                        "message": "Stop command received - canceling test",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    logger.info(f"⏹ Stop requested: {test_id}")
                    test_task.cancel()
                    break
                    
                elif data == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
            except asyncio.TimeoutError:
                # No message - check if test completed
                if test_task.done():
                    logger.info(f"[OK] Test completed: {test_id}")
                    break
                # Continue waiting
                continue
                
            except WebSocketDisconnect:
                logger.info(f"🔌 Client disconnected: {test_id}")
                test_task.cancel()
                break
                
            except Exception as e:
                logger.error(f"[FAIL] Error in receive loop: {e}")
                break
        
        # Wait for test to complete gracefully
        if not test_task.done():
            try:
                await asyncio.wait_for(test_task, timeout=5.0)
            except asyncio.TimeoutError:
                logger.warning(f"⏱ Test task timeout, canceling: {test_id}")
                test_task.cancel()
                
    except WebSocketDisconnect:
        logger.info(f"🔌 WebSocket disconnected during setup: {test_id}")
        
    except Exception as e:
        logger.error(f"[FAIL] WebSocket error: {e}", exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "level": "error",
                "message": f"WebSocket error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            })
        except:
            pass
            
    finally:
        # Clean up connection
        ws_manager.disconnect(test_id)
        logger.info(f"🧹 WebSocket cleanup completed: {test_id}")


@pipeline_test_router.delete("/pipeline/{test_id}", dependencies=[Depends(get_current_admin)])
async def delete_test(test_id: str):
    """Delete a completed test from memory"""
    if test_id in active_tests:
        del active_tests[test_id]
        return {"message": "Test deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Test not found")


@pipeline_test_router.get("/pipeline/list", dependencies=[Depends(get_current_admin)])
async def list_active_tests():
    """List all active and completed tests"""
    tests = []
    
    for test_id, runner in active_tests.items():
        tests.append({
            "test_id": test_id,
            "status": runner.status.value,
            "start_time": runner.start_time.isoformat() if runner.start_time else None,
            "end_time": runner.end_time.isoformat() if runner.end_time else None,
            "session_id": runner.session_id
        })
    
    return {
        "total_tests": len(tests),
        "tests": tests
    }