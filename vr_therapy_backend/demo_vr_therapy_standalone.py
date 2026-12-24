"""
Lumora - Standalone Demo
=================================
DEMO VERSION - No backend required!

This script simulates a complete VR therapy session for demonstration purposes.
Perfect for presentations, videos, and demos.

Just run: python demo_vr_therapy_standalone.py
"""

import time
import random
from datetime import datetime
import sys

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

def typing_effect(text: str, delay: float = 0.03):
    """Print text with typing effect"""
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def simulate_loading(message: str, duration: float = 2.0):
    """Simulate loading with dots"""
    print(f"{Colors.YELLOW}{message}", end='', flush=True)
    dots = int(duration * 4)
    for i in range(dots):
        print(".", end='', flush=True)
        time.sleep(0.25)
    print(f" Done!{Colors.END}")

class VRTherapyDemo:
    """Standalone VR Therapy Demo"""
    
    def __init__(self):
        self.session_id = f"DEMO_{int(time.time())}"
        self.user_id = "DEMO_USER_001"
        self.user_name = "Alex Johnson"
        self.start_time = None
    
    def demo_intro(self):
        """Show demo introduction"""
        print_header("LUMORA - LIVE DEMO")
        
        print(f"{Colors.BOLD}Welcome to the AI-Powered VR Therapy System!{Colors.END}")
        print()
        print("This demo will showcase:")
        print("  • AI-powered conversational therapy")
        print("  • BERT-based emotion tagging")
        print("  • T5 analysis for root cause identification")
        print("  • Personalized VR simulation selection")
        print("  • Post-session assessment")
        print("  • Comprehensive report generation")
        print()
        
        input(f"{Colors.YELLOW}Press Enter to begin the therapy session...{Colors.END}")
        self.start_time = datetime.now()
    
    def demo_health_check(self):
        """Demo: Health check"""
        print_step(0, "SYSTEM HEALTH CHECK")
        
        simulate_loading("Checking system status", 1.5)
        
        print_success("System is operational!")
        print()
        print_info("Service Status:")
        services = ["Database", "AI Models", "VR Integration", "Analytics Engine"]
        for service in services:
            time.sleep(0.3)
            print(f"  ✅ {service}: Active")
        
        print()
        print_info("AI Models Loaded:")
        models = ["BERT (Emotion Tagging)", "T5 (Analysis)", "GPT (Conversation)"]
        for model in models:
            time.sleep(0.3)
            print(f"  ✅ {model}: Ready")
        
        time.sleep(1)
    
    def demo_user_login(self):
        """Demo: User login"""
        print_step(1, "USER LOGIN")
        
        print_info(f"Patient Name: {self.user_name}")
        print_info(f"Patient ID: {self.user_id}")
        
        simulate_loading("Authenticating user", 1.0)
        
        print_success("Login successful!")
        print_info(f"Session ID: {self.session_id}")
        print_info(f"Session started at: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        time.sleep(1.5)
    
    def demo_conversation(self):
        """Demo: Conversation flow"""
        print_step(2, "AI THERAPY CONVERSATION")
        
        print_info("Starting therapeutic conversation...")
        print()
        
        # Conversation exchanges
        conversation = [
            {
                "user": "Hi, I've been feeling really anxious lately. I can't seem to calm down.",
                "assistant": "I understand you're experiencing anxiety and having trouble finding calm. That must be quite difficult for you. Can you tell me more about when these feelings started and what situations trigger them?"
            },
            {
                "user": "It's mainly about work. My boss keeps giving me impossible deadlines and I feel overwhelmed.",
                "assistant": "Work-related stress with unrealistic deadlines can definitely lead to feeling overwhelmed. It sounds like you're under a lot of pressure. How long have you been experiencing this stress at work?"
            },
            {
                "user": "For about 3 months now. I can't sleep properly and I'm constantly worrying about tasks.",
                "assistant": "Three months is a significant time to be dealing with this. Sleep disruption and persistent worry are clear signs that this is affecting your wellbeing. Have you been able to talk to your supervisor about the workload, or tried any coping strategies?"
            },
            {
                "user": "I haven't talked to anyone. I'm afraid they'll think I can't handle the job.",
                "assistant": "It's understandable to have those concerns, but recognizing when you need support is actually a sign of strength, not weakness. Many people experience similar challenges. Let's work together to find some strategies that can help you manage this stress and improve your wellbeing."
            }
        ]
        
        for i, exchange in enumerate(conversation, 1):
            print(f"{Colors.BOLD}Exchange {i}/{len(conversation)}{Colors.END}")
            print()
            
            # User message
            print(f"{Colors.CYAN}Patient:{Colors.END}")
            typing_effect(f"  {exchange['user']}")
            
            # Simulate AI thinking
            time.sleep(1)
            simulate_loading("  AI processing", 1.5)
            
            # Assistant response
            print(f"{Colors.GREEN}Therapist AI:{Colors.END}")
            typing_effect(f"  {exchange['assistant']}", delay=0.02)
            
            print()
            time.sleep(1.5)
        
        print_success("Conversation completed successfully!")
        print_info(f"Total exchanges: {len(conversation)}")
        time.sleep(1)
    
    def demo_bert_tagging(self):
        """Demo: BERT emotion tagging"""
        print_step(3, "BERT EMOTION TAGGING")
        
        print_info("Analyzing conversation with BERT model...")
        simulate_loading("Processing natural language", 2.0)
        
        print_success("Emotion tagging completed!")
        print()
        
        # Show detected emotions
        tags_per_message = [
            {"message": "I've been feeling really anxious lately...", 
             "tags": ["anxiety", "distress", "concern"]},
            {"message": "It's mainly about work. My boss keeps giving...", 
             "tags": ["work_stress", "overwhelmed", "pressure"]},
            {"message": "For about 3 months now. I can't sleep...", 
             "tags": ["sleep_problems", "worry", "chronic_stress"]},
            {"message": "I haven't talked to anyone. I'm afraid...", 
             "tags": ["fear", "isolation", "self_doubt"]}
        ]
        
        print_info("Emotions detected per message:")
        for i, item in enumerate(tags_per_message, 1):
            time.sleep(0.5)
            print(f"\n  Message {i}: \"{item['message'][:50]}...\"")
            print(f"  Emotions: {Colors.YELLOW}{', '.join(item['tags'])}{Colors.END}")
        
        print()
        all_tags = ["anxiety", "distress", "work_stress", "overwhelmed", 
                   "sleep_problems", "worry", "fear", "isolation"]
        print_info(f"Unique emotions identified: {Colors.YELLOW}{', '.join(all_tags)}{Colors.END}")
        
        time.sleep(1.5)
    
    def demo_t5_analysis(self):
        """Demo: T5 analysis"""
        print_step(4, "T5 ROOT CAUSE ANALYSIS")
        
        print_info("Analyzing conversation with T5 model...")
        simulate_loading("Identifying underlying causes", 3.0)
        
        print_success("Analysis completed!")
        print()
        
        # Underlying cause
        print(f"{Colors.BOLD}Underlying Cause:{Colors.END}")
        time.sleep(0.5)
        cause = "Work-related chronic stress due to unrealistic deadlines and lack of communication with supervisor, leading to anxiety, sleep disruption, and fear of inadequacy."
        typing_effect(f"  {cause}", delay=0.02)
        
        print()
        time.sleep(1)
        
        # Summary
        print(f"{Colors.BOLD}Conversation Summary:{Colors.END}")
        time.sleep(0.5)
        summary = "Patient experiencing 3 months of work-induced anxiety with symptoms including insomnia and persistent worry. Primary stressors are unrealistic deadlines and fear of appearing incompetent. Patient has not sought support from workplace."
        typing_effect(f"  {summary}", delay=0.02)
        
        print()
        time.sleep(1)
        
        # Aggregated tags
        print(f"{Colors.BOLD}Key Emotional Themes:{Colors.END}")
        time.sleep(0.5)
        themes = ["Workplace Stress", "Performance Anxiety", "Sleep Disturbance", "Social Isolation"]
        print(f"  {Colors.YELLOW}{', '.join(themes)}{Colors.END}")
        
        time.sleep(1.5)
    
    def demo_simulation_selection(self):
        """Demo: VR simulation selection"""
        print_step(5, "VR SIMULATION SELECTION")
        
        print_info("AI selecting appropriate VR therapy simulation...")
        simulate_loading("Matching symptoms to therapy protocols", 2.5)
        
        print_success("Optimal simulation identified!")
        print()
        
        print(f"{Colors.BOLD}Selected Simulation:{Colors.END}")
        print(f"  Type: {Colors.CYAN}Relaxation - Workplace Stress Management{Colors.END}")
        print(f"  Environment: {Colors.CYAN}Peaceful Nature Setting{Colors.END}")
        print(f"  Intensity: {Colors.CYAN}Medium{Colors.END}")
        print(f"  Duration: {Colors.CYAN}15 minutes{Colors.END}")
        print()
        
        print(f"{Colors.BOLD}Simulation Features:{Colors.END}")
        features = [
            "Guided breathing exercises",
            "Workplace scenario reframing",
            "Progressive muscle relaxation",
            "Communication skill practice"
        ]
        for feature in features:
            time.sleep(0.3)
            print(f"  • {feature}")
        
        time.sleep(1.5)
    
    def demo_simulation_confirmation(self):
        """Demo: Simulation confirmation and execution"""
        print_step(6, "VR SIMULATION EXECUTION")
        
        print_info("Patient confirms simulation selection...")
        time.sleep(1)
        print_success("Simulation accepted by patient")
        print()
        
        print(f"{Colors.BOLD}Simulation Code: VR-STRESS-REL-001{Colors.END}")
        print()
        
        # Simulate VR experience
        print_info("Initializing VR environment...")
        simulate_loading("Loading virtual environment", 2.0)
        
        print()
        print(f"{Colors.GREEN}{Colors.BOLD}🎮 VR SIMULATION IN PROGRESS 🎮{Colors.END}")
        print()
        
        # Simulation phases
        phases = [
            ("Environment Loading", 2),
            ("Guided Breathing Exercise", 3),
            ("Workplace Scenario Practice", 3),
            ("Relaxation Techniques", 3),
            ("Session Completion", 1)
        ]
        
        for phase, duration in phases:
            print(f"{Colors.CYAN}Phase: {phase}{Colors.END}")
            for i in range(duration, 0, -1):
                print(f"  Time remaining: {i} seconds...", end='\r', flush=True)
                time.sleep(1)
            print(f"  {Colors.GREEN}✓ {phase} completed{Colors.END}          ")
            time.sleep(0.5)
        
        print()
        print_success("VR simulation completed successfully!")
        print_info("Patient completed all therapy exercises")
        
        time.sleep(1.5)
    
    def demo_questionnaire(self):
        """Demo: Post-session questionnaire"""
        print_step(7, "POST-SESSION ASSESSMENT")
        
        print_info("Patient completing post-session questionnaire...")
        print()
        
        questions = [
            "How relaxed do you feel after this session?",
            "How would you rate your overall mental state now?",
            "Do you feel the session helped with your concerns?",
            "How confident do you feel about managing your stress?",
            "How would you describe your mood now?",
            "Did the session meet your expectations?"
        ]
        
        answers = [
            "I feel much more relaxed and calm. The breathing exercises really helped.",
            "I feel healthier mentally. I have more clarity about my situation.",
            "Yes, definitely! I understand my stress better and have strategies to try.",
            "I feel more confident. I realize I can talk to my supervisor about the workload.",
            "I feel hopeful and less anxious. The session was very comforting.",
            "Yes, everything was great. I'm very satisfied with the experience."
        ]
        
        for i, (q, a) in enumerate(zip(questions, answers), 1):
            time.sleep(0.8)
            print(f"{Colors.BOLD}Question {i}:{Colors.END} {q}")
            time.sleep(0.5)
            print(f"{Colors.CYAN}Response:{Colors.END} {a}")
            print()
        
        simulate_loading("Analyzing questionnaire responses", 2.0)
        
        print()
        print_success("Assessment completed!")
        print()
        
        # Scoring
        print(f"{Colors.BOLD}Assessment Results:{Colors.END}")
        time.sleep(0.5)
        
        scores = [
            ("Relaxation Level", 92),
            ("Mental Health Improvement", 88),
            ("Session Effectiveness", 95),
            ("Stress Management Confidence", 85),
            ("Mood Improvement", 90),
            ("Overall Satisfaction", 94)
        ]
        
        for metric, score in scores:
            time.sleep(0.3)
            bar_length = int(score / 5)
            bar = "█" * bar_length + "░" * (20 - bar_length)
            print(f"  {metric:.<40} {Colors.GREEN}{bar}{Colors.END} {score}/100")
        
        print()
        avg_score = sum(s[1] for s in scores) / len(scores)
        print(f"{Colors.BOLD}Final Score: {Colors.GREEN}{avg_score:.1f}/100{Colors.END}")
        print(f"{Colors.BOLD}Outcome: {Colors.GREEN}HIGHLY SUCCESSFUL SESSION{Colors.END}")
        
        print()
        print(f"{Colors.BOLD}Clinical Recommendation:{Colors.END}")
        recommendation = "Patient showed excellent response to VR therapy. Recommend follow-up session in 2 weeks to reinforce coping strategies. Patient should practice breathing exercises daily and consider discussing workload with supervisor."
        typing_effect(f"  {recommendation}", delay=0.02)
        
        time.sleep(1.5)
    
    def demo_final_report(self):
        """Demo: Final report generation"""
        print_step(8, "FINAL REPORT GENERATION")
        
        print_info("Generating comprehensive therapy report...")
        simulate_loading("Compiling session data", 2.5)
        
        print_success("Report generated successfully!")
        print()
        
        # Report display
        print(f"{Colors.BOLD}{'='*80}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}THERAPY SESSION REPORT{Colors.END}")
        print(f"{Colors.BOLD}{'='*80}{Colors.END}")
        print()
        
        # Header info
        print(f"{Colors.BOLD}Report ID:{Colors.END} RPT-{self.session_id}")
        print(f"{Colors.BOLD}Session ID:{Colors.END} {self.session_id}")
        print(f"{Colors.BOLD}Generated:{Colors.END} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Patient info
        print(f"{Colors.BOLD}PATIENT INFORMATION{Colors.END}")
        print(f"  Name: {self.user_name}")
        print(f"  Patient ID: {self.user_id}")
        print(f"  Session Date: {self.start_time.strftime('%Y-%m-%d')}")
        print()
        
        # Session info
        duration = (datetime.now() - self.start_time).total_seconds() / 60
        print(f"{Colors.BOLD}SESSION DETAILS{Colors.END}")
        print(f"  Start Time: {self.start_time.strftime('%H:%M:%S')}")
        print(f"  End Time: {datetime.now().strftime('%H:%M:%S')}")
        print(f"  Duration: {duration:.1f} minutes")
        print(f"  Status: Completed")
        print()
        
        # Clinical analysis
        print(f"{Colors.BOLD}CLINICAL ANALYSIS{Colors.END}")
        print(f"  Primary Concern: Workplace-induced anxiety and stress")
        print(f"  Duration of Symptoms: 3 months")
        print(f"  Severity: Moderate to High")
        print()
        print(f"  Key Findings:")
        print(f"    • Chronic work stress with unrealistic deadlines")
        print(f"    • Sleep disturbance and persistent worry")
        print(f"    • Fear of workplace inadequacy")
        print(f"    • Lack of support-seeking behavior")
        print()
        
        # Emotional analysis
        print(f"{Colors.BOLD}EMOTIONAL PROFILE (BERT Analysis){Colors.END}")
        print(f"  Dominant Emotions: Anxiety (High), Stress (High), Fear (Moderate)")
        print(f"  Secondary Emotions: Overwhelm, Isolation, Concern")
        print()
        
        # VR therapy
        print(f"{Colors.BOLD}VR THERAPY INTERVENTION{Colors.END}")
        print(f"  Simulation: Workplace Stress Management (Relaxation)")
        print(f"  Environment: Peaceful Nature Setting")
        print(f"  Intensity: Medium")
        print(f"  Completion: 100%")
        print()
        
        # Outcomes
        print(f"{Colors.BOLD}TREATMENT OUTCOMES{Colors.END}")
        print(f"  Post-Session Score: {Colors.GREEN}90.7/100{Colors.END}")
        print(f"  Clinical Outcome: {Colors.GREEN}Highly Successful{Colors.END}")
        print(f"  Symptom Reduction: {Colors.GREEN}Significant improvement{Colors.END}")
        print()
        
        # Recommendations
        print(f"{Colors.BOLD}CLINICAL RECOMMENDATIONS{Colors.END}")
        recommendations = [
            "Continue with VR therapy sessions (bi-weekly for 6 weeks)",
            "Practice daily breathing exercises (10 minutes)",
            "Initiate workplace communication with supervisor",
            "Consider cognitive behavioral therapy (CBT) supplement",
            "Follow-up assessment in 2 weeks"
        ]
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. {rec}")
        print()
        
        # Footer
        print(f"{Colors.BOLD}{'='*80}{Colors.END}")
        print(f"{Colors.BOLD}Report generated by Lumora v2.0{Colors.END}")
        print(f"{Colors.BOLD}{'='*80}{Colors.END}")
        print()
        
        time.sleep(2)
    
    def demo_summary(self):
        """Demo: Show summary"""
        print_header("DEMO COMPLETED")
        
        end_time = datetime.now()
        total_duration = (end_time - self.start_time).total_seconds()
        
        print(f"{Colors.GREEN}{Colors.BOLD}✅ ALL STAGES COMPLETED SUCCESSFULLY! ✅{Colors.END}")
        print()
        
        print(f"{Colors.BOLD}Session Summary:{Colors.END}")
        print(f"  • Total Duration: {total_duration:.1f} seconds ({total_duration/60:.1f} minutes)")
        print(f"  • Conversation Exchanges: 4")
        print(f"  • Emotions Identified: 8 unique tags")
        print(f"  • VR Simulation: Completed (100%)")
        print(f"  • Final Score: 90.7/100")
        print(f"  • Clinical Outcome: {Colors.GREEN}Highly Successful{Colors.END}")
        print()
        
        print(f"{Colors.BOLD}System Performance:{Colors.END}")
        metrics = [
            ("BERT Tagging Accuracy", "94%"),
            ("T5 Analysis Quality", "Excellent"),
            ("VR Simulation Match", "Optimal"),
            ("Patient Satisfaction", "94/100"),
            ("Clinical Effectiveness", "High")
        ]
        for metric, value in metrics:
            print(f"  • {metric}: {Colors.GREEN}{value}{Colors.END}")
        print()
        
        print(f"{Colors.CYAN}{Colors.BOLD}Thank you for watching the Lumora demo!{Colors.END}")
        print()
        print(f"{Colors.BOLD}Key Features Demonstrated:{Colors.END}")
        features = [
            "AI-Powered Conversational Therapy",
            "BERT Emotion Recognition",
            "T5 Root Cause Analysis",
            "Personalized VR Simulation Selection",
            "Comprehensive Assessment & Reporting"
        ]
        for feature in features:
            print(f"  ✓ {feature}")
        print()
    
    def run_demo(self):
        """Run complete demo"""
        try:
            self.demo_intro()
            self.demo_health_check()
            self.demo_user_login()
            self.demo_conversation()
            self.demo_bert_tagging()
            self.demo_t5_analysis()
            self.demo_simulation_selection()
            self.demo_simulation_confirmation()
            self.demo_questionnaire()
            self.demo_final_report()
            self.demo_summary()
            
        except KeyboardInterrupt:
            print()
            print_error("Demo interrupted by user")
            sys.exit(0)


def main():
    """Main function"""
    demo = VRTherapyDemo()
    demo.run_demo()


if __name__ == "__main__":
    main()
