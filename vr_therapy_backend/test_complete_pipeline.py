"""
Complete VR Therapy Session Test Pipeline
==========================================
UPDATED to match main_CORRECT.py (which matches your actual database.py)

This script simulates a full VR therapy session from start to finish:
1. User login (auto-creates user if not exists)
2. Conversation (5 exchanges)
3. BERT tagging
4. T5 analysis
5. Simulation selection
6. Simulation confirmation
7. Post-questionnaire
8. Final report generation

Run server first:
    uvicorn main:app --reload

Then run this script:
    python test_complete_pipeline.py
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, List
import sys

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

# Colors for terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text: str):
    """Print colored header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(80)}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.END}\n")

def print_step(step_num: int, title: str):
    """Print step header"""
    print(f"\n{Colors.CYAN}{Colors.BOLD}[STEP {step_num}] {title}{Colors.END}")
    print(f"{Colors.CYAN}{'-'*80}{Colors.END}")

def print_success(message: str):
    """Print success message"""
    print(f"{Colors.GREEN}✅ {message}{Colors.END}")

def print_error(message: str):
    """Print error message"""
    print(f"{Colors.RED}❌ {message}{Colors.END}")

def print_info(message: str):
    """Print info message"""
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.END}")

def print_response(title: str, data: Dict[str, Any]):
    """Print formatted response"""
    print(f"{Colors.YELLOW}{title}:{Colors.END}")
    print(json.dumps(data, indent=2, ensure_ascii=False))

# Test conversation messages (realistic work stress scenario)
CONVERSATION = [
    {
        "user": "Hi, I've been feeling really anxious lately. I can't seem to calm down.",
        "expected_assistant_keywords": ["anxiety", "tell me more", "what", "help", "understand"]
    },
    {
        "user": "It's mainly about work. My boss keeps giving me impossible deadlines and I feel overwhelmed.",
        "expected_assistant_keywords": ["work", "stress", "pressure", "manage", "deadline"]
    }
]

# Post-questionnaire answers (positive responses for high score)
QUESTIONNAIRE_ANSWERS = [
    "I feel much more relaxed and calm after this session. The conversation really helped me understand my situation better.",
    "I feel healthier mentally. The session gave me clarity and I feel less burdened.",
    "Yes, definitely! I feel like I can think more clearly now and my anxiety has reduced significantly.",
    "I feel much more confident in handling my work stress now. I have some strategies to try.",
    "I feel hopeful and relieved. The session was very comforting.",
    "Everything met my expectations. I'm very satisfied with the experience."
]


class VRTherapyPipelineTest:
    """Complete VR Therapy Session Test"""
    
    def __init__(self):
        self.session_id = None
        self.user_id = None
        self.user_name = None
        self.test_results = {
            "steps_completed": [],
            "steps_failed": [],
            "start_time": None,
            "end_time": None,
            "total_duration": None
        }
    
    def log_result(self, step: str, success: bool, details: str = ""):
        """Log test result"""
        if success:
            self.test_results["steps_completed"].append(f"{step}: {details}")
        else:
            self.test_results["steps_failed"].append(f"{step}: {details}")
    
    def test_health_check(self) -> bool:
        """Test if server is running"""
        print_step(0, "HEALTH CHECK")
        
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                print_success("Server is running!")
                print_info(f"Status: {data.get('status')}")
                
                # Check services
                services = data.get('services', {})
                models = data.get('models_loaded', {})
                
                print_info("Service Status:")
                for service, status in services.items():
                    symbol = "✅" if status else "❌"
                    print(f"  {symbol} {service}: {status}")
                
                print_info("Models Loaded:")
                for model, loaded in models.items():
                    symbol = "✅" if loaded else "❌"
                    print(f"  {symbol} {model}: {loaded}")
                
                self.log_result("health_check", True, "All systems operational")
                return True
            else:
                print_error(f"Health check failed: {response.status_code}")
                self.log_result("health_check", False, f"Status code: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectionError:
            print_error("Cannot connect to server!")
            print_info("Make sure server is running: uvicorn main:app --reload")
            self.log_result("health_check", False, "Connection refused")
            return False
        except Exception as e:
            print_error(f"Health check error: {e}")
            self.log_result("health_check", False, str(e))
            return False
    
    def test_user_login(self) -> bool:
        """
        Test user login
        Uses verify_user() from database.py line 146
        Auto-creates user if not exists using create_user() line 175
        """
        print_step(1, "USER LOGIN")
        
        try:
            # Generate unique user ID for this test
            payload = {
                "name": "Test Patient",
                "user_id": f"TEST_USER_{int(time.time())}"
            }
            
            print_info(f"Logging in user: {payload['name']}")
            print_info(f"User ID: {payload['user_id']}")
            
            response = requests.post(
                f"{API_BASE}/user/login",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.session_id = data['session_id']
                self.user_id = data['user_id']
                self.user_name = data['user_name']
                
                print_success("Login successful!")
                print_info(f"Session ID: {self.session_id}")
                print_info(f"User ID: {self.user_id}")
                print_info(f"User Name: {self.user_name}")
                
                self.log_result("user_login", True, f"Session: {self.session_id}")
                return True
            else:
                print_error(f"Login failed: {response.status_code}")
                print_response("Error Response", response.json())
                self.log_result("user_login", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Login error: {e}")
            self.log_result("user_login", False, str(e))
            return False
    
    def test_conversation(self) -> bool:
        """
        Test conversation flow
        Uses add_conversation_message() from database.py line 518
        """
        print_step(2, "CONVERSATION FLOW")
        
        print_info(f"Starting conversation with {len(CONVERSATION)} exchanges...")
        print()
        
        conversation_success = True
        
        for i, exchange in enumerate(CONVERSATION, 1):
            try:
                print(f"{Colors.BOLD}Exchange {i}/{len(CONVERSATION)}{Colors.END}")
                print(f"{Colors.CYAN}User:{Colors.END} {exchange['user']}")
                
                # Send user message
                response = requests.post(
                    f"{API_BASE}/conversation/respond",
                    params={
                        "session_id": self.session_id,
                        "user_message": exchange['user']
                    },
                )
                
                if response.status_code == 200:
                    data = response.json()
                    assistant_response = data['response']
                    
                    print(f"{Colors.GREEN}Assistant:{Colors.END} {assistant_response}")
                    print()
                    
                    # Validate response (check if response makes sense)
                    if len(assistant_response) > 20:  # Response should be substantial
                        print_success(f"Exchange {i} completed successfully")
                    else:
                        print_info(f"Exchange {i} completed (short response)")
                    
                    # Small delay between messages (natural conversation)
                    time.sleep(2)
                    
                else:
                    print_error(f"Exchange {i} failed: {response.status_code}")
                    print_response("Error", response.json())
                    conversation_success = False
                    break
                    
            except Exception as e:
                print_error(f"Exchange {i} error: {e}")
                conversation_success = False
                break
        
        if conversation_success:
            print_success("Conversation completed successfully!")
            self.log_result("conversation", True, f"{len(CONVERSATION)} exchanges")
            return True
        else:
            self.log_result("conversation", False, "Some exchanges failed")
            return False
    
    def test_bert_tagging(self) -> bool:
        """
        Test BERT tagging
        Uses update_conversation_with_tags() from database.py line 542
        """
        print_step(3, "BERT TAGGING")
        
        try:
            print_info("Applying BERT tags to conversation...")
            
            response = requests.post(
                f"{API_BASE}/analysis/tag-conversation",
                params={"session_id": self.session_id},
            )
            
            if response.status_code == 200:
                data = response.json()
                tagged_count = data['tagged_messages']
                
                print_success(f"Tagged {tagged_count} messages!")
                
                # Show tags
                print_info("Tags found in conversation:")
                all_tags = set()
                for msg in data.get('conversation', []):
                    tags = msg.get('tags', [])
                    if tags and msg.get('role') == 'user':
                        all_tags.update(tags)
                        print(f"  - Message: \"{msg['content'][:50]}...\"")
                        print(f"    Tags: {tags}")
                
                print()
                if all_tags:
                    print_info(f"Unique tags: {', '.join(all_tags)}")
                    self.log_result("bert_tagging", True, f"Tags: {', '.join(all_tags)}")
                else:
                    print_info("No tags found (this might be okay)")
                    self.log_result("bert_tagging", True, "No tags applied")
                
                return True
            else:
                print_error(f"Tagging failed: {response.status_code}")
                print_response("Error", response.json())
                self.log_result("bert_tagging", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Tagging error: {e}")
            self.log_result("bert_tagging", False, str(e))
            return False
    
    def test_t5_analysis(self) -> bool:
        """
        Test T5 analysis
        Uses update_session() from database.py line 485
        """
        print_step(4, "T5 ANALYSIS")
        
        try:
            print_info("Analyzing conversation with T5...")
            
            response = requests.post(
                f"{API_BASE}/analysis/analyze",
                params={"session_id": self.session_id},
            )
            
            if response.status_code == 200:
                data = response.json()
                analysis = data['analysis']
                
                print_success("Analysis completed!")
                print()
                
                print(f"{Colors.BOLD}Underlying Cause:{Colors.END}")
                print(f"  {analysis['underlying_cause']}")
                print()
                
                print(f"{Colors.BOLD}Conversation Summary:{Colors.END}")
                print(f"  {analysis['conversation_summary']}")
                print()
                
                print(f"{Colors.BOLD}Therapy Tags:{Colors.END}")
                tags = analysis.get('aggregated_therapy_tags', [])
                print(f"  {', '.join(tags) if tags else 'None'}")
                
                self.log_result("t5_analysis", True, f"Cause: {analysis['underlying_cause'][:50]}")
                return True
            else:
                print_error(f"Analysis failed: {response.status_code}")
                print_response("Error", response.json())
                self.log_result("t5_analysis", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Analysis error: {e}")
            self.log_result("t5_analysis", False, str(e))
            return False
    
    def test_simulation_selection(self) -> bool:
        """Test simulation selection"""
        print_step(5, "SIMULATION SELECTION")
        
        try:
            print_info("Selecting appropriate simulation...")
            
            response = requests.post(
                f"{API_BASE}/simulation/select",
                params={"session_id": self.session_id},
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print_success("Simulation selected!")
                print()
                
                if data.get('simulation_available', True):
                    print_info(f"Type: {data.get('simulation_type', 'N/A')}")
                    print_info(f"Intensity: {data.get('intensity', 'N/A')}")
                    print_info(f"Message: {data.get('message', '')}")
                else:
                    print_info(f"Requested: {data.get('requested_simulation', 'N/A')}")
                    print_info(f"Available: {data.get('available_simulation', 'N/A')}")
                    print_info(f"Message: {data.get('message', '')}")
                
                self.log_result("simulation_selection", True, 
                               f"Type: {data.get('simulation_type', 'N/A')}")
                return True
            else:
                print_error(f"Simulation selection failed: {response.status_code}")
                print_response("Error", response.json())
                self.log_result("simulation_selection", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Simulation selection error: {e}")
            self.log_result("simulation_selection", False, str(e))
            return False
    
    def test_simulation_confirmation(self) -> bool:
        """Test simulation confirmation"""
        print_step(6, "SIMULATION CONFIRMATION")
        
        try:
            print_info("User confirms simulation (OK)...")
            
            response = requests.post(
                f"{API_BASE}/simulation/confirm",
                params={
                    "session_id": self.session_id,
                    "user_decision": "OK"
                },
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print_success("Simulation confirmed!")
                print()
                
                if data.get('accepted', False):
                    print_info(f"Simulation Code: {data.get('simulation_code', 'N/A')}")
                    print_info(f"Duration: {data.get('duration_minutes', 'N/A')} minutes")
                    print_info(f"Message: {data.get('message', '')}")
                
                # Simulate VR experience (2 seconds for testing)
                print()
                print_info("Simulating VR experience (2 seconds in test)...")
                for i in range(2, 0, -1):
                    print(f"  {i}...", end='\r')
                    time.sleep(1)
                print("  Done!   ")
                
                # Mark simulation as complete
                complete_response = requests.post(
                    f"{API_BASE}/simulation/complete",
                    params={"session_id": self.session_id},
                    timeout=10
                )
                
                if complete_response.status_code == 200:
                    print_success("Simulation completed!")
                
                self.log_result("simulation_confirmation", True, "User accepted")
                return True
            else:
                print_error(f"Confirmation failed: {response.status_code}")
                print_response("Error", response.json())
                self.log_result("simulation_confirmation", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Confirmation error: {e}")
            self.log_result("simulation_confirmation", False, str(e))
            return False
    
    def test_questionnaire(self) -> bool:
        """
        Test post-questionnaire
        Uses update_session() from database.py line 485
        """
        print_step(7, "POST-SESSION QUESTIONNAIRE")
        
        try:
            print_info(f"Submitting questionnaire ({len(QUESTIONNAIRE_ANSWERS)} answers)...")
            print()
            
            # Show answers
            for i, answer in enumerate(QUESTIONNAIRE_ANSWERS, 1):
                print(f"{Colors.CYAN}Q{i}:{Colors.END} {answer[:60]}...")
            
            print()
            
            response = requests.post(
                f"{API_BASE}/questionnaire/submit",
                params={"session_id": self.session_id},
                json={"answers": QUESTIONNAIRE_ANSWERS},
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print_success("Questionnaire processed!")
                print()
                
                print(f"{Colors.BOLD}Final Score: {data['final_score']:.2f}/100{Colors.END}")
                print(f"{Colors.BOLD}Outcome: {data['outcome'].replace('_', ' ').title()}{Colors.END}")
                print()
                
                print_info("Detailed Scores:")
                for score in data['detailed_scores']:
                    print(f"  Q{score['question']}: {score['score']:.1f}/100")
                
                print()
                print(f"{Colors.BOLD}Recommendation:{Colors.END}")
                print(f"  {data['recommendation']}")
                
                self.log_result("questionnaire", True, 
                               f"Score: {data['final_score']:.2f}, Outcome: {data['outcome']}")
                return True
            else:
                print_error(f"Questionnaire failed: {response.status_code}")
                print_response("Error", response.json())
                self.log_result("questionnaire", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Questionnaire error: {e}")
            self.log_result("questionnaire", False, str(e))
            return False
    
    def test_final_report(self) -> bool:
        """
        Test final report generation
        Uses save_final_report() from database.py line 632
        Uses get_final_report() from database.py line 650
        """
        print_step(8, "FINAL REPORT GENERATION")
        
        try:
            print_info("Generating final report...")
            
            response = requests.post(
                f"{API_BASE}/report/generate",
                params={"session_id": self.session_id},
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print_success("Final report generated!")
                print()
                
                print(f"{Colors.BOLD}{'='*80}{Colors.END}")
                print(f"{Colors.BOLD}FINAL REPORT{Colors.END}")
                print(f"{Colors.BOLD}{'='*80}{Colors.END}")
                print()
                
                print(f"{Colors.BOLD}Report ID:{Colors.END} {data['report_id']}")
                print(f"{Colors.BOLD}Patient:{Colors.END} {data['user_info']['user_name']}")
                print(f"{Colors.BOLD}Session Duration:{Colors.END} {data['session_info']['duration_minutes']:.1f} minutes")
                print()
                
                print(f"{Colors.BOLD}Analysis:{Colors.END}")
                analysis = data.get('analysis', {})
                print(f"  Cause: {analysis.get('underlying_cause', 'N/A')[:80]}...")
                print(f"  Summary: {analysis.get('conversation_summary', 'N/A')[:80]}...")
                print()
                
                print(f"{Colors.BOLD}Simulation:{Colors.END}")
                sim = data.get('simulation', {})
                print(f"  Type: {sim.get('type', 'N/A')}")
                print(f"  Intensity: {sim.get('intensity', 'N/A')}")
                print(f"  Completed: {sim.get('completed', False)}")
                print()
                
                print(f"{Colors.BOLD}Final Assessment:{Colors.END}")
                assessment = data.get('final_assessment', {})
                print(f"  Score: {assessment.get('score', 0):.2f}/100")
                print(f"  Outcome: {assessment.get('outcome', 'N/A').replace('_', ' ').title()}")
                print(f"  Recommendation: {assessment.get('recommendation', 'N/A')[:80]}...")
                print()
                
                print(f"{Colors.BOLD}{'='*80}{Colors.END}")
                
                self.log_result("final_report", True, f"Report: {data['report_id']}")
                return True
            else:
                print_error(f"Report generation failed: {response.status_code}")
                print_response("Error", response.json())
                self.log_result("final_report", False, response.text)
                return False
                
        except Exception as e:
            print_error(f"Report generation error: {e}")
            self.log_result("final_report", False, str(e))
            return False
    
    def print_summary(self):
        """Print test summary"""
        print_header("TEST SUMMARY")
        
        self.test_results['end_time'] = datetime.now()
        duration = (self.test_results['end_time'] - 
                   self.test_results['start_time']).total_seconds()
        self.test_results['total_duration'] = duration
        
        completed = len(self.test_results['steps_completed'])
        failed = len(self.test_results['steps_failed'])
        total = completed + failed
        
        print(f"{Colors.BOLD}Total Steps:{Colors.END} {total}")
        print(f"{Colors.GREEN}Completed:{Colors.END} {completed}")
        print(f"{Colors.RED}Failed:{Colors.END} {failed}")
        print(f"{Colors.BOLD}Duration:{Colors.END} {duration:.1f} seconds ({duration/60:.1f} minutes)")
        print()
        
        if self.test_results['steps_completed']:
            print(f"{Colors.BOLD}Completed Steps:{Colors.END}")
            for step in self.test_results['steps_completed']:
                print(f"{Colors.GREEN}  ✅ {step}{Colors.END}")
            print()
        
        if self.test_results['steps_failed']:
            print(f"{Colors.BOLD}Failed Steps:{Colors.END}")
            for step in self.test_results['steps_failed']:
                print(f"{Colors.RED}  ❌ {step}{Colors.END}")
            print()
        
        if failed == 0:
            print(f"{Colors.GREEN}{Colors.BOLD}🎉 ALL TESTS PASSED! 🎉{Colors.END}")
            print()
            print(f"{Colors.GREEN}Your VR therapy pipeline is working perfectly!{Colors.END}")
        else:
            print(f"{Colors.YELLOW}{Colors.BOLD}⚠️  SOME TESTS FAILED ⚠️{Colors.END}")
            print()
            print(f"{Colors.YELLOW}Please check the errors above and fix them.{Colors.END}")
        
        print()
    
    def run_complete_pipeline(self):
        """Run complete test pipeline"""
        print_header("VR THERAPY COMPLETE PIPELINE TEST")
        
        print_info("This script will test the complete VR therapy pipeline:")
        print_info("0. Health Check")
        print_info("1. User Login (auto-creates user if needed)")
        print_info("2. Conversation (5 exchanges about work stress)")
        print_info("3. BERT Tagging")
        print_info("4. T5 Analysis")
        print_info("5. Simulation Selection")
        print_info("6. Simulation Confirmation")
        print_info("7. Post-Questionnaire (6 questions)")
        print_info("8. Final Report Generation")
        print()
        print_info("Expected duration: ~2-3 minutes")
        print()
        
        input(f"{Colors.YELLOW}Press Enter to start the test...{Colors.END}")
        
        self.test_results['start_time'] = datetime.now()
        
        # Run all tests in sequence
        tests = [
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
        
        for test_name, test_func in tests:
            success = test_func()
            
            if not success:
                print_error(f"{test_name} failed! Stopping pipeline.")
                print()
                print_info("Fix the error and run the test again.")
                break
            
            # Small delay between steps
            time.sleep(1)
        
        # Print summary
        self.print_summary()


def main():
    """Main function"""
    try:
        tester = VRTherapyPipelineTest()
        tester.run_complete_pipeline()
        
    except KeyboardInterrupt:
        print()
        print_error("Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()